# Asistente de Informes PS

Plataforma que genera y consolida los informes de los puestos de salud a partir de los archivos del mes.
Piloto: Puesto de Salud Nariño (254830299025).

**Estado:** fase 1, etapa 0 (quitar riesgos), **pendiente de aceptación en un equipo del puesto**. Ver [docs/etapas/etapa-0.md](docs/etapas/etapa-0.md).

## Documentación

| Documento | Contenido |
| --- | --- |
| [docs/requerimientos/requerimientos.md](docs/requerimientos/requerimientos.md) | Requerimientos de referencia (línea base) |
| [docs/arquitectura/ejecucion-local.md](docs/arquitectura/ejecucion-local.md) | Cómo funcionan Django y Angular en el equipo, sin internet; carpeta de datos; distribución |
| [docs/arquitectura/excel.md](docs/arquitectura/excel.md) | Llenado de plantillas con Excel: verificación, requisitos y limitaciones |
| [docs/plan-de-trabajo.md](docs/plan-de-trabajo.md) | Etapas, entregables, criterios de aceptación y decisiones pendientes |
| [docs/etapas/etapa-0.md](docs/etapas/etapa-0.md) | Informe de la etapa 0: pruebas, errores, resultados y pendientes |

## Partes

| Carpeta | Qué contiene |
| --- | --- |
| `nucleo/` | Núcleo común: Excel (`excel.py`) y verificación de integridad (`verificacion/`). Python puro, no depende de Django. |
| `apps/puesto/servidor/` | Servidor interno del puesto (Django + Django REST Framework), base SQLite local. |
| `apps/puesto/pantallas/` | Pantallas del puesto (Angular). |
| `apps/puesto/arranque.py` | Prepara la base, enciende el servidor en 127.0.0.1 y abre la ventana. |
| `apps/central/` | Consolidador de la ESE (fase 2). |
| `pruebas/` | Pruebas automáticas (pytest). |
| `empaquetado/` | `empaquetar.ps1` (genera el ejecutable) y `probar_ejecutable.ps1` (prueba de aceptación). |

## Requisitos de desarrollo

- Windows 10/11 de 64 bits con Microsoft Excel de escritorio activado.
- Python 3.12 (`py -3.12`), Node.js y Angular CLI, Git.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\pip install django djangorestframework waitress pywebview xlwings openpyxl pytest pyinstaller
npm --prefix apps\puesto\pantallas install
```

Recomendación: el entorno `.venv` y los temporales de compilación en un disco de estado sólido. En el disco USB mecánico la instalación tardó 60 minutos y la compilación 28.

## Uso para desarrollo

```powershell
.\.venv\Scripts\pytest                                       # pruebas (necesita Excel; ~55 min con las 36 plantillas reales)
npm --prefix apps\puesto\pantallas run build                 # compila las pantallas
.\.venv\Scripts\python apps\puesto\arranque.py               # abre el programa
.\.venv\Scripts\python apps\puesto\servidor\manage.py makemigrations api   # después de cambiar modelos
```

La prueba con plantillas reales lee la carpeta del puesto indicada en la variable `PS_PUESTO` (su subcarpeta `FORMATOS` y el .xlsm de la carpeta de entregados) o una carpeta de plantillas en `PS_PLANTILLAS`, y nunca copia esas plantillas al repositorio. Sin ninguna de las dos, esa prueba se omite:

```powershell
$env:PS_PUESTO = "E:uta\la\carpeta\del\puesto"
```

**No lance en paralelo corridas que usen Excel** (dos `pytest`, o `pytest` mientras el programa genera formatos). La regla «un Excel a la vez» las pone en fila: no fallan, pero tardan más. Los límites de tiempo de las pruebas solo cuentan desde que Excel queda disponible; aun así, las mediciones de tiempo (por ejemplo `pruebas/resistencia_excel.py`) se corren solas.

## Empaquetar y probar

```powershell
.\empaquetado\empaquetar.ps1        # genera dist\Informes_PS\; la compilación anterior pasa a dist_anterior\
.\empaquetado\probar_ejecutable.ps1 -Programa "$PWD\dist\Informes_PS" -SinPermisos
```

Para llevarlo a otro equipo, ver «Instalación en otro equipo» en [docs/etapas/etapa-0.md](docs/etapas/etapa-0.md).

## Datos

Nunca se guardan datos reales de pacientes en este repositorio: `datos/`, `dist/` y `dist_anterior/` están excluidas. El programa guarda sus datos fuera de su propia carpeta (`Informes_PS_datos\` o `%LOCALAPPDATA%\Informes_PS\datos`).
