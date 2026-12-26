import threading

import pytest

from openpyxl import load_workbook

from nucleo.excel import escribir_celdas


def test_escribe_y_relee(tmp_path):
    ruta = escribir_celdas(tmp_path / "prueba.xlsx", {"A1": "Puesto Nariño", "B2": 254830299025})
    hoja = load_workbook(ruta).active
    assert hoja["A1"].value == "Puesto Nariño"
    assert hoja["B2"].value == 254830299025


def test_pedidos_simultaneos_esperan_su_turno(tmp_path):
    # Antes fallaba con 0x80080005 cuando dos pedidos abrían Excel a la vez.
    errores = []

    def tarea(n):
        try:
            escribir_celdas(tmp_path / f"simultaneo{n}.xlsx", {"A1": n})
        except Exception as e:
            errores.append(e)

    hilos = [threading.Thread(target=tarea, args=(n,)) for n in range(3)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert not errores
    assert [load_workbook(tmp_path / f"simultaneo{n}.xlsx").active["A1"].value for n in range(3)] == [0, 1, 2]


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


def test_ruta_muy_larga_para_excel_avisa_antes_de_abrir(tmp_path):
    from nucleo.excel import llenar_plantilla

    plantilla = tmp_path / "p.xlsx"
    plantilla.write_bytes(b"")
    larga = tmp_path / ("c" * 120) / ("d" * 120) / "salida.xlsx"
    with pytest.raises(ValueError, match="ruta muy larga para Excel"):
        llenar_plantilla(plantilla, larga, {})
    assert not larga.exists()
