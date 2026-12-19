# Decisiones de la fase 1

## Pendientes de aprobación del usuario

La app funciona con la opción indicada mientras no se apruebe otra.

| # | Tema | Qué hace hoy la app | Pregunta |
| --- | --- | --- | --- |
| D-01 | Campo 52 (valoración integral) | Siempre 1800-01-01 | Lo entregado en octubre puso la fecha de la consulta en 12 personas de todas las edades, sin un patrón visible (finalidad, código o edad). ¿Qué consultas cuentan como valoración integral? |
| D-02 | Riesgo cardiovascular y metabólico (114, 117) | 21 desde los 18 años | Lo entregado puso 4 o 6 a 29 hipertensos o diabéticos; el dato no está en la historia. ¿Se pregunta al médico (un pendiente por cada paciente con HTA o DM) o se deja 21? |
| D-03 | Historias sin consulta en los RIPS | No entran al 202; quedan como hallazgo | Lo entregado en octubre incluyó a las 3. ¿Se incluyen con los datos de la historia o se espera a que Facturación las cargue? |
| D-04 | Gestación con Z32.0 o Z34 | Z34 y Z32.1 → gestante (1); Z32.0 (embarazo no confirmado) → no | Lo entregado tenía el caso inverso en 2 mujeres. ¿Quién confirma la gestación cuando hay duda? |
| D-05 | Salud bucal (76, 102) | Sin el registro de odontología con COP va 1800-01-01 / 21 | ¿De qué archivo sale el COP (registro del odontólogo)? Con él la app llena la fecha y el COP reales. |

## Tomadas con criterio (no necesitan aprobación salvo objeción)

| # | Decisión | Respaldo |
| --- | --- | --- |
| C-01 | Cuando lo entregado y una regla de Fénix posterior no coinciden, manda la regla | Logs de Fénix 18829 a 18832 |
| C-02 | Peso y talla con IMC menor de 10 se toman como relleno, no como medida | Historias de octubre con «Peso 1,00 Kg, Talla 1,00 m» |
| C-03 | No entra al 202 la persona cuya única consulta es de otro mes | Ya se reportó en su mes |
| C-04 | Las consultas facturadas sin historia sí entran; la falta de fecha de nacimiento bloquea la fila hasta que se responda | Requerimientos: lo que falta se pregunta, no se inventa |
| C-05 | Laboratorios: se reporta el último resultado con fecha que trae la historia, aunque sea de meses anteriores | Lo entregado reportó fechas de toma de otros meses |
