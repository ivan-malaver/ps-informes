"""Comparación celda por celda del libro generado contra la plantilla original.

- Contenido (todas las celdas): texto, número o fórmula igual a la plantilla, salvo las celdas que el programa escribió.
  Se lee del XML (incluye las fórmulas que la protección oculta); los .xls/.xlsb, de una copia .xlsm que guarda Excel.
- Formato en .xlsx/.xlsm (todas las celdas): el estilo completo de cada celda (formato de número, fuente, relleno,
  bordes, alineación, protección) leído del XML del archivo y comparado por su contenido, no por su número interno.
- Formato en .xls/.xlsb (binarios, sin XML): Excel informa el formato de las celdas escritas y de sus 8 vecinas.
"""

import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from openpyxl.formula.translate import Translator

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

def _contenido_xml(ruta: Path) -> dict[str, dict[str, tuple]]:
    """Contenido de .xlsx/.xlsm leído del archivo: fórmulas (también las ocultas por la protección), textos y números."""
    with zipfile.ZipFile(ruta) as z:
        compartidos = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ElementTree.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{_NS}si"):
                compartidos.append("".join(t.text or "" for t in si.iter(f"{_NS}t")))
        resultado = {}
        for nombre, destino in _hojas_xml(z).items():
            celdas = {}
            xml = ElementTree.fromstring(z.read(destino))
            # Excel reagrupa las fórmulas compartidas al guardar: se compara el texto efectivo de cada celda, no el grupo.
            maestras = {f.get("si"): (f.text, c.get("r")) for c in xml.iter(f"{_NS}c")
                        if (f := c.find(f"{_NS}f")) is not None and f.get("t") == "shared" and f.text}
            for c in xml.iter(f"{_NS}c"):
                f, v, tipo = c.find(f"{_NS}f"), c.find(f"{_NS}v"), c.get("t")
                if f is not None and f.get("t") == "shared":
                    texto, origen = maestras[f.get("si")]
                    texto = Translator("=" + texto, origin=origen).translate_formula(c.get("r"))[1:]
                    celdas[c.get("r")] = ("fórmula", texto, None)
                elif f is not None:
                    celdas[c.get("r")] = ("fórmula", f.text or "", f.get("t"))
                elif tipo == "s" and v is not None:
                    celdas[c.get("r")] = ("texto", compartidos[int(v.text)])
                elif tipo == "inlineStr":
                    celdas[c.get("r")] = ("texto", "".join(t.text or "" for t in c.iter(f"{_NS}t")))
                elif v is not None:
                    celdas[c.get("r")] = ("valor", tipo, v.text)
            resultado[nombre] = celdas
        return resultado


def _hojas_xml(z: zipfile.ZipFile) -> dict[str, str]:
    relaciones = {r.get("Id"): r.get("Target") for r in ElementTree.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    hojas = {}
    for hoja in ElementTree.fromstring(z.read("xl/workbook.xml")).iter(f"{_NS}sheet"):
        destino = relaciones[hoja.get(f"{_NS_REL}id")].lstrip("/")
        hojas[hoja.get("name")] = destino if destino.startswith("xl/") else f"xl/{destino}"
    return hojas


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
    """Contenido de todas las hojas y formato (vía Excel) de las celdas pedidas por hoja. Solo para .xls/.xlsb.

    El contenido sale del XML de una copia .xlsm: en hojas protegidas con fórmulas ocultas Excel no deja leer la
    fórmula por COM, y celda por celda tardaba más de 30 min (PREVALIDADOR.xlsb, 13,8 millones de celdas)."""
    formatos = {}
    with excel() as app, tempfile.TemporaryDirectory() as carpeta:
        libro = app.books.open(str(Path(ruta).resolve()), update_links=False, read_only=True)
        try:
            for hoja in libro.api.Worksheets:
                formatos[hoja.Name] = {ref: _formato_com(hoja.Range(ref)) for ref in formatos_de.get(hoja.Name, ())}
            copia = Path(carpeta) / "copia.xlsm"
            libro.api.SaveAs(str(copia), FileFormat=52)  # xlOpenXMLWorkbookMacroEnabled: conserva todo, también macros
        finally:
            libro.close()
        return _contenido_xml(copia), formatos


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

        resultado = {}
        for nombre, destino in _hojas_xml(z).items():
            hoja = ElementTree.fromstring(z.read(destino))
            celdas, filas, columnas = {}, {}, []
            for fila in hoja.iter(f"{_NS}row"):
                if fila.get("customFormat") in ("1", "true") and fila.get("s") is not None:
                    filas[int(fila.get("r"))] = xfs[int(fila.get("s"))]
            for col in hoja.iter(f"{_NS}col"):
                if col.get("style") is not None:
                    columnas.append((int(col.get("min")), int(col.get("max")), xfs[int(col.get("style"))]))
            for c in hoja.iter(f"{_NS}c"):
                celdas[c.get("r")] = xfs[int(c.get("s", "0"))]
            resultado[nombre] = (celdas, filas, columnas, xfs[0] if xfs else ())
        return resultado


def _estilo_heredado(ref: str, filas: dict, columnas: list, defecto: tuple) -> tuple:
    """Estilo de una celda que no está en el XML: el de su fila si la fila tiene formato, si no el de su columna, si no
    el del libro (así lo resuelve Excel). Al escribir en ella, Excel la crea con ese mismo estilo."""
    fila, columna = _partir(ref)
    if fila in filas:
        return filas[fila]
    for minimo, maximo, estilo in columnas:
        if minimo <= columna <= maximo:
            return estilo
    return defecto


# --- comparación -----------------------------------------------------------------------------------------------------

def comparar_celdas(plantilla: Path, generado: Path, escritas: dict[str, set[str]]) -> list[dict]:
    """Diferencias celda por celda entre el libro generado y la plantilla. Lista vacía = solo cambiaron las celdas escritas
    (en su contenido) y ninguna celda cambió de formato."""
    escritas = {hoja: {r.replace("$", "").upper() for r in refs} for hoja, refs in escritas.items()}
    if Path(plantilla).suffix.lower() in {".xlsx", ".xlsm"}:
        xml = True
        contenido_a, contenido_b = _contenido_xml(plantilla), _contenido_xml(generado)
        formato_a = formato_b = {}
    else:
        xml = False
        formatos_de = {hoja: _vecinas(refs) for hoja, refs in escritas.items()}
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
            (celdas_a, *herencia_a), (celdas_b, *herencia_b) = estilos_a[hoja], estilos_b[hoja]
            for ref in sorted(celdas_a.keys() | celdas_b.keys()):
                antes = celdas_a[ref] if ref in celdas_a else _estilo_heredado(ref, *herencia_a)
                despues = celdas_b[ref] if ref in celdas_b else _estilo_heredado(ref, *herencia_b)
                if antes != despues:
                    diferencias.append({"hoja": hoja, "celda": ref, "propiedad": "formato", "antes": antes, "despues": despues})
    return diferencias
