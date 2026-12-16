"""La regla "un Excel a la vez" es obligatoria: nadie abre Excel fuera de nucleo/excel.py y funciona entre procesos."""

import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# Único lugar permitido para abrir Excel, y la excepción a propósito: el modo "sin regla" de la prueba de resistencia.
PERMITIDOS = {RAIZ / "nucleo" / "excel.py", RAIZ / "pruebas" / "resistencia_excel.py"}
ABRE_EXCEL = re.compile(r"\bxw\.App\s*\(|xlwings\.App\s*\(|Dispatch(?:Ex)?\s*\(\s*['\"]Excel\.Application")


def test_nadie_abre_excel_fuera_del_nucleo():
    infractores = []
    for carpeta in ("nucleo", "apps", "pruebas"):
        for archivo in (RAIZ / carpeta).rglob("*.py"):
            if archivo in PERMITIDOS or "node_modules" in archivo.parts:
                continue
            for numero, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), 1):
                if ABRE_EXCEL.search(linea):
                    infractores.append(f"{archivo.relative_to(RAIZ)}:{numero}")
    assert not infractores, f"Abren Excel sin la regla (usar nucleo.excel.excel()): {infractores}"


def test_varios_procesos_a_la_vez_no_fallan(tmp_path):
    # Tres programas distintos piden Excel al mismo tiempo: el candado de Windows los pone en fila.
    codigo = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from nucleo.excel import escribir_celdas;"
        "escribir_celdas(sys.argv[2], {'A1': 'proceso'})"
    )
    procesos = [subprocess.Popen([sys.executable, "-c", codigo, str(RAIZ), str(tmp_path / f"p{n}.xlsx")],
                                 stderr=subprocess.PIPE, text=True) for n in range(3)]
    errores = [p.communicate(timeout=300)[1] for p in procesos]
    assert [p.returncode for p in procesos] == [0, 0, 0], errores
    assert all((tmp_path / f"p{n}.xlsx").is_file() for n in range(3))
