# Fase 1 — 202 y archivos planos: diseño

- **Fecha:** 2026-12-18
- **Estado:** borrador para aprobación del administrador
- **Requerimientos:** `docs/requerimientos/requerimientos.md` v2.0 (fase 1 de la sección 9)

## 1. Para qué

Hoy el 202 y su TXT para Fénix se arman conversando con un asistente de IA, y Fénix los ha rechazado por errores de coherencia (radicados 18828 a 18831) hasta que el 18832 pasó. La fase 1 hace que la app produzca ese trabajo sola, en el equipo y sin internet:

1. lee los RIPS y las historias del mes;
2. arma el 202 VINCULADO por EPS y el consolidado;
3. genera el TXT de Fénix validado con las reglas de coherencia;
4. pregunta lo que falta;
5. lee el log de Fénix cuando algo se rechaza.

Se empieza por aquí porque es lo que la plataforma rechaza y porque ya tiene reglas confirmadas.

Además, el administrador quiere **ver funcionando cada pantalla con un caso lo más real posible**. Por eso la fase se prueba de punta a punta con las fuentes reales de octubre, desde las pantallas y no solo con pruebas internas.

## 2. Metas, no metas y antimetas

**Metas**
- Cargar las fuentes de un mes y ver en pantalla qué se cargó, qué falta y si los conteos cuadran con el CT.
- Generar el 202 VINCULADO (consolidado + Nueva EPS + otras subsidiado + otras contributivo) desde RIPS e historias, en la plantilla oficial y sin alterarla.
- Generar el TXT de Fénix por EPS desde el 202 diligenciado, validado con las 9 reglas de coherencia.
- Generar el TXT de SIGIRES gestantes por EPS desde la estructura de gestantes diligenciada.
- Mostrar los pendientes con su pregunta en español y regenerar al responderlos.
- Importar un log de Fénix o SIGIRES y explicar cada error en español.

**No metas en esta fase**
- Los demás formatos mensuales, los informes, el comparativo completo y el ZIP del periodo (fases 2 a 4).
- La pantalla de ingreso y la clave de recuperación (fase 5, decisión 4).
- Leer casillas en la imagen del PDF (RF-06): el 202 no las necesita.
- RIPS en el formato de la Resolución 948.
- Cargar automáticamente en Fénix o SIGIRES.

**Antimetas** (fallaría aunque funcione)
- Un dato en el 202 o en el TXT que no salga de una fuente o de una respuesta del usuario.
- Una fila con datos de otro paciente.
- Un TXT entregado con un error CA, CE o CD que las reglas ya conocen.
- Datos de pacientes en el repositorio, en `registro.log` o sin cifrar en el disco.
- Una plantilla oficial alterada fuera de las celdas diligenciadas.

## 3. Restricciones

- Se construye sobre lo existente: Django + DRF + Angular, pywebview, waitress en 127.0.0.1, SQLCipher y `nucleo/excel.py` con xlwings para escribir (decisiones 1 y 2).
- El núcleo (`nucleo/`) sigue siendo Python puro, sin Django. Los lectores, las reglas y los generadores van ahí y se prueban sin servidor.
- **Sin pantalla de ingreso (decisión 4).** En modo desarrollo la app abre la base con una clave fija del equipo de desarrollo, guardada fuera del repositorio (variable de entorno `PS_LLAVE_DESARROLLO`). Sin esa variable, la app conserva la pantalla de contraseña actual. Nunca se usa el modo desarrollo en el puesto.
- Datos reales solo desde la carpeta de `PS_PUESTO`. Ningún dato de pacientes entra al repositorio ni a los registros de prueba.
- Licencias que permiten vender: pdfplumber (MIT), pypdfium2 (Apache/BSD), PyYAML (MIT). Se agregan solo pdfplumber y PyYAML; pypdfium2 llega con pdfplumber, que lo usa por dentro.
- `pdftotext` no se usa en la app: es de poppler (GPL) y no viene en Windows. Sí sirve como referencia para comparar el texto extraído durante el desarrollo.

## 4. Enfoques considerados

| Enfoque | Qué es | A favor | En contra |
| --- | --- | --- | --- |
| **A. Dos pasos: fuentes → 202 en Excel → TXT** (elegido) | Primero se llena el 202 VINCULADO oficial. El TXT se genera leyendo ese 202, como dice RF-22 | Es el flujo real del puesto. El usuario puede revisar y corregir el 202 antes del TXT. Permite probar el TXT byte a byte contra el 18832 con el 202 de noviembre aunque falten los RIPS de noviembre | Dos generadores en vez de uno |
| B. Un paso: fuentes → TXT directo | El TXT sale de la base sin pasar por el Excel | Más corto | No deja revisar el 202 ni sirve cuando el usuario corrige a mano. No se puede probar sin los RIPS de noviembre |
| C. Reglas escritas en Python | Cada regla de coherencia es una función | Más rápido de programar | Contradice el requisito de reglas editables sin reprogramar (sección 5 de los requerimientos) |

Las decisiones de herramientas (Django + Angular, Excel, pypdfium2, sin ingreso en desarrollo) las tomó el administrador el 2026-12-18. La elección de A frente a B y C es propuesta de este diseño.

## 5. Cómo funciona

### 5.1 Flujo en pantalla

El menú lateral actual (Puesto, Prueba de Excel, Contraseña) pasa a ser:

```
┌──────────────┬──────────────────────────────────────────────────────┐
│ Periodo      │  Octubre 2026 · abierto              [Cambiar mes]   │
│  Oct 2026 ▾  ├──────────────────────────────────────────────────────┤
│              │                                                      │
│ 1 Cargar     │  (contenido de la sección elegida)                   │
│ 2 Base       │                                                      │
│ 3 Pendientes │                                                      │
│ 4 202        │                                                      │
│ 5 Planos     │                                                      │
│ 6 Logs       │                                                      │
│ ──────────── │                                                      │
│ Puesto       │                                                      │
└──────────────┴──────────────────────────────────────────────────────┘
```

| # | Pantalla | Qué ve y qué hace el usuario |
| --- | --- | --- |
| 1 | **Cargar** | Arrastra el zip o la carpeta de RIPS, los PDF de historias (sueltos o en zip) y, para el 202, el registro COP y la plantilla si cambió. Ve cada archivo con su tipo, cantidad de registros, huella y si ya se había cargado. Ve el chequeo contra el CT (archivos esperados y conteos). El botón **Procesar** solo se activa cuando terminó la carga (error 1) |
| 2 | **Base** | Tabla de personas atendidas en medicina en el mes: documento, nombre, EPS y régimen, curso de vida, fecha de atención y si tiene historia. Arriba, los hallazgos del cruce: facturada sin historia, historia sin RIPS, de otro mes, duplicadas y diferencias de identidad. Filtros por EPS y por hallazgo. Las pantallas no muestran texto clínico libre |
| 3 | **Pendientes** | Lista de preguntas agrupada por responsable: paciente, dato, formato afectado, fuente revisada y la pregunta. El usuario responde y el dato entra marcado como «suministrado por el usuario». Los bloqueantes van primero, en rojo |
| 4 | **202** | Una tarjeta por archivo (consolidado y tres grupos de EPS) con semáforo, número de filas y número de pendientes. Botones **Generar** y **Abrir en Excel**. Al generar se ve la verificación de plantilla (celdas fuera de lo diligenciado, listas y fórmulas) y la comprobación suma por EPS = consolidado. Si hay un bloqueante, ese archivo no se genera y se muestra la pregunta (P-11) |
| 5 | **Planos** | TXT de Fénix por EPS y TXT de SIGIRES por EPS: estado de las reglas (CA, CE, CD y WA), nombre oficial, tamaño, huella y **Guardar zip**. El libro de ajustes y la lista de pendientes salen junto al TXT |
| 6 | **Logs** | Se importa el Excel de errores de Fénix o SIGIRES. Cada error aparece en español, con registro, campo, paciente y la corrección propuesta. Botón **Aplicar y regenerar**. Un error que ninguna regla explica queda como **regla candidata** |

### 5.2 Piezas del núcleo (Python puro)

| Pieza | Qué hace | Requisitos |
| --- | --- | --- |
| `nucleo/rips.py` | Lee CT, AC, AP, US y AF en latin-1; comprueba archivos y conteos contra el CT; fechas a AAAA-MM-DD; detecta repetidos por clave de negocio | RF-03, RF-04 |
| `nucleo/historias.py` | Extrae con pdfplumber el texto por página y lo agrupa por documento + fecha de ingreso. Saca identidad, edad a la fecha de atención, diagnósticos CIE-11_CIE-10 (incluidos los partidos en dos líneas), signos vitales, peso y talla, y laboratorios con fecha. Separa duplicadas, de otro mes y escaneadas sin texto | RF-05, RF-07 |
| `nucleo/base_mes.py` | Cruza RIPS y historias por documento + fecha, usando cada historia una sola vez. Divide nombres según el US, compara identidad, clasifica EPS, régimen y curso de vida, y produce los hallazgos | RF-08 a RF-11 |
| `nucleo/reglas/` | Carga los YAML de reglas y los evalúa sobre una fila. Devuelve severidad, mensaje, corrección propuesta y pendiente | RF-12, sección 5 |
| `nucleo/formatos/f202.py` | Arma una fila por persona atendida en medicina con los 119 campos, según la receta del 202. Lo que no tiene fuente va con el comodín del prevalidador y su pareja coherente, y genera pendiente. Llena la plantilla con `nucleo/excel.py` y la verifica con `nucleo/verificacion` | RF-16, RF-18, RF-21 |
| `nucleo/planos.py` | Lee un 202 diligenciado (sin las columnas K y L) y escribe el TXT de Fénix: ANSI sin BOM, `\|`, CRLF, consecutivo, nombre oficial y zip con solo el TXT. Lo mismo para SIGIRES desde la estructura de gestantes. Comprueba la codificación al terminar | RF-22, RF-23, RF-25, RNF-13 |
| `nucleo/logs.py` | Lee el Excel de errores de Fénix y de SIGIRES y relaciona cada error con un registro, un campo y una regla | RF-24 |

### 5.3 Reglas y receta en archivos

- `reglas/202.yaml`: las 9 reglas de coherencia del 202 (sección 5 de los requerimientos), las de estructura (119 campos, valores del prevalidador) y la de fila con dato real.
- `reglas/sigires.yaml`: línea de control, finalidad de 2 dígitos, tensión y nivel educativo obligatorios.
- `recetas/202.yaml`: para cada uno de los 119 campos, de qué dato de la base sale, su comodín «sin dato» y su pareja.

Cada regla lleva código, campos, condición, severidad, mensaje en español, corrección, fuente (por ejemplo «log Fénix 18830») y versión.

La condición se escribe con un conjunto pequeño de formas fijas, sin un lenguaje de programación dentro del YAML. Bastan cuatro para las 9 reglas confirmadas:
- **pareja:** si el campo A vale X, el campo B debe valer Y;
- **rango:** valor entre un mínimo y un máximo;
- **edad:** la regla aplica en un rango de edad, calculada a una fecha dada;
- **lista:** valor dentro de la lista del prevalidador.

Las listas del prevalidador se extraen una vez del .xlsb con pyxlsb a `reglas/listas_prevalidador.yaml`, con la versión del prevalidador (RF-37). pyxlsb es de licencia LGPL; si la matriz de licencias lo objeta, la extracción se hace con Excel.

### 5.4 Base local

Modelos nuevos en Django sobre la base cifrada:

| Modelo | Qué guarda |
| --- | --- |
| Periodo | Año, mes y estado (por ahora solo «abierto») |
| Carga | Archivo, tipo de fuente, huella, fecha, cantidad de registros y resultado |
| Registro de RIPS | Tipo (AC, AP, US, AF) y sus campos |
| Historia | Documento, fecha de ingreso y los campos extraídos, sin el texto completo |
| Atención | Fila de la base del mes, con el origen de cada dato |
| Pendiente | Paciente, dato, formato, fuente revisada, pregunta, responsable, respuesta, quién y cuándo |
| Generado | Formato, EPS, archivo, huella, estado de reglas y verificación |
| Ajuste | Valor anterior, valor nuevo, motivo y quién (libro de ajustes) |
| Regla candidata | Error del log que ninguna regla explica |

Los campos variables (los de cada tipo de RIPS, los extraídos de la historia y las filas del 202) se guardan como JSON para no fijar el modelo antes de las fases 2 y 3.

**Archivos originales (RF-02):** se guardan en la carpeta de datos cifrados con la misma llave de la base (PyNaCl, que ya está instalado), organizados por año y mes. Así una historia nunca queda legible en el disco fuera de la base. Esta decisión es de este diseño.

### 5.5 Modo desarrollo sin ingreso

Si existe `PS_LLAVE_DESARROLLO`, el arranque abre la base con esa llave y oculta la sección Contraseña. El modo se anuncia con una franja visible («Modo desarrollo: sin ingreso»). Si la variable no existe, todo sigue como en el piloto 0.2.0. El ejecutable del puesto se empaqueta sin el modo desarrollo: una prueba lo comprueba.

## 6. Cómo se prueba

**Caso real:** octubre de 2026, completo en el equipo (RIPS, 153 historias y la entrega enviada). Noviembre se usa donde alcanza sin RIPS.

| Prueba | Con qué | Criterio |
| --- | --- | --- |
| Lectores | RIPS y historias de octubre | Conteos iguales al CT; historias agrupadas = las de la base de historias de octubre ya entregada, con las mismas duplicadas y de otro mes |
| 202 desde fuentes | Fuentes de octubre | El 202 generado se compara celda por celda con `202_VINCULADO_NARINO_OCTUBRE_2026.xlsx` entregado. Cada diferencia se explica: es un error de la app, o es una regla posterior a octubre (por ejemplo la del campo 84, que se decidió en diciembre). Se documentan todas |
| **P-08** | 202 Nueva EPS de noviembre diligenciado | TXT idéntico byte a byte al del radicado 18832 |
| **P-11** | 202 contributivo con el tipo de documento borrado | Ese archivo no se genera y aparece la pregunta |
| **P-12** | TXT con nombres con Ñ | ANSI sin BOM y la Ñ se lee bien |
| Reglas | Un caso de prueba por regla del YAML | Cada regla detecta su caso. Las 9 reglas de coherencia reproducen los errores de los logs |
| P-10 (parcial) | Log `SistemaDeCargaDeFenix_18832.xlsx` y logs de SIGIRES 233562 y 233564 | Cada error o alerta queda explicado en español. Los logs 18828 a 18831 se suman cuando lleguen |
| SIGIRES | Estructura de gestantes de noviembre | TXT igual al `GESTANTE_MSPS_254830299025_06122026.txt` cargado, salvo las diferencias que explique su log |
| **De punta a punta en pantallas** | Ejecutable en modo desarrollo con las fuentes de octubre | Un guion recorre las 6 pantallas: cargar, procesar, ver la base, responder un pendiente, generar el 202, generar y guardar el TXT, importar un log. Captura de cada pantalla y registro sin datos personales |
| Fidelidad | 202 generado | `nucleo/verificacion` sin diferencias fuera de lo diligenciado |
| Privacidad | `registro.log` y capturas tras la prueba completa | 0 datos personales. Las capturas para el repositorio se toman con datos de prueba inventados, no con los reales |
| Modo desarrollo | Ejecutable de entrega | Sin `PS_LLAVE_DESARROLLO` pide contraseña como hoy; la prueba de aceptación 27/27 sigue pasando |

**P-09 (cargue real sin errores CA, CE y CD) no se puede correr en el equipo.** La hace el usuario con el siguiente cargue real en Fénix y SIGIRES. La fase se cierra técnicamente con las demás pruebas y queda aprobada cuando P-09 pase.

## 7. Datos que faltan y qué pasa sin ellos

| Falta | Efecto | Mientras tanto |
| --- | --- | --- |
| `r202_txt.py` del chat | Hay que reconstruir la lógica de los 119 campos | Se reconstruye desde el anexo técnico de la Res. 202, el prevalidador y los 202 entregados de octubre y noviembre, y P-08 confirma el resultado. Si llega el archivo, se compara con lo reconstruido |
| RIPS de noviembre | No se puede generar el 202 de noviembre desde fuentes | Se usa octubre para el 202 desde fuentes; P-08 usa el 202 de noviembre ya diligenciado |
| Logs de Fénix 18828 a 18831 | P-10 queda parcial | Las 9 reglas ya están en los requerimientos; los logs solo confirman los mensajes |
| Agenda | No afecta al 202 | Es necesaria para Seguimiento (fase 3). Según las reglas del puesto, n5 y n6 salen de la agenda o de la productividad |

## 8. Lo que queda a criterio del constructor

- El esquema exacto de los YAML y la forma de expresar las cuatro condiciones.
- Los patrones de extracción de las historias (los PDF son de Dinámica Gerencial). Se ajustan comparando con `pdftotext -layout` y con la base de historias ya entregada.
- Cuál de las versiones del 202 de noviembre de Nueva EPS produjo el 18832: hay varias en las carpetas. Se identifica por el número de filas (58) y por la comparación con el TXT.
- El orden interno de las tareas, siempre que cada sesión termine con una tarea completa y su commit (plan de trabajo).
- Si la extracción de las 153 historias tarda más de 10 minutos (RNF-02), dónde guardar en caché el texto extraído (cifrado).

## 9. Riesgos

- **Reconstruir los 119 campos sin `r202_txt.py`** es la parte más larga y la de más riesgo de diferencias. P-08 y la comparación con octubre las hacen visibles.
- **El 202 de octubre se hizo con las reglas de octubre.** Algunas diferencias serán correctas (reglas nuevas) y hay que explicarlas una por una, no forzar la igualdad.
- **Historias con formato distinto** (otro tipo de historia o cambio de versión de Dinámica Gerencial) pueden romper la extracción. Se reportan y el proceso sigue (RNF-10).
- **El modo desarrollo** no debe llegar al puesto. Lo cubre la prueba del ejecutable de entrega.
