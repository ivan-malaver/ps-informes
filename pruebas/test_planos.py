"""TXT del 202 para Fénix: Windows-1252 sin BOM, separador |, CRLF, consecutivo 1 a N y zip con el nombre oficial.
P-08 usa el TXT del radicado 18832 aceptado por Fénix (PS_PUESTO/../FORMATOS); el resto, filas inventadas."""

import zipfile
from datetime import date

import pytest

from nucleo.planos import guardar_zip_fenix, leer_202_diligenciado, txt_fenix, validar_fenix
from test_f202 import PERFIL
from test_reglas import _fila

NOVIEMBRE = "DOCUEMNTACION DILIGENCIADA Y ENVIADA/03. NOVIEMBRE 2026/ENTREGA_NOVIEMBRE_2026_PS_NARINO/" \
            "ENTREGA_NOVIEMBRE_2026/2_FORMATOS_DILIGENCIADOS/202_VINCULADO_NARINO_NOVIEMBRE_2026.xlsx"


def _lista(fila: dict[int, str]) -> list[str]:
    return [fila[c] for c in sorted(fila)]


def test_p08_radicado_18832(puesto):
    esperado = zipfile.ZipFile(puesto.parent / "FORMATOS/254830299025_10122026.zip").read("254830299025_10122026.txt")
    filas = [linea.split("|") for linea in esperado.decode("cp1252").split("\r\n") if linea]
    for fila in filas:
        fila[1] = "99"  # el consecutivo lo pone txt_fenix
    assert txt_fenix(filas) == esperado
    # El TXT son las 58 filas de Nueva EPS del 202 de noviembre, en el mismo orden (corregidas después a mano con las
    # reglas de Fénix que hoy aplica la receta; ver docs/fase-1/decisiones-pendientes.md, D-06).
    diligenciado = leer_202_diligenciado(puesto / NOVIEMBRE)
    assert {len(f) for f in diligenciado} == {119}
    documentos_txt = [f[4] for f in filas]
    assert [f[4] for f in diligenciado if f[4] in set(documentos_txt)] == documentos_txt


def test_txt_ansi_con_enie():
    contenido = txt_fenix([_lista(_fila(c5="MUÑOZ")), _lista(_fila())])
    assert b"|MU\xd1OZ|" in contenido
    assert not contenido.startswith(b"\xef\xbb\xbf")
    lineas = contenido.split(b"\r\n")
    assert len(lineas) == 3 and lineas[-1] == b""  # cada línea termina en CRLF
    assert [l.split(b"|")[1] for l in lineas[:2]] == [b"1", b"2"]


def test_zip_fenix_cumple_regla_archivo(puesto, tmp_path):
    from pathlib import Path

    from nucleo.reglas import cargar_reglas, evaluar_archivo

    reglas = cargar_reglas(Path(__file__).resolve().parents[1] / "reglas/202.yaml")
    regla = next(r for r in reglas if r.codigo == "R202-ARCHIVO")
    assert evaluar_archivo(regla, puesto.parent / "FORMATOS/254830299025_10122026.zip", PERFIL) == []  # aceptado
    with pytest.raises(ValueError, match="no cumple el formato"):
        guardar_zip_fenix(b"2|1|x\n", tmp_path, date(2026, 12, 10), PERFIL)  # LF en vez de CRLF
    assert list(tmp_path.iterdir()) == []  # el zip malo no queda


def test_zip_solo_txt(tmp_path):
    archivo = guardar_zip_fenix(b"2|1|x\r\n", tmp_path, date(2026, 12, 10), PERFIL)
    assert archivo.ruta.name == "254830299025_10122026.zip"
    with zipfile.ZipFile(archivo.ruta) as z:
        assert z.namelist() == ["254830299025_10122026.txt"]
        assert z.read("254830299025_10122026.txt") == b"2|1|x\r\n"
    assert archivo.tamano == archivo.ruta.stat().st_size and len(archivo.huella) == 64


def test_no_entrega_con_critico():
    tres_meses = _lista(_fila(nacimiento="2026-09-01", c84="1800-01-01", c85="21"))
    corta = _lista(_fila())[:118]
    resultados = validar_fenix([tres_meses, corta], "2026-12-10")
    assert (1, "error") in {(n, r.severidad) for n, r in resultados if r.codigo == "R202-TSH-2-DIAS"}
    assert (2, "critico") in {(n, r.severidad) for n, r in resultados if r.codigo == "R202-119-CAMPOS"}


def test_caracter_fuera_de_ansi():
    with pytest.raises(ValueError, match="línea 1, campo 5"):
        txt_fenix([_lista(_fila(c5="NGUYỄN"))])
