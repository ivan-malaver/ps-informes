"""Verificación de integridad de libros de Excel: inventario de lo que no se debe perder y comparación antes/después.

Lo lee el propio Excel, así sirve igual para .xlsx, .xlsm, .xls y .xlsb.
"""

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pywintypes

from nucleo.excel import excel

CELDAS_CON_LISTA, CELDAS_CON_FORMULA = -4174, -4123  # xlCellTypeAllValidation, xlCellTypeFormulas
_NS_LIBRO = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_RELACION = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


class ErrorDeIntegridad(Exception):
    """El libro generado perdió o cambió elementos de la plantilla. No se entrega."""

    def __init__(self, archivo, diferencias):
        self.diferencias = diferencias
        detalle = "; ".join(f"{d['hoja']}/{d['propiedad']}: {d['antes']} -> {d['despues']}" for d in diferencias)
        super().__init__(f"{Path(archivo).name}: {detalle}")


def _contar_celdas(hoja, tipo) -> int:
    try:
        return hoja.Cells.SpecialCells(tipo).Count
    except pywintypes.com_error:  # Excel da error cuando no hay ninguna celda de ese tipo
        return 0


def _areas_combinadas(rango, areas: set) -> None:
    """Divide el rango en mitades y solo baja donde Excel dice que hay celdas combinadas (MergeCells es True o mixto).
    No usa Find: Find se saltaba áreas en filas ocultas (KARDEX_DE_ADULTO_MAYOR, 2026-12-16)."""
    if rango.MergeCells is False:
        return
    primera_area = rango.Cells(1, 1).MergeArea
    if rango.Cells.Count == 1 or (rango.MergeCells is True and primera_area.Address == rango.Address):
        areas.add(primera_area.Address)  # dirección absoluta del área: un área de varias celdas cuenta una sola vez
        return
    filas, columnas, hoja, celda = rango.Rows.Count, rango.Columns.Count, rango.Worksheet, rango.Cells
    # Cada mitad se arma desde sus esquinas: con pywin32, Offset/Resize con argumentos se leen como "celda N" y fallan.
    if filas > 1:
        mitad = filas // 2
        partes = (hoja.Range(celda(1, 1), celda(mitad, columnas)), hoja.Range(celda(mitad + 1, 1), celda(filas, columnas)))
    else:
        mitad = columnas // 2
        partes = (hoja.Range(celda(1, 1), celda(1, mitad)), hoja.Range(celda(1, mitad + 1), celda(1, columnas)))
    for parte in partes:
        _areas_combinadas(parte, areas)


def _combinadas_com(hoja) -> int:
    """Áreas combinadas preguntándole a Excel. Exacto pero lento en hojas grandes (16 s en 21.000 celdas): solo .xls y .xlsb."""
    areas = set()
    _areas_combinadas(hoja.UsedRange, areas)
    return len(areas)


def _combinadas_xml(ruta: Path) -> dict[str, int]:
    """Áreas combinadas por hoja leídas del propio archivo .xlsx/.xlsm (cada área es un <mergeCell>). Exacto e inmediato."""
    with zipfile.ZipFile(ruta) as z:
        relaciones = {r.get("Id"): r.get("Target") for r in ElementTree.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        conteo = {}
        for hoja in ElementTree.fromstring(z.read("xl/workbook.xml")).iter(f"{{{_NS_LIBRO}}}sheet"):
            destino = relaciones[hoja.get(f"{{{_NS_RELACION}}}id")].lstrip("/")
            destino = destino if destino.startswith("xl/") else f"xl/{destino}"
            conteo[hoja.get("name")] = len(re.findall(rb"<(?:\w+:)?mergeCell\b", z.read(destino)))
        return conteo


def inventario(ruta: Path) -> dict:
    """Cuenta, hoja por hoja, los elementos de un libro que no se deben perder al diligenciarlo."""
    ruta = Path(ruta).resolve()
    combinadas_xml = _combinadas_xml(ruta) if ruta.suffix.lower() in {".xlsx", ".xlsm"} else None
    with excel() as app:  # excel() cierra Excel en finally aunque haya error: no quedan Excel colgados
        libro = app.books.open(str(ruta), update_links=False, read_only=True)
        try:
            hojas = {}
            for hoja in libro.api.Worksheets:  # incluye hojas ocultas y muy ocultas (Visible = 2)
                hojas[hoja.Name] = {
                    "nombre": hoja.Name,
                    "visible": hoja.Visible,  # -1 visible, 0 oculta, 2 muy oculta
                    "protegida": bool(hoja.ProtectContents),
                    "imagenes_y_formas": hoja.Shapes.Count,
                    "celdas_con_lista": _contar_celdas(hoja, CELDAS_CON_LISTA),
                    "celdas_con_formula": _contar_celdas(hoja, CELDAS_CON_FORMULA),
                    "formatos_condicionales": hoja.Cells.FormatConditions.Count,
                    "comentarios": hoja.Comments.Count,
                    "hipervinculos": hoja.Hyperlinks.Count,
                    "combinadas": combinadas_xml[hoja.Name] if combinadas_xml is not None else _combinadas_com(hoja),
                }
            return {
                "hojas": hojas,
                "hojas_de_grafico": libro.api.Charts.Count,
                "nombres": libro.api.Names.Count,
                "tiene_macros": bool(libro.api.HasVBProject),
                "formato_archivo": libro.api.FileFormat,
            }
        finally:
            libro.close()


def comparar(original: dict, generado: dict) -> list[dict]:
    """Diferencias entre dos inventarios, por hoja y por propiedad. Lista vacía = nada se perdió."""
    diferencias = []
    for propiedad in ("hojas_de_grafico", "nombres", "tiene_macros", "formato_archivo"):
        if original[propiedad] != generado[propiedad]:
            diferencias.append({"hoja": "(libro)", "propiedad": propiedad, "antes": original[propiedad], "despues": generado[propiedad]})
    for hoja in sorted(original["hojas"].keys() | generado["hojas"].keys()):
        a, d = original["hojas"].get(hoja), generado["hojas"].get(hoja)
        if a is None or d is None:
            diferencias.append({"hoja": hoja, "propiedad": "existe", "antes": a is not None, "despues": d is not None})
            continue
        diferencias += [{"hoja": hoja, "propiedad": p, "antes": a[p], "despues": d[p]} for p in a if a[p] != d[p]]
    return diferencias


def verificar(plantilla: Path, generado: Path, escritas: dict[str, set[str]] | None = None) -> None:
    """Compara el libro generado con su plantilla: inventario de elementos y, si se indican las celdas escritas, celda por
    celda (contenido y formato). Si hay diferencias, lanza ErrorDeIntegridad: no se entrega."""
    from nucleo.verificacion.celdas import comparar_celdas  # aquí: celdas importa excel(), igual que este módulo

    diferencias = comparar(inventario(plantilla), inventario(generado))
    if escritas is not None:
        diferencias += [{"hoja": f"{d['hoja']}!{d['celda']}", **{k: d[k] for k in ("propiedad", "antes", "despues")}}
                        for d in comparar_celdas(plantilla, generado, escritas)]
    if diferencias:
        raise ErrorDeIntegridad(generado, diferencias)
