# Inventario de formatos y documentos del puesto

- **Versión:** 1.0 (2026-12-17). Reemplaza la cifra de «unos 37 formatos» de la línea base.
- **Origen:** entrega de noviembre de 2026, plantillas recibidas el 2026-12-01 (`FORMATOS/`) y `REGLAS_PS_NARINO.md` v4.
- **Alcance:** la aplicación genera **completos** todos los documentos marcados «Sí». Completos quiere decir: plantilla oficial llena, verificada celda por celda, con la hoja de apoyo, las marcas de color y la lista de pendientes. No basta con un borrador.
- **Total:** 42 documentos. Hay 2 semanales, 35 mensuales y 4 trimestrales. A eso se suma 1 consolidado estadístico con corte trimestral, semestral y anual.
- **Plantillas (2026-12-18):** 35 archivos recibidos, 33 plantillas de entrega entre ellos y 34 en el catálogo con la del BAI por evento. La prueba de fidelidad usa 36 archivos. El detalle está en `requerimientos.md`, sección 6.

Tipos de salida: **X** plantilla Excel oficial · **T** archivo plano para plataforma · **W** documento Word · **I** informe o libro propio de la aplicación.

## Semanales (2)

| # | Documento | Tipo | En la app | Nota |
| --- | --- | --- | --- | --- |
| 1 | SIGIRES gestantes: estructura de gestantes + TXT por EPS | X + T | Sí | Nueva EPS y Sanitas. Reglas de la sección 4 de las reglas v4 |
| 2 | Planilla de notificación SIVIGILA (correo de la UPGD a la UNM) | X | Parcial | La notificación es manual en SIVIGILA. La app llena la planilla y prepara el correo, pero no lo envía |

## Mensuales (35)

### Formatos (28)

| # | Documento | Plantilla | Tipo | En la app | Nota |
| --- | --- | --- | --- | --- | --- |
| 3 | 202 VINCULADO (consolidado + Nueva EPS + otras EPS subsidiado y contributivo) | 202 VINCULADO.xlsx | X | Sí | Todos los atendidos en medicina, una fila por persona |
| 4 | Inscripción v1 (consolidado + 3 grupos de EPS) | plantilla_inscripcionv1.xlsx | X | Sí | |
| 5 | Seguimiento v2 (consolidado + 3 grupos de EPS) | plantilla_seguimientov2.xlsx | X | Sí | n5/n6 de la agenda |
| 6 | Asesoría pre prueba VIH | ASESORIA PRE PRUEBA VIH.xlsx | X | Sí | |
| 7 | Informe auditiva y visual | INFORME MENSUAL AUDITIVA Y VISUAL IPS.xlsx | X | Sí | |
| 8 | BAI general | BAI__2026_PS_NARIÑO.xlsx | X | Sí | Total de RIPS procesados = registros AC del mes |
| 9 | BAI fiebre amarilla | Formato BAI fiebre amarilla_Mod_ 26.xlsx | X | Sí | `Formato_BAI_fiebre_amarilla_2026.xlsx` es un duplicado y no se usa |
| 10 | Cánceres | CANCERES NARIÑO.xlsx | X | Sí | |
| 11 | Seguimiento ETMI plus | SEGUIMIENTO_ETMIPLUS.xlsx | X | Sí | |
| 12 | Gestantes HTA-diabetes | OK INFORME MENSUAL GESTANTES HTA-DIABETES IPS.xlsx | X | Sí | |
| 13 | Seguimiento de gestantes menores de 15 años | FSEGUIMIENTO GESTANTES - 15.xls | X | Sí | |
| 14 | Indicadores Res. 3280 | INDICADORES_RESOLUCION_3280.xlsx | X | Sí | Formato acumulado: la columna del mes se ubica por su encabezado (error 22) |
| 15 | Kárdex adulto mayor | KARDEX_DE_ADULTO_MAYOR.xlsx | X | Sí | Municipio NARIÑO y sin vínculos |
| 16 | Kárdex joven | KARDEX_JOVEN_2026.xlsx | X | Sí | |
| 17 | Kárdex PNF | KARDEX_DE_PNF_2026.xlsx | X | Sí | Solo consultas de planificación familiar |
| 18 | Kárdex tamizaje | KARDEX_TAMIZAJE.xlsx | X | Sí | |
| 19 | Notificados ITS | NOTIFICADOS ITS NARIÑO.xls | X | Sí | |
| 20 | Observatorio VIH | OBSERVATORIO_VIH_NARIÑO.xls | X | Sí | Hojas protegidas con las celdas de datos desbloqueadas. Se usa la original tal como está (decidido 2026-12-17) |
| 21 | Pacientes nuevos crónicos | PACIENTES_NUEVOS-CRONICOS.xls | X | Sí | |
| 22 | Reporte RCV municipios (formato mensual individual) | FORMATO MENSUAL INDIV- REPORTE MUNICIPIOS.xlsx | X | Sí | |
| 23 | Registro diario CYD | REGISTRO DIARIO CYD.xlsx | X | Sí | |
| 24 | Reporte de ITS | REPORTE_DE__ITS.xls | X | Sí | |
| 25 | Sala ERA (Anexo 1.2 GIPF18) | Anexo1.2 GIPF18 0Formato registro indV sala ERA.xlsx | X | Sí | Periodicidad por confirmar |
| 26 | SIVISALA notificación mensual | SIVISALA_NOTIFICACION_MENSUAL.xlsx | X | Sí | |
| 27 | Demanda inducida de crónicos e inasistentes | demanda inducida cronicos e inasistentes de cronicos 2026.xlsx | X | Sí | |
| 28 | SISVAN carga masiva | Plantilla_Carga_Masiva_Sisvan_Cundinamarca_2026.xlsx | X | Sí | Todas las EPS; las medidas que no están no se estiman |
| 29 | Indicador VIH-sífilis gestacional | INDICADOR VIH-SIFILIS GESTACIONAL 2026.xls | X | Sí | No se llena mientras no haya resultados de laboratorio. Periodicidad por confirmar |
| 30 | PAI FA | PAI FA.xlsx | X | Sí | La fuente es el registro de vacunación. Periodicidad por confirmar |

### Archivo plano (1)

| # | Documento | Tipo | En la app | Nota |
| --- | --- | --- | --- | --- |
| 31 | TXT del 202 para Fénix, por EPS (carpeta 5_PLANOS) | T | Sí | Se genera desde el 202 VINCULADO diligenciado y se valida contra las reglas de coherencia antes de entregar. Va con el libro de ajustes y pendientes |

### Informes, gerenciales y planes (6)

| # | Documento | Tipo | En la app | Nota |
| --- | --- | --- | --- | --- |
| 32 | Productividad de médicos | X (.ods) | Sí | Se mantiene el .ods: la app lo llena con Excel y lo verifica celda por celda (A16, decidido 2026-12-17) |
| 33 | Comparativo RIPS vs historias vs productividad | I | Sí | |
| 34 | Informe del mes de calidad del dato | I | Sí | Incluye lista de chequeo C01-C18, base de historias, cursos de vida, estado de formatos y pendientes |
| 35 | Memorandos y cartas por rol + cuadro de errores por rol | W + I | Sí | |
| 36 | Plan de mejora PAI + libro de apoyo (censo) + Anexo 3 revisado | W + X | Sí | Metas desde el censo; sin vacunación en casa |
| 37 | Plan de mitigación de riesgos | W | Sí | |

## Trimestrales (4)

| # | Documento | Tipo | En la app | Nota |
| --- | --- | --- | --- | --- |
| 38 | TB trimestral Cundinamarca | X | Sí | Un bloque por mes que se va llenando. No se edita con LibreOffice (error 23) |
| 39 | Matriz P y D de víctimas (Circular 138) | X | Sí | Fuente nueva: la base de víctimas. Cruce por documento y por nombre |
| 40 | BAI por evento (por ejemplo leishmaniasis) + documento de soporte | X + W | Sí, con revisión | La app arma la búsqueda y el soporte. Una persona confirma las casillas de tamizaje que solo se ven en la imagen del PDF |
| 41 | Informe gerencial + memorandos del trimestre | W | Sí | |

## Consolidado estadístico (1)

| # | Documento | Tipo | En la app | Nota |
| --- | --- | --- | --- | --- |
| 42 | Estadística acumulada del puesto (medicina general, RIPS y formatos) con informe de análisis | I + W | Sí, a pedido | Cortes trimestral, semestral y anual. Solo cuando el usuario la pida |

## Insumos que no se entregan

| Archivo | Uso |
| --- | --- |
| FO-SW-0003_PREVALIDADOR.xlsb | Solo para validar el 202 (listas y comodines) |
| Registro de odontología COP 202 | Fuente para el campo 102 (COP). Se audita, no se modifica |
| Formato_BAI_fiebre_amarilla_2026.xlsx | Duplicado con datos de octubre. No se usa |
| SistemaDeCargaDeFenix_NNNNN.xlsx | Log del cargue en Fénix. La app lo lee para corregir y aprender reglas |

## Periodicidades por confirmar con la Secretaría o la EPS

- Indicador VIH-sífilis, PAI FA y Sala ERA: hoy se tratan como mensuales porque llegan con el paquete del mes.
- 202: se entrega cada mes, pero falta confirmar si la norma pide otra periodicidad.

## Observatorio VIH: cómo diligenciarlo (decidido 2026-12-17)

**Hallazgo del 2026-12-17.** Las 5 hojas están protegidas, pero la entidad dejó desbloqueadas las celdas de diligenciamiento:

| Hoja | Celdas desbloqueadas |
| --- | --- |
| IDENTIFICACIÓN | 6 campos (municipio, puesto, responsable, cargo, correo, teléfono), ya diligenciados |
| POBLACIÓN GENERAL | 4.032 |
| GESTANTES | 1.476 |
| CASOS NUEVOS VIHSIDA | 360 |
| INSTRUCCIONES | 0 (no se diligencia) |

La aplicación ya escribe en la plantilla **original y protegida**. La prueba con la plantilla real da 0 diferencias celda por celda. El caso de «hoja protegida sin celdas desbloqueadas» de la etapa 0 era un error de la prueba: solo revisaba la primera hoja, y en esa hoja todos los campos desbloqueados ya tenían datos.

**Opciones evaluadas:**

| Opción | Qué es | A favor | En contra |
| --- | --- | --- | --- |
| 1. Llenado manual con plantilla alterna | La app entrega un libro con los mismos datos y la celda destino de cada uno (por ejemplo `GESTANTES!D7`). Una persona los transcribe a la original y la app compara después las dos | La original nunca la toca un programa | Doble trabajo y riesgo de error de transcripción |
| 2. Desproteger y reproteger | Se quita la protección, se escribe y se vuelve a proteger con la **contraseña de la entidad** y las mismas opciones | Permite escribir también en celdas bloqueadas | Exige que la entidad entregue su contraseña. Con otra contraseña, o sin ella, la protección queda distinta a la oficial. La copia `OBSERVATORIO_VIH_NARINO_SIN_PROTECCION.xls` no se usa para entregar |
| 3. Pedir a la entidad una versión desbloqueada | La entidad envía la plantilla con las celdas de diligenciamiento desbloqueadas | Solución definitiva y oficial | Depende de la entidad |

**Recomendación:** escribir directamente en la plantilla original protegida, como ya lo permite la entidad. En la práctica eso equivale a la opción 3, porque la versión vigente ya trae las celdas desbloqueadas. La opción 1 queda de respaldo si alguna celda que se deba llenar resulta bloqueada. La opción 2 solo procede con la contraseña entregada por la entidad.

**Decisión del administrador (2026-12-17):** usar la plantilla original tal como está. La app escribe solo en las celdas desbloqueadas, no quita la protección y no usa `OBSERVATORIO_VIH_NARINO_SIN_PROTECCION.xls`.
