# Comprobantes de pago — cosméticos (5587862) — 6 dic 2026

## El problema

Cuando un cliente mandaba la foto de su transferencia:

1. La visión (501) la leía con un prompt pensado para productos.
2. El agente usaba `[AVISAR_HUMANO: comprobante de pago recibido]`.
3. El módulo 60 lo detectaba → ruta 4: correo genérico al dueño **sin la foto
   ni el monto**, y el módulo 201 **pausaba el bot 2 horas**.

El cliente acababa de pagar y, si preguntaba algo, nadie le contestaba.

## Principio

**El bot cuadra el pago, el dueño lo confirma en el banco.** Una captura se
edita en segundos y los comprobantes falsos son una estafa común; el bot nunca
dice "pago confirmado". Le deja al dueño todo listo para verificar en un minuto.

## Decisiones del usuario

- Tolerancia del monto: **±$1**.
- Aviso al dueño: **solo correo** (lefranm.ok@gmail.com).
- Optimización If-else de fotos/audios: **solo si no afecta el escenario** →
  no se aplicó. `builtin:BasicIfElse` y `builtin:BasicMerge` existen, pero su
  especificación no documenta cómo se escriben las condiciones ni cómo el Merge
  entrega los datos al resto del flujo, y ninguno de los 26 escenarios de la
  cuenta los usa como ejemplo. Adivinar el formato arriesgaba que el agente se
  quedara sin la transcripción de los audios.

## Qué cambió

### Base de datos (estructura 544490, por API)

De 11 a 14 campos: `pedido_total` (number), `pedido_fecha` (text),
`pago_estado` (text). Los 11 originales, intactos.

### Escenario

| Módulo | Cambio |
|---|---|
| 106 | al cerrar la ficha guarda `pedido_total = 41.total`, la fecha y `pago_estado = pendiente` |
| 101 | arrastra los tres campos nuevos (tiene `overwrite: true`; sin esto se borrarían en cada mensaje) |
| 12 `message` | pasa `pedido_pendiente_total`, `pedido_fecha` y `pago_estado` en el CONTEXTO_INTERNO; si llega un PDF, avisa al agente para que pida captura |
| 501 | la primera línea clasifica `TIPO: PRODUCTO / COMPROBANTE / OTRO`; si es comprobante copia literal monto, fecha, banco, cuenta destino, beneficiario, clave de rastreo, estado y concepto |
| 60 | reconoce y recorta la marca `[COMPROBANTE: ...]`; variables nuevas `hay_comprobante` y `comprobante_datos` |
| **530** (nuevo) | Gmail al dueño, **foto adjunta**, asunto con semáforo, ruta 6 del router 90 |
| **531** (nuevo) | marca `pago_estado = comprobante_<resultado>` |
| 540, 541 | `Resume` de los dos anteriores |

### Prompt (7 ediciones)

- TU FUNCIÓN: ya no dice "ni pides comprobantes".
- Cierre tras la ficha: pide mandar captura del comprobante por WhatsApp.
- CONTEXTO_INTERNO: formato y explicación de los campos de pedido.
- FOTOS: el comprobante remite a la sección nueva y prohíbe `[AVISAR_HUMANO]`.
- AVISO A PERSONA DE RESPALDO: excepción explícita para comprobantes.
- Sección nueva **COMPROBANTES DE PAGO (TRANSFERENCIAS)**.

## Los cinco resultados

Se revisan en este orden:

| Resultado | Al cliente | Asunto del correo |
|---|---|---|
| ILEGIBLE | pide captura más clara | — (sin marca, sin correo) |
| CUENTA_DISTINTA | "la cuenta no coincide con la nuestra" + datos bancarios | 🚨 REVISAR: cuenta distinta |
| SIN_PEDIDO | pregunta de qué pedido es | ⚠️ Comprobante sin pedido |
| MONTO_DISTINTO | menciona la diferencia con amabilidad | ⚠️ Monto distinto |
| COINCIDE | "recibimos su comprobante por $X, el equipo lo valida" | ✅ Comprobante coincide |

La cuenta coincide si termina en 3358 (CLABE) o 3335 (cuenta), o si el
beneficiario es el titular. Si la captura no muestra cuenta ni beneficiario,
cuenta como coincidente (muchas apps no la muestran).

Si `pago_estado` ya empieza con `comprobante_` y llega el mismo comprobante, no
se reenvía el correo. Un comprobante distinto (segundo pago) sí.

El correo incluye: cliente, enlace `wa.me`, lo que cuadró el bot, el pedido
registrado, lo que leyó la visión, la foto adjunta y un recordatorio de
verificar en la cuenta NU o en el CEP de Banxico con la clave de rastreo.

## Verificación

- `validate_module_configuration`: el correo (google-email v4 con
  `attachments`) y la actualización de la base, **`valid: true`**.
- Simulación de las fórmulas de Make (`contains`, `replace`, `indexOf`,
  `substring`, `split`, `first`, `trim`) sobre siete respuestas del agente:
  la marca nunca llega al cliente, ningún comprobante activa `necesita_aviso`
  (no hay pausa), el semáforo y `pago_estado` salen correctos, y el aviso
  humano normal sigue funcionando aparte.
- Contra el escenario vivo: catálogo (93), tarifas, Kit, modo cotizador,
  cabina, ficha, fotos y audios, plantilla de envío y devoluciones sin cambio.
  Cero menciones de Buen Fin. Webhook, conexiones y scheduling sin cambio.

Módulos: 39 → 43. Modificados: 12, 60, 101, 106, 501. Prompt: 46,534 → 48,482.

## Costo

+2 operaciones solo en los mensajes que traen comprobante. El resto igual.

## Lo que no se puede probar desde aquí

Que la visión lea bien capturas reales de bancos mexicanos y que Gmail adjunte
el archivo descargado de WhatsApp. Eso se confirma con una prueba real.

## Corrección 6-dic: la foto nunca llegaba al agente

**Causa:** el mensaje del módulo 12 usaba `ifempty(texto; 502.text; foto; fallback)` con 4 argumentos.
En Make `ifempty()` solo acepta 2: con una foto devolvía `502.text` (vacío) y el agente recibía
un mensaje vacío. Venía así desde que se agregó la lectura de imágenes (17-nov), así que las
fotos de productos tampoco se estaban leyendo; los audios sí funcionaban.

**Arreglo:** `ifempty` anidados de 2 en 2 (`diciembre/fix_ifempty.py`). Probado en Make con un
escenario temporal (ya borrado), 6 casos:

| Caso | Fórmula vieja | Fórmula nueva |
|---|---|---|
| Foto de comprobante | vacío | `[FOTO: …]` |
| Foto + texto | vacío | `[FOTO: …] Junto escribió: …` |
| PDF | vacío | aviso de documento |
| Audio | transcripción | transcripción |
| Texto | texto | texto |
| Sticker | vacío | aviso de archivo no legible |

Archivo para importar: `5587862_fix_foto.json` (solo cambia el mensaje del módulo 12).

## Corrección 6-dic (2): llaves sencillas en 530 y 531

La prueba ya reconoció el comprobante, pero el asunto del correo (530) y `pago_estado` (531)
quedaron con `{if(...)}` en vez de `{{if(...)}}`: `str.format()` en `comprobantes.py` colapsó
las llaves dobles. Por eso se guardaba y se enviaba el texto de la fórmula en lugar del resultado.
Arreglado en el script (llaves cuádruples) y en `fix_llaves.py` → `5587862_fix_llaves.json`.
Ninguna otra fórmula del blueprint tiene llave sencilla. El registro de prueba se corrigió a mano
a `comprobante_cuenta_distinta`.
