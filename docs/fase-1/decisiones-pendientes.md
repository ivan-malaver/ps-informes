# Decisiones de la fase 1

## Aprobadas por el usuario el 19-12-2026

El usuario aprobó todas con lo que hace hoy la app («aprueba todo lo pendiente»). Las preguntas quedan como mejora futura,
no bloquean: D-05 se completa cuando llegue el registro de odontología con COP, y D-07 (SIGIRES) sigue sin hacer hasta
tener el anexo técnico o el script con que se armó el TXT de referencia; mientras tanto no se adivina el significado de
los campos.

| # | Tema | Qué hace hoy la app (aprobado) | Pregunta para mejorar después |
| --- | --- | --- | --- |
| D-01 | Campo 52 (valoración integral) | Siempre 1800-01-01 | Lo entregado en octubre puso la fecha de la consulta en 12 personas de todas las edades, sin un patrón visible (finalidad, código o edad). El log 18832 muestra que Fénix relaciona esa fecha con la escala de desarrollo (43 a 46) en niños de 0 a 7 años: con fecha real y escala en 21 da alerta (WA, no rechaza). ¿Qué consultas cuentan como valoración integral? |
| D-02 | Riesgo cardiovascular y metabólico (114, 117) | 21 desde los 18 años | Lo entregado puso 4 o 6 a 29 hipertensos o diabéticos; el dato no está en la historia. ¿Se pregunta al médico (un pendiente por cada paciente con HTA o DM) o se deja 21? |
| D-03 | Historias sin consulta en los RIPS | No entran al 202; quedan como hallazgo | Lo entregado en octubre incluyó a las 3. ¿Se incluyen con los datos de la historia o se espera a que Facturación las cargue? |
| D-04 | Gestación con Z32.0 o Z34 | Z34 y Z32.1 → gestante (1); Z32.0 (embarazo no confirmado) → no | Lo entregado tenía el caso inverso en 2 mujeres. ¿Quién confirma la gestación cuando hay duda? |
| D-06 | P-08 (radicado 18832) | La prueba arma el TXT desde las filas del TXT aceptado, con el consecutivo desordenado, y lo reproduce byte a byte; además comprueba que esas 58 personas son las de Nueva EPS del 202 de noviembre, en el mismo orden | No existe un Excel que produzca el TXT aceptado: después del Excel se corrigieron a mano los campos 3, 11, 34, 88 a 90 y 102 con las reglas de Fénix (las mismas que hoy aplica la receta). ¿Se acepta P-08 así, o hay otra copia del Excel corregido? |
| D-07 | TXT de SIGIRES gestantes (tarea 8) | Sin hacer | El archivo tiene un registro de control (7 campos), uno por gestante (31) y uno por control prenatal (23). La única referencia es el TXT del 06-12-2026 con 1 gestante y 2 controles, y la estructura de gestantes tiene 117 columnas. ¿Hay anexo técnico de SIGIRES (lineamiento MSPS de gestantes V2) o el script con que se armó ese TXT? Sin eso, el significado de cada campo sería adivinado |
| D-05 | Salud bucal (76, 102) | Sin el registro de odontología con COP va 1800-01-01 / 21 | ¿De qué archivo sale el COP (registro del odontólogo)? Con él la app llena la fecha y el COP reales. |

## Tomadas con criterio (aprobadas el 19-12-2026)

| # | Decisión | Respaldo |
| --- | --- | --- |
| C-01 | Cuando lo entregado y una regla de Fénix posterior no coinciden, manda la regla | Logs de Fénix 18829 a 18832 |
| C-02 | Peso y talla con IMC menor de 10 se toman como relleno, no como medida | Historias de octubre con «Peso 1,00 Kg, Talla 1,00 m» |
| C-03 | No entra al 202 la persona cuya única consulta es de otro mes | Ya se reportó en su mes |
| C-04 | Las consultas facturadas sin historia sí entran; la falta de fecha de nacimiento bloquea la fila hasta que se responda | Requerimientos: lo que falta se pregunta, no se inventa |
| C-05 | Laboratorios: se reporta el último resultado con fecha que trae la historia, aunque sea de meses anteriores | Lo entregado reportó fechas de toma de otros meses |
| C-06 | Los archivos que se envían (consolidado y por EPS) quedan limpios y verificados contra la plantilla, sin colores ni hoja de apoyo. Los colores de RF-18 y la hoja «APOYO (BORRAR ANTES DE ENVIAR)» van en un archivo aparte, `..._REVISION.xlsx`, con todas las filas, también las bloqueadas | RF-16 (integridad) y RF-18 sin depender de que alguien borre la hoja antes de enviar |
| C-09 | En código nuevo no se usan `resize()`, `sheets.add()` ni el rango que devuelve xlwings después de redimensionar: rangos por dirección completa y hojas nuevas fuera de COM. Los colores y la hoja de apoyo del archivo de revisión se ponen con openpyxl, después de que Excel llenó y verificó el archivo | Con dos o más aperturas de Excel en el mismo proceso, esas llamadas de xlwings apuntaban al Excel anterior, ya cerrado: fallo de segmento o «Interfaz desconocida». Reproducido y comprobado con un experimento el 19-12-2026 |
| C-07 | Los valores del 202 se escriben como texto (con apóstrofo inicial): fechas, códigos y COP quedan iguales a lo entregado y no los cambia Excel. El apóstrofo no cambia el formato de la celda | Plantilla en formato General; lo entregado tenía todo como texto |
| C-10 | Tarea 10 (servidor) hecha en parte: modo desarrollo con `PS_LLAVE_DESARROLLO` y originales cifrados (`api/archivos.py`). Faltan los modelos, las rutas de cargas y el procesamiento | Se priorizó lo que sirve para la prueba de punta a punta (tarea 13) |
| C-08 | Una fila con resultado crítico (sin tipo de documento, sin fecha de nacimiento o sin ningún dato real) bloquea su grupo y el consolidado. En octubre quedan bloqueadas 10 personas sin historia: Nueva EPS y Otras subsidiado no se generan hasta responder sus pendientes | P-11 y RF-21 (la suma de las partes debe ser igual al consolidado) |

## Estado al cierre del 19-12-2026 y cómo seguir

| Tarea del plan | Estado |
| --- | --- |
| 5. Receta y filas del 202 | Hecha. Comparación con octubre: ninguna diferencia sin clasificar ni error de la app (`registros/202_octubre.txt`) |
| 6. 202 en la plantilla oficial, por EPS, consolidado y revisión | Hecha. Octubre completo: 149 filas en unos 22 s por archivo |
| 7. TXT de Fénix | Hecha. P-08 idéntico byte a byte al radicado 18832 |
| 8. TXT de SIGIRES | Sin hacer (D-07) |
| 9. Logs de Fénix y SIGIRES | Hecha |
| 10. Servidor: carga y procesamiento | En parte (C-10) |
| 11 a 13. Servidor del 202 y planos, pantallas, punta a punta | Sin empezar |

Siguiente paso: terminar la tarea 10 (modelos `Periodo`, `Carga`, `Atencion`, `Hallazgo`, `Pendiente`; rutas `/api/periodos`,
`/api/cargas`, `/api/procesar`, `/api/base`, `/api/hallazgos`), luego la 11 y las pantallas (12).
Las corridas que usan Excel van de a una (regla «un Excel a la vez»); si una corrida se interrumpe, cerrar los Excel
invisibles que queden antes de repetir.

**Primer pendiente de mañana:** al correr en un mismo proceso `test_generar_202.py` seguido de `test_verificacion.py`
(y las demás suites con Excel), el proceso se cae (fallo de segmento de xlwings con varias aperturas de Excel). Cada
archivo pasa solo: `test_generar_202.py` 6 de 6, `test_verificacion.py` y el resto en verde por separado. Hasta
resolverlo, correr las suites con Excel por archivo. Hipótesis: xlwings conserva objetos del Excel anterior; probar a
quitar xlwings de `llenar_plantilla` (COM directo, como `marcar_revision` antes) o abrir cada Excel en un proceso aparte.
