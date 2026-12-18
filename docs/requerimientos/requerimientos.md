# Requerimientos del Asistente de Informes PS Nariño

- **Versión:** 2.0 (2026-12-18). Integra el documento «Requerimientos – Asistente de escritorio de informes del Puesto de Salud Nariño» (18 dic 2026) sobre la línea base 1.1.
- **Cambios frente a la 1.1:**
  - requisitos por módulo (M1 a M9, RF-01 a RF-37), que reemplazan la numeración RF-001 a RF-020;
  - motor de reglas en archivos editables, con las 9 reglas de coherencia del 202 y los 31 errores con su control;
  - catálogo único de formatos (sección 6), que cuadra las cifras de 35 y 36 plantillas;
  - pruebas P-01 a P-17, que reemplazan P-001 a P-027;
  - fases nuevas, empezando por el 202 y los archivos planos.
- **Decisiones del 2026-12-18 sobre el documento integrado** (el administrador aceptó las cuatro):
  1. Se mantienen Django + Django REST Framework + Angular. El documento proponía PySide6, que la 1.1 ya había descartado.
  2. Excel (xlwings) sigue como motor de escritura. LibreOffice portátil queda como respaldo y solo se usa si pasa la misma prueba celda por celda (sección 8).
  3. Las casillas del PDF se leen con pypdfium2 y no con PyMuPDF, porque la licencia AGPL impide vender el producto.
  4. Durante el desarrollo, la app abre sin pantalla de ingreso y con la base cifrada con una clave fija del equipo de desarrollo. El ingreso con usuario y clave es obligatorio antes de usarla con pacientes reales en el puesto (RNF-07).
- **Origen:** documento de requerimientos de Iván Malaver Fierro, propuesta del 2026-12-16, línea base 1.1 y documento integrado del 2026-12-18.

La aplicación es una herramienta de apoyo administrativo y de calidad del dato. No reemplaza a Fénix, SIGIRES, SIVIGILA ni al validador de RIPS del Ministerio (no genera el código único de validación): genera lo que se carga en ellos y lee sus respuestas.

---

## 1. Alcance, usuarios y entorno

La aplicación prepara, sin internet, todo lo que el Puesto de Salud Nariño (código **254830299025**) entrega cada semana, mes y trimestre. Hace el mismo trabajo que hoy se hace conversando con un asistente de IA: leer historias, RIPS y agenda, cruzar, llenar, verificar, entregar y preguntar lo que falta. No depende de ningún servicio de IA en línea. Si algún día se agrega uno opcional, no se le envían datos de pacientes sin anonimizar (Ley 1581 de 2012).

### Usuarios

| Rol | Qué hace en la aplicación | Ejemplo |
| --- | --- | --- |
| Responsable de formatos | Carga fuentes, responde pendientes, revisa y aprueba el periodo, envía | Jefe de Enfermería |
| Profesional que corrige | Ve sus hallazgos y completa los datos que le piden (COP, tensión, resultados) | Médicos, odontólogo, vacunadora |
| Administrador | Agrega o actualiza plantillas, reglas y catálogos; gestiona usuarios y copias | Quien mantiene la aplicación |
| Consulta | Solo ve reportes y el estado del periodo | Coordinación de la ESE |

### Entorno

- Windows 10 u 11 de 64 bits, 8 GB de RAM, sin permisos de administrador.
- Carpeta portátil en USB o instalador de Windows (Inno Setup). Es el mismo programa.
- Todo funciona sin internet. La red solo se usa, si el usuario quiere, para buscar actualizaciones de plantillas o reglas.
- Necesita Excel instalado para escribir las plantillas oficiales (decisión 2). Un equipo sin Excel solo podría usar LibreOffice si este pasa la prueba de fidelidad.
- Interfaz en español, con lenguaje de enfermería y no de sistemas.

### Fuera de alcance en esta versión

- Cargar automáticamente en las plataformas (Fénix, SIGIRES, SIVIGILA). La aplicación deja el archivo listo y lee el log que el usuario descarga.
- Historias escaneadas como imagen: solo se leen PDF con texto. Si llega una escaneada, se reporta.
- El consolidador de la ESE (sección 10) es la fase 6.

## 2. Arquitectura

| Decisión | Definición |
| --- | --- |
| Producto | Dos aplicaciones (puesto y consolidador) más un núcleo común. |
| Herramientas | Las dos aplicaciones usan Django + Django REST Framework + Angular. El núcleo es Python puro y no depende de Django. Un solo manejo de base de datos y un solo tipo de pantallas. |
| Ventana del puesto | pywebview sobre un servidor local (waitress) que solo escucha en 127.0.0.1. |
| Base local | SQLite cifrada con SQLCipher. |
| Base central | PostgreSQL. |
| Reglas y catálogo | Archivos YAML versionados, editables sin programar (sección 5). |
| Intercambio con el consolidador | Paquetes ZIP firmados y cifrados con la llave pública del consolidador de la ESE. |
| Integraciones | Preparadas con la API documentada, pero no obligatorias en la primera versión. |

### Herramientas

| Pieza | Herramienta | Por qué |
| --- | --- | --- |
| Lenguaje | Python 3.12 | |
| Servidor | Django + Django REST Framework; waitress en 127.0.0.1 | Ya construido y probado (piloto 0.2.0, 27/27) |
| Pantallas | Angular + Angular Material; gráficos con Chart.js | Ya construido |
| Hojas de cálculo | xlwings sobre Excel para escribir; openpyxl para revisar; pyxlsb para leer el prevalidador | Fidelidad probada con las plantillas reales. LibreOffice cambió fórmulas del formato de TB (error 23) |
| Historias en PDF | pdfplumber para el texto; pypdfium2 para la imagen de la página (casillas) | Licencias que permiten vender (MIT y Apache/BSD) |
| Reglas y catálogo | PyYAML | Archivos que un administrador edita y copia |
| Documentos Word | docxtpl | Memorandos, cartas y soportes |
| Huellas, firma y cifrado | SHA-256 (hashlib), Ed25519 y cifrado con llave pública (PyNaCl) | |
| Empaquetado | PyInstaller (carpeta portátil) + Inno Setup (instalador) | |
| Pruebas e historial | pytest, Git | |

### Licencias

Todas las librerías deben permitir vender el producto. Se descarta PyMuPDF (AGPL). De xlwings solo se usa la parte libre (BSD). Antes de vender se revisa la matriz completa de licencias, incluidas las dependencias internas.

## 3. Marco normativo

| Norma | Uso en el proyecto |
| --- | --- |
| Ley 1581 de 2012 | Protección de datos personales y sensibles. |
| Resolución 1995 de 1999 y Resolución 839 de 2017 | Reserva, custodia y conservación de la historia clínica. |
| Decreto 780 de 2016 | Marco reglamentario del sector. |
| Resolución 866 de 2021 | Interoperabilidad de la historia clínica electrónica. |
| Resolución 948 de 2026 | RIPS como soporte de la factura electrónica. Deroga las Resoluciones 2275 de 2023, 558 y 1884 de 2024. |
| Resolución 3374 de 2000 | RIPS en archivos de texto (CT, AC, AP, US, AF), el formato que llega hoy. |
| Ley 527 de 1999 | Mensajes de datos, integridad y acuses de recibo. |
| Resolución 3280 de 2018 y Resolución 202 de 2021 | Rutas de atención e informe de protección específica y detección temprana. |
| Resoluciones 207 de 2024 y 117 de 2026 | Tamizaje neonatal. No modifican los campos 84 y 85 del 202 (sección 5). |

## 4. Requerimientos funcionales por módulo

Son 9 módulos. Los 5 primeros siguen el flujo del trabajo mensual (cargar, cruzar, revisar, generar, entregar) y los otros 4 cubren planos, informes, calendario y administración. Cada requisito tiene un código para referirlo en las pruebas.

### M1. Carga de fuentes

- **RF-01** Cargar por arrastre, de una vez o por partes (semana, mes o carga extraordinaria): zip de RIPS, PDF de historias (sueltos o en zip), productividad (.ods o .xlsx), agenda, base de víctimas, registro PAI, registro COP, censo y plantillas. Cada carga registra quién, cuándo, el origen y el resultado, y distingue la fecha de recepción, la del documento y la de la atención.
- **RF-02** Guardar el original sin modificarlo, organizado por año, mes y semana, y trabajar siempre sobre copias. El usuario no toca los archivos internos.
- **RF-03** Huella SHA-256 de cada archivo para avisar si ya se cargó. Registros repetidos por clave de negocio: factura + tipo y número de documento + fecha + código del servicio + consecutivo cuando exista (nunca solo paciente + fecha). Detectar el mismo servicio facturado dos veces en meses distintos.
- **RF-04** RIPS: comprobar contra el CT que estén todos los archivos y que los conteos cuadren; leer en latin-1; pasar las fechas de dd/mm/aaaa a AAAA-MM-DD. Leer también el formato de la Resolución 948 de 2026 (fase 5); los dos llegan al mismo modelo interno.
- **RF-05** Historias: extraer el texto del PDF por página y agrupar por documento + fecha de ingreso. Sacar identidad, edad a la fecha de atención, dirección, teléfono, ocupación, procedencia, tipo de historia, diagnósticos en formato CIE-11_CIE-10 (incluidos los partidos en dos líneas; no confundir el código CIE-11 con uno CIE-10), signos vitales, laboratorios con fecha, remisiones y órdenes.
- **RF-06** Revisar en la imagen del PDF las casillas de tamizaje que no salen en el texto (por ejemplo «úlcera redondeada»). Lo que la app no pueda decidir lo confirma una persona.
- **RF-07** Separar y reportar las historias de otros meses, las duplicadas y las que tienen un nombre de archivo que no coincide con el paciente.

### M2. Cruce y base del mes

- **RF-08** Base del mes con una fila por atención: RIPS (AC, AP, US) + historia del mismo documento y fecha + agenda. Cada historia se usa una sola vez.
- **RF-09** Identidad: nombres divididos según el US; sexo, fecha de nacimiento y nombre comparados con la historia. Las diferencias son hallazgos y nunca se corrigen en silencio.
- **RF-10** Hallazgos automáticos: facturada sin historia, historia sin RIPS, atención de otro mes facturada en este, urgencias (890701), diagnóstico principal distinto, diagnóstico solo en RIPS, laboratorios tomados (AP) sin resultado y resultados sin fecha.
- **RF-11** Clasificación por EPS y régimen (Nueva EPS, otras subsidiado, otras contributivo), curso de vida (Res. 3280) y programa RIAS con su orden de prioridad.

### M3. Revisión y pendientes

- **RF-12** Semáforo por regla: **crítico** (bloquea el formato), **error** (se genera, pero con marca) y **advertencia** (informa).
- **RF-13** Cada dato faltante genera una pregunta en español con el paciente, el dato, el formato afectado, la fuente revisada y a quién pedirlo. Ejemplo: «Falta la tensión arterial del control prenatal del 2026-11-11. Pedir a enfermería o carné materno».
  - Si el dato **bloquea** el archivo (por ejemplo, el tipo de documento en el 202), ese archivo no se genera y la app pregunta.
  - Si **no bloquea**, la línea se genera con «sin dato» y su pareja coherente (sección 5), y el dato pasa a pendientes.
  - Al llegar el dato, el archivo se regenera.
- **RF-14** Las respuestas se guardan con quién y cuándo. El dato entra con la marca «suministrado por el usuario».
- **RF-15** Lista de pendientes por responsable, que se puede exportar para enviar o imprimir.

### M4. Generación de formatos

- **RF-16** Llenar la plantilla oficial sin alterar las celdas fuera de lo diligenciado: conservar listas desplegables, fórmulas, nombres, hipervínculos, imágenes, comentarios y protección.
  - Hojas protegidas: escribir solo en las celdas desbloqueadas y avisar si un dato cae en una celda bloqueada. Nunca quitar la protección sin orden del usuario.
  - Observatorio VIH (decidido el 2026-12-17): se usa la plantilla original protegida, escribiendo solo en las celdas que la entidad dejó desbloqueadas. La copia sin protección no se usa.
- **RF-17** Ubicar la columna del mes por el texto del encabezado, nunca por posición fija (error 22).
- **RF-18** Fechas AAAA-MM-DD. Marcas de color: amarillo claro = corregido, salmón = verificar, amarillo fuerte = manual, azul = nuevo tomado de los RIPS. Hoja «APOYO (BORRAR ANTES DE ENVIAR)» con la fuente de cada dato.
- **RF-19** Detectar y corregir el texto heredado de otra plantilla (otro municipio, otro evento, responsable anterior), dejando una nota.
- **RF-20** Verificación posterior obligatoria contra las reglas de plantilla (sección 5). Si falla, el formato no se marca como listo. La verificación es de solo lectura y trabaja sobre copias (error 30).
- **RF-21** Generar por EPS y el consolidado, y comprobar que la suma de las partes sea igual al consolidado.

### M5. Archivos planos para plataformas

- **RF-22** 202 para Fénix, uno por EPS:
  - se genera desde el 202 VINCULADO diligenciado de esa EPS, sin las 2 columnas vacías internas (K y L);
  - 119 campos y consecutivo de 1 a N;
  - comodines del prevalidador para las celdas sin fuente;
  - reglas de coherencia (sección 5) validadas antes de entregar: si falla una regla CA, CE o CD, no se entrega;
  - ANSI (Windows-1252) sin BOM, separador `|` y saltos CRLF;
  - nombre `254830299025_DDMMAAAA.txt`, dentro de un zip del mismo nombre que lleva solo el TXT;
  - se entrega con el libro de ajustes (valor anterior, valor nuevo y motivo) y la lista de pendientes.
- **RF-23** SIGIRES gestantes por EPS: línea de control, finalidad de 2 dígitos, tensión y nivel educativo obligatorios, y el mismo formato de archivo (ANSI, `|`, CRLF).
- **RF-24** Importar el log de la plataforma (el Excel de errores de Fénix o SIGIRES), listar los errores CA, CE, CD y WA por registro y campo, explicar cada uno en español con el paciente, proponer la corrección según las reglas y regenerar. Un error nuevo se guarda como **regla candidata**, que pasa a vigente cuando el administrador la aprueba.
- **RF-25** Mostrar el tamaño y la huella del zip generado para comprobar que se sube el correcto.

### M6. Informes, documentos gerenciales y planes

- **RF-26** Productividad de médicos con hallazgos, comparativo RIPS vs historias vs productividad, informe de calidad del dato (resumen, lista de chequeo C01-C18, cursos de vida, estado de formatos y pendientes) y cuadro de errores por rol.
- **RF-27** Memorandos, cartas de reconocimiento e informe de aclaración en Word, con plazos y compromisos.
- **RF-28** Plan de mejora PAI (censo por edades, metas reales, transporte con la Alcaldía, ruta de protección del menor, sin vacunación en casa) y plan de mitigación de riesgos con su seguimiento.
- **RF-29** Soporte de cada formato especial (por ejemplo, el BAI por evento): de dónde sale cada dato y por qué.

### M7. Entrega y cierre

- **RF-30** ZIP del periodo con las carpetas `MMMAAAA/1_INFORMES`, `2_FORMATOS`, `3_GERENCIALES`, `4_PLANES` y `5_PLANOS`, índice (nombre corto ↔ plantilla original), libro de ajustes y pendientes. La ruta más larga mide 100 caracteres o menos.
- **RF-31** Copia de envío sin hojas de apoyo.
- **RF-32** Estados del periodo: abierto → en validación → aprobado → cerrado. Reabrir crea una versión nueva y deja registro de quién y por qué. Al cerrar se conserva el resultado aprobado.

### M8. Calendario y alertas

- **RF-33** Calendario con cada documento y su periodicidad (semanal, mensual, trimestral, a pedido) y aviso de lo que vence.
- **RF-34** Tablero del periodo: qué está generado, qué falta y qué pendiente bloquea qué formato.

### M9. Administración de formatos y reglas

- **RF-35** Agregar un formato nuevo sin programar (asistente de 6 pasos, sección 6).
- **RF-36** Al recibir una plantilla nueva, compararla con la anterior (hojas, columnas, listas, fórmulas y textos) y pedir confirmación antes de usarla. Se guarda la huella de los encabezados: si la plantilla cambia sin confirmación, la app avisa y no escribe nada.
- **RF-37** Importar las listas de valores del prevalidador oficial (`FO-SW-0003_PREVALIDADOR.xlsb`) cuando cambie su versión.
- Las actualizaciones de reglas, plantillas y catálogos salen firmadas con la llave del administrador general (Ed25519). El contenido tiene tres niveles: nacional → departamento → puesto, y el administrador de una institución solo cambia el suyo.

## 5. Motor de reglas y catálogo de errores

Toda regla vive en archivos de configuración editables, no en el código. Así, una regla nueva de la Secretaría o de un log de Fénix se agrega sin reprogramar. Cada regla tiene código, formato al que aplica, condición, severidad, mensaje en español, corrección propuesta, fuente, versión, vigencia y la prueba que la comprueba. Las reglas del puesto (`REGLAS_PS_NARINO.md` v4) son requisito y prueba de regresión.

### Tipos de regla

| Tipo | Ejemplo | Severidad típica |
| --- | --- | --- |
| Estructura | 119 campos por línea; valor dentro de la lista del prevalidador | Crítico |
| Identidad | Nombre del formato = US = historia; un paciente por fila | Crítico |
| Fuente | Ningún dato sin fuente; el dato del usuario va marcado como tal | Crítico |
| Coherencia | Una fecha de toma real exige un resultado real | Error |
| Fechas y edades | AAAA-MM-DD; edad calculada a la fecha que usa la plataforma | Error |
| Cruce | Suma por EPS = consolidado; RIPS procesados del BAI = registros AC | Error |
| Plantilla | Celdas fuera de lo diligenciado sin cambios; listas y fórmulas intactas | Crítico |
| Archivo | ANSI, CRLF, nombre oficial, ruta de 100 caracteres o menos | Crítico |

### Reglas de coherencia del 202 confirmadas por Fénix (radicados 18829 a 18832)

| Campos | Regla |
| --- | --- |
| 76 y 102 | 1800-01-01 con COP 21; 1845-01-01 con COP 0; fecha real con COP real de 12 dígitos; menor de 6 meses: 1845-01-01 y 0 |
| Laboratorios (105/57, 72/92, 111/95, 118/98, 106/107) | Fecha real con resultado real; 1800-01-01 con 998; 1845-01-01 con 0 |
| 103 y 104 | Hemoglobina con fecha: entre 1,5 y 20; sin fecha: 0 |
| 86 a 90 | Sin tamizaje de cuello uterino (86 = 21): 88 = 21, 89 = 0, 90 = 0 |
| 49 | No gestante (14 = 2): 1800-01-01 |
| 43 a 46 | Niños de 0 a 7 años: 21 si no hay resultado, nunca 0 |
| 36 y 66 | Colonoscopia solo de 50 a 75 años, con la edad a la fecha del nombre del archivo |
| 84 y 85 | TSH neonatal solo en menores de 2 días (detalle abajo) |
| Toda la fila | Al menos un dato real; una fila de solo comodines se rechaza |

Cuando falta el dato para cumplir una regla, la pareja queda «sin dato» para que la línea cargue y el dato pasa a pendientes. Nunca se inventa.

**Campos 84 y 85 (TSH neonatal).** Anexo técnico 1 de la Res. 202 de 2021:
- Campo 84: 1800-01-01 si no se tiene el dato y 1845-01-01 si no aplica. Códigos de motivo: 1805 tradición, 1810 condición de salud, 1825 negación del usuario, 1830 datos de contacto no actualizados y 1835 otras razones.
- Campo 85: 0 no aplica, 4 alterado, 5 normal y 21 riesgo no evaluado.
- Fénix solo acepta una fecha en el 84, incluso 1800-01-01, si la persona tiene menos de 2 días.
- **Regla:** con 2 días de edad o más, 84 = `1845-01-01` y 85 = `0`. Con menos de 2 días: la fecha real y el resultado (4 o 5); si no hay dato, `1800-01-01` y 21; si la historia registra el motivo por el que no se hizo, el código de motivo.
- Las Res. 207 de 2024 y 117 de 2026 no modifican los campos 84 ni 85 (revisado el 2026-12-17). La 117 admite la muestra de talón hasta las 120 horas: si algún día hay una TSH real de un niño de 2 a 5 días, se reporta la real aunque Fénix dé la alerta WA, que no rechaza.

### Errores que ya ocurrieron y su control automático

| # | Error | Control en la aplicación |
| --- | --- | --- |
| 1 | Empezar con archivos a medio cargar | Botón «Procesar» solo cuando la carga terminó |
| 2 | Rellenar con supuestos | Regla de fuente: celda sin origen = vacía y marcada |
| 3 | Datos de otro paciente en la fila | Cruce documento + fecha; historia usada una vez |
| 4 | Nombre, sexo o fecha de nacimiento errados | Comparación US, historia y formato |
| 5 | Dejar sin escribir datos que estaban | Búsqueda en todas las fuentes antes de dejar vacío |
| 6 | Perder listas o hipervínculos | Conteo antes y después |
| 7 | Excel pide reparación | Limpieza de nombres rotos, vínculos externos y cálculo |
| 8 | Fechas en otro orden | Formato AAAA-MM-DD forzado |
| 9 | Plantilla vieja o duplicada | Catálogo versionado; aviso de duplicado |
| 10 | Kárdex adulto mayor con otro municipio o vínculos | Regla fija: NARIÑO, sin vínculos |
| 11 | 202 solo con vinculados | 202 = todos los atendidos en medicina, una fila por persona |
| 12 | PNF con otras consultas | Filtro por motivo de planificación familiar |
| 13 | Formatos sin separar por EPS | Generación por EPS + consolidado |
| 14 | TFG con creatinina dudosa | Rango plausible; no calcular si es dudosa |
| 15 | Historias duplicadas o de otro mes | Deduplicación y exclusión por fecha |
| 16 | Fórmula errada en plantilla oficial | Recalcular y comparar con cálculo de control |
| 17 | Texto de otro municipio o trazador | Búsqueda de nombres ajenos al recibir la plantilla |
| 18 | Vacunación en casa o metas sin censo | Plantilla del plan PAI con reglas fijas |
| 19 | Rutas demasiado largas en el zip | Medición antes de comprimir |
| 20 | Hoja de apoyo enviada a la entidad | Copia de envío sin hojas de apoyo |
| 21 | Etiquetas con <, > o = como criterio | Etiquetas en texto; recálculo con totales distintos de 0 |
| 22 | Datos del mes en la columna de otro mes | Columna por encabezado; auditoría de meses |
| 23 | Fórmulas alteradas al guardar | Comparación de fórmulas antes y después; no se edita con LibreOffice sin pasar la prueba de fidelidad |
| 24 | SIGIRES rechazado por formato o campos | Reglas SIGIRES y lectura del log |
| 25 | 202 con filas de solo comodines | Regla de fila con dato real |
| 26 | Subir el zip viejo | Tamaño y huella visibles; nombre único en la carpeta |
| 27 | 202 con errores de coherencia | Tabla de coherencia anterior |
| 28 | Archivo plano en UTF-8 | Escritura y comprobación en ANSI |
| 29 | Texto heredado de otro evento o responsable | Revisión de encabezados al generar |
| 30 | La verificación dañó el archivo de salida | Verificación solo de lectura sobre copias |
| 31 | Mensajes en inglés | Toda la interfaz y los mensajes en español |

## 6. Catálogo de formatos

El catálogo es **único y versionado**. Cada documento se registra con su plantilla, versión, periodicidad, fuentes, destino y carpeta del ZIP. La lista detallada está en `inventario-formatos.md`.

### Cómo cuadran las cifras de plantillas

| Cifra | Qué cuenta |
| --- | --- |
| **35** | Archivos de hoja de cálculo recibidos el 2026-12-01 en `FORMATOS/`: 27 .xlsx, 6 .xls, 1 .xlsb y 1 .ods |
| **33** | Plantillas de entrega dentro de esos 35. Se restan el prevalidador `FO-SW-0003_PREVALIDADOR.xlsb` (herramienta para validar el 202) y `Formato_BAI_fiebre_amarilla_2026.xlsx` (duplicado con datos de octubre) |
| **34** | Plantillas de entrega del catálogo: las 33 más la del BAI por evento (`Formato BAI leishmaniasis TRI 4.xlsx`, trimestral, recibida aparte) |
| **36** | Archivos de la prueba de fidelidad de la etapa 0.1: los 35 más el .xlsm del registro diario PAI (`CUNDINAMARCA REGISTRO DIARIO DIGITAL VF (MK XI).xlsm`), que es fuente de vacunación y no plantilla de entrega |

Archivos que llegaron después a `FORMATOS/` y no son plantillas: `OBSERVATORIO_VIH_NARINO_SIN_PROTECCION.xls` (no se usa), `SistemaDeCargaDeFenix_18832.xlsx` (log del cargue) y `254830299025_10122026.zip` (TXT del radicado 18832).

### Documentos

Son **42 documentos**: 2 semanales, 35 mensuales y 4 trimestrales, más 1 consolidado estadístico a pedido. Las 34 plantillas de entrega cubren los documentos tipo X. Los demás son archivos planos, documentos Word o informes propios de la aplicación.

| Periodicidad | Documentos | Carpeta |
| --- | --- | --- |
| Semanal (2) | SIGIRES gestantes (estructura + TXT por EPS); planilla de notificación SIVIGILA | 2_FORMATOS, 5_PLANOS |
| Mensual: formatos (28) | 202 vinculado; inscripción v1; seguimiento v2; asesoría VIH; auditiva y visual; BAI; BAI fiebre amarilla; cánceres; ETMI plus; gestantes HTA-DM; gestantes menores de 15; indicadores 3280; kárdex adulto mayor, joven, PNF y tamizaje; notificados ITS; observatorio VIH; pacientes nuevos crónicos; RCV municipios; registro CYD; reporte ITS; sala ERA; SIVISALA; demanda inducida; SISVAN; indicador VIH-sífilis; PAI FA | 2_FORMATOS |
| Mensual: archivo plano (1) | TXT del 202 para Fénix por EPS | 5_PLANOS |
| Mensual: informes y planes (6) | Productividad (.ods, se mantiene el formato); comparativo RIPS-historias; informe de calidad del dato; memorandos y cartas por rol; plan PAI con censo y Anexo 3; plan de riesgos | 1_INFORMES, 3_GERENCIALES, 4_PLANES |
| Trimestral (4) | TB; matriz P y D de víctimas; BAI por evento con soporte; informe gerencial | 2_FORMATOS, 3_GERENCIALES |
| A pedido (1) | Consolidado estadístico trimestral, semestral y anual | 1_INFORMES |

La periodicidad del indicador VIH-sífilis, el PAI FA, la sala ERA y el 202 debe confirmarse con la Secretaría y la EPS antes de fijarla en el catálogo.

### Agregar un formato nuevo sin programar (asistente de 6 pasos)

1. Cargar la plantilla vacía. La aplicación lista hojas, encabezados, listas desplegables, fórmulas, celdas bloqueadas y textos heredados.
2. Indicar si es una fila por paciente, una tabla de conteos por edad y sexo, o una ficha fija.
3. Relacionar cada columna o celda con un dato de la base del mes, escogiéndolo de una lista («edad en años», «fecha de toma de glicemia», «EPS») o con una fórmula simple.
4. Definir el filtro de pacientes (por ejemplo: gestantes, 60 años o más, diagnóstico B55) y la periodicidad.
5. Agregar las reglas del formato (valores permitidos, campos obligatorios, coherencias).
6. Probar con un mes ya entregado: la aplicación muestra la vista previa, las diferencias con lo entregado y los pendientes. El formato queda activo solo cuando el administrador lo aprueba.

Las definiciones se guardan como archivos que se pueden copiar a otro equipo o a otro puesto.

## 7. Requerimientos no funcionales y seguridad

La aplicación maneja historias clínicas. La base cifrada y el ingreso con usuario son condición para usarla con datos reales (decisión 4).

| Código | Requerimiento | Medida |
| --- | --- | --- |
| RNF-01 | Sin internet | Todas las funciones operan sin red |
| RNF-02 | Rendimiento | Procesar un mes (unos 500 RIPS y 200 historias) en 10 minutos o menos en un equipo de 8 GB |
| RNF-03 | Fidelidad de plantillas | 0 celdas cambiadas fuera de lo diligenciado; listas, fórmulas, hipervínculos e imágenes iguales antes y después |
| RNF-04 | Archivos que abren sin reparación | 0 nombres rotos, 0 vínculos externos, 0 errores al recalcular |
| RNF-05 | Usabilidad | Interfaz en español; la responsable genera un mes completo sin ayuda después de una capacitación de 2 horas |
| RNF-06 | Trazabilidad | Cada dato guarda fuente, archivo, fecha y usuario; libro de ajustes con valor anterior, nuevo y motivo |
| RNF-07 | Seguridad de datos | Base cifrada (SQLCipher); usuario y clave por persona; clave de recuperación guardada fuera del equipo; bloqueo tras 15 minutos sin uso. **En desarrollo:** sin pantalla de ingreso y con clave fija del equipo de desarrollo, nunca en el puesto. La forma de la clave de recuperación se rediseña antes de la entrega con ingreso |
| RNF-08 | Privacidad | Ley 1581 de 2012 y Resolución 1995 de 1999: solo los datos necesarios; nada sale del equipo sin acción del usuario; `registro.log` sin datos personales |
| RNF-09 | Copias de seguridad | Copia cifrada automática al cerrar cada periodo y a pedido, en otra unidad, con prueba de restauración |
| RNF-10 | Robustez | Un archivo dañado o inesperado no detiene el proceso: se reporta y se sigue con lo demás |
| RNF-11 | Mantenimiento | Reglas, catálogo y plantillas actualizables por archivo, sin reinstalar |
| RNF-12 | Portátil | Funciona desde USB sin instalar y sin permisos de administrador; BitLocker To Go recomendado para la USB |
| RNF-13 | Codificación | Archivos planos en ANSI (Windows-1252); la Ñ y las tildes se comprueban antes de entregar |
| RNF-14 | Datos reales fuera del repositorio | Las pruebas leen los meses reales desde la carpeta indicada en `PS_PUESTO`; ningún dato de pacientes se sube a Git |

Una revisión de privacidad por parte de la ESE debe aprobar estos controles antes de usar la aplicación con pacientes reales.

## 8. Pruebas de aceptación

La aplicación se acepta cuando, con las fuentes de un mes ya entregado, reproduce lo que se entregó y validó, y en un mes nuevo pasa los cargues sin rechazos. Las pruebas usan esos meses reales como «caso de oro».

**Datos disponibles el 2026-12-18:**
- **Octubre de 2026** está completo: RIPS (CT, AC, AP, US, AF), 153 historias y la entrega enviada.
- **Noviembre de 2026** tiene las 171 historias, la entrega y el TXT del radicado 18832, pero **faltan los RIPS**.
- Del log de Fénix solo está el del radicado 18832. Faltan los de 18828 a 18831 y la agenda.

Mientras no lleguen los RIPS de noviembre, las pruebas que necesitan cruzar fuentes se corren con octubre.

| Prueba | Qué se comprueba | Criterio de aprobación | Requerimientos |
| --- | --- | --- | --- |
| P-01 RIPS completos | Archivos del CT y conteos | Detecta un archivo faltante o un conteo que no cuadra | RF-04 |
| P-02 Duplicados | Servicio facturado dos veces en meses distintos | Encuentra el caso conocido de septiembre y octubre | RF-03 |
| P-03 Cruce | Base del mes | Mismos hallazgos del comparativo entregado (noviembre: 34 facturadas sin historia y 19 de otros meses; octubre: los del comparativo de octubre) | RF-08, RF-10 |
| P-04 Identidad | Nombres contra US e historia | 0 diferencias no reportadas | RF-09 |
| P-05 Formatos | Los formatos del mes | Coinciden celda por celda con lo entregado y verificado | RF-16 a RF-21 |
| P-06 Fidelidad | Plantillas después de generar | 0 celdas cambiadas fuera de lo diligenciado; listas, fórmulas e imágenes intactas | RNF-03 |
| P-07 Mes por encabezado | Formato acumulado con columnas por mes | Escribe en la columna correcta aunque la plantilla cambie de orden | RF-17 |
| P-08 202 Fénix | TXT de Nueva EPS de noviembre, generado desde el 202 diligenciado | Idéntico byte a byte al aceptado en el radicado 18832 (prueba de regresión) | RF-22 |
| P-09 Cargue real | TXT de un mes nuevo | 0 errores CA, CE y CD en Fénix y SIGIRES (la prueba real) | RF-22, RF-23 |
| P-10 Log de plataforma | Logs de los radicados 18828 a 18832 | Explica cada error en español y propone la corrección que funcionó | RF-24 |
| P-11 Bloqueo | Tipo de documento faltante en el 202 contributivo | No genera ese archivo y muestra la pregunta | RF-12, RF-13 |
| P-12 Codificación | Nombres con Ñ | El TXT es ANSI, sin BOM, y la Ñ se lee bien | RNF-13 |
| P-13 Errores conocidos | Los 31 errores | Cada uno tiene un caso de prueba que el control detecta | Sección 5 |
| P-14 Formato nuevo | Agregar un formato con el asistente | Un usuario no técnico lo deja funcionando en menos de 1 hora | RF-35 |
| P-15 Mes completo | Los 42 documentos | Se generan sin borradores; los pendientes quedan listados | RF-30 |
| P-16 Sin internet | Equipo desconectado | Todas las funciones operan | RNF-01 |
| P-17 Seguridad | Base y acceso | Sin clave no se abre la base; la copia de seguridad se restaura | RNF-07, RNF-09 |

Pruebas que siguen vigentes de la 1.1: un paquete de actualización sin firma válida se rechaza (RF-37 y M9), y una plantilla con encabezados cambiados detiene la generación (RF-36). Las pruebas P-001 a P-020 del consolidador pasan a la fase 6.

## 9. Fases

Se empieza por el 202 y los archivos planos: son los que la plataforma rechaza y ya tienen reglas probadas.

| Fase | Alcance | Puerta |
| --- | --- | --- |
| 0. Base técnica | Escritura fiel en Excel, base cifrada, ejecutable (piloto 0.2.0) | **Hecha** (27/27 el 2026-12-18) |
| 1. 202 y archivos planos | Lectura de RIPS e historias, base mínima para el 202, 202 por EPS y consolidado, TXT de Fénix y de SIGIRES, motor de reglas con las reglas del 202, lectura de logs, pendientes. Sin pantalla de ingreso (decisión 4) | P-08, P-09, P-11, P-12 |
| 2. Cruce y calidad del dato | Base del mes completa, comparativo, productividad, informe de calidad y pendientes por responsable | P-01 a P-04 |
| 3. Formatos mensuales | En grupos: crónicos y RCV; kárdex; gestantes; ITS y VIH; BAI y SIVISALA; SISVAN y CYD | P-05 a P-07 por grupo |
| 4. Gerenciales, planes, trimestrales y entrega | Memorandos, cartas, plan PAI, plan de riesgos, TB, víctimas, BAI por evento, calendario, ZIP y cierre de periodo | P-13 y P-15 |
| 5. Formatos nuevos y seguridad para el puesto | Asistente de 6 pasos, comparación de plantillas, RIPS de la Res. 948, ingreso con usuario y clave, clave de recuperación rediseñada, copias | P-14, P-16 y P-17 |
| 6. Consolidador de la ESE | Paquetes firmados y cifrados, recepción, cuarentena, versiones, consolidación, centro de control, licencias | Se define al iniciarla |

**El ingreso con usuario y clave (P-17) es condición para usar la app con pacientes reales en el puesto**, aunque las fases 1 a 4 se terminen antes. Si se quiere usar en el puesto antes de la fase 5, el ingreso se adelanta.

## 10. Consolidador de la ESE (fase 6)

Se conserva lo definido en la 1.1:
- **Operador:** la ESE, en sus propios equipos. La ESE es el prestador y la misma entidad que el puesto, así que puede recibir datos nominales.
- **Dos tipos de paquete:** nominal, hacia el consolidador de la ESE; y agregado, para tableros. Cada uno con su lista positiva de campos. Ningún paquete lleva historias completas, textos clínicos libres ni archivos originales. Los grupos pequeños se suprimen o agrupan.
- **Si algún día lo opera un tercero:** solo recibe paquetes agregados y se firma un contrato de encargado del tratamiento.
- **Funciones:** administración de instituciones, municipios y puestos; recepción con comprobación de firma, integridad y repetidos, y cuarentena; nunca sumar dos entregas del mismo puesto y periodo; consolidación que recalcula porcentajes con sus denominadores; documentos institucionales; solicitudes de corrección; cumplimiento de entregas; centro de control con filtros, indicadores y alertas.

## 11. Aspectos legales y comerciales

- Licencia por puesto (código del puesto + fecha de vencimiento), validable sin internet permanente.
- Certificado de firma de código para el ejecutable y el instalador. Evita bloqueos del antivirus y tiene un costo anual que va en el precio.
- Registro ante la Dirección Nacional de Derecho de Autor, contrato de encargado del tratamiento cuando aplique, soporte y precios.

## 12. Decisiones pendientes

- Confirmar con la Secretaría y la EPS la periodicidad del indicador VIH-sífilis, el PAI FA, la sala ERA y el 202.
- Definir quién será el administrador que mantiene plantillas y reglas.
- Aprobar la revisión de privacidad de la ESE antes de usar datos reales.
- Recibir del usuario los RIPS de noviembre, el generador `r202_txt.py` del chat, los logs de Fénix 18828 a 18831, la agenda y las novedades en estudio del chat (que entran como reglas candidatas).
- Rediseñar la clave de recuperación antes de activar el ingreso (fase 5).
