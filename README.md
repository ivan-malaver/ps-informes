# Asistente de Informes PS

Plataforma que genera y consolida los informes de los puestos de salud a partir de los archivos del mes.
Piloto: Puesto de Salud Nariño (254830299025). Etapa actual: fase 1, etapa 0 (quitar riesgos).
Requisitos: [docs/requerimientos/requerimientos.md](docs/requerimientos/requerimientos.md).

## Partes

| Carpeta | Qué contiene |
| --- | --- |
| `nucleo/` | Núcleo común: lee, revisa y llena formatos. Python puro, no depende de Django ni de las pantallas. |
| `apps/puesto/servidor/` | Servidor interno del puesto (Django + Django REST Framework). Solo llama al núcleo. |
| `apps/puesto/pantallas/` | Pantallas del puesto (Angular). |
| `apps/puesto/arranque.py` | Enciende el servidor interno en 127.0.0.1 y abre la ventana. |
| `apps/central/` | Consolidador de la ESE (fase 2). |
| `pruebas/` | Pruebas automáticas (pytest). Solo datos sin nombres reales. |
| `empaquetado/` | Script que genera la carpeta portable con `Informes_PS.exe`. |
| `docs/` | Requerimientos y documentación. |

## Uso para desarrollo

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\pip install django djangorestframework waitress pywebview xlwings openpyxl pytest pyinstaller
npm --prefix apps\puesto\pantallas install

.\.venv\Scripts\pytest pruebas                     # pruebas (necesita Excel instalado)
npm --prefix apps\puesto\pantallas run build        # compila las pantallas
.\.venv\Scripts\python apps\puesto\arranque.py      # abre el programa
.\empaquetado\empaquetar.ps1                        # genera dist\Informes_PS\Informes_PS.exe
```

Nunca se guardan datos reales de pacientes en este repositorio: `datos/` y `salidas/` están excluidas.
