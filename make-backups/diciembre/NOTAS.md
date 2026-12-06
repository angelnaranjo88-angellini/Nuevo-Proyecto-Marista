# Diciembre 2026

## Retiro de las promociones del Buen Fin — 6 dic

Al 6 de diciembre ambos asistentes seguían ofreciendo las promociones del Buen
Fin: cosméticos daba 15% en efectivo / 10% con tarjeta, y citas seguía con la
conoterapia 2x1 a $300, masajes a $350 / $250 y Dermapen a $950.

| | prompt antes | prompt después | se quita |
|---|---:|---:|---:|
| Cosméticos (5587862, módulo 12) | 46,534 | 44,180 | 2,354 |
| Citas (5645150, módulo 3) | 32,471 | 28,383 | 4,088 |

En los dos: un solo bloque de cambio, cero líneas agregadas, cero menciones de
"Buen Fin" restantes. Solo cambia el módulo del prompt; webhook y scheduling sin
cambio.

El bloque de citas medía 284 caracteres más que cuando se insertó: alguien
había reemplazado las instrucciones genéricas de calendario por los IDs exactos
de cada promo. Todo estaba dentro del bloque del Buen Fin, así que se va con él.

Se conservan, porque sirven para promociones futuras: el módulo 62 de
cosméticos (imagen de promo vía `[ENVIAR_IMAGEN:]`) y los arreglos de los
módulos 4 y 17 de citas (texto + imagen juntos).

En citas sigue el bloque de promociones de octubre, cuya cabecera dice "borrar
al terminar el mes". No se pidió quitarlo.

### Cambios hechos por alguien más desde el 17 de nov

El módulo 60 de cosméticos dejó de ser una llamada a OpenAI y pasó a ser
`util:SetVariables`, que recorta las marcas internas con fórmulas, y absorbió
al módulo 70, que se eliminó. Se agregaron filtros a 38, 41, 43 y 61. Más
barato y determinista; lo de este mes se construye encima.

### Blueprints fuera del repositorio

A partir de aquí los blueprints completos ya no se versionan: traen correos,
teléfonos, IDs de calendario y la credencial de Drive. Solo se suben notas y
scripts.
