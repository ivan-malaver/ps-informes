"""202 VINCULADO en la plantilla oficial (PS_PUESTO/FORMATOS/202 VINCULADO.xlsx) con filas inventadas: un archivo por
grupo de EPS, el consolidado y el de revisión. Cada archivo entregable pasa por la verificación de integridad."""

import time

import pytest
from openpyxl import load_workbook

from nucleo.base_mes import BaseMes
from nucleo.formatos.f202 import HOJA_APOYO, disposicion, filas_202, generar_202
from test_f202 import CORTE, PERFIL, _persona


def _filas(sin_tipo_en_contributivo=False):
    personas = []
    for i, grupo in enumerate(["NUEVA_EPS", "NUEVA_EPS", "OTRAS_SUBSIDIADO", "OTRAS_CONTRIBUTIVO"]):
        persona = _persona(f"100000000{i + 1}", tipo="" if sin_tipo_en_contributivo and grupo == "OTRAS_CONTRIBUTIVO" else "CC")
        persona.grupo_eps = grupo
        personas.append(persona)
    return filas_202(BaseMes(personas=personas), CORTE, PERFIL, respuestas={("1000000001", 13): "4"})


@pytest.fixture(scope="module")
def plantilla(puesto):
    return puesto / "FORMATOS/202 VINCULADO.xlsx"


@pytest.fixture(scope="module")
def completos(plantilla, tmp_path_factory):
    filas, pendientes = _filas()
    inicio = time.monotonic()
    generados = generar_202(filas, plantilla, tmp_path_factory.mktemp("202"), "OCTUBRE_2026", PERFIL, pendientes)
    return filas, generados, time.monotonic() - inicio


def test_genera_cuatro_archivos_y_revision(completos):
    _, generados, segundos = completos
    assert {g.grupo: g.filas for g in generados} == {"CONSOLIDADO": 4, "NUEVA_EPS": 2, "OTRAS_SUBSIDIADO": 1,
                                                      "OTRAS_CONTRIBUTIVO": 1, "REVISION": 4}
    assert {g.ruta.name for g in generados} >= {"202_VINCULADO_NARINO_OCTUBRE_2026.xlsx",
                                                "202_VINCULADO_NARINO_OCTUBRE_2026_NUEVA_EPS.xlsx"}
    assert all(len(g.huella) == 64 for g in generados)
    print(f"5 archivos en {segundos:.0f} s")


def test_suma_partes_igual_consolidado(completos, plantilla):
    _, generados, _ = completos
    _, inicio, _ = disposicion(plantilla)

    def documentos(g):
        hoja = load_workbook(g.ruta, read_only=True).worksheets[0]
        return sorted(f[4] for f in hoja.iter_rows(min_row=inicio, values_only=True) if f[4])

    por_grupo = {g.grupo: documentos(g) for g in generados}
    partes = sorted(d for g in ("NUEVA_EPS", "OTRAS_SUBSIDIADO", "OTRAS_CONTRIBUTIVO") for d in por_grupo[g])
    assert partes == por_grupo["CONSOLIDADO"]


def test_valores_como_texto_y_columnas_vacias(completos, plantilla):
    filas, generados, _ = completos
    _, inicio, columnas = disposicion(plantilla)
    hoja = load_workbook(next(g.ruta for g in generados if g.grupo == "CONSOLIDADO")).worksheets[0]
    primera = [c.value for c in hoja[inicio]]
    assert [primera[c] for c in columnas] == [filas[0].campos[k] if k != 1 else "1" for k in range(119)]
    assert primera[10] is None and primera[11] is None  # K y L quedan vacías
    assert primera[columnas[9]] == "1980-01-01"  # texto, no fecha de Excel


def test_grupo_con_bloqueante_no_se_genera(plantilla, tmp_path):
    filas, pendientes = _filas(sin_tipo_en_contributivo=True)
    grupos = {g.grupo for g in generar_202(filas, plantilla, tmp_path, "OCTUBRE_2026", PERFIL, pendientes)}
    assert grupos == {"NUEVA_EPS", "OTRAS_SUBSIDIADO", "REVISION"}  # sin contributivo ni consolidado (P-11)


def test_hoja_apoyo_con_origen(completos):
    _, generados, _ = completos
    libro = load_workbook(next(g.ruta for g in generados if g.grupo == "REVISION"))
    apoyo = list(libro[HOJA_APOYO].iter_rows(values_only=True))
    assert apoyo[0] == ("Fila", "Documento", "Campo", "Valor", "Fuente", "Observación")
    assert ("1000000001", 13, "4", "usuario") in {(f[1], f[2], f[3], f[4]) for f in apoyo[1:]}
    assert {f[4] for f in apoyo[1:]} >= {"rips", "historia", "comodin", "usuario"}
    rellenos = {c.fill.fgColor.rgb for fila in libro.worksheets[0].iter_rows() for c in fila if c.fill.fill_type}
    assert "FFFFFF00" in rellenos  # amarillo fuerte = dato manual


def test_entregables_sin_hoja_de_apoyo(completos):
    _, generados, _ = completos
    for g in generados:
        if g.grupo != "REVISION":
            assert HOJA_APOYO not in load_workbook(g.ruta, read_only=True).sheetnames
