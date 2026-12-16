"""Comparación celda por celda del libro generado contra la plantilla original.

- Contenido (todas las celdas, todos los formatos de archivo): texto, número o fórmula igual a la plantilla, salvo las
  celdas que el programa escribió. Lo lee Excel de una vez por hoja.
- Formato en .xlsx/.xlsm (todas las celdas): el estilo completo de cada celda (formato de número, fuente, relleno,
  bordes, alineación, protección) leído del XML del archivo y comparado por su contenido, no por su número interno.
- Formato en .xls/.xlsb (binarios, sin XML): Excel informa el formato de las celdas escritas y de sus 8 vecinas.
"""

import zipfile
from pathlib import Path
from xml.etree import ElementTree

from nucleo.excel import excel

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_BORDES = {"izquierdo": 7, "superior": 8, "inferior": 9, "derecho": 10}  # xlEdgeLeft, xlEdgeTop, xlEdgeBottom, xlEdgeRight


def _letras(columna: int) -> str:
    texto = ""
    while columna:
        columna, resto = divmod(columna - 1, 26)
        texto = chr(65 + resto) + texto
    return texto


def _numero_columna(letras: str) -> int:
    n = 0
    for letra in letras:
        n = n * 26 + ord(letra) - 64
    return n


def _partir(ref: str) -> tuple[int, int]:
    letras = "".join(c for c in ref if c.isalpha()).upper()
    return int(ref[len(letras):]), _numero_columna(letras)


def _vecinas(refs: set[str]) -> set[str]:
    todas = set()
    for ref in refs:
        fila, columna = _partir(ref)
        todas |= {f"{_letras(c)}{f}" for f in range(max(1, fila - 1), fila + 2) for c in range(max(1, columna - 1), columna + 2)}
    return todas


# --- contenido -----------------------------------------------------------------------------------------------------

def _contenido(hoja) -> dict[str, object]:
    usado = hoja.UsedRange
    formulas = usado.Formula
    if not isinstance(formulas, tuple):  # una sola celda: Excel devuelve el valor solo
        formulas = ((formulas,),)
    fila0, col0 = usado.Row, usado.Column
    return {
        f"{_letras(col0 + j)}{fila0 + i}": valor
        for i, fila in enumerate(formulas) for j, valor in enumerate(fila) if valor not in ("", None)
    }


def _formato_com(celda) -> dict:
    fuente, relleno = celda.Font, celda.Interior
    return {
        "formato de número": celda.NumberFormat,
        "fuente": (fuente.Name, fuente.Size, fuente.Bold, fuente.Italic, fuente.Underline, fuente.Color),
        "relleno": (relleno.Pattern, relleno.Color),
        "bordes": {nombre: (celda.Borders(i).LineStyle, celda.Borders(i).Weight, celda.Borders(i).Color) for nombre, i in _BORDES.items()},
        "alineación": (celda.HorizontalAlignment, celda.VerticalAlignment, celda.WrapText, celda.IndentLevel, celda.Orientation),
        "protección": (celda.Locked, celda.FormulaHidden),
        "área combinada": celda.MergeArea.Address,
    }


def _leer_con_excel(ruta: Path, formatos_de: dict[str, set[str]]) -> tuple[dict, dict]:
    """Contenido de todas las hojas y formato (vía Excel) de las celdas pedidas por hoja."""
    contenido, formatos = {}, {}
    with excel() as app:
        libro = app.books.open(str(Path(ruta).resolve()), update_links=False, read_only=True)
        try:
            for hoja in libro.api.Worksheets:
                contenido[hoja.Name] = _contenido(hoja)
                formatos[hoja.Name] = {ref: _formato_com(hoja.Range(ref)) for ref in formatos_de.get(hoja.Name, ())}
        finally:
            libro.close()
    return contenido, formatos


# --- estilos desde el XML (.xlsx/.xlsm) ------------------------------------------------------------------------------

def _canonico(elemento) -> tuple:
    """Un elemento XML como tupla comparable: no depende del orden de atributos ni del número interno del estilo."""
    if elemento is None:
        return ()
    return (elemento.tag.split("}")[-1], tuple(sorted(elemento.attrib.items())), tuple(_canonico(h) for h in elemento))


def _estilos_xml(ruta: Path) -> dict[str, dict[str, tuple]]:
    with zipfile.ZipFile(ruta) as z:
        estilos = ElementTree.fromstring(z.read("xl/styles.xml"))
        formatos_numero = {f.get("numFmtId"): f.get("formatCode") for f in estilos.iter(f"{_NS}numFmt")}
        listas = {}
        for nombre in ("fonts", "fills", "borders"):
            elemento = estilos.find(f"{_NS}{nombre}")
            listas[nombre] = list(elemento) if elemento is not None else []

        def de_lista(nombre, indice):
            lista = listas[nombre]
            return _canonico(lista[int(indice)]) if indice is not None and int(indice) < len(lista) else ()

        xfs = []
        for xf in estilos.find(f"{_NS}cellXfs"):
            numero = xf.get("numFmtId", "0")
            xfs.append((
                formatos_numero.get(numero, f"integrado {numero}"),
                de_lista("fonts", xf.get("fontId")), de_lista("fills", xf.get("fillId")), de_lista("borders", xf.get("borderId")),
                _canonico(xf.find(f"{_NS}alignment")), _canonico(xf.find(f"{_NS}protection")),
            ))

        relaciones = {r.get("Id"): r.get("Target") for r in ElementTree.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
        resultado = {}
        for hoja in ElementTree.fromstring(z.read("xl/workbook.xml")).iter(f"{_NS}sheet"):
            destino = relaciones[hoja.get(f"{_NS_REL}id")].lstrip("/")
            destino = destino if destino.startswith("xl/") else f"xl/{destino}"
            celdas = {}
            for c in ElementTree.fromstring(z.read(destino)).iter(f"{_NS}c"):
                celdas[c.get("r")] = xfs[int(c.get("s", "0"))]
            resultado[hoja.get("name")] = (celdas, xfs[0] if xfs else ())
        return resultado


# --- comparación -----------------------------------------------------------------------------------------------------

def comparar_celdas(plantilla: Path, generado: Path, escritas: dict[str, set[str]]) -> list[dict]:
    """Diferencias celda por celda entre el libro generado y la plantilla. Lista vacía = solo cambiaron las celdas escritas
    (en su contenido) y ninguna celda cambió de formato."""
    escritas = {hoja: {r.replace("$", "").upper() for r in refs} for hoja, refs in escritas.items()}
    xml = Path(plantilla).suffix.lower() in {".xlsx", ".xlsm"}
    formatos_de = {} if xml else {hoja: _vecinas(refs) for hoja, refs in escritas.items()}
    contenido_a, formato_a = _leer_con_excel(plantilla, formatos_de)
    contenido_b, formato_b = _leer_con_excel(generado, formatos_de)

    diferencias = []
    for hoja in sorted(contenido_a.keys() | contenido_b.keys()):
        a, b, propias = contenido_a.get(hoja, {}), contenido_b.get(hoja, {}), escritas.get(hoja, set())
        for ref in sorted((a.keys() | b.keys()) - propias):
            if a.get(ref) != b.get(ref):
                diferencias.append({"hoja": hoja, "celda": ref, "propiedad": "contenido", "antes": a.get(ref), "despues": b.get(ref)})
        for ref, formato in formato_a.get(hoja, {}).items():
            for propiedad, valor in formato.items():
                nuevo = formato_b[hoja][ref][propiedad]
                if valor != nuevo:
                    diferencias.append({"hoja": hoja, "celda": ref, "propiedad": propiedad, "antes": valor, "despues": nuevo})

    if xml:
        estilos_a, estilos_b = _estilos_xml(plantilla), _estilos_xml(generado)
        for hoja in sorted(estilos_a.keys() & estilos_b.keys()):
            (celdas_a, defecto_a), (celdas_b, defecto_b) = estilos_a[hoja], estilos_b[hoja]
            for ref in sorted(celdas_a.keys() | celdas_b.keys()):
                antes, despues = celdas_a.get(ref, defecto_a), celdas_b.get(ref, defecto_b)
                if antes != despues:
                    diferencias.append({"hoja": hoja, "celda": ref, "propiedad": "formato", "antes": antes, "despues": despues})
    return diferencias
