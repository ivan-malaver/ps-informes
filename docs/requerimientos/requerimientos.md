# Requerimientos del Asistente de Informes PS — línea base

- **Versión:** 1.0 (2026-12-16)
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
- **A3. Todos los formatos, no solo cinco.**
  - En la carpeta del puesto hay unos 37 formatos, con distinta periodicidad (semanal, mensual, trimestral).
  - Hay archivos para plataformas con estructura exacta: SIGIRES en TXT con `|` y cp1252, carga masiva de SISVAN y prevalidador .xlsb.
  - Hay formatos con criterio clínico (búsqueda activa institucional, indicadores 3280) que necesitan reglas programadas.
- **A4. Lectura de RIPS en los dos formatos:** archivos de texto (hoy) y el formato de la Resolución 948 de 2026. Los dos llegan al mismo modelo interno.
- **A5. Documentos Word:** memorandos, soportes e informes de aclaración, con plantillas Word.
- **A6. Reglas del puesto como requisito y como pruebas de regresión** (`REGLAS_PS_NARINO.md` v3):
  - marcas de color y hoja «APOYO (BORRAR ANTES DE ENVIAR)»;
  - fechas AAAA-MM-DD;
  - no perder listas desplegables ni hipervínculos;
  - archivos que Excel abre sin reparar;
  - los 17 errores que ya ocurrieron.
- **A7. Dos entregas distintas:**
  - el ZIP para la Secretaría: carpetas MMMAAAA/1_INFORMES, 2_FORMATOS, 3_GERENCIALES y 4_PLANES, índice y rutas de 100 caracteres o menos;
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
- **P-022:** ninguno de los 17 errores conocidos se repite.
- **P-023:** un paquete de actualización sin firma válida es rechazado.
- **P-024:** una plantilla con encabezados cambiados detiene la generación.

## 9. Fases

| Fase | Alcance | Duración estimada (un desarrollador, unas 20 h por semana) |
| --- | --- | --- |
| 1 | Piloto local en Nariño: núcleo (lectores, base, carga por partes, huellas, versiones, revisión), cinco formatos, periodos con cierre, ZIP para la Secretaría, portable e instalador | 16 a 18 semanas |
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
