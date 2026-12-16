# Fallos de la comparación celda por celda — diagnóstico (etapa 0.1)

- **Estado:** en diagnóstico. **La etapa 0.1 no se cierra con fallos abiertos.**
- **Corrida analizada:** suite completa del 2026-12-16, 15:00–15:30, commit `ec4a5ec`. Registro: `registros/pruebas_automaticas.txt`.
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
  - **.xls/.xlsb:** se lee con Excel. Si la hoja no deja leer las fórmulas, se baja fila por fila y celda por celda. Las celdas cuya fórmula está oculta quedan anotadas como «fórmula oculta» y su fórmula no se compara.
- **Por qué es aceptable lo que no se compara en binarios:** esas celdas están bloqueadas en una hoja protegida. `llenar_plantilla` nunca escribe en celdas bloqueadas, y Excel impide modificarlas, así que no pueden cambiar.
- **Pendiente:** contar cuántas celdas «fórmula oculta» quedan sin comparar en PREVALIDADOR.xlsb y dejarlo en el informe.

## Sobre «desproteger y reproteger» en el generador

**Decisión del administrador antes de la etapa 2.** La regla vigente (etapa 0) es **no desproteger nunca** una plantilla oficial y escribir solo en las celdas que la plantilla deja desbloqueadas. Desproteger y volver a proteger exige la contraseña de cada plantilla y cambia la protección que puso la entidad.

Opciones:
- **(a) Mantener la regla:** solo celdas desbloqueadas. Si una plantilla necesita escribir en celdas bloqueadas, se pide a la entidad una versión desbloqueada.
- **(b) Desproteger y reproteger con la contraseña:** solo para plantillas cuya contraseña entregue la entidad. Se reprotege con la misma contraseña y las mismas opciones, y se verifica después con el inventario (propiedad «protegida»).

Hasta que se decida, el generador sigue la opción (a).

## 4. Corrida de verificación

- **Corrida:** solo las 13 plantillas que fallaron, más las pruebas del libro de ejemplo y la prueba de varios procesos.
- **Resultado:** se anota aquí al terminar.
- **Después:** suite completa de las 38 plantillas para el registro oficial de la etapa 0.1.
