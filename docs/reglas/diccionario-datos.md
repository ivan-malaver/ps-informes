# Diccionario de datos (nombres que usan las reglas)

Los datos se nombran `entidad.dato`. Un `[]` indica lista. Las fechas son AAAA-MM-DD. Ninguna regla usa texto clínico libre salvo `historia.texto` para buscar palabras (preconcepcional, postparto), que no se guarda.

| Entidad | Dato | Origen | Nota |
| --- | --- | --- | --- |
| puesto | codigo_habilitacion, nombre, municipio, dane, nit_prestador, municipio_kardex | Perfil del puesto | Nunca en el código |
| persona | tipo_documento, documento | RIPS US / historia | Clave de la persona |
| persona | nombre1, nombre2, apellido1, apellido2, nombre_completo | US; historia | Nombres divididos según US |
| persona | sexo, nacimiento | Historia (prima); US | Diferencias = hallazgo |
| persona | telefono, direccion, vereda | Historia | Solo para contacto |
| persona | entidad, regimen, grupo_eps | US + perfil | CLA-05 |
| persona | nivel_educativo, etnia, pais | Historia; comodín si no hay | SIGIRES, 202 |
| atencion | fecha, cups, servicio, factura, finalidad, causa_externa | RIPS AC | CLA-01 |
| atencion | dx_principal, dx_relacionados[] | AC e historia | C15 compara ambos |
| atencion | edad_anios, edad_dias, curso_vida, programa | Calculados | Edad a la fecha de atención (formatos) o de corte (202) |
| historia | archivo, tipo_historia, fecha_ingreso, fecha_atencion, profesional | PDF | Deduplicar por documento + fecha + tipo |
| historia | tas, tad, peso, talla_cm, imc, cintura, muneca | PDF | 0 o 1 = no tomado |
| historia | perimetro_cefalico, perimetro_braquial, lactancia | PDF | Menores (C18) |
| historia | motivo, enfermedad_actual, plan_manejo, clasificacion_rcv | PDF | Solo presencia (sí/no) para la lista de chequeo |
| historia | diagnosticos[] (cie11, cie10, descripcion, principal) | PDF | Formato CIE-11_CIE-10 |
| historia | examenes_ordenados[], resultados[] | PDF | Código CUPS + nombre; fecha + texto |
| historia | estado_materno, fum, fpp, fecha_parto | PDF + CLA-04 | GESTANTE, PUERPERA, PRECONCEPCIONAL, DUDOSO, NO APLICA |
| laboratorio | cups, analito, fecha_orden, fecha_toma, fecha_resultado, valor, unidad, estado | Historia + AP | estado: vigente, vencido, sin dato, dudoso |
| cita | servicio, profesional, fecha_solicitud (n5), fecha_asignada (n6), primera_vez, cumplida, sin_registro | Agenda | M13 |
| vacuna | biologico, dosis, fecha, lote | Registro diario PAI | M11 |
| base_eps | nombre, fecha_corte, origen, filas[] | Archivo de la EPS | Anexo 5, abandonos, inasistentes, CCU |
| contacto | fecha, canal, resultado, usuario, observacion, motivo | Programa | M12 |
| indicador | codigo, periodo, valor, numerador, denominador, fuente, origen[] | Programa o archivo externo | M10 |
| accion | plan, descripcion, responsable, fecha_limite, estado, evidencia[], indicador | Programa | M14 |
| riesgo | codigo, proceso, probabilidad, impacto, zona, evidencia_mes, tendencia, aprobado_por | Programa | M14 |
| pendiente | documento, dato, formato, fuente_revisada, pregunta, responsable, bloqueante, respuesta, respondido_por | Motor de reglas | M3 |
| ajuste | formato, ubicacion, valor_anterior, valor_nuevo, motivo, usuario, fecha | Programa | Libro de ajustes |
| periodo | anio, mes, fecha_corte, estado, version | Programa | abierto → en validación → aprobado → cerrado |
| documento | tipo, eps, audiencia, cifras[], notas[], tiene_datos_clinicos, publicacion | Programa | M15 |
