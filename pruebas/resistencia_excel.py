"""Prueba de resistencia de Excel: N aperturas simultáneas, sin y con la regla de "un Excel a la vez".

No es parte de pytest (tarda). Uso:
    .venv\\Scripts\\python pruebas\\resistencia_excel.py --rondas 10 --salida docs\\etapas\\etapa-0.1\\registros\\resistencia_excel.txt

Mide por bloque (modo, N): intentos, fallos por tipo, tasa de fallos, Excel que quedan abiertos sin dueño y avisos de
Office "Excel no se inició correctamente la última vez" (registro Application, Microsoft Office 16, evento 2001).
Debe correr con la máquina sola: sin otras pruebas ni Excel abiertos por otros programas.
"""

import argparse
import collections
import datetime
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pythoncom  # noqa: E402
import pywintypes  # noqa: E402
import xlwings as xw  # noqa: E402

from nucleo.excel import escribir_celdas  # noqa: E402

SIMULTANEOS = (1, 2, 4, 8)


def con_regla(ruta):
    escribir_celdas(ruta, {"A1": "resistencia"})  # el código del programa: un Excel a la vez y reintento


def sin_regla(ruta):
    """La misma tarea llamando a Excel directamente: sin candado ni reintento (como antes del 2026-12-16)."""
    pythoncom.CoInitialize()
    try:
        app = xw.App(visible=False, add_book=False)
        try:
            app.display_alerts = False
            libro = app.books.add()
            libro.sheets[0].range("A1").value = "resistencia"
            libro.save(str(ruta))
            libro.close()
        finally:
            app.quit()
    finally:
        pythoncom.CoUninitialize()


def _powershell(comando: str) -> str:
    return subprocess.run(["powershell", "-NoProfile", "-Command", comando], capture_output=True, text=True).stdout.strip()


def avisos_modo_seguro(desde: datetime.datetime) -> int:
    inicio = desde.strftime("%Y-%m-%dT%H:%M:%S")
    return int(_powershell(
        "@(Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Microsoft Office 16'; Id=2001; "
        f"StartTime=[datetime]'{inicio}'}} -ErrorAction SilentlyContinue | Where-Object {{ $_.Message -match 'Excel' }}).Count"
    ) or 0)


def excel_sin_dueno() -> list[int]:
    salida = _powershell(
        "Get-CimInstance Win32_Process -Filter \"Name='EXCEL.EXE'\" | Where-Object { $_.CommandLine -match '/automation|-Embedding' } "
        "| ForEach-Object { $_.ProcessId }"
    )
    return [int(x) for x in salida.split()]


def bloque(tarea, simultaneos: int, rondas: int, carpeta: Path) -> dict:
    fallos, inicio, sin_dueno = collections.Counter(), datetime.datetime.now(), 0
    t0 = time.time()
    for ronda in range(rondas):
        def una(i):
            try:
                tarea(carpeta / f"r{ronda}_{i}.xlsx")
            except pywintypes.com_error as e:
                fallos[f"COM {e.hresult & 0xFFFFFFFF:#010x}"] += 1
            except Exception as e:  # cualquier otra falla cuenta: es lo que se está midiendo
                fallos[type(e).__name__] += 1

        hilos = [threading.Thread(target=una, args=(i,)) for i in range(simultaneos)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        time.sleep(2)
        restantes = excel_sin_dueno()
        sin_dueno += len(restantes)
        for pid in restantes:  # se cierran para que no contaminen el siguiente bloque
            _powershell(f"Stop-Process -Id {pid} -Force -ErrorAction SilentlyContinue")
    time.sleep(5)
    intentos = simultaneos * rondas
    return {
        "simultaneos": simultaneos, "intentos": intentos, "fallos": sum(fallos.values()), "tipos": dict(fallos),
        "tasa": sum(fallos.values()) / intentos, "segundos": round(time.time() - t0, 1),
        "sin_dueno": sin_dueno, "avisos": avisos_modo_seguro(inicio),
    }


def main():
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("--rondas", type=int, default=10)
    argumentos.add_argument("--salida", type=Path, required=True)
    a = argumentos.parse_args()

    lineas = [f"Prueba de resistencia de Excel - {datetime.datetime.now():%Y-%m-%d %H:%M} - {a.rondas} rondas por bloque",
              f"Excel sin dueño al empezar: {len(excel_sin_dueno())}", ""]
    encabezado = f"{'modo':<12} {'N':>2} {'intentos':>8} {'fallos':>6} {'tasa':>6} {'seg':>6} {'sin dueño':>9} {'avisos':>6}  tipos"
    lineas.append(encabezado)
    print(encabezado, flush=True)
    for nombre, tarea in (("sin regla", sin_regla), ("con regla", con_regla)):
        for n in SIMULTANEOS:
            with tempfile.TemporaryDirectory() as carpeta:
                r = bloque(tarea, n, a.rondas, Path(carpeta))
            linea = (f"{nombre:<12} {n:>2} {r['intentos']:>8} {r['fallos']:>6} {r['tasa']:>6.0%} {r['segundos']:>6} "
                     f"{r['sin_dueno']:>9} {r['avisos']:>6}  {r['tipos'] or '-'}")
            lineas.append(linea)
            print(linea, flush=True)
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    a.salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
