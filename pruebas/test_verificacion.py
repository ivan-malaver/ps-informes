"""Inventario y comparación con un libro de ejemplo construido aquí, en los cuatro formatos que usa el puesto."""

import shutil
import subprocess

import pytest

from nucleo.excel import excel, llenar_plantilla
from nucleo.verificacion import ErrorDeIntegridad, comparar, inventario, verificar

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
        protegida = libro.sheets.add("Protegida", after=datos)
        protegida.api.Range("B2").Locked = False
        protegida.api.Protect()
        libro.sheets.add("Oculta", after=protegida).api.Visible = 0
        libro.sheets.add("MuyOculta", after=libro.sheets["Oculta"]).api.Visible = 2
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
