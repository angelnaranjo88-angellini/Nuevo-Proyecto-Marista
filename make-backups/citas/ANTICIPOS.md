# Citas — anticipo del 50 % con comprobante (6-dic)

Script: `citas/anticipos.py 5645150_sin_buenfin.json 5645150_anticipos.json`
(base: versión en vivo del 6-dic, ya sin Buen Fin).

## Cambios
- **Prompt:** quitado el bloque de promociones de octubre (Microdermoabrasión y Spa de manos
  ya no se agendan por bot); "no hay promociones vigentes". Acupuntura 2 h → **1 h**
  (así la agenda el personal). Secciones nuevas: ANTICIPO DEL 50 %, COMPROBANTES DE
  ANTICIPO, FOTOS/DOCUMENTOS/AUDIOS. El flujo ya no crea el evento al juntar datos: pide
  anticipo y agenda solo cuando el comprobante cuadra (revisando disponibilidad otra vez).
  Reglas nuevas: servicios/personas en el mismo calendario van **uno tras otro**; horas de
  inicio en :00/:15/:30/:45; summary `Servicio - Nombre`; description con formato fijo que
  incluye anticipo, rastreo y resto.
- Cuenta de anticipos: BBVA tarjeta terminación 2457, Grupo Lefranm SA de CV / Misael
  Leopoldo Lera Franco. Anticipo = 50 % redondeado hacia arriba; ±$1; pagar de más cuenta.
- **Medios:** módulos 500 getMedia (conexión WhatsApp de citas), 501 visión gpt-5.2
  (TIPO: COMPROBANTE/OTRO), 502 transcripción; handlers 510–512. El filtro "mensaje y no
  pausado" pasó del agente (3) al 500 y ahora usa `messages[].type` (antes solo texto).
  Mensaje del agente con `ifempty` anidado de 2 en 2.
- **Módulo 30:** corta `[COMPROBANTE` del texto; `hay_comprobante`, `comprobante_datos`.
- **Router 18, ruta nueva:** 530 correo a vivacupunturaa@gmail.com con la foto adjunta;
  asunto 🚨 otra cuenta / 🚨 no completada / ⚠️ monto distinto / ⚠️ sin cita /
  ✅ coincide (agendada o falta horario).

## Verificado
- Fórmulas de 30 y asunto de 530 probadas en Make (escenario temporal, ya borrado).
- 500 y 530 validados con `validate_module_configuration`.
- Calendarios: los 41 servicios agendables apuntan a calendarios existentes de la cuenta.
- Revisión de citas creadas por el bot (nov–dic): duraciones correctas; problemas vistos y
  ahora cubiertos: citas simultáneas en el mismo calendario, summary con precio, formato
  de description variable, una hora de inicio 15:09.

## Fix 9 dic — servicio cambiado y monto mal leído (`citas/fix_servicio_monto.py`)
Caso: clienta pidió "limpieza facial"; mandó varias fotos juntas (7 ejecuciones a la vez, en paralelo, sobre el mismo hilo del agente) y el resumen del anticipo salió como "Eliminación de verrugas". Después un comprobante de $300.00 se leyó como 30000, se aceptó como COINCIDE y el evento quedó con "Resta: $-29301".
Cambios:
- Prompt: el servicio es el que el cliente pide con palabras; si es genérico se le muestran las opciones; fotos/anuncios no lo cambian; varias fotos seguidas = una sola respuesta.
- Mensaje de anticipo: servicio escrito de forma natural + "Si algo no es correcto, dígame antes de transferir".
- Montos: mayor que el precio total = MONTO_DISTINTO; resto nunca negativo.
- Visión (501): MONTO con punto decimal; centavos elevados ($300⁰⁰ = 300.00).
- `metadata.scenario.sequential = true` (procesamiento secuencial).
