<#
Prueba de aceptación del programa empaquetado. Se puede correr en cualquier equipo Windows con Excel:
    powershell -ExecutionPolicy Bypass -File probar_ejecutable.ps1 -Programa "D:\Informes_PS"
Opcional: -SinPermisos copia el programa a una carpeta sin permiso de escritura y comprueba que los datos
se van a %LOCALAPPDATA%\Informes_PS\datos (borra esa carpeta de prueba al terminar).
Deja el resultado en -Registro (por defecto, prueba_ejecutable_<fecha>.txt junto a este script).
#>
param(
    [Parameter(Mandatory)] [string] $Programa,
    [string] $Registro = (Join-Path $PSScriptRoot ("prueba_ejecutable_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".txt")),
    [switch] $SinPermisos
)
$ErrorActionPreference = "Stop"
$resultados = New-Object System.Collections.Generic.List[object]

function Anotar($prueba, $ok, $detalle) {
    $resultados.Add([pscustomobject]@{ Prueba = $prueba; Resultado = $(if ($ok) { "OK" } else { "FALLA" }); Detalle = $detalle })
    $linea = "{0,-5} {1}: {2}" -f $(if ($ok) { "OK" } else { "FALLA" }), $prueba, $detalle
    Write-Host $linea
    Add-Content -Path $Registro -Value $linea -Encoding UTF8
}

function Pedir($url, $metodo = "Get", $cuerpo = $null) {
    # El servidor responde JSON en UTF-8 sin declarar la codificación; PowerShell 5.1 lo leería como Latin-1 ("NariÃ±o").
    $r = Invoke-WebRequest $url -Method $metodo -UseBasicParsing -ContentType "application/json; charset=utf-8" -Body $cuerpo
    [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray()) | ConvertFrom-Json
}

function ExcelDeAutomatizacion { @(Get-CimInstance Win32_Process -Filter "Name='EXCEL.EXE'" | Where-Object { $_.CommandLine -match '/automation|-Embedding' }).Count }

function Abrir($carpeta) {
    $inicio = Get-Date
    $p = Start-Process (Join-Path $carpeta "Informes_PS.exe") -PassThru
    $puerto = $null
    for ($i = 0; $i -lt 180 -and -not $puerto; $i++) {
        Start-Sleep -Milliseconds 500
        $puerto = (Get-NetTCPConnection -OwningProcess $p.Id -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).LocalPort
    }
    if (-not $puerto) { throw "El programa no abrió el servidor interno en 90 s" }
    $base = "http://127.0.0.1:$puerto"
    for ($i = 0; $i -lt 60; $i++) { try { $estado = Pedir "$base/api/estado"; break } catch { Start-Sleep -Milliseconds 500 } }
    [pscustomobject]@{ Proceso = $p; Puerto = $puerto; Base = $base; Estado = $estado; Segundos = [math]::Round(((Get-Date) - $inicio).TotalSeconds, 1) }
}

function Cerrar($app) {
    $app.Proceso.CloseMainWindow() | Out-Null
    $cerro = $app.Proceso.WaitForExit(20000)
    if (-not $cerro) { Stop-Process -Id $app.Proceso.Id -Confirm:$false }
    $cerro
}

Set-Content -Path $Registro -Value ("Prueba del ejecutable - " + (Get-Date -Format "yyyy-MM-dd HH:mm") + " - equipo " + $env:COMPUTERNAME) -Encoding UTF8
Add-Content -Path $Registro -Value ("Windows: " + (Get-CimInstance Win32_OperatingSystem).Caption + " " + (Get-CimInstance Win32_OperatingSystem).Version) -Encoding UTF8
$excelVer = (Get-ItemProperty 'HKLM:\SOFTWARE\Classes\Excel.Application\CurVer' -ErrorAction SilentlyContinue).'(default)'
Add-Content -Path $Registro -Value ("Excel: " + $excelVer) -Encoding UTF8
$exe = Get-ChildItem $Programa -Recurse -File
Add-Content -Path $Registro -Value ("Programa: $Programa ($($exe.Count) archivos, $([math]::Round(($exe | Measure-Object Length -Sum).Sum / 1MB, 1)) MB)") -Encoding UTF8
Add-Content -Path $Registro -Value "" -Encoding UTF8

$excelAntes = ExcelDeAutomatizacion

# 1. Arranque
$app = Abrir $Programa
Anotar "Arranque" ($null -ne $app.Estado) "servidor listo en $($app.Segundos) s, puerto $($app.Puerto)"
Start-Sleep 2
$app.Proceso.Refresh()
Anotar "Ventana" ($app.Proceso.MainWindowTitle -eq "Asistente de Informes PS") "título: '$($app.Proceso.MainWindowTitle)'"
$c = $app.Estado.compilacion
Anotar "Versión" ($app.Estado.version -and $c.commit) "núcleo $($app.Estado.version), commit $($c.commit), compilado $($c.fecha), Django $($app.Estado.django), Angular $($c.angular)"
Anotar "Carpeta de datos" (Test-Path $app.Estado.datos) "$($app.Estado.datos) ($($app.Estado.datos_modo))"

# 2. Seguridad local
$escucha = @(Get-NetTCPConnection -OwningProcess $app.Proceso.Id -State Listen)
Anotar "Solo 127.0.0.1" (@($escucha | Where-Object { $_.LocalAddress -ne "127.0.0.1" }).Count -eq 0) (($escucha | ForEach-Object { "$($_.LocalAddress):$($_.LocalPort)" }) -join ", ")
$ips = @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -ExpandProperty IPAddress)
foreach ($ip in $ips) {
    $cliente = New-Object Net.Sockets.TcpClient
    $conecto = $false
    try { $conecto = $cliente.ConnectAsync($ip, $app.Puerto).Wait(2000) } catch { $conecto = $false } finally { $cliente.Dispose() }
    Anotar "Sin acceso desde la red ($ip)" (-not $conecto) $(if ($conecto) { "SE PUDO CONECTAR" } else { "conexión rechazada" })
}
try { Invoke-WebRequest "$($app.Base)/api/estado" -Headers @{ Host = "malicioso.example" } -UseBasicParsing | Out-Null; $rechazo = $false } catch { $rechazo = $_.Exception.Response.StatusCode.value__ -eq 400 }
Anotar "Rechaza nombres ajenos" $rechazo "Host: malicioso.example -> 400"

# 3. Pantallas
$html = (Invoke-WebRequest "$($app.Base)/" -UseBasicParsing).Content
Anotar "Pantallas" ($html -match "<app-root") "index.html entregado por el servidor interno"

# 4. Guardar datos
$marca = "PRUEBA " + (Get-Date -Format "yyyyMMdd_HHmmss")
$perfil = @{ nombre_puesto = "Puesto de Salud Nariño"; codigo_habilitacion = "254830299025"; municipio = "Nariño"; responsable = $marca; cargo_responsable = "Prueba"; jefe = ""; cargo_jefe = ""; institucion = "ESE" }
$cuerpo = [Text.Encoding]::UTF8.GetBytes(($perfil | ConvertTo-Json))
$guardado = Pedir "$($app.Base)/api/perfil" "Put" $cuerpo
Anotar "Guardar perfil" ($guardado.responsable -eq $marca -and $guardado.nombre_puesto -eq "Puesto de Salud Nariño") "guardado: $($guardado.actualizado)"

# 5. Excel
$t = Get-Date
$excel = Pedir "$($app.Base)/api/prueba-excel" "Post"
Anotar "Excel" (Test-Path $excel.archivo) "$($excel.archivo) en $([math]::Round(((Get-Date) - $t).TotalSeconds, 1)) s"

# 6. Cierre
$puerto = $app.Puerto
$cerro = Cerrar $app
Start-Sleep 2
Anotar "Cierre" $cerro "el proceso terminó al cerrar la ventana"
Anotar "Puerto liberado" (-not (Get-NetTCPConnection -LocalPort $puerto -State Listen -ErrorAction SilentlyContinue)) "puerto $puerto"
Anotar "Sin Excel huérfano" ((ExcelDeAutomatizacion) -le $excelAntes) "Excel de automatización: antes $excelAntes, después $(ExcelDeAutomatizacion)"

# 7. Reinicio y persistencia
$app = Abrir $Programa
$leido = Pedir "$($app.Base)/api/perfil"
Anotar "Reinicio" ($null -ne $app.Estado) "servidor listo en $($app.Segundos) s"
Anotar "Datos conservados" ($leido.responsable -eq $marca -and $leido.nombre_puesto -eq "Puesto de Salud Nariño") "responsable leído: $($leido.responsable)"
Cerrar $app | Out-Null

# 8. Carpeta sin permiso de escritura (opcional)
if ($SinPermisos) {
    $prueba = Join-Path $env:TEMP "ps-informes-sin-permisos"
    $respaldo = Join-Path $env:LOCALAPPDATA "Informes_PS"
    $respaldoExistia = Test-Path $respaldo
    Remove-Item -Recurse -Force $prueba -ErrorAction SilentlyContinue
    New-Item -ItemType Directory $prueba | Out-Null
    Copy-Item -Recurse $Programa (Join-Path $prueba "Informes_PS")
    # Como "Archivos de programa" o una USB protegida: se puede leer y ejecutar, pero no crear nada junto al programa.
    icacls $prueba /deny "${env:USERNAME}:(AD,WD)" | Out-Null
    try {
        $app = Abrir (Join-Path $prueba "Informes_PS")
        $esperado = Join-Path $env:LOCALAPPDATA "Informes_PS\datos"
        Anotar "Sin permisos: carpeta de respaldo" ($app.Estado.datos -eq $esperado) "$($app.Estado.datos) ($($app.Estado.datos_modo))"
        $g = Pedir "$($app.Base)/api/perfil" "Put" $cuerpo
        Anotar "Sin permisos: guardar" ($g.responsable -eq $marca) "perfil guardado en la carpeta de respaldo"
        Cerrar $app | Out-Null
    } finally {
        icacls $prueba /remove:d "${env:USERNAME}" | Out-Null
        Remove-Item -Recurse -Force $prueba -ErrorAction SilentlyContinue
        if (-not $respaldoExistia) { Remove-Item -Recurse -Force $respaldo -ErrorAction SilentlyContinue }
    }
}

$fallas = @($resultados | Where-Object Resultado -eq "FALLA").Count
Add-Content -Path $Registro -Value "" -Encoding UTF8
Add-Content -Path $Registro -Value ("Total: {0} pruebas, {1} OK, {2} con falla" -f $resultados.Count, ($resultados.Count - $fallas), $fallas) -Encoding UTF8
Write-Host "Registro: $Registro"
if ($fallas) { exit 1 }
