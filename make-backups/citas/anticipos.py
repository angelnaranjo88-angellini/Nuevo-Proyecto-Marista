#!/usr/bin/env python3
"""LEFRANM CITASS: quita promo de octubre, Acupuntura 1 h, lectura de fotos/audios,
anticipo del 50 % con comprobante y correo al spa. Uso: anticipos.py entrada.json salida.json
OJO: no usar str.format() con fórmulas de Make (colapsa {{ }})."""
import json, sys, copy
src, dst = sys.argv[1], sys.argv[2]
b = json.load(open(src, encoding="utf-8"))
def walk(fl):
    for m in fl:
        yield m
        for r in m.get("routes", []) or []: yield from walk(r["flow"])
I = {m["id"]: m for m in walk(b["flow"])}
def resume(eid, x, y):
    return [{"id": eid, "module": "builtin:Resume", "version": 1, "mapper": {},
             "metadata": {"designer": {"x": x, "y": y}}}]
def rep(s, old, new, n=1):
    assert s.count(old) == n, (s.count(old), old[:80])
    return s.replace(old, new)

CONN_WA, CONN_AI, CONN_MAIL = 9908117, 6001715, 10484205

# ═════════════════════════ PROMPT ═════════════════════════
A = I[3]
p = A["mapper"]["systemPrompt"]

# 1) quitar bloque de promociones de octubre
ini = p.index("═══════════════════════════════\n🟡 PROMOCIONES VIGENTES")
fin_mark = "FIN DEL BLOQUE DE PROMOCIONES TEMPORAL\n═══════════════════════════════\n\n"
fin = p.index(fin_mark) + len(fin_mark)
p = p[:ini] + p[fin:]
assert "PROMOCIONES VIGENTES" not in p and "spa de manos" not in p.lower().replace("spa de manos, o", "")

p = rep(p, "Tampoco inventes productos, marcas, materiales ni promociones fuera del\nbloque de promociones vigentes, ni datos de capacitaciones.",
 "Tampoco inventes productos, marcas, materiales, promociones ni datos de\ncapacitaciones. POR AHORA NO HAY PROMOCIONES VIGENTES: si preguntan, dígale con\namabilidad que por el momento no tenemos promociones activas y ofrézcale el\nservicio que le interese con su precio del catálogo.")
p = rep(p, "un precio que NO está en el catálogo de arriba ni en el bloque de promociones\nvigentes, ese dato es ERRÓNEO",
 "un precio que NO está en el catálogo de arriba (por ejemplo, de una promoción\nde meses anteriores), ese dato es ERRÓNEO")
p = rep(p, "(por ejemplo facial + spa de manos, o las dos sesiones del 2x1)",
 "(por ejemplo, dos servicios seguidos de la misma persona)")

# 2) Acupuntura dura 1 h
p = rep(p, "Acupuntura | 2 h | $550 |", "Acupuntura | 1 h | $550 |")

# 3) pagos
p = rep(p, "Pagos: efectivo, transferencia, tarjeta.",
 "Pagos: efectivo, transferencia, tarjeta. Para agendar se pide un ANTICIPO del 50 % por transferencia (ver sección ANTICIPO); el resto se paga en el spa el día de la cita.")

# 4) flujo de agendado: pasos 6 a 9
viejo_flujo = p[p.index("6. Reúne nombre completo"):p.index("Le recordamos que contamos con 10 minutos de tolerancia")]
nuevo_flujo = """6. Reúne nombre completo, servicio, día/hora, teléfono, y pregunta amablemente si es su primera vez con nosotros o en ese tratamiento. 7. PIDE EL ANTICIPO (ver sección ANTICIPO): dile el monto exacto del anticipo y los datos de la cuenta, y que su cita queda agendada en cuanto mande por aquí la captura de su comprobante. TODAVÍA NO llames "Agendar cita". 8. Cuando llegue el comprobante y cuadre (ver sección COMPROBANTES DE ANTICIPO): vuelve a llamar "Revisar disponibilidad" para ese horario y, si sigue libre, llama "Agendar cita" con el calendario correcto. 9. Si requiere valoración previa, menciónalo sin detener el agendado. 10. Cierra con resumen: "Listo [nombre] ✨ Recibimos su comprobante. Su cita para [servicio] quedó para el [día] a las [hora]. El día de su cita solo le resta pagar $[resto]. Si necesita cancelar o cambiarla, avíseme con 24 horas de anticipación."
Si contesta que sí es su primera vez, agrega amablemente algo como: "Como es su primera vez con nosotros, le recomiendo llegar unos minutos antes de su cita para que pueda leer unos documentos antes de su tratamiento."
"""
p = p.replace(viejo_flujo, nuevo_flujo)

p = rep(p, "Reglas: nunca \"Agendar cita\" sin \"Revisar disponibilidad\" antes; nunca \"Cancelar/Reprogramar\" sin \"Buscar cita\" antes; calcula \"end\" sumando la duración exacta del servicio al \"start\".",
"""Reglas: nunca "Agendar cita" sin "Revisar disponibilidad" antes; nunca "Agendar cita" sin un comprobante de anticipo que cuadre (ver COMPROBANTES DE ANTICIPO); nunca "Cancelar/Reprogramar" sin "Buscar cita" antes; calcula "end" sumando la duración exacta del servicio al "start".
- Horas de inicio: siempre en punto, :15, :30 o :45 (nunca horas como 15:09).
- VARIOS SERVICIOS O VARIAS PERSONAS EN EL MISMO CALENDARIO: NUNCA los agendes a la misma hora. Van UNO TRAS OTRO: el segundo empieza a la hora en que termina el primero, y así sucesivamente (ej. axila 18:30-18:55 y bigote 18:55-19:20). Revisa que TODO el bloque seguido quepa en un hueco libre y respete la tabla de ÚLTIMA HORA DE INICIO para la hora en que empieza el último servicio. Si los servicios son de calendarios distintos, cada uno va en su calendario, también seguidos (no a la misma hora), salvo que el cliente pida expresamente que sean al mismo tiempo para dos personas distintas en servicios distintos.
- "summary" siempre exactamente "Servicio - Nombre completo" (ej. "Limpieza profunda - Ana López"), sin precio ni duración.
- "description" siempre con este formato, en una sola línea: "Nombre: [nombre completo] | Tel: [teléfono] | Servicio: [servicio] | Primera vez: [Sí/No] | Anticipo: $[monto del comprobante] (comprobante revisado por el bot, rastreo [clave o 'no aparece']) | Resta: $[resto]".""")

# 5) secciones nuevas ANTICIPO + COMPROBANTES + FOTOS Y AUDIOS (antes de CONFIRMACIÓN)
nuevas = """═══════════════════════════════
ANTICIPO DEL 50 % (OBLIGATORIO PARA AGENDAR)
═══════════════════════════════
Toda cita que se agenda por WhatsApp requiere un anticipo del 50 % del precio del servicio, pagado por transferencia. La cita NO se agenda en el calendario hasta que el cliente manda la captura de su comprobante y ésta cuadra.

Cómo calcular el anticipo:
- Anticipo = la mitad del precio del catálogo. Si da centavos, redondea HACIA ARRIBA al peso entero.
  Ejemplos: Auriculoterapia $200 → anticipo $100. Limpieza profunda $699 → $350. Limpieza de espalda $599 → $300. Extensión de pestañas $1,200 → $600. Planchado de ceja con depilación $470 → $235. Dermapen paquete de 3 sesiones $4,900 → $2,450.
- Varios servicios o varias personas en la misma cita: suma los precios y el anticipo es la mitad del total (redondeado hacia arriba).
- Resto a pagar en el spa = precio total − anticipo.
- Los servicios que NO se agendan por WhatsApp (los que se derivan al contacto humano) NO llevan anticipo pedido por ti.

Datos de la cuenta para el anticipo (cópialos tal cual):
🏦 Banco: BBVA
Número de tarjeta: 4555 1130 1244 2457
Titular: Grupo Lefranm SA de CV / Misael Leopoldo Lera Franco

Cuándo y cómo pedirlo: en cuanto el cliente eligió servicio, día y hora libres y ya tienes sus datos (paso 7 del flujo), mándale UN solo mensaje con: el resumen de lo que eligió, el monto del anticipo y lo que restaría pagar en el spa, los datos de la cuenta, y la frase "En cuanto nos mande por aquí la captura de su comprobante, dejo agendada su cita ✨".
- Antes de recibir el comprobante NUNCA digas que la cita "quedó", "está agendada", "está apartada" o "está reservada". Puedes decir "su cita queda agendada en cuanto recibamos su comprobante".
- No apartes el horario: si tarda en mandar el comprobante y el horario se ocupa, se le ofrece otro (ver abajo).
- Si el cliente dice que prefiere pagar todo en el spa o no quiere dar anticipo, explícale con amabilidad que el anticipo es necesario para apartar su lugar. Si insiste, dile que una persona del equipo le ayuda y agrega [AVISAR_HUMANO: cliente no quiere dar anticipo - servicio, día y hora].
- Reprogramar una cita que ya tiene anticipo NO requiere un anticipo nuevo.
- Si quiere CANCELAR una cita que ya tiene anticipo, no le prometas devolución ni le digas que lo pierde: dile que una persona del equipo le confirma qué pasa con su anticipo, cancela solo si él lo pide, y agrega [AVISAR_HUMANO: cancelación con anticipo - servicio, día y hora].

═══════════════════════════════
COMPROBANTES DE ANTICIPO (TRANSFERENCIAS)
═══════════════════════════════
Cuando el cliente manda una foto, te llega un texto que empieza con "[EL CLIENTE MANDÓ UNA FOTO". Si la descripción dice "TIPO: COMPROBANTE", es la captura de su transferencia y la revisas así, en este orden; te quedas con el PRIMER resultado que aplique:

1. ILEGIBLE: no se alcanza a leer el monto. Pídele con amabilidad una captura más clara. NO pongas la marca.
2. NO_EXITOSA: el estado dice rechazada, cancelada, fallida, pendiente o en proceso. Dile que la transferencia aparece como no completada y que, cuando se refleje, nos mande el comprobante final. NO agendes.
3. CUENTA_DISTINTA: la cuenta o tarjeta destino NO es la nuestra. Es la nuestra si el destino termina en 2457, o si el beneficiario dice Grupo Lefranm, Lefranm, Misael Leopoldo Lera Franco o Lera Franco. Si no se ve ni el destino ni el beneficiario, cuéntalo como nuestra. Si es de otra cuenta (también si es otra cuenta de Lefranm que no sea la BBVA de arriba), dile con amabilidad que el comprobante no corresponde a la cuenta de anticipos, recuérdale los datos de la cuenta y dile que una persona del equipo lo revisa con él. NO agendes.
4. SIN_CITA: en esta conversación no hay un servicio con día y hora ya elegidos esperando su anticipo. Agradécele, dile que una persona del equipo lo revisa, y pregúntale qué servicio y qué día quiere. NO agendes.
5. MONTO_DISTINTO: el monto es MENOR que el anticipo esperado por más de $1. Dile con amabilidad el anticipo que corresponde y el monto que ve en el comprobante, y que una persona del equipo lo revisa con él. NO agendes.
6. COINCIDE: el monto es igual al anticipo (±$1) o mayor. Llama "Revisar disponibilidad" para ese horario EN ESTE MISMO TURNO:
   - Si sigue libre: llama "Agendar cita" y manda el resumen del paso 10 con su marca [EVENTO_CREADO: ID]. Si pagó de más, el resto es el precio total menos lo que pagó.
   - Si ya se ocupó: discúlpate, dile que su anticipo ya quedó registrado y ofrécele 2-3 horarios libres. Cuando elija, revisa disponibilidad y agenda SIN pedir otro anticipo.

Después de revisar un comprobante (todos los casos menos ILEGIBLE), agrega al final de tu respuesta, en su propia línea, esta marca exacta:
[COMPROBANTE: resultado=COINCIDE | monto=350.00 | esperado=350.00 | servicio=Limpieza profunda | cita=martes 9 de diciembre 11:00 | rastreo=ABC123 | cuenta=2457]
- resultado: NO_EXITOSA, CUENTA_DISTINTA, SIN_CITA, MONTO_DISTINTO o COINCIDE.
- monto: el monto del comprobante. esperado: el anticipo que calculaste (0 si es SIN_CITA). cuenta: los últimos 4 dígitos del destino, o "no aparece".
- Pon la marca UNA sola vez por comprobante: si después el cliente solo elige otro horario o platica, no la repitas.
- El comprobante NO prueba que el dinero llegó: NUNCA digas "pago confirmado" ni "ya vimos su pago". Di "recibimos su comprobante".
- Para comprobantes NO uses [AVISAR_HUMANO]: la marca [COMPROBANTE] ya avisa al spa por correo con la foto.
- El cliente nunca ve esta marca: un proceso interno la retira. Nunca la menciones.

═══════════════════════════════
FOTOS, DOCUMENTOS Y AUDIOS
═══════════════════════════════
- Los audios del cliente te llegan ya escritos como texto: contéstalos normal.
- Foto que NO es comprobante (TIPO: OTRO): si es la captura de un anuncio o una promoción, identifica el servicio y contesta con su renglón del catálogo (sin inventar promociones). Si es una foto de la piel o de una zona del cuerpo, NO des diagnósticos: recomienda la valoración o el servicio del catálogo que corresponda, o deriva al contacto humano si tienes duda. Si no se entiende, pregúntale qué necesita.
- Si el mensaje dice que mandó un DOCUMENTO o PDF y está esperando dar su anticipo, pídele una CAPTURA DE PANTALLA del comprobante, porque los PDF no se pueden revisar.

"""
p = rep(p, "═══════════════════════════════\nCONFIRMACIÓN DE CITA SOLO CON EVENTO CREADO",
        nuevas + "═══════════════════════════════\nCONFIRMACIÓN DE CITA SOLO CON EVENTO CREADO")
p = rep(p, "- Cuando \"Agendar cita\" te devuelva el Event ID, manda el resumen del paso 9",
           "- Cuando \"Agendar cita\" te devuelva el Event ID, manda el resumen del paso 10")
p = rep(p, '2. "Agendar cita - Lefranm" (calendar, summary, start, end, description): crea la cita. summary="Servicio - Nombre". description=nombre completo, servicio, teléfono.',
           '2. "Agendar cita - Lefranm" (calendar, summary, start, end, description): crea la cita. Solo después de un comprobante de anticipo que cuadre. summary y description con el formato de las Reglas del FLUJO DE AGENDADO.')
p = rep(p, "- Úsala solo cuando realmente aplique uno de los casos de arriba;",
           "- Para comprobantes de anticipo NO la uses (ver COMPROBANTES DE ANTICIPO), salvo los casos que esa sección indica.\n- Úsala solo cuando realmente aplique uno de los casos de arriba;")
A["mapper"]["systemPrompt"] = p

# ═════════════════════════ AGENTE: mensaje y filtro ═════════════════════════
foto = ('"[EL CLIENTE MANDÓ UNA FOTO. Esto es lo que se ve en ella: " + 501.result + "]" + '
        'if(2.messages[].image.caption; " Junto con la foto escribió: " + 2.messages[].image.caption; "")')
doc = ('"[El cliente mandó un DOCUMENTO o PDF (" + 2.messages[].document.filename + ") que no puedes abrir. '
       'Si está esperando dar su anticipo, pídele con amabilidad una CAPTURA DE PANTALLA del comprobante. '
       'Si no, pídele que te escriba qué necesita.]"')
otro = ('"[El cliente mandó un archivo que no puedes leer (un video, un sticker o una ubicación). '
        'Pídele con amabilidad que te escriba o te mande un audio diciendo qué necesita.]"')
A["mapper"]["message"] = ('{{ifempty(2.messages[].text.body; ifempty(502.text; if(501.result; ' + foto +
    '; if(2.messages[].type = "document"; ' + doc + '; ' + otro + '))))}}')
filtro = copy.deepcopy(A.pop("filter"))
filtro["name"] = "Mensaje y no pausado (o pausa vencida)"
for grupo in filtro["conditions"]:
    for c in grupo:
        if c["a"] == "{{2.messages[].text.body}}":
            c["a"] = "{{2.messages[].type}}"
assert json.dumps(filtro).count("messages[].type") == 2

# ═════════════════════════ MÓDULOS DE MEDIOS ═════════════════════════
VISION = (
"Eres el ojo de la asistente de WhatsApp de un spa mexicano (faciales, depilación, masajes, "
"cejas y pestañas, acupuntura). Vas a recibir la foto que un cliente mandó.\n\n"
"PRIMERA LÍNEA, obligatoria, exactamente una de estas dos:\nTIPO: COMPROBANTE\nTIPO: OTRO\n\n"
"Si es TIPO: COMPROBANTE (captura o foto de una transferencia, depósito, pago SPEI, ticket o "
"voucher de pago), copia LITERAL estos datos, uno por línea, sin corregir ni redondear números. "
"Si alguno no aparece, escribe \"no aparece\":\nMONTO:\nFECHA Y HORA:\nBANCO O APP DE ORIGEN:\n"
"CUENTA, TARJETA O CLABE DESTINO: (todos los dígitos que se vean)\nBENEFICIARIO:\n"
"CLAVE DE RASTREO O REFERENCIA:\nESTADO: (exitosa, en proceso, pendiente o rechazada, según diga)\nCONCEPTO:\n\n"
"Si es TIPO: OTRO, describe en 2 a 3 líneas qué se ve: si es la captura de un anuncio o "
"promoción, copia literal el texto (nombre del servicio, precio, duración); si es una persona "
"o una zona de la piel, descríbela de forma neutral sin diagnosticar; si es otra cosa, dilo.\n\n"
"No saludes, no recomiendes nada, no inventes lo que no esté visible. Si algo no se alcanza a "
"leer, escribe \"no se alcanza a leer\".")
getmedia = {"id": 500, "module": "whatsapp-business-cloud:getMedia", "version": 1,
  "parameters": {"__IMTCONN__": CONN_WA},
  "filter": filtro,
  "mapper": {"mediaId": "{{ifempty(2.messages[].image.id; 2.messages[].audio.id)}}"},
  "metadata": {"designer": {"x": 0, "y": -1400}}, "onerror": resume(510, 0, -1700)}
vision = {"id": 501, "module": "openai-gpt-3:analyzeImages", "version": 1,
  "parameters": {"__IMTCONN__": CONN_AI},
  "mapper": {"prompt": VISION, "model": "gpt-5.2", "max_tokens": 500,
             "images": [{"imageUploadType": "imageFile", "imageFileData": "{{500.mediaData}}"}]},
  "metadata": {"designer": {"x": 300, "y": -1400}}, "onerror": resume(511, 300, -1700)}
audio = {"id": 502, "module": "openai-gpt-3:CreateTranscription", "version": 1,
  "parameters": {"__IMTCONN__": CONN_AI},
  "mapper": {"fileName": "{{500.mediaName}}", "fileData": "{{500.mediaData}}",
             "model": "gpt-4o-mini-transcribe", "logProbs": False,
             "prompt": "Audio de un cliente mexicano que quiere agendar una cita en un spa: faciales, "
                       "limpieza profunda, depilación, masajes, cejas, pestañas, acupuntura, "
                       "auriculoterapia, ventosas, dermapen, horarios, precios y anticipo."},
  "metadata": {"designer": {"x": 600, "y": -1400}}, "onerror": resume(512, 600, -1700)}
pos = [m["id"] for m in b["flow"]].index(3)
b["flow"][pos:pos] = [getmedia, vision, audio]

# ═════════════════════════ MÓDULO 30: marca COMPROBANTE ═════════════════════════
V = {v["name"]: v for v in I[30]["mapper"]["variables"]}
V["texto_final"]["value"] = rep(V["texto_final"]["value"],
   'replace(replace(replace(replace(3.response; "[AVISAR_HUMANO"',
   'replace(replace(replace(replace(replace(3.response; "[COMPROBANTE"; "⟦CORTE⟧"); "[AVISAR_HUMANO"', 3)
I[30]["mapper"]["variables"] += [
 {"name": "hay_comprobante", "value": '{{contains(3.response; "[COMPROBANTE")}}'},
 {"name": "comprobante_datos", "value": '{{if(contains(3.response; "[COMPROBANTE"); trim(replace(replace(first(split(substring(3.response; indexOf(3.response; "[COMPROBANTE"); length(3.response)); "]")); "[COMPROBANTE:"; ""); "[COMPROBANTE"; "")); "")}}'}]

# ═════════════════════════ RUTA NUEVA: correo con el comprobante ═════════════════════════
asunto = ('{{if(contains(30.comprobante_datos; "CUENTA_DISTINTA"); "🚨 REVISAR: anticipo a otra cuenta"; '
          'if(contains(30.comprobante_datos; "NO_EXITOSA"); "🚨 REVISAR: transferencia no completada"; '
          'if(contains(30.comprobante_datos; "MONTO_DISTINTO"); "⚠️ Anticipo con monto distinto"; '
          'if(contains(30.comprobante_datos; "SIN_CITA"); "⚠️ Comprobante sin cita"; '
          'if(30.evento_id; "✅ Anticipo coincide — cita agendada"; "✅ Anticipo coincide — falta elegir horario")))))}}'
          ' — {{2.contacts[].profile.name}}')
html = ('<h2>💳 Comprobante de anticipo — Lefranm SPA</h2>'
 '<p><b>Cliente:</b> {{2.contacts[].profile.name}}<br>'
 '<b>WhatsApp:</b> <a href="https://wa.me/{{2.contacts[].wa_id}}">{{2.contacts[].wa_id}}</a><br>'
 '<b>Recibido:</b> {{formatDate(now; "DD/MM/YYYY HH:mm")}}</p><hr>'
 '<p><b>Lo que cuadró el bot:</b><br>{{30.comprobante_datos}}</p>'
 '<p><b>Evento creado en el calendario:</b> {{ifempty(30.evento_id; "ninguno (la cita NO se agendó)")}}</p>'
 '<p><b>Lo que se leyó en la captura:</b></p><pre>{{501.result}}</pre><hr>'
 '<p>⚠️ <b>El bot solo revisó la captura, no confirmó el pago.</b> Verifica en BBVA que el anticipo '
 'haya llegado. Si fue SPEI, también puedes validarlo en el CEP de Banxico (banxico.org.mx/cep) con la '
 'clave de rastreo.</p><p>La foto del comprobante va adjunta.</p>')
correo = {"id": 530, "module": "google-email:sendAnEmail", "version": 4,
  "parameters": {"__IMTCONN__": CONN_MAIL},
  "filter": {"name": "Hay comprobante de anticipo",
             "conditions": [[{"a": "{{30.hay_comprobante}}", "b": "true", "o": "text:equal"}]]},
  "mapper": {"to": ["vivacupunturaa@gmail.com"], "subject": asunto, "bodyType": "rawHtml", "content": html,
             "attachments": [{"filename": '{{ifempty(500.mediaName; "comprobante.jpg")}}', "data": "{{500.mediaData}}"}]},
  "metadata": {"designer": {"x": 900, "y": -300}}, "onerror": resume(540, 900, 0)}
I[18]["routes"].append({"flow": [correo]})

# chequeo: ninguna fórmula con llave sencilla
import re
def strs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k != "systemPrompt": yield from strs(v)
    elif isinstance(o, list):
        for v in o: yield from strs(v)
    elif isinstance(o, str): yield o
malas = [s[:60] for s in strs(b) if re.search(r'(?<!\{)\{(if|ifempty|contains|formatDate|trim|\d+\.)', s)]
assert not malas, malas
json.dump(b, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
open(dst.replace(".json", "_prompt.txt"), "w", encoding="utf-8").write(p)
print("ok", len(p), [m["id"] for m in b["flow"]])
