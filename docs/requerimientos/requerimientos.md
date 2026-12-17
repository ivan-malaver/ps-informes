# Requerimientos del Asistente de Informes PS — línea base

- **Versión:** 1.1 (2026-12-17). Cambios frente a la 1.0: inventario de 42 documentos generados completos, reglas v4, TXT del 202 para Fénix, carpeta 5_PLANOS, Observatorio VIH y anexos A13 a A18.
- **Origen:** documento de requerimientos entregado por Iván Malaver Fierro, revisado e integrado con la propuesta del 2026-12-16.
- **Marcas:** las partes que corrigen el documento original llevan **[CORREGIDO]**; las que no estaban llevan **[ANEXO]**.

La plataforma es una herramienta de apoyo administrativo y de calidad del dato. No sustituye los sistemas oficiales de reporte, la validación oficial del Ministerio de Salud (no genera el código único de validación de RIPS) ni las responsabilidades del prestador.

---

## 1. Decisiones de arquitectura

| Decisión | Definición |
| --- | --- |
| Producto | Dos aplicaciones (puesto y consolidador) más un núcleo común. |
| Herramientas **[CORREGIDO]** | Las dos aplicaciones usan Django + Django REST Framework + Angular. El núcleo es Python puro y no depende de Django. Se descartan PySide6 y SQLAlchemy/Alembic: así hay un solo manejo de base de datos y un solo tipo de pantallas. |
| Base local | SQLite, cifrada. |
| Base central | PostgreSQL. |
| Operador del consolidador **[CORREGIDO]** | La ESE, en sus propios equipos. La ESE es el prestador y la misma entidad que el puesto, así que **puede recibir datos nominales**. |
| Intercambio | Paquetes ZIP firmados y cifrados con la llave pública del consolidador de la ESE. |
| Distribución del puesto **[CORREGIDO]** | Las dos formas: carpeta portable en USB y también instalador de Windows (Inno Setup). Es el mismo programa. |
| Forma de trabajo del puesto **[ANEXO]** | Aplicación de escritorio o portable que hace el trabajo mensual completo que hoy se hace conversando con un asistente de IA. Ver A15. |
| Orden de construcción | Fase 1: piloto local en Nariño. Fase 2: consolidador con 3 puestos. |
| Operación | El puesto funciona sin internet. El consolidador funciona con lo que haya recibido. |
| Integraciones | Preparadas mediante la puerta de comunicación (API) documentada, pero no obligatorias en la primera versión. |

## 2. Marco normativo

| Norma | Uso en el proyecto |
| --- | --- |
| Ley 1581 de 2012 | Protección de datos personales y sensibles. |
| Resolución 1995 de 1999 y Resolución 839 de 2017 | Reserva, custodia y conservación de la historia clínica. |
| Decreto 780 de 2016 | Marco reglamentario del sector. |
| Resolución 866 de 2021 | Interoperabilidad de la historia clínica electrónica. |
| Resolución 948 de 2026 | RIPS como soporte de la factura electrónica (formato del Ministerio). Deroga las Resoluciones 2275 de 2023, 558 y 1884 de 2024. |
| Ley 527 de 1999 | Mensajes de datos, integridad y acuses de recibo. |
| Resolución 3280 de 2018 y Resolución 202 de 2021 | Rutas de atención e informe de protección específica y detección temprana. |

## 3. Protección de datos **[CORREGIDO]**

- **Dos tipos de paquete:**
  - **nominal**, hacia el consolidador de la ESE: formatos con identificación del paciente;
  - **agregado**, para tableros e informes comparativos.
- **Lista positiva de campos para cada tipo de paquete.** El exportador solo incluye los campos de esa lista. Ningún paquete lleva historias clínicas completas, textos clínicos libres ni archivos originales.
- **Si algún día el consolidador lo opera un tercero** (por ejemplo, la empresa del administrador): solo recibe paquetes agregados y se firma un contrato de encargado del tratamiento.
- **Datos agregados:** los grupos pequeños se suprimen o se agrupan, por el riesgo de identificar a una persona.
- **Controles:** minimización, finalidad definida, roles, cifrado, auditoría, política de conservación y procedimiento ante incidentes.

## 4. Aplicación del puesto

| Código | Requisito | Puntos clave |
| --- | --- | --- |
| RF-001 | Carga por partes | Varias cargas por periodo (semana, mes, extraordinaria). Conserva el original y registra quién cargó, cuándo, el origen y el resultado. Distingue la fecha de recepción, la del documento y la de la atención. |
| RF-002 | Periodos | Diario, semanal y mensual. Las semanas se definen con fecha de inicio y fin. Cada registro tiene periodo de atención, de recepción, de procesamiento y de consolidación. |
| RF-003 | Repositorio | El programa organiza los archivos por año, mes y semana. El usuario no toca los archivos internos. |
| RF-004 | Repetidos | **Archivos:** huella SHA-256. **Registros:** clave de negocio (factura + tipo y número de documento + fecha + código del servicio + consecutivo cuando exista). Nunca solo paciente + fecha. |
| RF-005 | Modificaciones | Conserva la versión anterior, compara campos, pide revisión si hay duda y registra quién decidió. Nunca borra automáticamente. |
| RF-006 | Revisión (validación) | Cinco grupos: estructura, documentos, lógica, fechas y cruces. Cada regla tiene código, nombre, descripción, fuente, gravedad, versión, vigencia, mensaje y acción recomendada. Gravedad: crítico, error, advertencia, observación, información. En pantalla se muestra como semáforo. |
| RF-007 | Cruces entre fuentes | RIPS con historias, RIPS con agenda, laboratorios con atenciones, vacunación con actividad, semanal con mensual, formatos con base. Algunos cruces son alertas para revisión humana. |
| RF-008 | Formatos | Plantilla oficial sin alterar, versión, receta (dónde va cada dato), reglas, fórmulas documentadas, controles, fecha, periodo, puesto e identificador de versión. |
| RF-009 | Cierre de periodo | Estados: abierto → en validación → con novedades → listo para aprobación → aprobado → cerrado → reabierto. Al cerrar se conserva el resultado aprobado y cualquier cambio posterior queda registrado. |
| RF-018 | Formatos completos **[ANEXO]** | Genera completos todos los documentos del inventario (`inventario-formatos.md`): plantilla llena y verificada, hoja de apoyo, marcas de color y pendientes. No se entregan borradores. |
| RF-019 | Pendientes y preguntas **[ANEXO]** | Lo que falta para cumplir una regla (tipo de documento, COP, resultado o fecha de laboratorio, nivel educativo, tensión arterial) queda en una lista de pendientes. Cada pendiente tiene paciente, dato, formato afectado, fuente consultada y la pregunta en español. La línea afectada se genera con «sin dato» si la plataforma lo admite. Si el dato bloquea el archivo, por ejemplo el tipo de documento del 202, ese archivo no se genera y la app pregunta. Al llegar el dato, el archivo se regenera. |
| RF-020 | Logs de plataformas **[ANEXO]** | Lee el log de cargue (Fénix, SIGIRES), lista los errores CA/CE/CD/WA por registro y campo, y propone la corrección según las reglas. Un error nuevo se registra como regla candidata para que el administrador la apruebe. |
| RF-010 | Paquete hacia el consolidador | Manifiesto (identificador, puesto, periodo, versiones de programa, esquema y reglas, archivos, huellas, entrega anterior, tipo), formatos, indicadores, validaciones, firma. Cifrado con la llave pública del consolidador. |

## 5. Aplicación central (consolidador)

| Código | Requisito | Puntos clave |
| --- | --- | --- |
| RF-011 | Administración | Institución, municipios, puestos, responsables, estado, periodos y plantillas que aplican. |
| RF-012 | Recepción de paquetes | Comprueba formato, descifrado, firma, integridad, versión, origen, periodo, que no esté repetido y la estructura. Emite comprobante. Si algo falla, queda en cuarentena. |
| RF-013 | Repetidos y versiones | Nunca suma dos entregas del mismo puesto y periodo. La versión nueva queda vigente tras aprobación. Importar dos veces el mismo paquete no cambia nada. |
| RF-014 | Consolidación | Por institución, municipio, puesto, periodo, tipo de atención y servicio. Porcentajes y promedios se recalculan con sus denominadores; no se suman. |
| RF-015 | Documentos institucionales | Formatos consolidados (posibles porque recibe datos nominales), informe general, por puesto, comparativo, de cumplimiento, de inconsistencias, de calidad del dato e histórico. |
| RF-016 | Solicitudes de corrección | Puesto, periodo, código, descripción, prioridad, fechas, responsable, respuesta, evidencia y estado (nueva → asignada → en revisión → corregida → verificada → cerrada). |
| RF-017 | Cumplimiento | Porcentaje de puestos que entregaron, completas, oportunas, tardías, rechazadas, pendientes y tiempos promedio. |
| — | Centro de control | Una pantalla con filtros (año, mes, municipio, puesto), indicadores, gráficos, alertas y panel lateral de detalle. Indicadores: cobertura de entregas, completas, oportunidad, repetidos, inconsistencias, producción, correcciones pendientes, calidad documental. |

## 6. Anexos: lo que faltaba **[ANEXO]**

- **A1. Modelo de actualización y negocio.**
  - Un administrador general (Iván Malaver Fierro). Al crecer, personal de soporte y un administrador por cada institución compradora.
  - Los paquetes de actualización (recetas, reglas, plantillas, catálogos) salen firmados con la llave del administrador general (Ed25519).
  - Licencia por puesto: código del puesto + fecha de vencimiento.
  - El contenido se organiza en tres niveles: nacional → departamento → puesto. El administrador de una institución solo cambia su propio nivel.
- **A2. Asistente para agregar formatos.** Se sube la plantilla vacía, el programa propone qué dato va en cada columna y el administrador confirma. Se guarda la huella de los encabezados: si la plantilla cambia, el programa avisa y no escribe nada.
- **A3. Todos los formatos, no solo cinco. [CORREGIDO en 1.1]**
  - Son **42 documentos** (2 semanales, 35 mensuales, 4 trimestrales y 1 consolidado estadístico a pedido). La lista completa, con periodicidad, tipo de salida y notas, está en `inventario-formatos.md`. Todos se generan completos (RF-018).
  - Hay archivos para plataformas con estructura exacta: SIGIRES en TXT con `|` y cp1252, carga masiva de SISVAN y prevalidador .xlsb.
  - Hay formatos con criterio clínico (búsqueda activa institucional, indicadores 3280) que necesitan reglas programadas.
- **A4. Lectura de RIPS en los dos formatos:** archivos de texto (hoy) y el formato de la Resolución 948 de 2026. Los dos llegan al mismo modelo interno.
- **A5. Documentos Word:** memorandos, soportes e informes de aclaración, con plantillas Word.
- **A6. Reglas del puesto como requisito y como pruebas de regresión** (`REGLAS_PS_NARINO.md` **v4**, 2026-12-16):
  - marcas de color y hoja «APOYO (BORRAR ANTES DE ENVIAR)»;
  - fechas AAAA-MM-DD;
  - no perder listas desplegables ni hipervínculos;
  - archivos que Excel abre sin reparar;
  - los **31** errores que ya ocurrieron (del 22 al 31 son nuevos en la v4);
  - las reglas de archivos planos y de coherencia de Fénix y SIGIRES (sección 4 de las reglas), con la regla del campo 84 de A17.
- **A7. Dos entregas distintas:**
  - el ZIP para la Secretaría: carpetas MMMAAAA/1_INFORMES, 2_FORMATOS, 3_GERENCIALES, 4_PLANES y **5_PLANOS**, índice y rutas de 100 caracteres o menos;
  - el paquete cifrado para el consolidador de la ESE.
- **A8. Fidelidad de Excel [CORREGIDO]:** las plantillas oficiales se escriben con xlwings sobre el Excel instalado. openpyxl solo se usa para revisar, porque pierde imágenes y algunas listas desplegables y no escribe .xls ni .xlsb. El consolidador también genera las plantillas oficiales en un equipo con Excel.
- **A9. Licencias de librerías.** Todas deben permitir vender el producto:
  - **se descarta PyMuPDF** (licencia AGPL);
  - PDF con pypdfium2 (Apache/BSD) y pdfplumber (MIT);
  - cifrado con PyNaCl (Apache);
  - de xlwings solo la parte libre (BSD).
- **A10. Cifrado local:** la base local con SQLCipher, más BitLocker To Go recomendado para la USB.
- **A11. Certificado de firma de código** para el ejecutable y el instalador. Evita bloqueos del antivirus y tiene un costo anual que va en el precio.
- **A12. Aspectos legales y comerciales:** registro ante la Dirección Nacional de Derecho de Autor, contrato de encargado del tratamiento cuando aplique, soporte y precios.
- **A13. TXT del 202 para Fénix [ANEXO].**
  - Se genera desde el 202 VINCULADO diligenciado de cada EPS, sin las 2 columnas vacías internas (K y L).
  - Va en ANSI (Windows-1252) sin BOM, con separador `|`, saltos CRLF, 119 campos y consecutivo de 1 a N. Nombre `254830299025_DDMMAAAA.txt`, dentro de un zip del mismo nombre que lleva solo el TXT.
  - Antes de entregar se valida contra la tabla de coherencia de las reglas v4. Si falla una regla CA, CE o CD, no se entrega.
  - Se entrega con el libro de ajustes (valor anterior, valor nuevo y motivo) y la lista de pendientes.
  - Referencia: el zip del radicado 18832 (Nueva EPS, 58 registros) se cargó con estado Exitoso, 0 rechazos y 17 alertas WA. Es la prueba P-025.
  - La lógica del generador usado en el chat (`r202_txt.py`) se pasa al núcleo.
- **A14. Observatorio VIH [ANEXO].** La plantilla tiene las hojas protegidas, pero las celdas de datos están desbloqueadas, y la app ya escribe en la original sin quitar la protección. Las tres opciones evaluadas (llenado manual con plantilla alterna, desproteger y reproteger con la contraseña de la entidad, o pedir una versión desbloqueada) están en `inventario-formatos.md`. **Cerrado el 2026-12-17. Decisión del administrador:** se usa la plantilla original tal como está, protegida, escribiendo solo en las celdas que la entidad dejó desbloqueadas. La copia sin protección no se usa.
- **A15. La aplicación hace el trabajo del asistente [ANEXO].**
  - Hoy el trabajo mensual se hace conversando con un asistente de IA: leer historias, RIPS y agenda, cruzar, llenar, verificar, entregar y preguntar lo que falta. La aplicación hace ese mismo flujo en el equipo del puesto, sin internet.
  - Cada decisión y cada regla que hoy se acuerda en el chat queda programada como regla con versión (A6 y RF-006). Las preguntas al usuario aparecen como pendientes en español (RF-019).
  - La aplicación no depende de un servicio de IA en línea. Si algún día se agrega un asistente de IA opcional, no se le envían datos de pacientes sin anonimizar (Ley 1581), y su uso se decide aparte.
  - Las herramientas del chat (`apply_multi.py` con LibreOffice, `integ.py`, `r202_txt.py`) son la referencia funcional. En la app, las plantillas se escriben con Excel (A8): LibreOffice cambió fórmulas en el formato de TB (error 23).
- **A16. Productividad de médicos en .ods [ANEXO, decidido 2026-12-17].** El archivo de productividad llega en formato OpenDocument (.ods, el de LibreOffice). **Decisión del administrador:** se mantiene el .ods. La app lo llena con Excel, lo guarda en .ods y lo compara celda por celda contra el original, igual que las demás plantillas. La plantilla real `PRODUCTIVIDAD MEDICO NARIÑO NOVIEMBRE 2026.ods` pasa la prueba con 0 diferencias.
- **A17. Campos 84 y 85 del 202 (TSH neonatal) [ANEXO].**
  - Anexo técnico 1 de la Res. 202 de 2021, campo 84 «Fecha de TSH neonatal»: «Si no se tiene el dato registrar 1800-01-01 […] Si no aplica registrar 1845-01-01». Además hay códigos de motivo: 1805 tradición, 1810 condición de salud, 1825 negación del usuario, 1830 datos de contacto no actualizados y 1835 otras razones. Campo 85 «Resultado de TSH neonatal»: 0 no aplica, 4 alterado, 5 normal, 21 riesgo no evaluado.
  - Fénix solo acepta una fecha en el 84, incluso 1800-01-01, si la persona tiene menos de 2 días («Si registra Fecha TSH Neonatal, la edad debe ser menor a 2 días»).
  - **Regla:** con 2 días de edad o más, 84 = `1845-01-01` y 85 = `0`. Con menos de 2 días: la fecha real y el resultado (4 o 5); si no hay dato, `1800-01-01` y 21; si la historia registra el motivo por el que no se hizo, el código de motivo.
  - **Revisión de normas posteriores (2026-12-17):** la Res. 207 de 2024 (tamizaje neonatal) y la Res. 117 de 2026, que sustituye su anexo técnico 1, **no modifican los campos 84 ni 85**. Las dos remiten a la 202: «La fecha de realización del tamizaje y el resultado debe ser reportado para el 100 % de los recién nacidos conforme con lo establecido en la Resolución número 202 de 2021» (207, anexo 1, num. 4.1.1). La 117 agrega además el reporte a SIVIGILA y al Repositorio de Tamizaje Neonatal del INS. **La regla queda como está.**
  - **Punto a vigilar:** la 117 de 2026 admite la muestra de talón hasta las 120 horas (5 días), con el tiempo ideal entre 48 y 72 horas para hipotiroidismo. Si algún día el puesto toma o recibe una TSH real de un niño de 2 a 5 días, se reporta la fecha y el resultado reales, aunque Fénix dé la alerta WA, que no rechaza. La regla de 1845-01-01 y 0 aplica cuando no hay una TSH real que reportar.
  - **Caso de origen:** radicado 18832, registro 6, niño de 3 meses con 1800-01-01 y 21. **El radicado 18832 ya pasó («Exitoso», 0 rechazados) y no hace falta volver a cargarlo.** La corrección del campo 84 se aplica desde el próximo cargue: el 202 del subsidiado (86 personas), que se valida antes de subirlo. Pasa a las reglas v5.
- **A18. Novedades en estudio [ANEXO].** Las correcciones que todavía se estudian en el chat entran al sistema como reglas candidatas (RF-020). Pasan a vigentes cuando el administrador las aprueba y quedan en el registro de cambios de las reglas.
  - **Pendiente de recibir del usuario (2026-12-17):** las novedades en estudio del chat y el generador `r202_txt.py`. Al llegar, las novedades se cargan como reglas candidatas, y la lógica del 202 se pasa al núcleo y se prueba contra el zip del radicado 18832 (P-025).

## 7. Herramientas

| Parte | Herramienta |
| --- | --- |
| Lenguaje | Python 3.12 |
| Servidor (puesto y central) | Django + Django REST Framework; en el puesto con waitress y solo en 127.0.0.1 |
| Pantallas | Angular + Angular Material; gráficos con Chart.js |
| Ventana del puesto | pywebview |
| Bases de datos | SQLite + SQLCipher (puesto), PostgreSQL (central) |
| Excel | xlwings (escribir), openpyxl (revisar), pandas (leer listas) |
| PDF | pypdfium2, pdfplumber; Tesseract opcional para escaneados |
| Word | docxtpl |
| Huellas, firma y cifrado | SHA-256 (hashlib), Ed25519 y cifrado con llave pública (PyNaCl) |
| Empaquetado | PyInstaller (carpeta portable) + Inno Setup (instalador) |
| Pruebas e historial | pytest, Git |

## 8. Pruebas de aceptación

Son las pruebas P-001 a P-020 del documento original:
- cargas por semanas, archivo repetido, registros repetidos, correcciones, RIPS parcial y definitivo, PDF escaneado;
- formato con la estructura intacta, cierre, exportación cifrada y firmada;
- importación válida, repetida y alterada, varios puestos, informe institucional;
- bloqueo de campos no permitidos, reapertura, restauración de respaldo y tablero que coincide con la base.

**[ANEXO]** Se suman:
- **P-021:** los cinco formatos de noviembre de 2026 coinciden celda por celda con lo entregado.
- **P-022:** ninguno de los 31 errores conocidos se repite.
- **P-023:** un paquete de actualización sin firma válida es rechazado.
- **P-024:** una plantilla con encabezados cambiados detiene la generación.
- **P-025:** el TXT del 202 que genera la app para Nueva EPS de noviembre es idéntico byte a byte al del radicado 18832, y su validación da 0 errores CA/CE/CD.
- **P-026:** con un dato bloqueante faltante (tipo de documento), el 202 de esa EPS no se genera y aparece el pendiente con la pregunta.
- **P-027:** los 42 documentos del inventario se generan completos en un mes de prueba.

## 9. Fases

| Fase | Alcance | Duración estimada (un desarrollador, unas 20 h por semana) |
| --- | --- | --- |
| 1 | Piloto local en Nariño: núcleo (lectores, base, carga por partes, huellas, versiones, revisión), formatos del inventario por prioridad (primero los cinco de noviembre, luego el 202 con su TXT y los demás), pendientes, periodos con cierre, ZIP para la Secretaría, portable e instalador | **Por recalcular** con el inventario de 42 documentos (la estimación de 16 a 18 semanas era para cinco formatos) |
| 2 | Consolidador de la ESE con 3 puestos: paquetes firmados y cifrados, recepción, versiones, consolidación, centro de control; firma de actualizaciones y licencias | 14 a 16 semanas |
| 3 | Más formatos, asistente para agregar formatos, RIPS en formato de la Resolución 948, Word | 10 a 14 semanas |

## 10. Pendiente de obtener de la institución

- Plantillas originales vigentes.
- Muestras de RIPS e historias.
- Catálogo de servicios.
- Listado de puestos y calendario de entregas.
- Reglas de producción.
- Responsables y aprobadores.
- Política de conservación.
- Equipos disponibles.
- Si los formatos varían por puesto o municipio.
