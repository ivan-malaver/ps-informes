"""Inventario y comparación con un libro de ejemplo construido aquí, en los cuatro formatos que usa el puesto."""

import datetime
import shutil
import subprocess
import time
from contextlib import contextmanager

import pytest

from nucleo.excel import excel, llenar_plantilla
from nucleo.verificacion import celdas
from nucleo.verificacion import ErrorDeIntegridad, comparar, inventario, verificar
from nucleo.verificacion.celdas import _contenido_xml, _estilo_heredado, _leer_con_excel, comparar_celdas

FORMATOS = {".xlsx": 51, ".xlsm": 52, ".xls": 56, ".xlsb": 50}  # FileFormat de Excel


@pytest.fixture(scope="module")
def ejemplos(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("ejemplos")
    with excel() as app:
        libro = app.books.add()
        datos = libro.sheets[0]
        datos.name = "Datos"
        h = datos.api
        h.Range("A1:C1").Merge()
        h.Range("A5:B6").Merge()
        h.Range("D2").AddComment("nota de prueba")
        h.Hyperlinks.Add(Anchor=h.Range("E2"), Address="https://www.minsalud.gov.co")
        h.Range("F1:F10").FormatConditions.Add(Type=1, Operator=5, Formula1="=5")  # valor de celda mayor que 5
        h.Range("G1:G3").Validation.Add(Type=3, AlertStyle=1, Operator=1, Formula1="SI,NO")  # lista desplegable
        h.Range("H1").Formula = "=1+1"
        h.Range("H2").Formula = "=H1*2"
        h.Shapes.AddShape(1, 300, 100, 60, 30)  # rectángulo
        # COM directo: sheets.add de xlwings falla si antes, en el mismo proceso, se abrió y cerró otro Excel
        hojas = libro.api.Worksheets
        for nombre, visible in (("Protegida", -1), ("Oculta", 0), ("MuyOculta", 2)):
            hoja = hojas.Add(After=hojas(hojas.Count))
            hoja.Name = nombre
            if nombre == "Protegida":
                hoja.Range("B2").Locked = False
                hoja.Protect()
            hoja.Visible = visible
        libro.api.Names.Add("Opciones", "=Datos!$G$1:$G$3")
        rutas = {}
        for ext, formato in FORMATOS.items():
            rutas[ext] = carpeta / f"ejemplo{ext}"
            libro.api.SaveAs(str(rutas[ext]), FileFormat=formato)
        libro.close()
    return rutas


@pytest.mark.parametrize("ext", FORMATOS)
def test_inventario_cuenta_todo(ejemplos, ext):
    inv = inventario(ejemplos[ext])
    datos = inv["hojas"]["Datos"]
    assert datos["combinadas"] == 2  # A1:C1 y A5:B6, cada área una sola vez
    assert datos["comentarios"] == 1
    assert datos["hipervinculos"] == 1
    assert datos["formatos_condicionales"] == 1
    assert datos["celdas_con_lista"] == 3
    assert datos["celdas_con_formula"] == 2
    assert datos["imagenes_y_formas"] == 2  # el rectángulo y la nota (Excel guarda las notas como formas)
    assert datos["protegida"] is False
    assert inv["hojas"]["Protegida"]["protegida"] is True
    assert inv["hojas"]["Oculta"]["visible"] == 0
    assert inv["hojas"]["MuyOculta"]["visible"] == 2
    assert inv["nombres"] == 1
    assert inv["formato_archivo"] == FORMATOS[ext]


@pytest.mark.parametrize("ext", FORMATOS)
def test_llenar_conserva_todo(ejemplos, ext, tmp_path):
    salida = llenar_plantilla(ejemplos[ext], tmp_path / f"lleno{ext}", {"Datos": {"A20": "dato"}, "Protegida": {"B2": "permitido"}})
    assert comparar(inventario(ejemplos[ext]), inventario(salida)) == []


def test_comparar_detecta_perdidas(ejemplos, tmp_path):
    danado = tmp_path / "danado.xlsx"
    shutil.copy2(ejemplos[".xlsx"], danado)
    with excel() as app:
        libro = app.books.open(str(danado))
        libro.sheets["Datos"].api.Range("D2").Comment.Delete()
        libro.sheets["Datos"].api.Range("A1:C1").UnMerge()
        libro.save()
        libro.close()
    with pytest.raises(ErrorDeIntegridad) as error:
        verificar(ejemplos[".xlsx"], danado)
    perdidas = {(d["hoja"], d["propiedad"]) for d in error.value.diferencias}
    assert {("Datos", "comentarios"), ("Datos", "combinadas")} <= perdidas


def _danar(origen, destino, cambio):
    shutil.copy2(origen, destino)
    with excel() as app:
        libro = app.books.open(str(destino))
        cambio(libro.sheets["Datos"].api)
        libro.save()
        libro.close()
    return destino


@pytest.mark.parametrize("ext", FORMATOS)
def test_celdas_detecta_contenido_cambiado_en_celda_no_escrita(ejemplos, ext, tmp_path):
    def cambio(h):
        h.Range("A20").Value = "escrita por el programa"
        h.Range("H2").Formula = "=H1*3"  # no escrita: era =H1*2

    danado = _danar(ejemplos[ext], tmp_path / f"d{ext}", cambio)
    diferencias = comparar_celdas(ejemplos[ext], danado, {"Datos": {"A20"}})
    assert [(d["celda"], d["propiedad"]) for d in diferencias] == [("H2", "contenido")]


@pytest.mark.parametrize("ext", [".xlsx", ".xlsm"])
def test_celdas_detecta_formato_cambiado_lejos_de_lo_escrito(ejemplos, ext, tmp_path):
    danado = _danar(ejemplos[ext], tmp_path / f"d{ext}", lambda h: setattr(h.Range("H1").Font, "Bold", True))
    diferencias = comparar_celdas(ejemplos[ext], danado, {"Datos": {"A20"}})
    assert ("H1", "formato") in [(d["celda"], d["propiedad"]) for d in diferencias]


@pytest.mark.parametrize("ext", FORMATOS)
def test_celdas_detecta_formato_cambiado_en_una_vecina(ejemplos, ext, tmp_path):
    danado = _danar(ejemplos[ext], tmp_path / f"d{ext}", lambda h: setattr(h.Range("B21").Interior, "Color", 255))
    diferencias = comparar_celdas(ejemplos[ext], danado, {"Datos": {"A20"}})
    assert {d["celda"] for d in diferencias} == {"B21"}


def test_celda_ausente_hereda_formato_de_fila_luego_columna_luego_libro():
    # Falso positivo de la etapa 0.1 (tipo A): una celda vacía no está en el XML y su formato es el heredado.
    filas, columnas = {5: "fila5"}, [(1, 3, "colAC")]
    assert _estilo_heredado("B5", filas, columnas, "libro") == "fila5"
    assert _estilo_heredado("B6", filas, columnas, "libro") == "colAC"
    assert _estilo_heredado("D6", filas, columnas, "libro") == "libro"


def _libro_con_celdas(ruta, celdas_xml):
    from openpyxl import Workbook
    import re, zipfile
    libro = Workbook()
    libro.active["A1"] = 0
    libro.save(ruta)
    with zipfile.ZipFile(ruta) as z:
        partes = {n: z.read(n) for n in z.namelist()}
    hoja = partes["xl/worksheets/sheet1.xml"].decode()
    partes["xl/worksheets/sheet1.xml"] = re.sub(r"<sheetData>.*</sheetData>|<sheetData/>",
                                                f"<sheetData>{celdas_xml}</sheetData>", hoja, flags=re.S).encode()
    with zipfile.ZipFile(ruta, "w") as z:
        for n, datos in partes.items():
            z.writestr(n, datos)


def test_formula_compartida_reagrupada_por_excel_no_es_diferencia(tmp_path):
    # Formato_BAI_fiebre_amarilla_2026: Excel movió la maestra del grupo J14:J22 a J15:J22 al guardar.
    fila = '<row r="{0}"><c r="J{0}">{1}</c></row>'
    antes = "".join(fila.format(n, '<f t="shared" ref="J14:J16" si="0">(H14/G14)*100</f>' if n == 14 else '<f t="shared" si="0"/>')
                    for n in (14, 15, 16))
    despues = fila.format(14, "<f>(H14/G14)*100</f>") + "".join(
        fila.format(n, '<f t="shared" ref="J15:J16" si="0">(H15/G15)*100</f>' if n == 15 else '<f t="shared" si="0"/>')
        for n in (15, 16))
    cambiado = despues.replace('<c r="J16"><f t="shared" si="0"/>', '<c r="J16"><f>(H16/G16)*10</f>')
    for nombre, celdas in {"a": antes, "b": despues, "c": cambiado}.items():
        _libro_con_celdas(tmp_path / f"{nombre}.xlsx", celdas)
    a, b, c = (_contenido_xml(tmp_path / f"{n}.xlsx")["Sheet"] for n in "abc")
    assert a == b
    assert a["J16"] == ("fórmula", "(H16/G16)*100", None)
    assert c["J16"] != a["J16"]


@pytest.mark.parametrize("ext", [".xls", ".xlsb"])
def test_formulas_ocultas_en_hoja_protegida_binaria_se_comparan(ext, tmp_path, monkeypatch):
    # Tipo B de la etapa 0.1: por COM Excel no deja leer estas fórmulas, y celda por celda tardaba más de 30 min
    # con PREVALIDADOR.xlsb. Ocultas y visibles intercaladas, como en esa plantilla.
    ruta = tmp_path / f"oculta{ext}"
    with excel() as app:
        libro = app.books.add()
        h = libro.sheets[0].api
        h.Name = "Calc"
        h.Range("B1:AX2000").Formula = "=ROW()"
        h.Range("B1:B2000").FormulaHidden = True
        h.Range("D1:D2000").FormulaHidden = True
        h.Range("C1:C3").Value = "visible"
        h.Protect()
        libro.api.SaveAs(str(ruta), FileFormat=FORMATOS[ext])
        libro.close()
    # El límite mide la lectura, no la espera por el candado "un Excel a la vez" si otra corrida usa Excel.
    inicio = []

    @contextmanager
    def excel_medido():
        with excel() as app:
            inicio.append(time.monotonic())
            yield app

    monkeypatch.setattr(celdas, "excel", excel_medido)
    contenido, _ = _leer_con_excel(ruta, {})
    assert time.monotonic() - inicio[0] < 60
    calc = contenido["Calc"]
    assert calc["C2"] == ("texto", "visible")
    assert calc["B1"][0] == calc["D1"][0] == "fórmula"  # ocultas, pero leídas
    assert len(calc) == 49 * 2000


@pytest.mark.parametrize("ext", FORMATOS)
def test_escribir_una_fecha_conserva_el_formato_de_la_plantilla(ejemplos, ext, tmp_path):
    # Excel pone formato de fecha solo al escribir una fecha; llenar_plantilla lo devuelve al de la plantilla
    # y su verificación celda por celda fallaría si quedara cambiado.
    salida = llenar_plantilla(ejemplos[ext], tmp_path / f"f{ext}", {"Datos": {"C20": datetime.date(2026, 12, 16)}})
    assert comparar_celdas(ejemplos[ext], salida, {"Datos": {"C20"}}) == []  # C20 cambió de contenido, no de formato
    with excel() as app:
        libro = app.books.open(str(salida), read_only=True)
        assert libro.sheets["Datos"].api.Range("C20").NumberFormat == "General"
        libro.close()


def test_celda_combinada_que_no_es_la_primera_se_rechaza(ejemplos, tmp_path):
    # B1 está dentro de A1:C1: Excel descartaría el dato sin avisar.
    with pytest.raises(ValueError, match="A1"):
        llenar_plantilla(ejemplos[".xlsx"], tmp_path / "c.xlsx", {"Datos": {"B1": "se perdería"}})


def _excel_abiertos():
    salida = subprocess.run(["tasklist", "/FI", "IMAGENAME eq EXCEL.EXE", "/NH"], capture_output=True, text=True).stdout
    return salida.upper().count("EXCEL.EXE")


def test_celda_bloqueada_se_rechaza_y_excel_se_cierra(ejemplos, tmp_path):
    antes = _excel_abiertos()
    with pytest.raises(PermissionError):
        llenar_plantilla(ejemplos[".xlsx"], tmp_path / "x.xlsx", {"Protegida": {"C3": "no permitido"}})
    assert _excel_abiertos() == antes, "quedó un Excel abierto en segundo plano"


def test_bloque_se_escribe_y_verifica(ejemplos, tmp_path):
    # Bloque de 3x3 desde A20, con texto que Excel convertiría (fecha, ceros a la izquierda) y una columna vacía.
    from openpyxl import load_workbook

    bloque = [["'2026-10-15", None, "'010203040506"], ["'NONE", None, "'1845-01-01"], ["'70.5", None, "'0"]]
    salida = llenar_plantilla(ejemplos[".xlsx"], tmp_path / "b.xlsx", {"Datos": {"A20": bloque}})
    hoja = load_workbook(salida)["Datos"]
    assert [[c.value for c in fila] for fila in hoja["A20:C22"]] == [
        ["2026-10-15", None, "010203040506"], ["NONE", None, "1845-01-01"], ["70.5", None, "0"]]


def test_bloque_sobre_celda_bloqueada(ejemplos, tmp_path):
    # B2 está desbloqueada y C3 bloqueada: el bloque B2:C3 se rechaza aunque solo una celda esté bloqueada.
    with pytest.raises(PermissionError):
        llenar_plantilla(ejemplos[".xlsx"], tmp_path / "x.xlsx", {"Protegida": {"B2": [["a", "b"], ["c", "d"]]}})


def test_bloque_sobre_area_combinada(ejemplos, tmp_path):
    with pytest.raises(ValueError, match="combinada"):
        llenar_plantilla(ejemplos[".xlsx"], tmp_path / "c.xlsx", {"Datos": {"A4": [["a", "b"], ["c", "d"]]}})
