<#
Prueba de punta a punta del flujo del mes con el programa empaquetado y los datos reales de octubre de 2026:
    powershell -ExecutionPolicy Bypass -File probar_flujo.ps1 -Programa dist\Informes_PS
Abre el programa en modo desarrollo (sin contraseña) con una carpeta de datos temporal, y por la API: escoge el mes,
carga los RIPS, las historias y la plantilla del 202, procesa, compara los conteos de la base con los del comparativo
entregado, genera el 202, responde un pendiente, arma el TXT de Fénix, explica el log 18832, cierra y revisa que
registro.log no tenga documentos de pacientes. Al final borra la carpeta temporal.
El registro solo lleva OK o FALLA por paso y conteos: ningún dato de pacientes.
Necesita PS_PUESTO (carpeta de datos reales del puesto) y curl.exe (incluido en Windows 10 y 11).
#>
param(
    [Parameter(Mandatory)] [string] $Programa,
    [string] $Puesto = $env:PS_PUESTO,
    [string] $Perfil = "",  # en PowerShell 5.1 $PSScriptRoot está vacío aquí: se completa abajo
    [string] $Registro = ""
)
$ErrorActionPreference = "Stop"
if (-not $Puesto) { throw "Defina PS_PUESTO o pase -Puesto con la carpeta de datos reales del puesto." }
$raiz = Split-Path $PSScriptRoot -Parent
if (-not $Perfil) { $Perfil = Join-Path $raiz "config\puestos\254830299025.ejemplo.yaml" }
if (-not $Registro) {
    $commit = (git -C $raiz rev-parse --short HEAD).Trim()
    $Registro = Join-Path $raiz "docs\fase-1\registros\flujo_octubre_$commit.txt"
}
$mes = Join-Path $Puesto "DOCUEMNTACION DILIGENCIADA Y ENVIADA\02. OCTUBRE 2026\10-11-2026"
$plantilla = Join-Path $Puesto "FORMATOS\202 VINCULADO.xlsx"
$log18832 = Join-Path (Split-Path $Puesto -Parent) "FORMATOS\SistemaDeCargaDeFenix_18832.xlsx"
$fallas = 0

# --- Registro: una línea por paso con OK o FALLA y solo conteos ---
function Anotar($paso, $ok, $detalle) {
    if (-not $ok) { $script:fallas++ }
    $linea = "{0,-5} {1}: {2}" -f $(if ($ok) { "OK" } else { "FALLA" }), $paso, $detalle
    Write-Host $linea
    Add-Content -Path $Registro -Value $linea -Encoding UTF8
}

# --- Llamadas a la API (JSON en UTF-8, sin lanzar error por códigos 4xx) y subida de archivos con curl.exe ---
function Llamar($url, $metodo = "Get", $cuerpo = $null) {
    [byte[]] $bytes = if ($null -ne $cuerpo) { [Text.Encoding]::UTF8.GetBytes(($cuerpo | ConvertTo-Json)) } else { $null }
    try {
        $r = Invoke-WebRequest $url -Method $metodo -UseBasicParsing -ContentType "application/json; charset=utf-8" -Body $bytes -TimeoutSec 1800
        $codigo, $texto = [int]$r.StatusCode, [Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
    } catch [System.Net.WebException] {
        if (-not $_.Exception.Response) { throw }
        $codigo = [int]$_.Exception.Response.StatusCode
        $texto = (New-Object IO.StreamReader($_.Exception.Response.GetResponseStream(), [Text.Encoding]::UTF8)).ReadToEnd()
    }
    [pscustomobject]@{ Codigo = $codigo; Datos = $(try { $texto | ConvertFrom-Json } catch { $null }) }
}

function Subir($url, $campo, $archivos) {
    # La respuesta va a un archivo y se lee en UTF-8: por la consola, PowerShell 5.1 la leería en otra codificación.
    $salida = [IO.Path]::GetTempFileName()
    $argumentos = @("-s", "-X", "POST", "-o", $salida)
    foreach ($a in $archivos) { $argumentos += @("-F", "$campo=@`"$a`"") }
    & curl.exe @argumentos $url | Out-Null
    try { [IO.File]::ReadAllText($salida, [Text.Encoding]::UTF8) | ConvertFrom-Json } finally { Remove-Item $salida }
}

# --- Abrir y cerrar el programa (como en probar_ejecutable.ps1) ---
function Abrir($carpeta) {
    $p = Start-Process (Join-Path $carpeta "Informes_PS.exe") -PassThru
    $puerto = $null
    for ($i = 0; $i -lt 180 -and -not $puerto; $i++) {
        Start-Sleep -Milliseconds 500
        $puerto = (Get-NetTCPConnection -OwningProcess $p.Id -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).LocalPort
    }
    if (-not $puerto) { throw "El programa no abrió el servidor interno en 90 s" }
    [pscustomobject]@{ Proceso = $p; Base = "http://127.0.0.1:$puerto" }
}

function Cerrar($app) {
    # WM_CLOSE a la ventana, como la X. CloseMainWindow() se niega si en ese momento Windows marca la ventana como
    # deshabilitada (pasa mientras carga la vista web) y el programa nunca recibe el cierre.
    Add-Type -Namespace PruebaFlujo -Name Ventana -MemberDefinition '[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);' -ErrorAction SilentlyContinue
    $app.Proceso.Refresh()
    [PruebaFlujo.Ventana]::PostMessage($app.Proceso.MainWindowHandle, 0x10, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null
    if (-not $app.Proceso.WaitForExit(20000)) { Stop-Process -Id $app.Proceso.Id -Confirm:$false; return $false }
    $true
}

# --- Preparación: carpeta de datos temporal con el perfil del puesto y llave de desarrollo al azar ---
$datos = Join-Path $env:TEMP ("ps-flujo-" + (Get-Date -Format "yyyyMMddHHmmss"))
New-Item -ItemType Directory -Force (Join-Path $datos "config\puestos") | Out-Null
Copy-Item $Perfil (Join-Path $datos "config\puestos\puesto.yaml")
$env:PS_DATOS = $datos
$env:PS_LLAVE_DESARROLLO = -join ((1..32) | ForEach-Object { "{0:x2}" -f (Get-Random -Maximum 256) })
Set-Content -Path $Registro -Value ("Flujo de octubre 2026 - " + (Get-Date -Format "yyyy-MM-dd HH:mm") + " - programa $Programa") -Encoding UTF8

$app = $null
try {
    $app = Abrir $Programa
    $b = $app.Base
    $estado = (Llamar "$b/api/estado").Datos
    Anotar "Arranque en modo desarrollo" ($estado.modo_desarrollo -eq $true) "versión $($estado.version), commit $($estado.compilacion.commit)"

    # 1. Mes y carga de los originales (se guardan cifrados)
    Anotar "Mes de trabajo" ((Llamar "$b/api/periodos" "Post" @{ anio = 2026; mes = 10 }).Codigo -eq 201) "2026-10"
    $rips = @(Get-ChildItem (Join-Path $mes "rips") -File | Select-Object -ExpandProperty FullName)
    $t = Get-Date
    $subidos = (Subir "$b/api/cargas" "archivos" ($rips + @((Join-Path $mes "HISTORIAS CLINICAS OCT 26.zip"), $plantilla))).archivos
    $noReconocidos = @($subidos | Where-Object { -not $_.reconocido }).Count
    Anotar "Carga" ($subidos.Count -eq $rips.Count + 2 -and $noReconocidos -eq 0) "$($subidos.Count) archivos, $noReconocidos sin reconocer, $([math]::Round(((Get-Date) - $t).TotalSeconds)) s"

    # 2. Procesar y comparar con el comparativo entregado (tarea 3)
    $t = Get-Date
    $resumen = (Llamar "$b/api/procesar" "Post").Datos
    Anotar "Procesar: consultas de medicina" ($resumen.atenciones -eq 161) "$($resumen.atenciones) (esperadas 161), $($resumen.personas) personas, $([math]::Round(((Get-Date) - $t).TotalSeconds)) s"
    $conteo = @{}
    foreach ($h in (Llamar "$b/api/hallazgos").Datos) { $conteo[$h.tipo] = 1 + [int]$conteo[$h.tipo] }
    foreach ($esperado in @(@("urgencias", 37), @("facturada_sin_historia", 18), @("historia_sin_rips", 3), @("otro_mes", 2), @("fecha_distinta", 2))) {
        Anotar "Hallazgo $($esperado[0])" ([int]$conteo[$esperado[0]] -eq $esperado[1]) "$([int]$conteo[$esperado[0]]) (esperados $($esperado[1]))"
    }
    $documentos = @((Llamar "$b/api/base").Datos | ForEach-Object { $_.documento } | Sort-Object -Unique)

    # 3. 202 por EPS: 149 personas; los grupos con bloqueantes no se generan (C-08)
    $t = Get-Date
    $generado = Llamar "$b/api/202/generar" "Post" @{ fecha_corte = "2026-11-10" }
    Anotar "Generar 202" ($generado.Codigo -eq 201 -and $generado.Datos.filas -eq 149) "$($generado.Datos.filas) personas (esperadas 149), $($generado.Datos.pendientes) pendientes, $([math]::Round(((Get-Date) - $t).TotalSeconds)) s"
    $tarjetas = (Llamar "$b/api/202").Datos
    Anotar "Tarjetas del 202" ($tarjetas.Count -ge 4) (($tarjetas | ForEach-Object { "$($_.grupo)=$($_.estado)/$($_.filas)" }) -join ", ")

    # 4. Responder un pendiente: el 202 deja de contarlo (el valor es de prueba y la carpeta se borra al final)
    $pendiente = (Llamar "$b/api/pendientes").Datos | Where-Object { -not $_.respuesta -and $_.dato -eq "nacimiento" } | Select-Object -First 1
    if ($pendiente) {
        $antes = ($tarjetas | Where-Object grupo -eq "CONSOLIDADO").pendientes
        $r = Llamar "$b/api/pendientes/$($pendiente.id)/responder" "Post" @{ valor = "1990-01-01"; quien = "Prueba de flujo" }
        $despues = ((Llamar "$b/api/202").Datos | Where-Object grupo -eq "CONSOLIDADO").pendientes
        Anotar "Responder pendiente" ($r.Codigo -eq 200 -and $despues -eq $antes - 1) "pendientes del consolidado: $antes -> $despues"
    } else {
        Anotar "Responder pendiente" $false "no hay pendientes de fecha de nacimiento"
    }

    # 5. TXT de Fénix del primer grupo generado
    $grupo = ($tarjetas | Where-Object { $_.archivo -and $_.grupo -ne "CONSOLIDADO" } | Select-Object -First 1).grupo
    if ($grupo) {
        $plano = Llamar "$b/api/planos/fenix/$grupo" "Post"
        $criticos = @($plano.Datos.resultados | Where-Object severidad -eq "critico").Count
        Anotar "TXT de Fénix ($grupo)" ($plano.Codigo -eq 201 -and $plano.Datos.tamano -gt 0) "$($plano.Datos.nombre), $($plano.Datos.lineas) líneas, $($plano.Datos.tamano) bytes, $criticos críticos"
        $zip = Join-Path $datos "descarga.zip"
        Invoke-WebRequest "$b/api/planos/$($plano.Datos.id)/archivo" -OutFile $zip -UseBasicParsing
        $huella = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
        Anotar "Descarga del zip" ($huella -eq $plano.Datos.huella) "la huella del archivo descargado coincide"
    } else {
        Anotar "TXT de Fénix" $false "ningún grupo quedó generado"
    }

    # 6. Log de Fénix del radicado 18832 (aceptado)
    $log = Subir "$b/api/logs" "archivo" @($log18832)
    $sinRegla = @($log.explicaciones | Where-Object { -not $_.regla }).Count
    Anotar "Log 18832" ($log.radicado -eq "18832") "$($log.explicaciones.Count) observaciones, $sinRegla sin regla (candidatas)"
} finally {
    if ($app) { Anotar "Cierre" (Cerrar $app) "el programa terminó al cerrar la ventana" }
    Remove-Item Env:PS_LLAVE_DESARROLLO, Env:PS_DATOS -ErrorAction SilentlyContinue
}

# 7. Privacidad: registro.log sin documentos de pacientes; después se borra la carpeta temporal
$texto = Get-Content (Join-Path $datos "registro.log") -Raw -Encoding UTF8 -ErrorAction SilentlyContinue
$filtrados = @($documentos | Where-Object { $_ -and "$texto".Contains($_) }).Count
Anotar "registro.log sin documentos" ($filtrados -eq 0) "$($documentos.Count) documentos buscados, $filtrados encontrados"
Remove-Item -Recurse -Force $datos -ErrorAction SilentlyContinue
Anotar "Carpeta temporal borrada" (-not (Test-Path $datos)) "datos de prueba eliminados"

Add-Content -Path $Registro -Value ("Total: {0} con falla" -f $fallas) -Encoding UTF8
Write-Host "Registro: $Registro"
if ($fallas) { exit 1 }
