# Hallazgos sobre la entrega de octubre de 2026

Resultado de comparar lo que leen los lectores de la fase 1 (RIPS, historias y base del mes) con lo que se entregó en octubre: la base de historias y el comparativo RIPS vs historias vs productividad. Solo hay conteos; los casos con nombre se revisan en el equipo del puesto.

## Diferencias de formato (eran del lector y se corrigieron)

La primera comparación dio 133 diferencias. Todas eran del lector y se llevaron a 0:

| Causa | Corrección |
| --- | --- |
| Fecha de nacimiento con día de un dígito (`6/06/2006`) | Fechas de 1 o 2 dígitos |
| Código CIE-10 partido en dos líneas en cualquier punto (`M5` + `4.5`, `G40` + `.0`, `K29.` + `1`) | Se une el pedazo de la línea siguiente |
| Plantilla del programa de crónicos: tensión en `Tensiones: ... Sentado: 145/90`, peso en `Peso: 66 Kg.` | Se lee esa plantilla |
| Plantilla pediátrica y de adulto: `Peso Kg:`, `Talla metros: ,82`, `Tensión Sistolica: 135,0000` | Se leen esas etiquetas |
| La fecha de la atención es la «Fecha de Registro» del folio, no la «Fecha de Ingreso» (el ingreso se puede abrir meses antes) | Se usa la fecha de registro. Con eso octubre tiene 146 historias, igual que la entrega |

## Diferencias reales (la entrega tenía otro dato)

Quedan 4 diferencias en las 146 historias comparadas. En todas, la app es más estricta que la entrega:

| Casos | Qué pasó | Qué hace la app |
| --- | --- | --- |
| 2 | El médico escribió `Sentado: 170 Ambos Brazos: 100`. La entrega puso 170/100 | Toma la sistólica (170) y deja la diastólica vacía, para pedirla como pendiente. No supone |
| 1 | La talla estaba vacía o errada en la entrega y el PDF tiene una talla válida | Usa la del PDF |
| 1 | La entrega tiene una talla imposible (menos de 30 cm) y el PDF no trae talla | La deja vacía |

## Filas de la entrega sin historia en la carpeta de prueba

Eran 2 y se investigaron:
- **Una era un error del lector:** la atención fue el 2 de octubre, pero el ingreso se había abierto en agosto. Corregido con la fecha de registro.
- **La otra es una historia que falta:** una atención del 8 de octubre (folio 2) de un paciente que tiene otra atención el 28 (folio 3). Las dos carpetas de historias de octubre solo tienen el PDF del folio 3; la entrega tomó la del día 8 de otra fuente. En la app queda como «consulta facturada sin historia». Hay que pedir ese PDF.

## Hallazgos para facturación

- **16 consultas de odontología facturadas con el código de urgencias 890701.** Sus diagnósticos son todos dentales (K00 a K14). Se separan de medicina; con eso quedan las 161 consultas de medicina del comparativo y 37 urgencias de medicina.
- **2 consultas de otro mes** (septiembre) facturadas en los RIPS de octubre.
- **2 casos de fecha distinta:** mismo paciente con RIPS e historia de fechas diferentes. La app no los cruza y los reporta. El comparativo había señalado uno.

## Texto clínico libre

La historia que guarda la app no lleva motivo de consulta, enfermedad actual, examen físico, análisis ni medicamentos (prueba `test_no_guarda_texto_clinico_libre`). Sí guarda los resultados de apoyo diagnóstico con su fecha, porque los formatos piden laboratorios, y la descripción de cada diagnóstico.

## Decisiones pendientes de confirmar

| Tema | Cómo quedó | Quién confirma |
| --- | --- | --- |
| Tensión escrita como `Sentado: 170 Ambos Brazos: 100` | Diastólica vacía y pendiente. Si es costumbre del puesto escribir así la diastólica, se agrega la regla de tomarla de «Ambos Brazos» | Responsable de formatos del puesto |
| Agrupación por EPS | Nueva EPS = EPS037, EPS041, EPSS37 y EPSS41. Las demás: contributivo si el tipo de usuario es 1; subsidiado en cualquier otro caso, incluido EAS048 | ESE o facturación |
