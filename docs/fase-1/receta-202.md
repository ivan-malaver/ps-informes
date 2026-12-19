# Receta del 202: de dónde sale cada campo

Archivo: `recetas/202.yaml`. Campos numerados como el anexo técnico de la Res. 202 de 2021 (0 a 118). Fuentes usadas para reconstruirla: el 202 de octubre entregado (145 filas), `reglas/listas_prevalidador.yaml` (prevalidador FO-SW-0003 v0.18) y las reglas de Fénix de los radicados 18829 a 18832 (`reglas/202.yaml`). Cuando lo entregado y una regla de Fénix posterior no coinciden, manda la regla.

Comodines: **0 / 1845-01-01** = no aplica; **21 / 998 / 999 / 1800-01-01** = aplica, pero no hay dato. Siempre van en pareja: fecha sin dato con resultado sin dato.

## Fijos

| Campos | Valor | Por qué |
| --- | --- | --- |
| 0 | 2 | Tipo de registro (anexo) |
| 2 | 254830299025 | Código de habilitación del puesto |
| 11, 12, 34 | 6, 9999, 170 | Sin pertenencia étnica, sin ocupación, Colombia: igual en las 145 filas entregadas |
| 13 | 13 | Nivel educativo sin dato; 4 filas entregadas traían otro valor que no está en las fuentes |
| 15, 17, 26, 39, 41, 47, 74, 94, 101, 115, 116 | 0 | Siempre 0 en lo entregado (el anexo pide 0) |
| 18, 20, 21, 25, 79 | 21 | Siempre 21 en lo entregado |
| 49, 50, 68, 91, 93, 99, 100, 108, 112 | 1845-01-01 | No aplica en el puesto (parto, colposcopia, biopsias, psicología, baciloscopia) |
| 78 | 1800-01-01 | Antígeno de hepatitis B sin dato, igual en lo entregado |
| 113 | 4 | Baciloscopia no aplica cuando el campo 18 es 21 |
| 23 | 0 | Ácido fólico preconcepcional: un caso entregado tenía 21 sin fuente |
| 52 | 1800-01-01 | Valoración integral: **pendiente de aprobación** (ver `decisiones-pendientes.md`) |

## Datos de la persona

| Campo | Fuente | Si falta |
| --- | --- | --- |
| 1 | Consecutivo de la fila | — |
| 3 | Tipo de documento (RIPS AC) | Pendiente **bloqueante** a Facturación |
| 4, 5, 7 | Documento, primer apellido y nombre (RIPS) | — |
| 6, 8 | Segundo apellido y nombre (RIPS) | `NONE` |
| 9 | Fecha de nacimiento (historia) | Pendiente **bloqueante**: sin ella no se sabe qué aplica |
| 10 | Sexo (RIPS US) | Pendiente **bloqueante** |

## Grupos por edad, sexo o gestación

La edad es a la fecha de corte (la del nombre del archivo). Si la fuente trae el dato, se usa aunque el grupo no aplique por edad.

| Grupo | Campos | Aplica | Fuente del dato | Pendiente |
| --- | --- | --- | --- | --- |
| Peso | 29, 30 | Todos | Historia (fecha de la atención). Se descarta si el IMC es menor de 10 (valores de relleno «1 Kg, 1,00 m») | Sí, al médico |
| Talla | 31, 32 | Todos | Historia, en cm enteros | Sí, al médico |
| Gestación | 14 | Mujeres de 10 a 59 años | Diagnóstico CIE-10 O, Z33, Z34, Z35 o Z32.1 → 1 | No |
| Control prenatal | 58 | Gestantes | Fecha de la última consulta | No |
| Seguimiento de la gestante | 33, 35, 51, 56, 59-61, 80-83 | Gestantes | — | No |
| Hemoglobina | 103, 104 | Gestantes | Resultados de la historia | No |
| Glicemia, LDL, HDL, triglicéridos, creatinina | 105/57, 72/92, 111/95, 118/98, 106/107 | 18 años o más | Resultados de la historia (texto «glucosa 96», «hdl 50») | No |
| Riesgo cardiovascular y metabólico | 114, 117 | 18 años o más | — (ver decisiones pendientes) | No |
| Salud bucal | 76, 102 | 6 meses o más | Registro de odontología (fecha y COP de 12 dígitos) | No |
| Tabaco | 19 | 12 años o más (99); menores, 98 | — | No |
| Mini-mental | 16 | 60 años o más | — | No |
| Agudeza visual | 27, 28, 62 | 3 años o más | — | No |
| Tamizaje VALE | 40, 63 | 0 a 12 años | — | No |
| Escala de desarrollo | 43-46 | 0 a 7 años (regla de Fénix) | — | No |
| Tamizajes neonatales | 37/69, 38/75, 48/65 | Menores de 12 meses | — | No |
| TSH neonatal | 84, 85 | 0 y 1 día (regla de Fénix) | — | No |
| Fortificación casera | 70 | 6 a 23 meses | — | No |
| Vitamina A y hierro | 71, 77 | 24 a 59 meses | — | No |
| Anticoncepción | 53, 54, 55 | 10 a 59 años | — | No |
| Hepatitis C | 42, 110 | 50 años o más | — | No |
| Cáncer de colon | 24, 36, 66, 67 | 50 a 75 años | — | No |
| Próstata | 22, 64, 73, 109 | Hombres de 50 a 75 años | — | No |
| Cuello uterino | 86-90 | Mujeres de 25 a 65 años; sin dato 21, 1800, 21, 0, 0 (regla de Fénix) | — | No |
| Mamografía | 96, 97 | Mujeres de 50 a 69 años | — | No |

Los límites de edad salen de lo entregado. Donde lo entregado no tenía personas en el borde (por ejemplo, entre 3 y 5 años para agudeza visual, o entre 18 y 19 para laboratorios), se tomó el límite del anexo técnico o el que deja todas las filas entregadas del mismo lado.

## Qué no entra al 202 del mes

- Personas cuya única consulta es de otro mes (facturada ahora, ya reportada en su mes).
- Historias sin consulta en los RIPS: no tienen tipo de documento ni datos de facturación; quedan como hallazgo de la base (ver decisiones pendientes).

## Comparación con octubre

`docs/fase-1/registros/202_octubre.txt` (la escribe `pruebas/test_f202.py::test_octubre_real`). Ninguna diferencia es un error de la app. Las causas son reglas de Fénix posteriores a octubre (COP, cuello uterino, laboratorios con fecha de orden, TSH, hemoglobina), errores de lo entregado (resultados de la historia no reportados), datos que lo entregado llenó sin fuente, faltas de fecha de nacimiento y desacuerdos de sexo o gestación entre fuentes.
