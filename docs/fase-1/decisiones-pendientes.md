# Decisiones de la fase 1

## Requerimientos v3.0: fase 1 ampliada (25-12-2026)

La versión 3.0 (`docs/requerimientos/requerimientos.md`) suma a la fase 1 el perfil del puesto (RF-73, RF-74), los
ajustes AJ-04, AJ-06, AJ-07, AJ-08 y AJ-09, las formas de regla `obligatorio`, `unico` y `archivo`, y la prueba P-30.

| Punto | Estado | Commit | Prueba |
| --- | --- | --- | --- |
| Paquete v3 (CLAUDE.md, esquema y diccionario de reglas, perfil de ejemplo, 12 archivos de contenido) | Integrado | d88821b | `test_catalogo_reglas` 15/15 |
| RF-73 perfil del puesto (`nucleo/perfil.py`) | Hecho | fed74a5 | `test_perfil` |
| AJ-04 EPS y grupos desde el perfil | Hecho | fed74a5 | `test_grupo_eps`, octubre real |
| AJ-06 habilitación desde el perfil (receta con `@perfil`, zip de Fénix) | Hecho | fed74a5 | `test_zip_solo_txt`, octubre real |
| P-30 sin datos del puesto en el código | Hecho: busca en el código las cadenas del perfil de ejemplo | fed74a5 | `test_p30_sin_datos_del_puesto_en_el_codigo` |
| AJ-07 encabezado del 202 por huella | Hecho: cada campo por el número de su título | 028fd62 | `test_encabezado_por_huella`, P-08 |
| AJ-08 listas del prevalidador (1, 68, 108) | Revisado sin cambio (V-01) | 028fd62 | `test_extraer_listas_prevalidador` |
| AJ-09 código «sin dato» por formato | Hecho para el 202 (V-02) | 028fd62 | `test_lab_sin_dato_formato` |
| Formas `obligatorio`, `unico`, `archivo` y ciclo de vida | Hecho | 6271e38 | `test_reglas` (formas nuevas) |
| R202-ARCHIVO: el zip de Fénix se revisa antes de entregarlo | Hecho | 64e1b35 | `test_zip_fenix_cumple_regla_archivo` |
| P-09 cargue real en Fénix de un mes nuevo | **Pendiente del puesto**: solo se prueba cargando en la plataforma | — | — |
| Lectores con archivos en memoria (RIPS, historias, zip) | Hecho | be99447 | `test_en_memoria_igual_que_carpeta`, `test_excluidas_en_memoria_y_en_zip` |
| Tarea 10 del servidor: periodo, cargas cifradas, procesar, base, hallazgos | Hecha | ecb019e | `test_carga_cifrada_y_procesar` |
| Tarea 11 (parte): `POST /api/logs` y reglas candidatas | Hecho | 49edc32 | `test_log_explicado_y_candidatas` |
| Tarea 11 del servidor: pendientes con respuesta y libro de ajustes, 202 por EPS con estado por grupo, plantilla del 202 en «Cargar», planos de Fénix y descarga del zip | Hecha (26-12-2026) | ver git log | `test_202_bloqueado_por_tipo_documento`, `test_responder_pendiente_regenera`, `test_plano_fenix_y_no_se_genera_con_critico` |
| Caída al correr juntas las suites con Excel (pendiente del 19-12) | Causa hallada y corregida (V-07) | ver V-07 | experimento `exp_specialcells` y corrida conjunta |

Fase 1 cerrada el 26-12-2026: ver `cierre.md`.

### Tarea 12: pantallas del flujo (26-12-2026)

Menú lateral con el mes de trabajo, `1 Cargar` a `6 Logs` y la administración del puesto; en modo desarrollo, franja
«Modo desarrollo: sin ingreso» y sin «Contraseña». Cada pantalla es un componente (`cargar.ts`, `base.ts`,
`pendientes.ts`, `f202.ts`, `planos.ts`, `logs.ts`) que usa el servicio común `api.ts`. Pruebas: `npm test` 8 de 8.
Recorrido real con el servidor en modo desarrollo, Excel del equipo y datos inventados: cargar, procesar, base, 202
bloqueado con sus preguntas, responder (fecha de nacimiento y peso con fecha y valor), regenerar (Nueva EPS «Listo») y
zip de Fénix con tamaño y huella. Capturas con datos inventados en `capturas/`.

Encontrado y corregido en el recorrido:

| # | Qué pasaba | Arreglo |
| --- | --- | --- |
| V-14 | Con la carpeta de datos en una ruta larga (252 caracteres), Excel no abría el archivo y la pantalla solo decía «Error del servidor interno (500)» | `llenar_plantilla` avisa antes de abrir Excel si la ruta pasa de 218 caracteres y dice qué hacer (`test_ruta_muy_larga_para_excel_avisa_antes_de_abrir`) |
| V-15 | Si la verificación de la plantilla fallaba, el mensaje traía miles de celdas y tapaba toda la pantalla | El servidor dice cuántos elementos cambiaron y dónde empieza, sin valores (`test_integridad_fallida_da_mensaje_corto`); el pie de página tiene alto máximo |
| V-16 | Las horas de carga y de respuesta salían en UTC (5 horas adelante) | Se muestran en la hora de Colombia |
| V-17 | «Aplicar y regenerar» en Logs (autorizado por el usuario el 26-12-2026): el botón no cambia datos por su cuenta, porque eso sería suponer el dato. Cada error explica la corrección; se corrige respondiendo en Pendientes y el botón regenera el 202 con esas respuestas | Regla «ningún dato supuesto» (CLAUDE.md) |
| V-18 | En una ventana baja el menú lateral se salía de su espacio y el pie de página tapaba «6 Logs» (no se podía pulsar) | El menú se desplaza (`overflow-y: auto`) |
| V-19 | La pantalla 202 mostraba la fecha de hoy como fecha de corte aunque el mes ya tuviera una guardada | `GET /api/periodo` devuelve `fecha_corte` y la pantalla la usa |



### Decisiones tomadas con criterio el 26-12-2026 (tarea 11)

| # | Decisión | Respaldo |
| --- | --- | --- |
| V-08 | Una pregunta de un grupo de la receta con fecha y valor (peso, talla, laboratorios, COP) pide los dos datos. Antes la respuesta entraba solo al campo más bajo del grupo: en glicemia (105 fecha, 57 valor) ese campo es el valor, y el peso quedaba con fecha real y 999. El segundo dato se guarda como «complemento» de la pregunta y cada uno entra a su campo | Prueba `test_plano_fenix_y_no_se_genera_con_critico`: el TXT lleva 2026-09-10 y 61 en los campos 29 y 30 |
| V-09 | La plantilla oficial del 202 se sube en «Cargar» (un .xlsx con «202» en el nombre) y queda en `datos/plantillas/202 VINCULADO.xlsx` sin cifrar. Si trae filas diligenciadas o no tiene el encabezado de los campos 0 a 118, se rechaza: así nunca queda un 202 con datos de pacientes sin cifrar | Sección 5.1 del diseño («la plantilla si cambió»); privacidad |
| V-10 | La fecha de corte del 202 (la del nombre del zip de Fénix y la de la edad en las reglas) se escribe al generar; si no se escribe, se usa la última guardada en el periodo o la de hoy | Review Focus 5 del plan; `test_edad_a_fecha_de_corte` |
| V-11 | Los 202 y los zip generados quedan en claro en `datos/salidas/AAAA/MM/`, porque Excel y Fénix los abren. Al regenerar se borran los anteriores, para que un grupo que quedó bloqueado no deje su archivo viejo | C-08 (un grupo bloqueado no se entrega) |
| V-12 | El TXT de Fénix se arma leyendo el 202 ya generado del grupo, no las filas en memoria: lo que se envía por correo y lo que se carga en Fénix son lo mismo | RF-16 |
| V-13 | `POST /api/planos/sigires/<eps>` responde «no disponible» (501) hasta tener el anexo técnico (D-07) | D-07 |

«Aplicar y regenerar» de Logs: resuelto en V-17.

### Decisiones tomadas con criterio el 25-12-2026

| # | Decisión | Respaldo |
| --- | --- | --- |
| V-01 | AJ-08 no es un error del extractor: el prevalidador 0.18 define 68 (consulta de psicología) y 108 (preservativos a pacientes con ITS) como «Lista» con solo 1845-01-01, y el campo 1 sin tipo porque es el consecutivo | Hoja Datos del prevalidador leída celda por celda; el radicado 18832 (aceptado) trae 1845-01-01 en las 58 filas en 68 y 108 |
| V-02 | El 202 usa 998 como resultado «sin dato» en laboratorios, salvo hemoglobina, que usa 0 (excepción anotada en `laboratorios.yaml`). Los 999 de los formatos del puesto quedan «por confirmar» hasta construir esos formatos (fase 3) | Reglas R202-HB-SIN-FECHA y R202-LAB-* confirmadas por Fénix (18829 a 18832); skill formatos-ps-narino |
| V-03 | AJ-05 (vinculado y particular) y AJ-01, AJ-02, AJ-03, AJ-10 se dejan para la fase 2, como dice la tabla de fases | Requerimientos v3.0, sección de fases |
| V-04 | Una regla `candidata` se aplica como advertencia; una `derogada` no se carga; una forma o una exigencia de archivo que el programa no conoce detiene la carga con un mensaje, nunca se ignora | Sección 7.3 de los requerimientos («una regla con una forma desconocida no se carga y el programa avisa») |
| V-05 | P-30 revisa `nucleo/`, `recetas/`, `empaquetado/` y el código de `apps/`. `reglas/` queda fuera porque es contenido por niveles (puede nombrar EPS, por ejemplo en la fuente de un indicador) | RF-74 habla del código; la sección 7.4 permite contenido por institución y por puesto |
| V-06 | El perfil real del puesto vive en la carpeta de datos, `config/puestos/<código>.yaml` (uno solo; con cero o dos, procesar responde qué falta). Todavía no hay pantalla para editarlo. El modelo `PerfilPuesto` de la etapa 0 (firmas de los formatos) sigue aparte; unirlo con el YAML queda para RF-75 (fase 5) | Comentario del perfil de ejemplo del paquete v3 |
| V-07 | `nucleo/excel.py` inicia COM una vez por hilo y no llama a `CoUninitialize`. Con `CoUninitialize` al cerrar cada Excel, los objetos que el código que llamó aún tenía quedaban sueltos y, desde la segunda apertura, cualquier error normal de Excel (por ejemplo `SpecialCells` sin celdas) tumbaba el proceso con «access violation». La regla C-09 se mantiene como precaución | Experimento: con xlwings y `CoUninitialize`, cae en la vuelta 2; COM directo soltando los objetos antes, 4 de 4; xlwings sin `CoUninitialize`, 4 de 4. Corrida conjunta de generar_202, verificacion, excel, regla_un_excel y plantillas_reales en un solo proceso: 78 de 79 sin caída (48 min); el único fallo fue un arranque de Excel que murió al iniciar («servidor RPC no disponible») con 3 Excel invisibles colgados de corridas anteriores, y esa prueba pasa sola |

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

**Primer pendiente de mañana (resuelto el 25-12-2026, ver V-07):** al correr en un mismo proceso `test_generar_202.py` seguido de `test_verificacion.py`
(y las demás suites con Excel), el proceso se cae (fallo de segmento de xlwings con varias aperturas de Excel). Cada
archivo pasa solo: `test_generar_202.py` 6 de 6, `test_verificacion.py` y el resto en verde por separado. Hasta
resolverlo, correr las suites con Excel por archivo. Hipótesis: xlwings conserva objetos del Excel anterior; probar a
quitar xlwings de `llenar_plantilla` (COM directo, como `marcar_revision` antes) o abrir cada Excel en un proceso aparte.
