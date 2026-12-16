# Genera dist\Informes_PS\Informes_PS.exe: una carpeta que se copia a la USB y se abre con doble clic.
$ErrorActionPreference = "Stop"
$raiz = Split-Path $PSScriptRoot -Parent
Set-Location $raiz

npm --prefix apps\puesto\pantallas run build
if ($LASTEXITCODE -ne 0) { throw "Falló la compilación de las pantallas" }

# Django carga config.urls y api.views por nombre: PyInstaller no los ve solo, por eso se listan.
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --windowed --name Informes_PS `
    --paths . --paths apps\puesto\servidor `
    --hidden-import config.settings --hidden-import config.urls --hidden-import api.views `
    --collect-submodules rest_framework `
    --add-data "apps\puesto\pantallas\dist\pantallas\browser;pantallas" `
    apps\puesto\arranque.py
if ($LASTEXITCODE -ne 0) { throw "Falló el empaquetado" }
"Listo: $raiz\dist\Informes_PS\Informes_PS.exe"
