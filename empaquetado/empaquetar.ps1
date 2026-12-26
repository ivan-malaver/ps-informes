# Genera dist\Informes_PS\Informes_PS.exe: una carpeta que se copia a la USB y se abre con doble clic.
# Nunca sobrescribe una compilación anterior: la mueve a dist_anterior\ con fecha y hora.
$ErrorActionPreference = "Stop"
$raiz = Split-Path $PSScriptRoot -Parent
Set-Location $raiz
$py = ".\.venv\Scripts\python.exe"
$trabajo = Join-Path $env:TEMP "ps-informes-build"  # temporales en el disco del sistema: más rápido que una USB

# 1. Versión: commit de Git, aviso si hay cambios sin registrar.
$commit = (git rev-parse --short HEAD).Trim()
# Archivos nuevos sin registrar (registros, borradores) no entran al programa: solo cuentan los ya registrados.
if (git status --porcelain --untracked-files=no) { $commit += "-con-cambios-sin-commit"; Write-Warning "Hay cambios sin commit: la versión quedará marcada." }
$version = & $py -c "import nucleo; print(nucleo.VERSION)"
$angular = (Get-Content apps\puesto\pantallas\node_modules\@angular\core\package.json -Raw | ConvertFrom-Json).version
$django = & $py -c "import django; print(django.get_version())"

# 2. Conservar la compilación anterior y limpiar temporales.
if (Test-Path dist\Informes_PS) {
    New-Item -ItemType Directory -Force dist_anterior | Out-Null
    Move-Item dist\Informes_PS ("dist_anterior\Informes_PS_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
}
Remove-Item -Recurse -Force $trabajo, build, Informes_PS.spec -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $trabajo | Out-Null

# 3. Pantallas.
npm --prefix apps\puesto\pantallas run build
if ($LASTEXITCODE -ne 0) { throw "Falló la compilación de las pantallas" }

# 4. version.json dentro del programa.
$info = [ordered]@{ version = $version; commit = $commit; fecha = (Get-Date -Format "yyyy-MM-dd HH:mm"); django = $django; angular = $angular }
[IO.File]::WriteAllText("$trabajo\version.json", ($info | ConvertTo-Json), (New-Object Text.UTF8Encoding $false))

# 5. Ejecutable. Django carga config.urls, api.views y las migraciones por nombre: PyInstaller no los ve solo.
# Las migraciones se listan una por una: --collect-submodules api falla en silencio porque api.models necesita Django configurado.
$migraciones = Get-ChildItem apps\puesto\servidor\api\migrations\*.py | Where-Object BaseName -ne "__init__" | ForEach-Object { "--hidden-import"; "api.migrations.$($_.BaseName)" }
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean --windowed --name Informes_PS `
    --workpath "$trabajo\work" --specpath $trabajo `
    --paths $raiz --paths "$raiz\apps\puesto\servidor" `
    --hidden-import config.settings --hidden-import config.urls --hidden-import api.migrations @migraciones `
    --hidden-import basecifrada.base --hidden-import nucleo.privacidad `
    --collect-submodules rest_framework --collect-data pdfminer `
    --add-data "$raiz\apps\puesto\pantallas\dist\pantallas\browser;pantallas" `
    --add-data "$trabajo\version.json;." `
    --add-data "$raiz\reglas;reglas" --add-data "$raiz\recetas;recetas" `
    apps\puesto\arranque.py
if ($LASTEXITCODE -ne 0) { throw "Falló el empaquetado" }

$archivos = Get-ChildItem dist\Informes_PS -Recurse -File
"Listo: $raiz\dist\Informes_PS\Informes_PS.exe"
"Versión $version, commit $commit, $($archivos.Count) archivos, $([math]::Round(($archivos | Measure-Object Length -Sum).Sum / 1MB, 1)) MB"
