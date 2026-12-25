---
title: "Requerimientos del Asistente de Informes PS"
subtitle: "Requisitos técnicos, funcionales y no funcionales · Versión 3.0"
author: "Iván Malaver Fierro"
date: "2026-12-25"
lang: es-CO
---

# Control del documento

| Campo | Valor |
| --- | --- |
| Producto | Asistente de Informes PS (programa de escritorio sin internet) |
| Piloto | Puesto de Salud Nariño, código de habilitación 254830299025, ESE Hospital Universitario de La Samaritana |
| Destino | Red de puestos de salud de la ESE y, después, de otras instituciones |
| Versión | 3.0 (2026-12-25). Reemplaza la 2.0 del 2026-12-18 |
| Quién construye | Claude (Claude Code), por fases, con pruebas y un commit por tarea |
| Quién aprueba | El administrador del proyecto (Iván Malaver Fierro) |

## Qué cambia frente a la versión 2.0

La versión 2.0 se conserva completa: módulos M1 a M9 (RF-01 a RF-37), las 9 reglas de coherencia del 202, los 31 errores con su control, el catálogo de 42 documentos y las pruebas P-01 a P-17. La 3.0 agrega lo que se construyó en el chat entre el 18 y el 25 de diciembre de 2026 y lo que hace falta para llevar el programa a otros puestos:

1. **Siete módulos nuevos (M10 a M16, RF-38 a RF-86):**
   - M10: indicadores, cuadro de mando y fichas técnicas;
   - M11: seguimiento nominal de las rutas (cardiometabólica, materno perinatal, PAI) y de las bases que envían las EPS;
   - M12: demanda inducida con registro de contactos;
   - M13: acceso y oportunidad desde la agenda;
   - M14: planes con evidencia y avance;
   - M15: documentos para las EPS y los comités (circular, presentaciones, informe de gestión);
   - M16: red de puestos (perfil del puesto configurable).
2. **Requisitos de sencillez (sección 6):** pantallas, lenguaje, número de pasos y tiempos de respuesta medibles.
3. **Motor de reglas ampliado (sección 7):** 12 formas nuevas de regla, ciclo de vida de la regla (candidata, vigente, derogada), cuatro niveles de contenido y un editor en pantalla. Se entregan 12 archivos de contenido nuevos (10 de reglas, el de indicadores y el de metas terapéuticas).
4. **Errores 32 a 39** con su control (sección 8).
5. **Ajustes obligatorios al código actual** (sección 9), encontrados al revisar `rips.py`, `historias.py`, `base_mes.py` y `planos.py`.
6. **Requisitos no funcionales RNF-15 a RNF-24, pruebas P-18 a P-32 y fases actualizadas.**

# Propósito, alcance y principios

## Propósito

El programa hace, sin internet y en el equipo del puesto, lo que hoy se hace conversando con un asistente de IA:

- leer historias, RIPS, agenda y bases de las EPS;
- cruzarlas;
- llenar y verificar los formatos;
- calcular los indicadores;
- preparar la entrega;
- preguntar lo que falta.

Es una herramienta de apoyo administrativo y de calidad del dato. No reemplaza a Fénix, SIGIRES, SIVIGILA, PAIWEB ni al validador de RIPS del Ministerio. Genera lo que se carga en ellos y lee sus respuestas.

## Alcance por etapas

| Etapa | Alcance |
| --- | --- |
| Piloto | Puesto de Salud Nariño, con los 42 documentos del catálogo, el cuadro de mando de 48 indicadores y los seguimientos nominales |
| Red de la ESE | Los demás puestos de la ESE Hospital Universitario de La Samaritana, cada uno con su perfil, sus plantillas y sus EPS. Nada propio de Nariño queda escrito en el código (M16) |
| Consolidador | La ESE recibe paquetes cifrados de cada puesto y consolida (fase 6, sección 10 de la versión 2.0) |

## Principios de diseño (obligatorios)

1. **Ningún dato supuesto.** Lo que no está en una fuente queda vacío, marcado y como pendiente. El programa pregunta; nunca inventa.
2. **Un paciente por fila.** Se cruza por documento + fecha, y cada historia se usa una sola vez.
3. **Las reglas viven fuera del código.** Toda regla, catálogo, meta, plantilla y texto que cambie con el tiempo o con el puesto está en archivos editables (YAML) y se actualiza sin reinstalar.
4. **Sencillo para enfermería.** Quien usa el programa es personal de salud, no de sistemas. El programa guía paso a paso, habla en español y explica qué hacer.
5. **Liviano.** Arranca rápido, procesa un mes en minutos y no exige más equipo del que tiene el puesto (sección 6.4).
6. **Sin internet.** Todo funciona desconectado. La red solo se usa, si el usuario quiere, para buscar actualizaciones de contenido.
7. **Fidelidad.** Las plantillas oficiales salen idénticas, salvo las celdas diligenciadas.
8. **Trazabilidad.** Cada dato y cada cifra de un informe sabe de qué fuente salió.

# Usuarios, roles y escenarios

## Roles

| Rol | Qué hace | Qué ve | Ejemplo |
| --- | --- | --- | --- |
| Responsable de formatos | Carga fuentes, responde pendientes, revisa, aprueba y entrega el periodo | Todo lo de su puesto | Jefe de Enfermería |
| Profesional que corrige | Ve **solo sus** hallazgos y pendientes y responde los datos que le piden (COP, tensión, resultados) | Sus pacientes con hallazgos | Médicos, odontólogo, vacunadora, admisiones, facturación |
| Gestor de demanda inducida | Registra los contactos con los pacientes de los listados | Nombre, teléfono, dirección y motivo; sin datos clínicos | Auxiliar o promotor |
| Administrador de contenido | Agrega o actualiza plantillas, reglas, catálogos, indicadores y perfiles de puesto | Configuración, sin datos de pacientes | Quien mantiene el programa |
| Consulta | Ve tableros, indicadores y el estado del periodo | Cifras agregadas, sin nombres | Coordinación de la ESE, gerencia |

## Escenarios de uso (historias de usuario)

| # | Como… | quiero… | para… |
| --- | --- | --- | --- |
| HU-01 | responsable de formatos | arrastrar todos los archivos del mes a una sola pantalla | no tener que saber qué va en cada sitio |
| HU-02 | responsable de formatos | ver en una lista qué falta y a quién pedirlo | completar el mes sin buscar en cada formato |
| HU-03 | responsable de formatos | generar todos los formatos con un botón y ver cuáles salieron listos | entregar a tiempo |
| HU-04 | médico | ver mis errores de registro del mes con ejemplos | corregir mi forma de registrar |
| HU-05 | responsable de formatos | abrir el cuadro de mando y ver el semáforo de cada indicador | preparar el comité y la reunión con la EPS |
| HU-06 | gestor de demanda inducida | marcar a quién llamé y qué respondió | que nadie quede sin contactar |
| HU-07 | responsable de formatos | sacar la presentación para la EPS solo con los datos de esa EPS | no mezclar información de otras EPS |
| HU-08 | administrador | cargar la plantilla nueva que envió la Secretaría y ver qué cambió | actualizar sin programar |
| HU-09 | administrador | crear el perfil de otro puesto en menos de una hora | llevar el programa a la red |
| HU-10 | coordinación de la ESE | ver los indicadores de cada puesto sin nombres de pacientes | hacer seguimiento a la red |

# Arquitectura y tecnología

Se mantienen las decisiones de la versión 2.0 y del piloto 0.2.0 (27 de 27 pruebas el 2026-12-18).

| Decisión | Definición |
| --- | --- |
| Producto | Programa del puesto + consolidador de la ESE + núcleo común en Python puro |
| Servidor interno | Django 6 + Django REST Framework, servido por waitress solo en 127.0.0.1 y en un puerto libre |
| Pantallas | Angular + Angular Material, compiladas una vez; en el puesto solo viajan archivos estáticos |
| Ventana | pywebview sobre WebView2 (Edge), sin abrir el navegador del usuario |
| Base local | SQLite cifrada con SQLCipher; llave de datos envuelta con la contraseña y con la clave de recuperación (Argon2id + XSalsa20-Poly1305) |
| Escritura de plantillas | Excel instalado manejado con xlwings, un Excel a la vez, macros desactivadas, verificación celda por celda |
| Lectura | openpyxl (.xlsx), pyxlsb (prevalidador), pdfplumber (texto de historias), pypdfium2 (imagen de la página) |
| Documentos | docxtpl para Word; **python-pptx** para presentaciones (nuevo, licencia MIT); gráficos para documentos con **matplotlib** (nuevo, licencia PSF/BSD) |
| Reglas y catálogos | YAML versionado con PyYAML, en cuatro niveles (sección 7.4) |
| Intercambio con la ESE | Paquetes ZIP firmados (Ed25519) y cifrados con la llave pública del consolidador |
| Empaquetado | PyInstaller (carpeta portátil) + Inno Setup (instalador) |

**Restricciones que se mantienen:** solo librerías con licencia que permita vender el producto (se descarta PyMuPDF por AGPL); los datos reales nunca entran al repositorio; el `registro.log` nunca lleva datos personales.

## Capas del núcleo

| Paso | Capa | Qué hace |
| --- | --- | --- |
| 1 | Fuentes | RIPS, historias, agenda, bases de las EPS, registro PAI, plantillas |
| 2 | Lectores | `rips`, `historias`, `agenda`, `bases_eps`, `pai`: leen sin modificar el original |
| 3 | Base del mes | Personas, atenciones, laboratorios, vacunas, citas y contactos cruzados |
| 4 | Motor de reglas | Decide crítico, error o advertencia y crea los pendientes |
| 5 | Generadores | Formatos, archivos planos, indicadores y documentos |
| 6 | Verificación | Celda por celda, reglas de archivo y cuadre de cifras |
| 7 | Entrega | Zip, índice, copia de envío y huella |
| ↺ | Log de la plataforma | El log de Fénix o SIGIRES vuelve al motor de reglas (reglas candidatas) |

Cada capa es Python puro y se prueba sola. Django solo expone la capa al usuario.

# Requerimientos funcionales

## Módulos M1 a M9 (de la versión 2.0, vigentes)

Se mantienen sin cambio de numeración. Resumen:

| Módulo | Requisitos | Contenido |
| --- | --- | --- |
| M1 Carga de fuentes | RF-01 a RF-07 | Arrastre por partes; original intacto; huella SHA-256; clave de negocio; RIPS contra el CT; historias por documento + fecha; casillas de la imagen; exclusiones |
| M2 Cruce y base del mes | RF-08 a RF-11 | Base con una fila por atención; identidad contra US e historia; hallazgos automáticos; EPS, régimen, curso de vida y programa RIAS |
| M3 Revisión y pendientes | RF-12 a RF-15 | Semáforo crítico/error/advertencia; pregunta en español por cada dato faltante; respuestas con autor; pendientes por responsable |
| M4 Generación de formatos | RF-16 a RF-21 | Plantilla oficial sin alterar; mes por encabezado; colores y hoja APOYO; texto heredado; verificación posterior; por EPS + consolidado |
| M5 Archivos planos | RF-22 a RF-25 | 202 por EPS para Fénix; SIGIRES; lectura de logs y reglas candidatas; tamaño y huella del zip |
| M6 Informes y planes | RF-26 a RF-29 | Productividad, comparativo, calidad del dato, memorandos, plan PAI, plan de riesgos, soportes |
| M7 Entrega y cierre | RF-30 a RF-32 | ZIP por carpetas con índice; copia de envío sin apoyo; estados del periodo |
| M8 Calendario | RF-33 a RF-34 | Vencimientos y tablero del periodo |
| M9 Administración | RF-35 a RF-37 | Formato nuevo en 6 pasos; comparación de plantillas; listas del prevalidador; actualizaciones firmadas |

**Precisiones de la 3.0 sobre requisitos existentes:**

- **RF-05:** la deduplicación de historias es por documento + fecha + **tipo de historia**. Una consulta externa y un control de crónicos del mismo día son dos historias distintas.
- **RF-08:** los procedimientos y laboratorios tomados (AP) de una persona con varias atenciones en el mes se asignan a la **última** atención del mes (regla del puesto).
- **RF-11:** la clasificación usa la tabla de decisión de `reglas/clasificacion.yaml`, incluido el **estado materno** (gestante, puérpera, preconcepcional) de M11.
- **RF-22:** el código de habilitación, las EPS y el prestador salen del perfil del puesto (M16), nunca de una constante.
- **RF-27:** se amplía en M15.
- **RF-28:** se amplía en M14.

## M10. Indicadores, cuadro de mando y fichas técnicas

**Objetivo:** que el puesto sepa cada mes cómo va en cada indicador, con la misma definición que usan la EPS y el Ministerio, sin calcular a mano.

- **RF-38 Catálogo de indicadores en archivo (`reglas/indicadores.yaml`).** Cada indicador tiene la ficha técnica completa:
  - código, nombre, área, perspectiva del cuadro de mando integral y objetivo;
  - numerador, denominador y fórmula;
  - unidad, meta, umbral, sentido (mayor o menor es mejor) y tipo (mensual o acumulado);
  - periodicidad, fuente y responsables de medir y del dato;
  - referencia normativa y observaciones.

  El catálogo inicial son los 48 indicadores del cuadro de mando del 2026-12-25, en 7 áreas:

  | Área | Indicadores |
  | --- | --- |
  | Ruta cardiometabólica | 16 |
  | PAI | 8 |
  | Acceso | 7 |
  | Calidad del dato | 7 |
  | Facturación y RIPS | 4 |
  | Materno perinatal | 3 |
  | Reportes | 3 |

- **RF-39 Cálculo automático.** Cuando el indicador se puede calcular con la base del mes, el programa lo calcula con su ficha y guarda numerador, denominador y la lista de pacientes o registros que lo forman. Ejemplos: oportunidad, inasistencia, cumplimiento de la lista de chequeo y control de tensión en historias.
- **RF-40 Valor externo con fuente.** Los indicadores que da la EPS se importan desde el archivo de la EPS, guardando archivo y fecha:
  - captación, metas terapéuticas y estudiados de Nueva EPS;
  - tendencia Fénix;
  - Anexo 3 de coberturas.

  También se pueden escribir a mano con la fuente obligatoria. Nunca se acepta un valor sin fuente.
- **RF-41 Plausibilidad de insumos externos.** Si un insumo de la EPS no cuadra con la base del puesto, el valor se registra tal cual, con alerta y observación, y se genera la nota para pedir revisión a la EPS. Por ejemplo: un denominador de 1,2 personas esperadas con 16 diabéticos en el Anexo 5.
- **RF-42 Semáforo y tendencia.** Con el mes de corte se calcula:
  - verde: cumple la meta;
  - amarillo: entre la meta y el umbral;
  - rojo: peor que el umbral;
  - sin dato.

  Los acumulados se comparan con lo esperado al corte (meta × mes / 12). La tendencia frente al mes anterior se muestra como mejora, igual o empeora.
- **RF-43 Tablero.** Semáforo por área y por perspectiva, con gráficos de tendencia de los indicadores que el usuario escoja. Al hacer clic en un indicador se abre su ficha y la lista nominal que lo forma; el rol Consulta no ve nombres.
- **RF-44 Exportar.**
  - Cuadro de mando en Excel, con fórmulas vivas y la celda del mes de corte.
  - Fichas técnicas en Word y PDF.
  - Mapa estratégico del cuadro de mando integral.
- **RF-45 Editar fichas sin programar.** El administrador cambia metas, umbrales o fuentes desde un formulario. El cambio queda versionado y con la norma que lo sustenta. Los meses anteriores conservan la meta con la que se evaluaron.
- **RF-46 Puntaje de metas terapéuticas (`reglas/metas_terapeuticas.yaml`).** Calcula, paciente por paciente, el puntaje de las metas terapéuticas de la EPS y muestra qué meta le falta y por qué:
  - sin dato vigente;
  - fuera de meta.

  Los pesos y valores que no estén confirmados por la EPS van marcados «por confirmar».

## M11. Seguimiento nominal de rutas y bases de las EPS

**Objetivo:** pasar de «cuántos» a «quiénes»: cada paciente que falta en una ruta, con lo que le falta.

- **RF-47 Kárdex de programas por EPS.** Personas únicas y consultas del periodo por programa y curso de vida.
  - La tabla resumen distingue personas de consultas y explica cada diferencia: por ejemplo, una persona con dos consultas cuenta una vez como persona y dos veces como consulta.
  - Las notas solo aparecen si su caso existe; no se escribe «persona que cambió de EPS» cuando hay 0 casos.
- **RF-48 Ruta cardiometabólica contra el Anexo 5 de la EPS.** Cruza el Anexo 5 con la base del puesto y muestra:
  - inscritos de la EPS atendidos en el puesto;
  - hipertensos y diabéticos de la EPS atendidos que **no** están en el Anexo 5, para inscribir;
  - del Anexo 5 sin consulta en los últimos 6 meses;
  - por paciente: última TA, LDL, HbA1c, creatinina, microalbuminuria, IMC y cintura, cada uno con fecha y estado (vigente, vencido o sin dato).
- **RF-49 Ruta materno perinatal con estado materno.** Cada mujer queda en un estado, con su evidencia:
  - **gestante:** Z34–Z36 o capítulo O, con FUM o FPP;
  - **puérpera:** parto o cesárea hace 42 días o menos, incluido el parto domiciliario registrado en la historia;
  - **preconcepcional:** consulta preconcepcional; no cuenta como gestante aunque tenga Z34 codificado;
  - **no aplica.**

  Por cada gestante se muestran los tamizajes del trimestre (VIH, sífilis, hepatitis B) con orden, toma y resultado. Si el estado es dudoso, el programa no decide: deja la pregunta a la responsable.
- **RF-50 PAI nominal.** Menores de 6 años de cada EPS con el esquema para la edad (al día, atrasado o por verificar), las dosis que faltan y la fecha en que corresponde cada una. Se genera la matriz que pide la EPS y la lista para demanda inducida.
- **RF-51 Bases que envía la EPS.** Se importan las listas de abandonos, inasistentes, usuarias sin citología, obesidad y esquemas incompletos.
  - Se cruzan con la base del puesto: atendido después, con cita o sin gestión.
  - Cada base guarda su fecha de corte y origen.
  - El formato de cada base se define en el catálogo (M9), sin programar.
- **RF-52 Solo una EPS cuando se pide.** Cualquier salida de M11 se puede filtrar por una EPS. En ese caso no aparece ninguna fila ni total de otra EPS (error 36).

## M12. Demanda inducida y contacto con el paciente

- **RF-53 Listados por programa y por EPS.** Una fila por paciente y motivo, en archivos separados por EPS. Programas:
  - cardiometabólica;
  - materno perinatal;
  - vacunación;
  - detección temprana (citología, preconcepcional);
  - inasistentes a consulta;
  - inasistentes a especialista;
  - otros.

  Cada fila lleva documento, nombre, edad, teléfono, dirección, vereda, motivo, fecha límite y la fuente del motivo.
- **RF-54 Registro de contactos.** Por cada intento se guarda:
  - fecha;
  - canal (llamada, mensaje, visita o en consulta);
  - resultado, de lista: contactado con cita, contactado sin cita, no contesta, número errado, rechaza, cambió de domicilio, falleció;
  - quién lo hizo y observación.

  Los pacientes sin teléfono pasan a «buscar por otro medio».
- **RF-55 Cierre automático.** Cuando el paciente aparece atendido en un mes siguiente para el mismo motivo, el caso se cierra solo, con la fecha de la atención. Lo que sigue abierto pasa al mes siguiente con su historial.
- **RF-56 Indicador de gestión.** Porcentaje de pacientes gestionados (ACC-07) y porcentaje que terminó atendido, por EPS y por programa.
- **RF-57 Privacidad.** El rol Gestor de demanda inducida ve solo lo necesario para contactar: nombre, teléfono, dirección y motivo general. No ve diagnósticos ni resultados.

## M13. Acceso y oportunidad desde la agenda

- **RF-58 Oportunidad de primera vez** por servicio (medicina general, odontología, enfermería): días entre la solicitud (n5) y la cita (n6). Se excluyen los controles. Se calcula el promedio por mes, como la ficha E.3.1 y E.3.2 de la Resolución 256.
- **RF-59 Inasistencia** por servicio y por mes: citas no cumplidas / citas con asistencia registrada. También se cuentan las citas sin registro.
- **RF-60 Especialistas.** Jornadas por especialidad, cupos, asistencia y días entre jornadas.
  - Si la fecha de solicitud es igual a la de la cita en más del 80 % de los registros, la oportunidad se marca «no medible» y se explica por qué (error 39).
- **RF-61 Agenda vs historia.** Atendidos sin agenda y citas cumplidas sin historia, por profesional (indicador CAL-06).

## M14. Planes con evidencia y avance

- **RF-62 Planes en un solo lugar.** Cada acción tiene responsable, fecha límite, estado e indicador asociado. Planes:
  - plan de mejora PAI;
  - plan de mitigación de riesgos;
  - plan de acción de cada EPS (compromisos de la UTAGRD u otras mesas);
  - planes individuales de calidad del dato.
- **RF-63 Estados con evidencia.** Estados: pendiente, en ejecución, cumplida, vencida y sin evidencia.
  - **Cumplida exige evidencia adjunta:** acta, archivo, constancia de carga o captura (error 38).
  - Una acción vencida sin evidencia pasa sola a «vencida».
- **RF-64 Riesgos con seguimiento.** Riesgo inherente y residual por mes (probabilidad × impacto, guía DAFP), con la cifra real que lo evidencia. Tendencia: controlado, en mejora, sin mejora, empeora o sin seguimiento.
- **RF-65 Avance.** Porcentaje de avance por plan y total, tablero con semáforo y lista de lo vencido. Es el insumo del comité mensual y de la presentación de gestión.
- **RF-66 Herramientas de análisis.** Pareto de errores, Ishikawa y 5 por qué como plantillas que se llenan con datos del mes; ciclo PHVA en el informe. Las valoraciones de probabilidad e impacto se presentan como propuesta para que la responsable decida.

## M15. Documentos para EPS, comités y personal

- **RF-67 Circular de registro del dato.** Circular formal con los datos obligatorios por formato y un anexo individual por persona (médicos, odontólogo, admisiones, facturación, vacunadora, enfermería). Cada anexo lleva:
  - el porcentaje de error por ítem;
  - ejemplos identificados con documento + fecha, nunca con el nombre;
  - los casos recurrentes;
  - el compromiso.
- **RF-68 Memorandos y cartas.** Se generan desde la lista de chequeo con plazos. Carta de reconocimiento a quien cumpla el 95 % o más y plan individual a quien no (de la 2.0).
- **RF-69 Presentación** para la EPS, la gerencia o el comité, en PowerPoint y PDF, con plantilla institucional editable, gráficos y notas del presentador.
  - El usuario escoge la audiencia, el periodo y la EPS.
  - Cada cifra de la presentación se calcula desde la base y lleva su trazabilidad (error 33).
- **RF-70 Informe de gestión** del periodo en Word y PDF: logros, puntos críticos, indicadores, avance de planes y próximos pasos.
- **RF-71 Plantillas de documentos editables.** Los textos fijos (encabezados, firmas, logos, párrafos institucionales) están en plantillas que el administrador cambia sin programar, por puesto.
- **RF-72 Revisión antes de emitir.** Todo documento muestra una vista previa y la lista de cifras con su origen, y pide aprobación de la responsable antes de quedar «emitido».

## M16. Red de puestos (perfil del puesto)

**Objetivo:** que el mismo programa sirva para cualquier puesto cambiando la configuración, sin tocar el código.

- **RF-73 Perfil del puesto (`config/puestos/<código>.yaml`):**
  - código de habilitación, nombre, municipio, código DANE, departamento, ESE y NIT del prestador;
  - responsable de formatos (nombre, cargo, documento, teléfono, correo);
  - profesionales con su rol y con el nombre como aparece en las historias;
  - EPS que atiende, con sus códigos RIPS por régimen y su grupo;
  - municipio que se escribe en los kárdex;
  - metas programáticas del PAI;
  - plantillas activas;
  - calendario de entregas.
- **RF-74 Nada quemado en el código.** Ningún código de habilitación, municipio, EPS, nombre de persona, meta ni texto institucional queda escrito en el código. Una prueba automática busca esas cadenas en el código fuente y falla si las encuentra (P-30).
- **RF-75 Alta de un puesto nuevo con asistente** (menos de 1 hora, prueba P-31):
  1. datos del puesto;
  2. responsables y profesionales;
  3. EPS y códigos;
  4. plantillas (se heredan las del departamento y se cargan las propias);
  5. metas;
  6. prueba con un mes real.
- **RF-76 Herencia de contenido.** Nacional → departamento → institución → puesto (sección 7.4). Un puesto solo cambia su nivel y ve de dónde viene cada regla.
- **RF-77 Exportar e importar la configuración** de un puesto como paquete firmado, sin datos de pacientes, para copiarla a otro equipo o usarla de base para otro puesto.
- **RF-78 Varios puestos en un equipo.** Un mismo equipo puede atender más de un puesto, cada uno con su base cifrada y su carpeta de datos separadas. El puesto activo se ve siempre en pantalla.
- **RF-79 Paquete para el consolidador.** El paquete agregado y el nominal de la fase 6 incluyen los indicadores de M10 con su ficha y versión, para que la ESE compare puestos con la misma definición.

## Requisitos transversales

- **RF-80 Ayuda en cada pantalla:** qué hace, qué archivos necesita y qué sigue. También el glosario de términos (RIPS, CUPS, CIE-10, comodín, prevalidador).
- **RF-81 Bitácora del periodo:** quién cargó, generó, respondió, aprobó y envió, y cuándo.
- **RF-82 Deshacer:** revertir una respuesta o un ajuste antes de aprobar el periodo.
- **RF-83 Búsqueda de un paciente** por documento, con todo lo que el periodo tiene de él: atenciones, hallazgos, pendientes, formatos y contactos. Solo para los roles autorizados.
- **RF-84 Copia de seguridad guiada,** a pedido y al cerrar el periodo, con prueba de restauración (de RNF-09).
- **RF-85 Importar el trabajo ya hecho.** Se importan los libros entregados de meses anteriores (formatos, cuadro de mando, planes) como históricos, para tener tendencia desde enero de 2026.
- **RF-86 Actualización de contenido:** buscar y aplicar paquetes firmados de reglas, plantillas e indicadores, desde un archivo o, si el usuario quiere, desde internet. Antes de aplicar se muestra qué cambia.

# Sencillez y experiencia de uso

La sencillez es un requisito medible, no una intención.

## Pantallas

| Pantalla | Qué tiene | Rol |
| --- | --- | --- |
| **Inicio – «Mi mes»** | Los 5 pasos del mes (cargar, revisar, completar, generar, entregar) con semáforo y un solo botón: «Continuar con…». Vencimientos de la semana | Responsable |
| Cargar | Zona de arrastre única. El programa reconoce cada archivo (RIPS, historia, agenda, base de la EPS, plantilla) y muestra lo reconocido y lo que no reconoce | Responsable |
| Pendientes | Lista por responsable, con la pregunta en español y un campo para responder. Filtros: bloquea / no bloquea | Responsable, profesional |
| Formatos | Tarjetas por formato: listo, con marcas, bloqueado (con el porqué) | Responsable |
| Indicadores | Tablero con semáforo, mes de corte, fichas y lista nominal | Responsable, consulta |
| Seguimiento | Rutas, bases de la EPS y demanda inducida | Responsable, gestor |
| Planes | Acciones, evidencias y avance | Responsable |
| Documentos | Circular, memorandos, presentación, informe de gestión | Responsable |
| Entregar | Revisión final, zip, copia de envío y huella | Responsable |
| Mis hallazgos | Solo lo del profesional que entra | Profesional |
| Administración | Plantillas, reglas, indicadores, perfil del puesto, usuarios, copias | Administrador |

## Reglas de interfaz

1. **Un botón principal por pantalla,** con verbo claro: «Cargar», «Generar todos», «Entregar».
2. **Máximo 3 clics** desde Inicio hasta cualquier tarea frecuente.
3. **Lenguaje de enfermería:** «historia», «control», «toma del examen». Nunca «registro», «parsear» ni «exception». Todo mensaje dice qué pasó y qué hacer. Ejemplo: «Faltan los RIPS de noviembre. Pídalos a facturación y cárguelos aquí».
4. **Ningún mensaje técnico** a la vista. El detalle técnico va al registro sin datos personales.
5. **Letra mínima de 14 px,** contraste AA, todo usable con teclado y ventanas desde 1366 × 768.
6. **Vista previa** antes de cada documento y confirmación antes de cada acción que no se puede deshacer.
7. **Progreso visible** en los procesos largos, con estimado de tiempo y opción de seguir trabajando.
8. **Colores con significado fijo** en todo el programa: verde cumple, amarillo alerta, rojo falla, gris sin dato. Las marcas de los formatos conservan los colores del puesto (amarillo claro, salmón, amarillo fuerte, azul, rojo).

## Medidas de sencillez

| Código | Medida | Meta |
| --- | --- | --- |
| US-01 | Capacitación necesaria para hacer un mes completo sin ayuda | 2 horas o menos (RNF-05) |
| US-02 | Tiempo para responder un pendiente | 30 segundos o menos |
| US-03 | Tareas del mes completadas sin ayuda en la prueba con la responsable | 9 de 10 |
| US-04 | Satisfacción (escala SUS) | 75 o más |

## Liviano

| Código | Medida | Meta |
| --- | --- | --- |
| LV-01 | Tamaño del programa instalado | 350 MB o menos, sin contar Excel |
| LV-02 | Arranque hasta la pantalla de Inicio | 15 segundos o menos en disco de estado sólido |
| LV-03 | Memoria del programa (sin contar Excel) | 600 MB o menos al procesar un mes |
| LV-04 | Procesar un mes (unos 500 RIPS y 200 historias), sin generar formatos | 3 minutos o menos |
| LV-05 | Generar los 42 documentos | 15 minutos o menos (limitado por Excel, un libro a la vez) |
| LV-06 | Equipo mínimo | Windows 10/11 de 64 bits, 8 GB de RAM, Excel de escritorio activado |

**Nota sobre Excel:** escribir las plantillas con el Excel instalado es lo que garantiza la fidelidad (decisión 2 de la 2.0). Por eso el programa no puede ser «liviano» en el sentido de no necesitar Office. Lo liviano se logra en lo que sí depende del programa: arranque, memoria, pasos y tiempos.

# Motor de reglas ampliado

## Estructura de una regla

Toda regla, en cualquier archivo, tiene estos campos. Los marcados con \* son obligatorios.

| Campo | Qué es |
| --- | --- |
| `codigo`\* | Único en todo el catálogo. Prefijo por dominio: `R202-`, `IDE-`, `CLA-`, `LAB-`, `FOR-`, `SIG-`, `CAL-`, `PAI-`, `PLN-`, `ENT-`, `DOC-` |
| `forma`\* | Tipo de comprobación (tabla 7.2) |
| `aplica_a` | Formatos o salidas a los que aplica (por defecto, todos los que usan esos campos) |
| `campos` | Campos del diccionario de datos (`docs/reglas/diccionario-datos.md`) o números de campo de un archivo plano |
| `si` / `entonces` | Condición y exigencia, con las marcas de valor `@fecha_real`, `rango:MIN:MAX`, `re:EXPRESIÓN`, `distinto:VALOR`, `vacio`, `no_vacio` |
| `severidad`\* | `critico` (bloquea), `error` (genera con marca) o `advertencia` (informa) |
| `mensaje`\* | En español, para la responsable |
| `correccion`\* | Qué hacer, en español |
| `responsable` | Rol a quien se le pregunta el dato que falta |
| `fuente`\* | Norma, log de plataforma o decisión del puesto con fecha |
| `nivel` | `nacional`, `departamento`, `institucion` o `puesto` |
| `estado` | `vigente`, `candidata` o `derogada` |
| `vigente_desde` / `vigente_hasta` | Fechas AAAA-MM-DD |
| `prueba` | Nombre del caso de prueba que la comprueba |

## Formas de regla

| Forma | Estado | Qué comprueba | Ejemplo |
| --- | --- | --- | --- |
| `cantidad_campos` | Existe | Número de campos por línea | 119 campos del 202 |
| `lista` | Existe | Valor dentro de la lista permitida | Prevalidador |
| `fila_con_dato_real` | Existe | Al menos un dato que no sea comodín | 202 |
| `pareja` | Existe | Si un campo tiene X, otro debe tener Y | Fecha 1800-01-01 → resultado 998 |
| `edad` | Existe | Exigencia según la edad a una fecha | TSH solo antes de 2 días |
| `rango` | Existe | Valor numérico dentro de un rango | Hemoglobina 1,5 a 20 |
| `obligatorio` | **Nueva** | Campo no vacío; si falta, crea el pendiente para el `responsable` | Nivel educativo de la gestante |
| `unico` | **Nueva** | Clave única en un conjunto | Una fila por persona en el 202 |
| `clasificacion` | **Nueva** | Tabla de decisión ordenada que asigna un valor | Programa RIAS, curso de vida |
| `cruce` | **Nueva** | El registro existe (o no) en otra fuente | Facturada sin historia |
| `suma_partes` | **Nueva** | Suma de las partes = consolidado | Por EPS = consolidado |
| `formula_control` | **Nueva** | Recalcula un valor de la plantilla y compara | DPT de 5 años sobre 21 |
| `columna_mes` | **Nueva** | El dato va en la columna cuyo encabezado es el mes | Indicadores 3280 |
| `archivo` | **Nueva** | Codificación, separador, fin de línea, nombre, largo de ruta | TXT ANSI, CRLF |
| `texto_prohibido` | **Nueva** | Textos que no deben aparecer | «fiebre amarilla» en la BAI de leishmaniasis |
| `plausibilidad` | **Nueva** | Valor posible para un ser humano | TA sistólica 50 a 300 |
| `fechas_ordenadas` | **Nueva** | Orden entre fechas | Orden ≤ toma ≤ resultado ≤ corte |
| `evidencia` | **Nueva** | Un estado exige adjunto | Acción cumplida con evidencia |
| `alcance` | **Nueva** | Ninguna fila fuera del filtro pedido | Presentación solo de Nueva EPS |

Cada forma nueva se implementa en `nucleo/reglas` con su prueba unitaria. Una regla con una forma desconocida no se carga y el programa avisa al administrador.

## Ciclo de vida

1. **Candidata:** nace de un log de plataforma (RF-24), de una plantilla nueva o del administrador. No bloquea; solo informa.
2. **Vigente:** el administrador la aprueba con su prueba. Desde ahí aplica.
3. **Derogada:** deja de aplicar desde una fecha, pero se conserva para revisar meses anteriores.

Cada cambio queda en el historial con quién, cuándo y por qué. Los meses cerrados se revisan con las reglas que estaban vigentes en ese momento.

## Niveles de contenido

| Nivel | Qué contiene | Quién lo cambia |
| --- | --- | --- |
| Nacional | Res. 202, Res. 3280, Res. 256, RIPS, prevalidador, CUPS y CIE-10 | Administrador general |
| Departamento | Plantillas de la Secretaría de Cundinamarca, SISVAN, SIVISALA, TB | Administrador general |
| Institución | Reglas de la ESE, plantillas de documentos, metas institucionales, EPS contratadas | Administrador de la institución |
| Puesto | Perfil, responsables, municipio, metas PAI, decisiones propias del puesto | Administrador del puesto |

Un nivel de abajo puede **agregar** reglas o **ajustar** metas, pero no puede quitar una regla nacional crítica.

## Editor de reglas en pantalla

El administrador no edita YAML a mano. El formulario:

- arma la regla;
- valida los campos contra el diccionario;
- muestra cuántos registros de un mes cerrado cumplen o fallan con la regla antes de guardarla;
- genera el archivo.

El YAML sigue siendo la forma de guardar y copiar.

## Catálogo de reglas que acompaña esta versión

| Archivo | Contenido | Reglas |
| --- | --- | --- |
| `reglas/202.yaml` | Coherencia del 202 confirmada por Fénix (existente) | 32 |
| `reglas/listas_prevalidador.yaml` | Valores permitidos de los 119 campos (existente) | — |
| `reglas/identidad.yaml` | Cruce documento + fecha, una historia por fila, nombres, sexo, tipo de documento según la edad | 9 |
| `reglas/clasificacion.yaml` | Servicio por CUPS, curso de vida, programa RIAS, estado materno, grupo de EPS | 5 tablas |
| `reglas/laboratorios.yaml` | CUPS de laboratorio, orden/toma/resultado, plausibilidad, vigencia, códigos «sin dato» por formato | 14 |
| `reglas/formatos.yaml` | Criterios por formato (202, PNF, kárdex, SISVAN, BAI, víctimas, seguimiento v2, por EPS) | 16 |
| `reglas/sigires.yaml` | Estructura y obligatorios de SIGIRES gestantes | 9 |
| `reglas/calidad_dato.yaml` | Lista de chequeo C01–C18 con rol, meta y forma de comprobación | 18 |
| `reglas/entrega.yaml` | Zip, rutas, copia de envío, hoja APOYO, colores | 8 |
| `reglas/pai.yaml` | Plan PAI, metas por censo, esquema por edad, inventario | 7 |
| `reglas/planes.yaml` | Estados, evidencia y riesgos | 5 |
| `reglas/documentos.yaml` | Alcance por EPS, cifras con origen, ejemplos sin nombre | 6 |
| `reglas/indicadores.yaml` | 48 indicadores con ficha técnica | 48 |
| `reglas/metas_terapeuticas.yaml` | Puntaje de metas de la EPS (por confirmar) | 2 programas |

La prueba `pruebas/test_catalogo_reglas.py` comprueba que todos los archivos cargan, que los códigos no se repiten y que cada regla tiene los campos obligatorios.

# Errores conocidos y su control

Siguen los 31 errores de la versión 2.0 con su control. Se agregan los que ocurrieron del 18 al 25 de diciembre:

| # | Error | Control en el programa |
| --- | --- | --- |
| 32 | Clasificación materna errada: una puérpera contada como gestante y una consulta preconcepcional con Z34 contada como gestante | Tabla de estado materno con evidencia (FUM, FPP, fecha de parto); si es dudoso, pregunta a la responsable (RF-49) |
| 33 | Una cifra de una presentación no cuadraba con su fuente (se escribió 52 pacientes cuando eran 44) | Toda cifra de un documento se calcula desde la base con su lista de origen; prueba de cuadre antes de emitir (RF-69, RF-72) |
| 34 | Un porcentaje de la circular se calculó mal | Porcentajes calculados por el motor con numerador y denominador visibles; nunca escritos a mano |
| 35 | Nota engañosa en un resumen («persona que cambió de EPS» con 0 casos) | Las notas solo se generan si su condición tiene casos (RF-47) |
| 36 | Riesgo de mezclar EPS en un documento dirigido a una EPS | Regla de alcance: ninguna fila ni total de otra EPS (RF-52) |
| 37 | Un indicador de la EPS con insumos imposibles (1,2 esperados) tomado sin alerta | Plausibilidad de insumos externos (RF-41) |
| 38 | Acción del plan marcada cumplida sin evidencia | Estado «cumplida» exige evidencia (RF-63) |
| 39 | Oportunidad de especialistas calculada con la fecha de solicitud copiada de la cita | Marca «no medible» con explicación (RF-60) |

Cada error tiene un caso en la prueba P-13.

# Ajustes obligatorios al código actual

Al revisar el código del 2026-12-18 se encontraron diferencias con las reglas del puesto. Se corrigen en la fase 1 o 2, cada uno con su prueba:

| # | Archivo | Qué hace hoy | Qué debe hacer | Regla |
| --- | --- | --- | --- | --- |
| AJ-01 | `nucleo/base_mes.py` | Asigna los procedimientos AP a la **primera** atención del mes de la persona | Asignarlos a la **última** atención del mes | Reglas del puesto, laboratorios |
| AJ-02 | `nucleo/historias.py` | Deduplica por documento + fecha; una consulta y un control de crónicos del mismo día quedan como duplicados | Deduplicar por documento + fecha + tipo de historia | RF-05 |
| AJ-03 | `nucleo/historias.py` | Entre duplicadas conserva la primera (sin sufijo) | Si las versiones difieren, conservar la cargada más recientemente y reportar la diferencia | Reglas del puesto, fuentes |
| AJ-04 | `nucleo/base_mes.py` | `ENTIDADES_NUEVA_EPS` y los grupos de EPS escritos en el código | Leer EPS, códigos y grupos del perfil del puesto | RF-73, RF-74 |
| AJ-05 | `nucleo/base_mes.py` | `grupo_eps`: todo lo que no es contributivo (incluidos vinculado y particular) queda como «otras subsidiado» | Grupos por régimen según el perfil; vinculado y particular en su propio grupo o como hallazgo | RF-11 |
| AJ-06 | `nucleo/planos.py` | `HABILITACION` escrito en el código | Tomarlo del perfil del puesto | RF-74 |
| AJ-07 | `nucleo/planos.py` | Lee el encabezado del 202 como si siempre fuera de una fila (marcado `shortcut`) | Ubicar columnas por la huella de encabezados de la plantilla (RF-36) | RF-17, RF-36 |
| AJ-08 | `reglas/listas_prevalidador.yaml` | Los campos 68 y 108 quedaron como tipo «Lista» con el valor 1845-01-01, y el campo 1 sin tipo | Revisar el extractor contra la hoja Datos del prevalidador y corregir; el campo 1 es el consecutivo | RF-37 |
| AJ-09 | Skill del puesto y `202.yaml` | El skill dice «sin dato = 999» y el 202 exige **998** en los resultados de laboratorio | Código de «sin dato» por formato en `laboratorios.yaml`: 998 en el 202 (Fénix); 999 en los formatos del puesto que lo usan. Confirmar con los instructivos | Decisión pendiente 1 |
| AJ-10 | `nucleo/base_mes.py` | `curso_vida` usa la edad de la historia o la del US, sin fecha de referencia explícita | Edad calculada con la fecha de nacimiento a la fecha de la atención (formatos) o a la fecha de corte del archivo (202) | Res. 3280, 202 |

# Requerimientos no funcionales

Siguen RNF-01 a RNF-14 de la versión 2.0. Se agregan:

| Código | Requerimiento | Medida |
| --- | --- | --- |
| RNF-15 | Liviano | Metas LV-01 a LV-06 (sección 6.4) |
| RNF-16 | Sencillez | Metas US-01 a US-04 (sección 6.3) |
| RNF-17 | Configurable por puesto | 0 datos de un puesto en el código (P-30); alta de un puesto en menos de 1 hora (P-31) |
| RNF-18 | Contenido actualizable | Reglas, plantillas, indicadores y documentos se actualizan por paquete firmado, sin reinstalar ni perder datos |
| RNF-19 | Exactitud de los indicadores | Cada indicador calculado reproduce el valor de referencia de un mes cerrado (P-18); cada cifra de un documento cuadra con su lista de origen (P-26) |
| RNF-20 | Separación por EPS | Una salida filtrada por EPS no contiene datos de otra (P-25) |
| RNF-21 | Acceso por rol | Cada rol ve solo lo de la tabla 3.1; el rol Consulta nunca ve nombres ni documentos (P-29) |
| RNF-22 | Accesibilidad | Contraste AA, letra mínima de 14 px, teclado, 1366 × 768 |
| RNF-23 | Conservación | Periodos cerrados de solo lectura; conservación según la Res. 839 de 2017 para los soportes que contengan historia clínica |
| RNF-24 | Mantenibilidad del código | Núcleo sin Django; cobertura de pruebas del núcleo del 80 % o más; cada regla con su prueba; mensajes y nombres en español |

# Pruebas de aceptación

Siguen P-01 a P-17. Se agregan las de los módulos nuevos. Los valores de referencia salen del trabajo ya entregado y validado. Las pruebas leen los datos reales desde la carpeta `PS_PUESTO` y nunca los copian al repositorio.

| Prueba | Qué se comprueba | Criterio de aprobación | Requisitos |
| --- | --- | --- | --- |
| P-18 Indicadores | Los 48 indicadores de noviembre de 2026 | Mismos valores del cuadro de mando del 2026-12-25 (9 verdes, 6 amarillos, 28 rojos, 5 sin dato con corte en noviembre) | RF-38 a RF-42 |
| P-19 Fichas | Exportar fichas y cuadro de mando | Word, PDF y Excel abren sin reparación; el Excel recalcula con 0 errores | RF-44 |
| P-20 Metas terapéuticas | Anexo 5 de noviembre | Reproduce el puntaje por paciente del archivo de la EPS y lista la meta faltante de cada uno | RF-46 |
| P-21 Kárdex de programas | Nueva EPS, septiembre a noviembre | 149 personas únicas y 210 consultas; la tabla resumen cuadra filas con totales | RF-47 |
| P-22 Anexo 5 | Cruce con la base del puesto | 52 pacientes del Anexo 5; 11 crónicos de la EPS atendidos sin inscribir | RF-48 |
| P-23 Estado materno | Casos de septiembre a noviembre | Los dos casos corregidos el 2026-12-22 (puérpera con parto domiciliario y consulta preconcepcional con Z34) quedan bien clasificados | RF-49 |
| P-24 Demanda inducida | Listados de diciembre | Nueva EPS 123 pacientes, Sanitas 88, Salud Total 45; los que no tienen teléfono quedan marcados | RF-53 |
| P-25 Alcance por EPS | Presentación y listados de Nueva EPS | 0 filas o totales de otra EPS | RF-52, RNF-20 |
| P-26 Cuadre de cifras | Cada cifra de la presentación y del informe | 100 % con lista de origen y valor igual al recalculado | RF-69, RF-72 |
| P-27 Oportunidad | Agenda de mayo a noviembre | Medicina general 1,8 días y odontología 1,9 días en noviembre; inasistencia de medicina 15,2 % | RF-58, RF-59 |
| P-28 Planes | Tablero de planes del 2026-12-23 | Avance total 37,3 %; ninguna acción cumplida sin evidencia | RF-62 a RF-65 |
| P-29 Roles | Ingreso con cada rol | Cada rol ve solo lo permitido; Consulta sin nombres | RNF-21 |
| P-30 Sin datos quemados | Búsqueda en el código fuente | 0 apariciones del código de habilitación, municipios, EPS o personas fuera de `config/` y `pruebas/` | RF-74 |
| P-31 Puesto nuevo | Alta de un puesto de prueba con el asistente | Menos de 1 hora; genera el 202 de un mes de prueba sin tocar el código | RF-75 |
| P-32 Sencillez | Prueba con la responsable | US-01 a US-04 cumplidas | RNF-16 |

# Fases actualizadas

El orden de la versión 2.0 se mantiene. Los módulos nuevos se ubican donde ya existen sus datos. El perfil del puesto (M16) arranca en la fase 1 para no tener que quitar datos quemados después.

| Fase | Alcance | Puerta |
| --- | --- | --- |
| 0. Base técnica | Escritura fiel en Excel, base cifrada, ejecutable | **Hecha** (27/27) |
| 1. 202 y archivos planos | Lo de la 2.0 + perfil del puesto (RF-73, RF-74) + ajustes AJ-04, AJ-06, AJ-07, AJ-08, AJ-09 + formas `obligatorio`, `unico`, `archivo` | P-08, P-09, P-11, P-12, P-30 |
| 2. Cruce y calidad del dato | Lo de la 2.0 + M13 (agenda) + AJ-01, AJ-02, AJ-03, AJ-05, AJ-10 + formas `clasificacion`, `cruce`, `plausibilidad`, `fechas_ordenadas` | P-01 a P-04, P-27 |
| 3. Formatos mensuales y rutas | Lo de la 2.0 + M11 (kárdex de programas, Anexo 5, estado materno, PAI nominal, bases de la EPS) | P-05 a P-07, P-21 a P-23 |
| 4. Indicadores, planes, documentos y entrega | Lo de la 2.0 + M10, M12, M14, M15 | P-13, P-15, P-18 a P-20, P-24 a P-26, P-28 |
| 5. Formatos nuevos, seguridad y red | Lo de la 2.0 + RF-75 a RF-78 + editor de reglas + roles completos | P-14, P-16, P-17, P-29, P-31, P-32 |
| 6. Consolidador de la ESE | Lo de la 2.0 + indicadores con ficha en el paquete (RF-79) | Se define al iniciarla |

**El ingreso con usuario y clave sigue siendo condición para usar el programa con pacientes reales en el puesto.**

# Decisiones pendientes

1. **Código de «sin dato» por formato:** confirmar que el 202 usa 998 en los resultados de laboratorio (así lo exigen Fénix y el prevalidador) y en qué formatos del puesto se usa 999 (AJ-09).
2. **Listas del prevalidador:** revisar los campos 68 y 108 (AJ-08).
3. **Puntaje de metas terapéuticas:** pedir a Nueva EPS la ficha oficial del puntaje y los valores de glicemia, HDL, triglicéridos, IMC y cintura. Hoy están deducidos del Anexo 5.
4. **Captación de diabetes de Nueva EPS:** pedir la revisión del denominador de noviembre (1,2 esperados).
5. Periodicidad del indicador VIH-sífilis, PAI FA, sala ERA y 202 (de la 2.0).
6. Quién es el administrador de contenido en la ESE y en cada puesto.
7. Revisión de privacidad de la ESE antes de usar datos reales (de la 2.0).
8. Orden de llegada a los demás puestos de la red y quién entrega sus plantillas y perfiles.

# Anexo A. Diccionario de datos resumido

Las reglas nombran los datos con estos nombres. El detalle está en `docs/reglas/diccionario-datos.md`.

| Entidad | Datos principales |
| --- | --- |
| `puesto` | codigo_habilitacion, nombre, municipio, dane, nit_prestador, eps[], profesionales[] |
| `persona` | tipo_documento, documento, nombre1, nombre2, apellido1, apellido2, sexo, nacimiento, telefono, direccion, eps, regimen, grupo_eps |
| `atencion` | fecha, cups, servicio, factura, finalidad, dx_principal, dx_relacionados[], profesional, programa, curso_vida, edad_anios |
| `historia` | archivo, tipo_historia, fecha_atencion, tas, tad, peso, talla_cm, imc, cintura, muneca, perimetro_cefalico, diagnosticos[], examenes_ordenados[], resultados[], estado_materno, fum, fpp, fecha_parto |
| `laboratorio` | cups, nombre, fecha_orden, fecha_toma (AP), fecha_resultado, valor, unidad, estado (vigente, vencido, sin dato, dudoso) |
| `cita` | servicio, profesional, fecha_solicitud (n5), fecha_asignada (n6), primera_vez, cumplida, sin_registro |
| `vacuna` | biologico, dosis, fecha, lote, edad_en_dias |
| `base_eps` | nombre, fecha_corte, origen, filas[] (documento, motivo, datos) |
| `contacto` | fecha, canal, resultado, usuario, observacion, motivo, cerrado_por_atencion |
| `indicador` | codigo, periodo, valor, numerador, denominador, fuente, origen[] |
| `accion` | plan, responsable, fecha_limite, estado, evidencia[], indicador |
| `pendiente` | documento, dato, formato, fuente_revisada, pregunta, responsable, bloqueante, respuesta, respondido_por |
| `ajuste` | formato, celda o campo, valor_anterior, valor_nuevo, motivo, usuario, fecha |

# Anexo B. Fuentes normativas y técnicas

- Resolución 256 de 2016 (Sistema de Información para la Calidad) y sus fichas técnicas (MinSalud, 2017).
- Resolución 3280 de 2018; Resolución 202 de 2021 y su anexo técnico 1.
- Resolución 1552 de 2013 (oportunidad de citas).
- Resolución 3374 de 2000 y Resolución 948 de 2026 (RIPS).
- Ley 1581 de 2012; Resolución 1995 de 1999 y Resolución 839 de 2017 (historia clínica).
- Lineamientos del Ministerio para la gestión de las enfermedades cardiovasculares y metabólicas.
- Guía para la administración del riesgo de la Función Pública (DAFP).
- Reglas de trabajo del puesto (`REGLAS_PS_NARINO.md` v4) y logs de Fénix de los radicados 18829 a 18832.
