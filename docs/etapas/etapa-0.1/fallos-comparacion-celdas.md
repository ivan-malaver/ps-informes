# Fallos de la comparación celda por celda — diagnóstico (etapa 0.1)

- **Estado:** **resuelto** (2026-12-17). Suite completa: 98 OK y 0 fallos (sección 5). Corrida del 2026-12-17 tras agregar el .ods: 36 de 36 plantillas y 64 de 64 pruebas del núcleo. OBSERVATORIO_VIH se diligencia en la plantilla original tal como está (decisión del 2026-12-17).
- **Corrida analizada:** suite completa del 2026-12-16, 15:00–15:30, commit `b7e4f92`. Registro: `registros/pruebas_automaticas.txt`.
- **Resultado:** 79 OK, 13 fallos y 1 caso para decisión (OBSERVATORIO_VIH.xls, hoja protegida sin celdas desbloqueadas). Los 13 fallos son de plantillas reales.

## Fallos por tipo

| Tipo | Plantillas | Dónde falla |
| --- | --- | --- |
| A. Diferencia de formato en la celda escrita | 9 de los fallos (Anexo1.2 ERA, ASESORIA PRE PRUEBA VIH, demanda inducida, KARDEX_DE_PNF, KARDEX_JOVEN, KARDEX_TAMIZAJE, NARI_O_ESTRUCTURA_GESTANTES, Plantilla_Carga_Masiva_Sisvan, SEGUIMIENTO_ETMIPLUS) | `comparar_celdas`, comparación de estilos por XML |
| B. Error 0x800A03EC al leer el contenido | 4 (KARDEX_DE_ADULTO_MAYOR, FO-SW-0003_PREVALIDADOR.xlsb, Sistemas informacion TRIMESTRAL TB, CUNDINAMARCA REGISTRO DIARIO .xlsm) | `_contenido`: `UsedRange.Formula` |

La asignación exacta de cada plantilla a A o B se confirma con la corrida de verificación (sección 4). En el registro largo, algunos bloques de error quedaron agrupados.

## A. Diferencia de formato: falso positivo de la comparación (comprobado en el código)

- **Qué reporta:** siempre la celda de prueba (A42, A51, A33, A15, A25, A21, A826, A27, A44), que la prueba escribe 2 filas debajo de lo usado. Ninguna celda que la plantilla ya tenía aparece con diferencia.
- **Causa:** en el XML de un .xlsx, una celda vacía no existe como elemento `<c>`. Su formato efectivo lo hereda Excel:
  1. de la fila, si la fila tiene formato propio (`<row s=".." customFormat="1">`);
  2. si no, de la columna (`<col min max style="..">`);
  3. si no, del formato por defecto del libro (estilo 0).
- **Error de la comparación:** en la plantilla, la celda vacía se comparaba siempre contra el estilo 0. En el archivo generado, Excel crea la celda con el estilo heredado de su fila o columna, que es el **mismo formato efectivo** que ya tenía. La comparación veía «estilo 0 contra estilo de la columna» y lo marcaba como diferencia.
- **Conclusión:** falso positivo de la comparación, no defecto del generador. Excel no cambió el formato efectivo de la celda.
- **Corrección aplicada:** `_estilo_heredado()` resuelve el formato de una celda ausente igual que Excel (fila → columna → libro).
- **Pendiente de confirmar** con la corrida de la sección 4: las 9 plantillas deben quedar con 0 diferencias. Si alguna sigue con diferencia de formato, se trata como **defecto real** y se documenta celda por celda.

## B. Error 0x800A03EC: hojas protegidas con fórmulas ocultas (comprobado en Excel)

- **Comprobado en KARDEX_DE_ADULTO_MAYOR.xlsx, hoja «Indicadores» (A1:S1115):** `ProtectContents = True`, `A1.FormulaHidden = True`. Excel no deja leer `.Formula` ni de una sola celda: falla con 0x800A03EC aunque A1 sea un texto.
- **Causa:** la comparación leía `UsedRange.Formula` sin tener en cuenta la protección.
- **Corrección aplicada:**
  - **.xlsx/.xlsm:** el contenido (fórmulas, textos y números) se lee del XML del archivo, donde las fórmulas ocultas sí están. Se comparan todas las celdas, también las de hojas protegidas. Ya no se usa `UsedRange.Formula`.
  - **.xls/.xlsb:** Excel guarda una copia .xlsm temporal y el contenido se lee de su XML, igual que en .xlsx. Se comparan todas las celdas; ninguna queda sin comparar.
- **Dos intentos descartados** (commits `086ec2d` y siguiente):
  1. Bajar a fila y celda por COM cuando Excel no deja leer la fórmula: con PREVALIDADOR.xlsb pasó de 30 min sin terminar.
  2. Partir en bloques: la hoja «Res4505» de PREVALIDADOR (A1:EH100010, 13,8 millones de celdas, protegida) intercala celdas con fórmula oculta y visibles en las 138 columnas. Ningún bloque es uniforme y la prueba pasó de 80 min sin terminar.
- **Con la copia .xlsm:** PREVALIDADOR pasa en 2 min 35 s.

## Sobre «desproteger y reproteger» en el generador

**Decisión del administrador antes de la etapa 2.** La regla vigente (etapa 0) es **no desproteger nunca** una plantilla oficial y escribir solo en las celdas que la plantilla deja desbloqueadas. Desproteger y volver a proteger exige la contraseña de cada plantilla y cambia la protección que puso la entidad.

Opciones:
- **(a) Mantener la regla:** solo celdas desbloqueadas. Si una plantilla necesita escribir en celdas bloqueadas, se pide a la entidad una versión desbloqueada.
- **(b) Desproteger y reproteger con la contraseña:** solo para plantillas cuya contraseña entregue la entidad. Se reprotege con la misma contraseña y las mismas opciones, y se verifica después con el inventario (propiedad «protegida»).

Hasta que se decida, el generador sigue la opción (a).

**Actualización 2026-12-17:** OBSERVATORIO_VIH no es un caso de celdas bloqueadas. Sus hojas de datos tienen las celdas de diligenciamiento desbloqueadas, y el xfail era un error de la prueba, ya corregido: la plantilla pasa con 0 diferencias. Las tres opciones para esta plantilla, con su recomendación, están en `docs/requerimientos/inventario-formatos.md`. Decisión del 2026-12-17: plantilla original tal como está.

## 4. Corrida de verificación

- **Corrida:** solo las 13 plantillas que fallaron, más las pruebas del libro de ejemplo y la prueba de varios procesos.
- **Resultado** (2026-12-16, commit `15a870a`, 11 min 6 s; registro `registros/verificacion_13_plantillas.txt`):
  - **13 de 13 con 0 diferencias.** Tipo A: Anexo1.2 ERA, ASESORIA PRE PRUEBA VIH, demanda inducida, KARDEX_DE_PNF, KARDEX_JOVEN, KARDEX_TAMIZAJE, NARI_O_ESTRUCTURA_GESTANTES, Plantilla_Carga_Masiva_Sisvan, SEGUIMIENTO_ETMIPLUS. Tipo B: KARDEX_DE_ADULTO_MAYOR, FO-SW-0003_PREVALIDADOR.xlsb, Sistemas informacion TRIMESTRAL TB, CUNDINAMARCA REGISTRO DIARIO .xlsm.
  - **0 con diferencias.**
  - El filtro de la corrida también tomó 4 plantillas que ya pasaban (BAI, CANCERES, MATRIZ P Y D, NOTIFICADOS ITS): siguen pasando. OBSERVATORIO_VIH: caso para decisión (xfail).
  - Libro de ejemplo y regla «un Excel a la vez» (5 pruebas, incluida la de 3 procesos): todas pasan.
- **Después:** suite completa de las 35 plantillas para el registro oficial de la etapa 0.1.

## 5. Suite completa (registro oficial de la etapa 0.1)

- **Primera corrida** (2026-12-17, sobre `77a9d28`): 96 OK, 1 fallo y 1 xfail.
  - El fallo fue `Formato_BAI_fiebre_amarilla_2026.xlsx`, en `Consolidado!J15`. El texto de la fórmula `(H15/G15)*100` era igual antes y después; solo cambió el grupo de fórmula compartida (`J14:J22` pasó a `J15:J22`).
  - Causa: Excel reagrupa las fórmulas compartidas al guardar, y la lectura del XML comparaba el grupo en vez del texto efectivo de cada celda. Falso positivo, la tercera causa después de los tipos A y B.
  - Corrección: `_contenido_xml` expande cada fórmula compartida al texto de su celda (`Translator` de openpyxl). La prueba `test_formula_compartida_reagrupada_por_excel_no_es_diferencia` falla con el código anterior y pasa con el nuevo. También comprueba que una fórmula cambiada dentro del grupo sí se detecta.
- **Segunda corrida** (2026-12-17, con la corrección): **98 OK, 0 fallos**, 1 xfail, 56 min. Registro: `registros/pruebas_automaticas.txt`.
- **OBSERVATORIO_VIH:** el xfail de esa corrida viene de la prueba anterior, que ya estaba cargada cuando se corrigió. Con la prueba corregida (busca en todas las hojas visibles), la plantilla **pasa**. Registro: `registros/observatorio_y_formula_compartida.txt`.
- **Repositorio publicado** (2026-12-17, https://github.com/ivan-malaver/ps-informes): la versión subida pasa la suite completa. Son 36 de 36 plantillas reales (las 35 más el .ods de productividad), 64 de 64 pruebas del núcleo, cifrado, privacidad y servidor, y 2 de 2 pruebas de las pantallas. Registro: `registros/plantillas_reales_con_ods.txt`.
  - En esa corrida, la prueba de fórmulas ocultas en .xls superó su límite de 60 s porque esperó por Excel mientras corría en paralelo la de plantillas reales. Sola pasó en 16 s. Desde entonces su límite cuenta solo desde que Excel queda disponible: con el candado retenido 75 s por otro proceso, la prueba pasa (104 s en total).
  - **Regla:** las corridas que miden tiempo no se lanzan en paralelo con otras que usen Excel (README, «Uso para desarrollo»).
