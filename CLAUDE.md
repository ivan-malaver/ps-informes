# Instrucciones para Claude en este repositorio

Asistente de Informes PS: programa de escritorio sin internet que prepara los informes de los puestos de salud. Piloto: Puesto de Salud Nariño (254830299025). Después se lleva a los demás puestos de la red.

## Antes de escribir código

1. Leer `docs/requerimientos/requerimientos.md` (versión 3.0) y la fase vigente en su sección de fases.
2. **Una sesión = una tarea del plan**, cerrada con pruebas y un commit. Las pruebas largas de Excel se corren una sola vez, al cerrar la tarea.
3. Si un requisito no es claro o contradice una regla del puesto, **preguntar en español** antes de construir. Nunca suponer.

## Reglas que no se negocian

- **Ningún dato supuesto.** Lo que no tiene fuente queda vacío, marcado y como pendiente con su pregunta (`nucleo/pendientes.py`).
- **Un paciente por fila:** cruce por documento + fecha; cada historia se usa una vez.
- **Nada del puesto en el código** (RF-74): ni el código de habilitación, ni municipios, ni EPS, ni nombres de personas, ni metas. Todo sale de `config/puestos/<código>.yaml` o de `reglas/*.yaml`. La prueba P-30 lo comprueba.
- **Las reglas viven en `reglas/*.yaml`**, con la estructura de `docs/reglas/esquema-reglas.md`. Una regla nueva entra como `candidata`, con su prueba, y pasa a `vigente` cuando el administrador la aprueba. No escribir reglas de negocio con `if` en el código si se pueden expresar como regla.
- **Excel:** todo acceso pasa por `nucleo/excel.py` (un Excel a la vez, macros desactivadas, verificación celda por celda). openpyxl solo lee. Nunca LibreOffice para escribir plantillas oficiales.
- **Archivos planos:** Windows-1252 sin BOM, separador `|`, CRLF. Un carácter que no existe en Windows-1252 es un error, nunca se reemplaza por `?`.
- **Fechas AAAA-MM-DD** en todo.
- **Privacidad:** nunca datos reales de pacientes en el repositorio, en las pruebas ni en `registro.log`. Las pruebas con meses reales leen la carpeta de `PS_PUESTO`. Los mensajes de error registran rutas, hojas y celdas, nunca valores de pacientes.
- **Español en todo:** interfaz, mensajes, nombres de funciones y variables, comentarios y commits. Lenguaje de enfermería en las pantallas.
- **Sencillez:** un botón principal por pantalla, máximo 3 clics a cualquier tarea frecuente, mensajes que dicen qué pasó y qué hacer (sección 6 de los requerimientos).
- **Licencias:** solo librerías que permitan vender el producto. Nada AGPL (PyMuPDF descartado).

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `nucleo/` | Lógica en Python puro, sin Django: lectores (`rips.py`, `historias.py`), `base_mes.py`, `reglas/`, `planos.py`, `logs.py`, `excel.py`, `verificacion/`, `cifrado.py`, `privacidad.py` |
| `reglas/` | Reglas YAML, indicadores y metas (contenido, no código) |
| `config/puestos/` | Perfiles de ejemplo; el real vive en la carpeta de datos del equipo |
| `apps/puesto/servidor/` | Django + DRF, base SQLCipher |
| `apps/puesto/pantallas/` | Angular |
| `apps/central/` | Consolidador de la ESE (fase 6) |
| `pruebas/` | pytest; `test_catalogo_reglas.py` valida todo el catálogo |
| `docs/` | Requerimientos, arquitectura, esquema de reglas, diccionario de datos, etapas |

## Ajustes pendientes del código actual

Ver la sección «Ajustes obligatorios al código actual» de los requerimientos (AJ-01 a AJ-10). Cada ajuste se hace con su prueba en la fase indicada.

## Cómo cerrar una tarea

1. Pruebas nuevas y existentes en verde (`.\.venv\Scripts\pytest`).
2. Si tocó plantillas: prueba de fidelidad con las plantillas reales.
3. Actualizar el documento de la etapa con lo hecho, las pruebas, los resultados y lo pendiente.
4. Commit en español que diga qué se hizo y por qué.
