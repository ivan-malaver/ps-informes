"""Llena una copia de cada plantilla oficial y comprueba que no se pierde nada.

Las plantillas se leen desde fuera del repositorio (pueden tener datos reales): carpeta del puesto en la variable
PS_PUESTO (lee su FORMATOS y el .xlsm de entregados) o carpeta de plantillas en PS_PLANTILLAS. Sin ninguna, se omite.
"""

import hashlib
import os
from pathlib import Path

import pytest
from openpyxl import load_workbook

from nucleo.excel import excel, llenar_plantilla
from nucleo.verificacion import inventario

# Carpeta del puesto fuera del repositorio (el repositorio es público: ningún nombre de carpeta del puesto en el código).
PUESTO = Path(os.environ["PS_PUESTO"]) if "PS_PUESTO" in os.environ else None
CARPETA = Path(os.environ["PS_PLANTILLAS"]) if "PS_PLANTILLAS" in os.environ else PUESTO and PUESTO / "FORMATOS"
EXTENSIONES = {".xlsx", ".xls", ".xlsb", ".xlsm", ".ods"}
PLANTILLAS = sorted(p for p in CARPETA.glob("*") if p.suffix.lower() in EXTENSIONES) if CARPETA and CARPETA.is_dir() else []
if PUESTO:  # el único .xlsm (con macros) del puesto está en la carpeta de entregados
    PLANTILLAS += sorted((PUESTO / "DOCUEMNTACION DILIGENCIADA Y ENVIADA").glob("*.xlsm"))
MARCA = "PRUEBA-ETAPA-0"
TOLERANCIA_ANCHO = 0.1  # Excel ajusta los anchos a su cuadrícula de píxeles al guardar (diferencias de ~0,03)


def _huella(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def _celda_libre(ruta):
    """Una hoja visible y una celda donde escribir sin pisar nada de la plantilla.

    Primera hoja sin proteger: dos filas debajo de lo usado. Si está protegida: la primera celda vacía desbloqueada
    de las hojas visibles (las que la plantilla deja para diligenciar); None si ninguna hoja tiene.
    """
    with excel() as app:
        libro = app.books.open(str(ruta), update_links=False, read_only=True)
        try:
            visibles = [h for h in libro.sheets if h.api.Visible == -1]
            usado = visibles[0].api.UsedRange
            if not visibles[0].api.ProtectContents:
                return visibles[0].name, f"A{usado.Row + usado.Rows.Count + 1}"
            # OBSERVATORIO_VIH: la primera hoja solo trae campos ya diligenciados; las de datos están más adelante.
            for hoja in visibles:
                for c in hoja.api.UsedRange.Cells:
                    primera_del_area = not c.MergeCells or c.MergeArea.Cells(1, 1).Address == c.Address
                    if (not hoja.api.ProtectContents or not c.Locked) and c.Formula == "" and primera_del_area:
                        return hoja.name, c.Address.replace("$", "")
            return visibles[0].name, None
        finally:
            libro.close()


def _leer(ruta, hoja, celda):
    with excel() as app:
        libro = app.books.open(str(ruta), update_links=False, read_only=True)
        try:
            return libro.sheets[hoja].range(celda).value
        finally:
            libro.close()


def _detalle_openpyxl(ruta):
    libro = load_workbook(ruta, keep_vba=ruta.suffix.lower() == ".xlsm")
    return {
        h.title: {
            "combinadas": sorted(str(r) for r in h.merged_cells.ranges),
            "listas": len(h.data_validations.dataValidation),
            "anchos": {k: v.width for k, v in h.column_dimensions.items() if v.width},
            "imagenes": len(h._images),
        }
        for h in libro.worksheets
    }


def _iguales_salvo_redondeo(antes, despues):
    for hoja, a in antes.items():
        d = despues[hoja]
        assert (a["combinadas"], a["listas"], a["imagenes"]) == (d["combinadas"], d["listas"], d["imagenes"]), hoja
        assert a["anchos"].keys() == d["anchos"].keys(), hoja
        assert all(abs(a["anchos"][c] - d["anchos"][c]) < TOLERANCIA_ANCHO for c in a["anchos"]), hoja
    assert antes.keys() == despues.keys()


@pytest.mark.skipif(not PLANTILLAS, reason=f"Sin plantillas reales: defina PS_PUESTO o PS_PLANTILLAS (carpeta actual: {CARPETA})")
@pytest.mark.parametrize("plantilla", PLANTILLAS, ids=lambda p: p.name)
def test_plantilla_se_conserva(plantilla, tmp_path):
    huella_original = _huella(plantilla)
    antes = inventario(plantilla)
    hoja, celda = _celda_libre(plantilla)
    if celda is None:
        pytest.xfail(f"Hoja '{hoja}' protegida y sin celdas desbloqueadas: el administrador debe decidir cómo diligenciarla")

    # llenar_plantilla ya compara el inventario antes/después y lanza ErrorDeIntegridad si algo cambió.
    salida = llenar_plantilla(plantilla, tmp_path / f"salida{plantilla.suffix}", {hoja: {celda: MARCA}})

    assert _huella(plantilla) == huella_original, "la plantilla original cambió"
    assert _leer(salida, hoja, celda) == MARCA, "el dato no quedó escrito"
    # shortcut: openpyxl tarda más de 10 min en el .xlsm de 1,3 MB; el control cruzado se hace solo con archivos < 1 MB.
    if plantilla.suffix.lower() in {".xlsx", ".xlsm"} and plantilla.stat().st_size < 1_000_000:
        detalle = _detalle_openpyxl(plantilla)
        _iguales_salvo_redondeo(detalle, _detalle_openpyxl(salida))
        # Control cruzado del conteo rápido de combinadas contra openpyxl.
        assert {h: len(d["combinadas"]) for h, d in detalle.items()} == {h: v["combinadas"] for h, v in antes["hojas"].items()}
