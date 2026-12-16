import threading

from openpyxl import load_workbook

from nucleo.excel import escribir_celdas


def test_escribe_y_relee(tmp_path):
    ruta = escribir_celdas(tmp_path / "prueba.xlsx", {"A1": "Puesto Nariño", "B2": 254830299025})
    hoja = load_workbook(ruta).active
    assert hoja["A1"].value == "Puesto Nariño"
    assert hoja["B2"].value == 254830299025


def test_funciona_desde_otro_hilo(tmp_path):
    # El servidor atiende cada pedido en un hilo distinto: Excel debe funcionar ahí también.
    errores = []

    def tarea():
        try:
            escribir_celdas(tmp_path / "hilo.xlsx", {"A1": "ok"})
        except Exception as e:
            errores.append(e)

    hilo = threading.Thread(target=tarea)
    hilo.start()
    hilo.join()
    assert not errores
    assert load_workbook(tmp_path / "hilo.xlsx").active["A1"].value == "ok"
