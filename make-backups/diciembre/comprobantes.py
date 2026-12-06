#!/usr/bin/env python3
"""Flujo de comprobantes de pago para LEFRANM COSMETICOS (5587862)."""
import json, copy, re

src = json.load(open("5587862_sin_buenfin.json", encoding="utf-8"))
out = copy.deepcopy(src)
def index(bp):
    d = {}
    def w(m):
        for x in m:
            d[x["id"]] = x
            for r in x.get("routes", []): w(r.get("flow", []))
            for e in x.get("onerror") or []: w([e])
    w(bp["flow"]); return d
I = index(out)
def resume(eid, x, y):
    return [{"id": eid, "module": "builtin:Resume", "version": 1, "mapper": {},
             "metadata": {"designer": {"x": x, "y": y}}}]

sp = I[12]["mapper"]["systemPrompt"]; E = []
def rep(tag, old, new):
    global sp
    assert sp.count(old) == 1, f"[{tag}] {sp.count(old)} veces"
    sp = sp.replace(old, new, 1); E.append(tag)

# ── prompt ───────────────────────────────────────────────────────────────
rep("tu funcion",
"Tú no confirmas pagos ni pides comprobantes — solo recopilas los datos, cierras el pedido y compartes los datos bancarios para que el cliente pague.",
"Tú no confirmas pagos: recopilas los datos, cierras el pedido, compartes los datos bancarios y, cuando el cliente te manda la foto de su comprobante, lo CUADRAS y se lo pasas al equipo para que lo valide en el banco (ver COMPROBANTES DE PAGO).")

rep("cierre: pedir el comprobante",
"En cuanto confirmemos su ficha de compra nos pondremos en contacto con usted.",
"Cuando haga su transferencia, por favor mándenos por aquí una captura de pantalla del comprobante y lo revisamos 🙂")

rep("contexto: formato",
"direccion_guardada=DIRECCION_O_VACIO]",
"direccion_guardada=DIRECCION_O_VACIO; pedido_pendiente_total=NUMERO_O_VACIO; pedido_fecha=FECHA_O_VACIO; pago_estado=pendiente|comprobante_...|VACIO]")

rep("contexto: explicar campos de pedido",
'- Si "direccion_guardada=" trae una dirección',
'''- "pedido_pendiente_total" es el total de la ÚLTIMA Ficha de Compra de este cliente, y "pedido_fecha" cuándo se hizo. "pago_estado" dice si ya mandó comprobante ("pendiente" = todavía no; "comprobante_..." = ya lo mandó). Úsalos solo para cuadrar comprobantes de pago (ver COMPROBANTES DE PAGO); no se los menciones al cliente por iniciativa propia.
- Si "direccion_guardada=" trae una dirección''')

rep("fotos: comprobante -> nueva seccion",
"- Si la foto es un COMPROBANTE DE PAGO, una transferencia o un recibo: tú no confirmas pagos. Agradécele, dile que el equipo lo va a verificar y se pondrá en contacto, y agrega la marca [AVISAR_HUMANO: comprobante de pago recibido].",
"- Si la descripción de la foto empieza con \"TIPO: COMPROBANTE\" (una transferencia, depósito o recibo de pago): sigue la sección COMPROBANTES DE PAGO. Con un comprobante NUNCA uses [AVISAR_HUMANO].")

rep("aviso humano: excepcion",
"En estos casos, agrega SIEMPRE al final",
"Excepción: los comprobantes de pago NO llevan esta marca, llevan la marca [COMPROBANTE: ...] de la sección COMPROBANTES DE PAGO.\n\nEn estos casos, agrega SIEMPRE al final")

SECCION = '''═══════════════════════════════════════
COMPROBANTES DE PAGO (TRANSFERENCIAS)
═══════════════════════════════════════
Cuando la descripción de la foto empieza con "TIPO: COMPROBANTE", el cliente te mandó la prueba de su pago. Tu trabajo es CUADRARLA, no confirmarla: una captura de pantalla se puede editar, así que el pago SOLO lo confirma el equipo en el banco. NUNCA digas "pago confirmado", "ya quedó pagado", "ya nos llegó" ni "ya vimos su pago". Di que lo RECIBISTE y que el equipo lo valida.

Datos para cuadrar:
- Monto esperado: "pedido_pendiente_total" del CONTEXTO_INTERNO. Si viene vacío, búscalo en la última Ficha de Compra de esta conversación.
- Nuestra cuenta: NU MEXICO, CLABE 638180000147033358, cuenta 00014703335, titular Misael Leopoldo Lera Franco. La cuenta del comprobante COINCIDE si termina en 3358 o en 3335, o si el beneficiario es Misael Leopoldo Lera Franco (aunque venga abreviado). Si el comprobante no muestra ni la cuenta ni el beneficiario, NO la cuentes como distinta: tómala como coincidente.

Decide UN solo resultado, revisando en este orden:
1. ILEGIBLE — no se alcanza a leer el monto. Pídele con amabilidad una captura más clara y completa, sin recortar. En este caso NO mandes la marca.
2. CUENTA_DISTINTA — se ve claramente una cuenta, CLABE o beneficiario que NO es el nuestro.
3. SIN_PEDIDO — no hay "pedido_pendiente_total" ni Ficha de Compra en la conversación.
4. MONTO_DISTINTO — el monto difiere del esperado por más de $1.
5. COINCIDE — el monto es el esperado (con $1 de tolerancia por redondeo) y la cuenta coincide o no se ve.

Qué decirle al cliente (corto y cálido):
- COINCIDE: "¡Muchas gracias! 🙌 Recibimos su comprobante por $X, que coincide con su pedido. El equipo lo valida en el banco y en cuanto salga su pedido le avisamos 💚"
- MONTO_DISTINTO: menciona con amabilidad la diferencia ("su pedido es por $X y el comprobante es por $Y") y dile que ya se lo pasaste al equipo para que lo revise con usted. Nunca lo regañes ni le exijas nada.
- CUENTA_DISTINTA: "Gracias por mandarlo 🙂 Veo que la cuenta del comprobante no coincide con la nuestra; ya se lo pasé al equipo para que lo revise con usted." y vuelve a darle nuestros datos bancarios por si se equivocó de cuenta.
- SIN_PEDIDO: agradécele, pregúntale de qué pedido es, y dile que ya se lo pasaste al equipo.

En todos los casos MENOS ILEGIBLE, agrega al final de tu respuesta, en su propia línea, esta marca exacta (el cliente NUNCA la ve; un proceso interno la quita):
[COMPROBANTE: resultado=COINCIDE | monto=1250.00 | esperado=1250.00 | rastreo=CLAVE | cuenta=3358]
- resultado: COINCIDE, MONTO_DISTINTO, CUENTA_DISTINTA o SIN_PEDIDO
- monto: el monto del comprobante, solo el número
- esperado: el total del pedido, solo el número (vacío si es SIN_PEDIDO)
- rastreo: la clave de rastreo o referencia tal cual aparece, o "no aparece"
- cuenta: los últimos 4 dígitos de la cuenta destino, o "no aparece"

Con esa marca el equipo recibe un correo con la foto del comprobante adjunta. Por eso, con un comprobante NUNCA uses [AVISAR_HUMANO]: no hace falta y pausaría la conversación.

Si "pago_estado" ya empieza con "comprobante_" y el cliente vuelve a mandar EL MISMO comprobante (mismo monto y misma clave), o pregunta "¿ya les llegó?", NO mandes la marca otra vez: dile que ya lo tiene el equipo y que le avisan en cuanto quede validado. Si es un comprobante DISTINTO (otro monto u otra clave, por ejemplo un segundo pago), sí cuádralo y manda la marca.

Si el cliente manda su comprobante como PDF o archivo en vez de foto, pídele con amabilidad una captura de pantalla del comprobante.

'''
ancla = "═══════════════════════════════════════\nDEVOLUCIONES Y CAMBIOS"
assert sp.count(ancla) == 1
sp = sp.replace(ancla, SECCION + ancla, 1); E.append("seccion COMPROBANTES DE PAGO")
I[12]["mapper"]["systemPrompt"] = sp

# ── mensaje al agente: contexto del pedido + PDFs ─────────────────────────
m = I[12]["mapper"]["message"]
old = "direccion_guardada={{2.direccion_envio}}]"
assert m.count(old) == 1
m = m.replace(old, "direccion_guardada={{2.direccion_envio}}; pedido_pendiente_total={{2.pedido_total}}; "
                   "pedido_fecha={{2.pedido_fecha}}; pago_estado={{2.pago_estado}}]", 1)
old_tail = '"[El cliente mandó un archivo que no puedes leer (un video, un sticker o una ubicación). Pídele con amabilidad que te escriba o te mande un audio diciendo qué necesita.]"'
assert m.count(old_tail) == 1
m = m.replace(old_tail,
 'if(1.messages[].type = "document"; "[El cliente mandó un DOCUMENTO o PDF (" + 1.messages[].document.filename + ") que no puedes abrir. '
 'Si por la conversación parece su comprobante de pago, pídele con amabilidad una CAPTURA DE PANTALLA del comprobante. '
 'Si no, pídele que te escriba qué necesita.]"; ' + old_tail + ')', 1)
I[12]["mapper"]["message"] = m

# ── visión: distinguir comprobantes y extraer sus datos ──────────────────
I[501]["mapper"]["prompt"] = (
"Eres el ojo de un asistente de ventas de cosméticos mexicano. Vas a recibir la foto que un cliente mandó por WhatsApp.\n\n"
"PRIMERA LÍNEA, obligatoria, exactamente una de estas tres:\n"
"TIPO: PRODUCTO\nTIPO: COMPROBANTE\nTIPO: OTRO\n\n"
"Si es TIPO: COMPROBANTE (captura o foto de una transferencia, depósito, pago SPEI, ticket o voucher de pago), "
"copia LITERAL estos datos, uno por línea, sin corregir ni redondear números. Si alguno no aparece, escribe \"no aparece\":\n"
"MONTO:\nFECHA Y HORA:\nBANCO O APP DE ORIGEN:\nCUENTA O CLABE DESTINO: (todos los dígitos que se vean)\n"
"BENEFICIARIO:\nCLAVE DE RASTREO O REFERENCIA:\nESTADO: (exitosa, en proceso o rechazada, según diga)\nCONCEPTO:\n\n"
"Si es TIPO: PRODUCTO, describe en 2 a 4 líneas:\n"
"1. TODO el texto legible del envase o la etiqueta, tal cual aparece (nombre del producto, marca, contenido en g o mL, código). "
"Es lo más importante: cópialo literal, no lo interpretes ni lo corrijas.\n"
"2. Qué tipo de producto parece (crema, gel, jabón, mascarilla, loción, aceite, protector solar...), su color y el tipo de envase.\n\n"
"Si es TIPO: OTRO (una persona, una pantalla, una receta, un lugar...), descríbelo brevemente en una línea.\n\n"
"No saludes, no recomiendes nada, no inventes lo que no esté visible. Si algo no se alcanza a leer, escribe \"no se alcanza a leer\".")

# ── módulo 60: reconocer y recortar la marca [COMPROBANTE] ────────────────
V = {v["name"]: v for v in I[60]["mapper"]["variables"]}
inner = 'replace(replace(replace(12.response; "[ENVIAR_ARCHIVO"; "⟦CORTE⟧"); "[AVISAR_HUMANO"; "⟦CORTE⟧"); "[ENVIAR_IMAGEN"; "⟦CORTE⟧")'
assert V["mensaje_limpio"]["value"].count(inner) == 3
V["mensaje_limpio"]["value"] = V["mensaje_limpio"]["value"].replace(inner, 'replace(' + inner + '; "[COMPROBANTE"; "⟦CORTE⟧")')
I[60]["mapper"]["variables"] += [
 {"name": "hay_comprobante", "value": '{{contains(12.response; "[COMPROBANTE")}}'},
 {"name": "comprobante_datos", "value":
  '{{if(contains(12.response; "[COMPROBANTE"); trim(replace(replace(first(split(substring(12.response; '
  'indexOf(12.response; "[COMPROBANTE"); length(12.response)); "]")); "[COMPROBANTE:"; ""); "[COMPROBANTE"; "")); "")}}'}]

# ── al cerrar la ficha: guardar el pedido pendiente ──────────────────────
I[106]["mapper"]["data"].update({
 "pedido_total": "{{41.total}}",
 "pedido_fecha": '{{formatDate(now; "DD/MM/YYYY HH:mm")}}',
 "pago_estado": "pendiente"})
# 101 reescribe el registro completo en cada mensaje: arrastrar los campos nuevos
I[101]["mapper"]["data"].update({
 "pedido_total": "{{2.pedido_total}}",
 "pedido_fecha": "{{2.pedido_fecha}}",
 "pago_estado": "{{2.pago_estado}}"})

# ── ruta nueva: correo al dueño con la foto + marcar el estado ───────────
# OJO: .format() colapsa {{ }} a { }, por eso van cuádruples
RES = ('{{{{if(contains(60.comprobante_datos; "CUENTA_DISTINTA"); "{A}"; if(contains(60.comprobante_datos; "MONTO_DISTINTO"); "{B}"; '
       'if(contains(60.comprobante_datos; "SIN_PEDIDO"); "{C}"; "{D}")))}}}}')
asunto = RES.format(A="🚨 REVISAR: cuenta distinta", B="⚠️ Monto distinto", C="⚠️ Comprobante sin pedido",
                    D="✅ Comprobante coincide") + " — {{1.contacts[].profile.name}}"
estado = RES.format(A="comprobante_cuenta_distinta", B="comprobante_monto_distinto",
                    C="comprobante_sin_pedido", D="comprobante_coincide")
html = ('<h2>💳 Comprobante de pago recibido — Lefranm Cosméticos</h2>'
 '<p><b>Cliente:</b> {{1.contacts[].profile.name}}<br>'
 '<b>WhatsApp:</b> <a href="https://wa.me/{{1.contacts[].wa_id}}">{{1.contacts[].wa_id}}</a><br>'
 '<b>Recibido:</b> {{formatDate(now; "DD/MM/YYYY HH:mm")}}</p><hr>'
 '<p><b>Lo que cuadró el bot:</b><br>{{60.comprobante_datos}}</p>'
 '<p><b>Pedido registrado:</b> ${{2.pedido_total}} — ficha del {{2.pedido_fecha}}</p>'
 '<p><b>Lo que se leyó en la captura:</b></p><pre>{{501.result}}</pre><hr>'
 '<p>⚠️ <b>El bot solo cuadró la captura, no confirmó el pago.</b> Antes de enviar el pedido, verifica que el '
 'dinero esté en la cuenta NU. Si fue SPEI, también puedes validarlo en el CEP de Banxico (banxico.org.mx/cep) '
 'con la clave de rastreo.</p><p>La foto del comprobante va adjunta.</p>')
correo = {"id": 530, "module": "google-email:sendAnEmail", "version": 4,
  "parameters": {"__IMTCONN__": 10484205},
  "filter": {"name": "Hay comprobante de pago",
             "conditions": [[{"a": "{{60.hay_comprobante}}", "b": "true", "o": "text:equal"}]]},
  "mapper": {"to": ["lefranm.ok@gmail.com"], "subject": asunto, "bodyType": "rawHtml", "content": html,
             "attachments": [{"filename": '{{ifempty(500.mediaName; "comprobante.jpg")}}', "data": "{{500.mediaData}}"}]},
  "metadata": {"designer": {"x": 2700, "y": 1200}}, "onerror": resume(540, 2700, 1500)}
marca = {"id": 531, "module": "datastore:UpdateRecord", "version": 1,
  "parameters": {"datastore": 178047},
  "mapper": {"key": "{{1.contacts[].wa_id}}", "data": {"pago_estado": estado},
             "upsert": False, "overwriteArrays": False},
  "metadata": {"designer": {"x": 3000, "y": 1200}}, "onerror": resume(541, 3000, 1500)}
I[90]["routes"].append({"flow": [correo, marca]})

json.dump(out, open("5587862_comprobantes.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# ── verificación ─────────────────────────────────────────────────────────
A, B = index(src), index(out)
sh = lambda d: {k: {a: b for a, b in v.items() if a not in ("routes","onerror")} for k, v in d.items()}
a, b = sh(A), sh(B)
print("ediciones al prompt:", len(E)); [print("  -", t) for t in E]
print("modulos nuevos     :", sorted(set(b)-set(a)))
print("modulos modificados:", sorted(k for k in set(a)&set(b) if json.dumps(a[k],sort_keys=True,ensure_ascii=False)!=json.dumps(b[k],sort_keys=True,ensure_ascii=False)))
s1, s2 = json.dumps(src), json.dumps(out); g = lambda s,p: sorted(set(re.findall(p,s)))
print("webhook   :", g(s2,'"__IMTHOOK__":\\s*(\\d+)'), "| conexiones:", g(s2,'"__IMTCONN__":\\s*(\\d+)'))
print("scheduling:", json.dumps(out.get("scheduling")), "| onerror:", s1.count('"onerror"'), "->", s2.count('"onerror"'))
print("prompt    :", len(A[12]["mapper"]["systemPrompt"]), "->", len(sp))
print("rutas 90  :", len(B[90]["routes"]))
print("101 data  :", list(B[101]["mapper"]["data"].keys()))
print("106 data  :", list(B[106]["mapper"]["data"].keys()))
print("60 vars   :", [v["name"] for v in B[60]["mapper"]["variables"]])
