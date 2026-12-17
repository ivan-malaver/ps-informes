# Llenado de plantillas con el Excel instalado

## Decisión

Las plantillas oficiales se llenan con **el Excel instalado en el equipo**, manejado desde Python con **xlwings** (automatización COM de Windows). Así quien guarda el archivo es el propio Excel y no se pierden imágenes, listas desplegables, fórmulas, formatos, macros ni hojas. openpyxl solo se usa para leer y revisar archivos .xlsx.

## Qué hace el núcleo

| Función | Archivo | Qué hace |
| --- | --- | --- |
| `excel()` | `nucleo/excel.py` | Abre un Excel invisible, sin diálogos y con las macros **desactivadas a la fuerza**: abrir una plantilla nunca ejecuta su código. Lo cierra en `finally`, aunque haya error. Atiende un trabajo a la vez y reintenta si Windows rechaza el arranque (0x80080005). |
| `llenar_plantilla()` | `nucleo/excel.py` | Copia la plantilla (la original nunca se toca), escribe en la copia, guarda en el mismo formato y **verifica**. Rechaza con un mensaje claro: celdas bloqueadas en hojas protegidas (nunca desprotege) y celdas combinadas que no son la primera del área (Excel descartaría el dato sin avisar). |
| `inventario()` | `nucleo/verificacion/` | Cuenta por hoja: nombre, visibilidad (incluye muy ocultas), protección, imágenes y formas, celdas con lista, celdas con fórmula, formatos condicionales, comentarios, hipervínculos y áreas combinadas. Por libro: hojas de gráfico, nombres definidos, macros y formato de archivo. Las áreas combinadas se leen del XML del archivo en .xlsx/.xlsm (exacto e inmediato) y se le preguntan a Excel dividiendo la hoja en mitades en .xls/.xlsb. La búsqueda de Excel (`Find`) se descartó porque se saltaba áreas en filas ocultas. |
| `comparar()` | `nucleo/verificacion/` | Devuelve las diferencias entre dos inventarios, por hoja y por propiedad. |
| `verificar()` | `nucleo/verificacion/` | Si hay diferencias lanza `ErrorDeIntegridad` y el archivo **no se entrega**. `llenar_plantilla` lo llama siempre, así ningún archivo con pérdidas llega al zip de entrega. |

## Formatos probados (etapa 0, 2026-12-16)

Se probaron las plantillas reales del puesto: 27 .xlsx, 6 .xls, 1 .xlsb y 1 .ods de `FORMATOS`, más el único .xlsm del puesto (36 en total). Resultado detallado en `docs/etapas/etapa-0.md`.

| Formato | Resultado | Observación |
| --- | --- | --- |
| .xlsx | Se conserva todo | Excel ajusta los anchos de columna a su cuadrícula de píxeles al guardar (diferencias de ~0,03 caracteres, menos de un píxel). No es una pérdida. |
| .xls (Excel 97-2003) | Se conserva todo | Se guarda en su mismo formato, sin el diálogo de compatibilidad. |
| .xlsb (binario) | Se conserva todo | Probado con el prevalidador FO-SW-0003. |
| .xlsm (con macros) | Se conserva todo, macros incluidas | Las macros no se ejecutan al abrir. |

## Requisitos del equipo

- Windows 10 u 11 de 64 bits.
- **Microsoft Excel de escritorio instalado y activado** (Microsoft 365, 2019 o posterior). No sirve Excel en la web, Excel de prueba vencido ni LibreOffice.
- Excel no debe estar mostrando un diálogo de activación o de primer uso. Antes de la primera vez, se abre Excel a mano una vez en ese equipo.
- El usuario de Windows que abre el programa es el mismo que tiene Excel activado.

## Limitaciones de manejar Excel desde un programa

1. **Solo en Windows y con Excel instalado.** No funciona en un servidor sin escritorio: Microsoft no da soporte para automatizar Office desde un servidor. Por eso el consolidador de la ESE genera las plantillas oficiales en un equipo con Excel, no en el servidor.
2. **Un trabajo a la vez (regla obligatoria).** Sin la regla falla el 50 % de las aperturas con 2 a 8 Excel simultáneos (prueba de resistencia, etapa 0.1). El núcleo la garantiza con un candado entre hilos y un candado de Windows entre procesos; una prueba impide abrir Excel fuera de `nucleo/excel.py`. Ver `docs/etapas/etapa-0.md`, sección 9.
3. **Es lento comparado con escribir el archivo directamente.** Cada apertura de Excel tarda de 2 a 10 segundos (más en disco USB mecánico). Por eso se escribe por bloques y no celda por celda.
4. **Si la persona tiene Excel abierto** trabajando en otro libro, el programa abre su propia copia invisible y no interfiere. Si cierra Excel a la fuerza mientras el programa trabaja, ese formato falla con error y se repite.
5. **Hojas protegidas:** el programa solo escribe en las celdas que la plantilla deja desbloqueadas. Si una plantilla necesita datos en celdas bloqueadas, el administrador decide en la receta (por ejemplo, pedir la contraseña de la plantilla); nunca se desprotege por cuenta propia.
6. **Mensajes de cierre en pruebas:** al cerrar Excel, Windows emite avisos internos (0x800706BA y 0x800706BE) que xlwings ya maneja. pytest los mostraba como «fatal», por eso `pytest.ini` desactiva ese vigilante.
7. **Versión de Excel:** las pruebas se hicieron con Excel 16 (Microsoft 365). Hay que repetirlas en el equipo del puesto con su versión.
