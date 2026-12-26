<#
Prueba de aceptación del programa empaquetado. Se puede correr en cualquier equipo Windows con Excel:
    powershell -ExecutionPolicy Bypass -File probar_ejecutable.ps1 -Programa "D:\Informes_PS"
Sirve para la 0.1.0 (sin cifrar) y para la 0.2.0 o posterior (base cifrada): si el programa no tiene contraseña,
las pruebas de cifrado se anotan como "no aplica".
Con base cifrada: si es la primera vez crea la contraseña -Contrasena y anota la clave de recuperación en el registro
(SOLO para equipos de prueba); si ya existe, abre con -Contrasena.
Opcional: -SinPermisos copia el programa a una carpeta sin permiso de escritura y comprueba que los datos
se van a %LOCALAPPDATA%\Informes_PS\datos (borra esa carpeta de prueba al terminar).
Deja el resultado en -Registro (por defecto, prueba_ejecutable_<fecha>.txt junto a este script).
#>
param(
    [Parameter(Mandatory)] [string] $Programa,
    [string] $Registro = (Join-Path $PSScriptRoot ("prueba_ejecutable_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".txt")),
    [string] $Contrasena = "Prueba de aceptacion 2026",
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

function Llamar($url, $metodo = "Get", $cuerpo = $null) {
    # Devuelve código y datos sin lanzar error. El servidor responde JSON en UTF-8 sin declararlo; PowerShell 5.1
    # lo leería como Latin-1 ("NariÃ±o"), por eso se decodifica a mano.
    # [byte[]]: un "if" de PowerShell devuelve el arreglo como Object[] y Invoke-WebRequest ya no envía los bytes.
    [byte[]] $bytes = if ($null -ne $cuerpo) { [Text.Encoding]::UTF8.GetBytes(($cuerpo | ConvertTo-Json)) } else { $null }
    try {
        $r = Invoke-WebRequest $url -Method $metodo -UseBasicParsing -ContentType "application/json; charset=utf-8" -Body $bytes
        $codigo, $flujo = [int]$r.StatusCode, $r.RawContentStream
        $texto = [Text.Encoding]::UTF8.GetString($flujo.ToArray())
    } catch [System.Net.WebException] {
        if (-not $_.Exception.Response) { throw }
        $codigo = [int]$_.Exception.Response.StatusCode
        $texto = (New-Object IO.StreamReader($_.Exception.Response.GetResponseStream(), [Text.Encoding]::UTF8)).ReadToEnd()
    }
    $datos = try { $texto | ConvertFrom-Json } catch { $null }
    [pscustomobject]@{ Codigo = $codigo; Datos = $datos }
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
    $estado = $null
    for ($i = 0; $i -lt 60 -and -not $estado; $i++) { try { $estado = (Llamar "$base/api/estado").Datos } catch { Start-Sleep -Milliseconds 500 } }
    [pscustomobject]@{ Proceso = $p; Puerto = $puerto; Base = $base; Estado = $estado; Segundos = [math]::Round(((Get-Date) - $inicio).TotalSeconds, 1) }
}

function Cerrar($app) {
    $app.Proceso.CloseMainWindow() | Out-Null
    $cerro = $app.Proceso.WaitForExit(20000)
    if (-not $cerro) { Stop-Process -Id $app.Proceso.Id -Confirm:$false }
    $cerro
}

function Desbloquear($app, $prefijo) {
    # Devuelve $true si la versión tiene base cifrada (y la deja abierta), $false si es la 0.1.0 sin cifrar.
    $llave = Llamar "$($app.Base)/api/llave"
    if ($llave.Codigo -eq 404) {
        Anotar "$prefijo cifrado" $true "no aplica: versión $($app.Estado.version) sin base cifrada"
        return $false
    }
    Anotar "$prefijo base bloqueada al abrir" ((Llamar "$($app.Base)/api/perfil").Codigo -eq 423) "el perfil responde 423 hasta escribir la contraseña"
    if (-not $llave.Datos.existe) {
        $r = Llamar "$($app.Base)/api/llave/crear" "Post" @{ contrasena = $Contrasena }
        Anotar "$prefijo crear contraseña" ($r.Codigo -eq 201) "clave de recuperación (equipo de prueba): $($r.Datos.recuperacion)"
    } else {
        $r = Llamar "$($app.Base)/api/llave/abrir" "Post" @{ contrasena = $Contrasena }
        Anotar "$prefijo abrir con contraseña" ($r.Codigo -eq 200) "código $($r.Codigo)"
    }
    return $true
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
# El programa de entrega nunca debe abrir sin contraseña (PS_LLAVE_DESARROLLO es solo para pruebas).
Anotar "Sin modo desarrollo" ($app.Estado.modo_desarrollo -ne $true) "modo_desarrollo: $($app.Estado.modo_desarrollo)"
$datos = $app.Estado.datos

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

# 4. Contraseña (solo versiones con base cifrada)
$cifrada = Desbloquear $app "Primera apertura:"

# 5. Guardar datos
$marca = "PRUEBA " + (Get-Date -Format "yyyyMMdd_HHmmss")
$perfil = @{ nombre_puesto = "Puesto de Salud de Prueba"; codigo_habilitacion = "999999999999"; municipio = "Municipio de Prueba"; responsable = $marca; cargo_responsable = "Prueba"; jefe = ""; cargo_jefe = ""; institucion = "ESE" }
$guardado = (Llamar "$($app.Base)/api/perfil" "Put" $perfil).Datos
Anotar "Guardar perfil" ($guardado.responsable -eq $marca -and $guardado.nombre_puesto -eq "Puesto de Salud de Prueba") "guardado: $($guardado.actualizado)"

# 6. Excel
$t = Get-Date
$excel = (Llamar "$($app.Base)/api/prueba-excel" "Post").Datos
Anotar "Excel" ($excel.archivo -and (Test-Path $excel.archivo)) "$($excel.archivo) en $([math]::Round(((Get-Date) - $t).TotalSeconds, 1)) s"

# 7. Cierre
$puerto = $app.Puerto
$cerro = Cerrar $app
Start-Sleep 2
Anotar "Cierre" $cerro "el proceso terminó al cerrar la ventana"
Anotar "Puerto liberado" (-not (Get-NetTCPConnection -LocalPort $puerto -State Listen -ErrorAction SilentlyContinue)) "puerto $puerto"
Anotar "Sin Excel huérfano" ((ExcelDeAutomatizacion) -le $excelAntes) "Excel de automatización: antes $excelAntes, después $(ExcelDeAutomatizacion)"

# 8. Base cifrada en disco (con el programa cerrado)
if ($cifrada) {
    $archivo = Join-Path $datos "puesto.sqlite3"
    if (-not (Test-Path $archivo)) { Anotar "Base cifrada en disco" $false "no existe $archivo (no se creó la contraseña)"; $cifrada = $false }
}
if ($cifrada) {
    $bytes = [IO.File]::ReadAllBytes($archivo)
    $encabezado = [Text.Encoding]::ASCII.GetString($bytes, 0, 15)
    Anotar "Base cifrada en disco" ($encabezado -ne "SQLite format 3") "el archivo no empieza como una base SQLite normal"
    $enClaro = [Text.Encoding]::UTF8.GetString($bytes).Contains($marca)
    Anotar "Datos no legibles en el archivo" (-not $enClaro) "el responsable guardado no aparece en claro"
}

# 9. Reinicio y persistencia
$app = Abrir $Programa
Anotar "Reinicio" ($null -ne $app.Estado) "servidor listo en $($app.Segundos) s"
if ($cifrada) {
    Anotar "Reinicio: base bloqueada" ((Llamar "$($app.Base)/api/perfil").Codigo -eq 423) "pide la contraseña otra vez"
    $mala = Llamar "$($app.Base)/api/llave/abrir" "Post" @{ contrasena = "CONTRASENA-EQUIVOCADA-DE-PRUEBA" }
    Anotar "Contraseña equivocada rechazada" ($mala.Codigo -eq 401) "código $($mala.Codigo)"
    $buena = Llamar "$($app.Base)/api/llave/abrir" "Post" @{ contrasena = $Contrasena }
    Anotar "Contraseña correcta abre" ($buena.Codigo -eq 200) "código $($buena.Codigo)"
}
$leido = (Llamar "$($app.Base)/api/perfil").Datos
Anotar "Datos conservados" ($leido.responsable -eq $marca -and $leido.nombre_puesto -eq "Puesto de Salud de Prueba") "responsable leído: $($leido.responsable)"
Cerrar $app | Out-Null
if ($cifrada) {
    $log = Get-Content (Join-Path $datos "registro.log") -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
    Anotar "Registro sin contraseñas" (-not ("$log".Contains($Contrasena) -or "$log".Contains("CONTRASENA-EQUIVOCADA-DE-PRUEBA"))) "registro.log revisado"
}

# 10. Carpeta sin permiso de escritura (opcional)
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
        Desbloquear $app "Sin permisos:" | Out-Null
        $g = (Llamar "$($app.Base)/api/perfil" "Put" $perfil).Datos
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
