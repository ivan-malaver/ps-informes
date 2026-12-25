"""El catálogo de reglas carga completo, sin códigos repetidos y con los campos obligatorios (sección 7 de los requerimientos)."""

from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
REGLAS = RAIZ / "reglas"
NO_SON_REGLAS = {"listas_prevalidador.yaml", "indicadores.yaml", "metas_terapeuticas.yaml"}
OBLIGATORIOS = {"codigo", "forma", "severidad", "mensaje", "correccion", "fuente"}
SEVERIDADES = {"critico", "error", "advertencia"}
FORMAS = {
    "cantidad_campos", "lista", "fila_con_dato_real", "pareja", "edad", "rango",  # existentes
    "obligatorio", "unico", "clasificacion", "cruce", "suma_partes", "formula_control", "columna_mes",
    "archivo", "texto_prohibido", "plausibilidad", "fechas_ordenadas", "evidencia", "alcance",  # nuevas (3.0)
}
CAMPOS_FICHA = {"codigo", "nombre", "area", "perspectiva", "objetivo", "numerador", "denominador", "formula", "unidad",
                "meta", "umbral", "sentido", "tipo", "periodicidad", "fuente", "responsable_medir", "responsable_dato",
                "referencia_normativa"}


def _archivos_de_reglas():
    return sorted(p for p in REGLAS.glob("*.yaml") if p.name not in NO_SON_REGLAS)


def _reglas(ruta: Path) -> list[dict]:
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return datos.get("reglas") or datos.get("tablas") or []


@pytest.mark.parametrize("ruta", _archivos_de_reglas(), ids=lambda p: p.name)
def test_cada_regla_tiene_lo_obligatorio(ruta):
    for regla in _reglas(ruta):
        faltan = OBLIGATORIOS - regla.keys() - ({"mensaje", "correccion", "severidad"} if ruta.name == "clasificacion.yaml" else set())
        assert not faltan, f"{ruta.name} {regla.get('codigo')}: faltan {sorted(faltan)}"
        assert regla["forma"] in FORMAS, f"{regla['codigo']}: forma desconocida {regla['forma']}"
        if "severidad" in regla:
            assert regla["severidad"] in SEVERIDADES, f"{regla['codigo']}: severidad {regla['severidad']}"


def test_codigos_unicos_en_todo_el_catalogo():
    vistos = {}
    for ruta in _archivos_de_reglas():
        for regla in _reglas(ruta):
            assert regla["codigo"] not in vistos, f"{regla['codigo']} está en {vistos.get(regla['codigo'])} y en {ruta.name}"
            vistos[regla["codigo"]] = ruta.name


def test_reglas_vigentes_nuevas_tienen_prueba():
    for ruta in _archivos_de_reglas():
        if ruta.name == "202.yaml":  # anterior a la 3.0: sus pruebas están en test_reglas_202
            continue
        for regla in _reglas(ruta):
            if regla.get("estado", "vigente") == "vigente" and ruta.name != "clasificacion.yaml":
                assert regla.get("prueba"), f"{regla['codigo']} está vigente sin prueba"


def test_fichas_de_indicadores_completas():
    datos = yaml.safe_load((REGLAS / "indicadores.yaml").read_text(encoding="utf-8"))
    codigos = set()
    for ficha in datos["indicadores"]:
        faltan = CAMPOS_FICHA - ficha.keys()
        assert not faltan, f"{ficha.get('codigo')}: faltan {sorted(faltan)}"
        assert ficha["sentido"] in {"MAYOR", "MENOR"} and ficha["tipo"] in {"MES", "ACUM"}
        assert ficha["perspectiva"] in datos["perspectivas"]
        assert ficha["codigo"] not in codigos
        codigos.add(ficha["codigo"])
    assert len(codigos) == 48


def test_metas_terapeuticas_suman_100():
    datos = yaml.safe_load((REGLAS / "metas_terapeuticas.yaml").read_text(encoding="utf-8"))
    for programa, metas in datos["programas"].items():
        assert sum(m["puntos"] for m in metas) == 100, programa
