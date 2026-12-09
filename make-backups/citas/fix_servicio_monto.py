"""Citas (5645150): evita que el bot cambie el servicio elegido y que acepte montos absurdos.
Uso: python3 citas/fix_servicio_monto.py ENTRADA.json SALIDA.json
Caso real (9 dic): clienta pide "limpieza facial", manda varias fotos juntas (7 ejecuciones
en paralelo sobre el mismo hilo del agente) y el resumen sale como "Eliminación de verrugas";
además un comprobante de $300.00 se leyó como 30000 y se agendó con "Resta: $-29301".
"""
import json, re, sys

src, dst = sys.argv[1], sys.argv[2]
b = json.load(open(src))
mods = {m['id']: m for m in b['flow']}
agent = mods[3]['mapper']
key = 'systemPrompt' if 'systemPrompt' in agent else None
if key is None:
    key = next(k for k, v in agent.items() if isinstance(v, str) and 'COMPROBANTES DE ANTICIPO' in v)
p = agent[key]

def rep(old, new):
    global p
    assert p.count(old) == 1, (p.count(old), old[:80])
    p = p.replace(old, new)

# 1) Servicio: lo decide el texto del cliente, no las fotos; confirmar si es genérico.
rep("1. Identifica servicio exacto. ",
    "1. Identifica servicio exacto: es el que el cliente PIDIÓ CON PALABRAS en el chat. Si lo pidió de forma genérica (\"una limpieza facial\", \"un facial\", \"un masaje\", \"depilación\") y en el catálogo hay más de una opción, pregúntale cuál quiere mostrando esas opciones con precio y duración, y no sigas hasta que elija una. Una vez elegido, ese servicio NO cambia a menos que el cliente pida otro con palabras: las fotos, anuncios o mensajes viejos de la conversación no lo cambian. Si dudas de cuál eligió, pregúntale. ")

# 2) El mensaje del anticipo confirma el servicio y pide avisar si algo está mal.
rep("y la frase \"En cuanto nos mande por aquí la captura de su comprobante, dejo agendada su cita ✨\".",
    "y la frase \"En cuanto nos mande por aquí la captura de su comprobante, dejo agendada su cita ✨\". En ese resumen escribe el nombre del servicio de forma natural (ej. \"Limpieza profunda (1 h 30 min, $699)\"), no pegues el renglón completo del catálogo, y termina con \"Si algo no es correcto, dígame antes de transferir 🙏\". Antes de mandarlo, verifica que el servicio sea el mismo que el cliente pidió en el chat.")

# 3) Montos: nunca aceptar más que el precio total, nunca resto negativo.
rep("5. MONTO_DISTINTO: el monto es MENOR que el anticipo esperado por más de $1.",
    "5. MONTO_DISTINTO: el monto es MENOR que el anticipo esperado por más de $1, O es MAYOR que el precio total del servicio (casi siempre es que los centavos se leyeron como pesos: $300⁰⁰ es 300.00, no 30000). Lee el monto con punto decimal.")
rep("6. COINCIDE: el monto es igual al anticipo (±$1) o mayor.",
    "6. COINCIDE: el monto es igual al anticipo (±$1) o mayor, SIN pasar del precio total del servicio.")
rep("Si pagó de más, el resto es el precio total menos lo que pagó.",
    "Si pagó de más, el resto es el precio total menos lo que pagó. El resto NUNCA puede ser negativo: si te sale negativo, es MONTO_DISTINTO y NO agendes.")

# 4) Fotos que no son comprobante no cambian el servicio ya elegido.
rep("si es la captura de un anuncio o una promoción, identifica el servicio y contesta con su renglón del catálogo (sin inventar promociones).",
    "si es la captura de un anuncio o una promoción, identifica el servicio y contesta con su renglón del catálogo (sin inventar promociones). Esa foto es solo información: si el cliente ya había elegido un servicio, NO lo cambies; pregúntale si quiere cambiarlo o agregarlo.")
rep("Si es una foto de la piel o de una zona del cuerpo, NO des diagnósticos:",
    "Si es una foto de la piel o de una zona del cuerpo, NO des diagnósticos ni cambies el servicio que ya eligió:")
rep("- Los audios del cliente te llegan ya escritos como texto: contéstalos normal.",
    "- Los audios del cliente te llegan ya escritos como texto: contéstalos normal.\n- Si el cliente manda varias fotos seguidas, contesta UNA sola vez considerando todas y sin cambiar el servicio que ya pidió con palabras.")
agent[key] = p

# 5) Visión: monto con punto decimal, centavos pequeños o elevados.
v = mods[501]['mapper']
old = "MONTO:\n"
assert v['prompt'].count(old) == 1
v['prompt'] = v['prompt'].replace(old,
    "MONTO: (con punto decimal, ej. 300.00. Muchas apps muestran los centavos pequeños o elevados junto al número: \"$300⁰⁰\" o \"$300 00\" es 300.00, NO 30000)\n")

# 6) Procesamiento secuencial: varias fotos seguidas ya no corren en paralelo sobre el mismo hilo.
b['metadata']['scenario']['sequential'] = True

s = json.dumps(b, ensure_ascii=False)
assert not re.search(r'(?<!\{)\{(?:if|ifempty|replace|get|first|contains|length|trim|lower|upper|parseNumber|formatDate|[0-9]+\.)', s), "fórmula con llave sencilla"
json.dump(b, open(dst, 'w'), ensure_ascii=False, indent=1)
print("ok", key, len(p))
