"""Perfil del puesto (RF-73) y P-30: ningún dato del puesto escrito en el código (RF-74)."""

import re
from pathlib import Path

import pytest
import yaml

from nucleo.perfil import cargar_perfil, para_nombre_archivo, valor

RAIZ = Path(__file__).resolve().parents[1]
EJEMPLO = RAIZ / "config/puestos/254830299025.ejemplo.yaml"
# Código fuente y contenido nacional; config/, pruebas/ y reglas/ (contenido por niveles) quedan fuera.
CARPETAS_CODIGO = ["nucleo", "recetas", "empaquetado", "apps/puesto/servidor", "apps/puesto/pantallas/src", "apps/central"]
EXTENSIONES = {".py", ".yaml", ".ts", ".html", ".ps1", ".iss", ".md"}


def test_carga_el_ejemplo():
    perfil = cargar_perfil(EJEMPLO)
    assert valor(perfil, "puesto.codigo_habilitacion") == "254830299025"
    assert para_nombre_archivo(valor(perfil, "puesto.municipio")) == "NARINO"


def test_perfil_incompleto_dice_que_falta(tmp_path):
    ruta = tmp_path / "incompleto.yaml"
    ruta.write_text("puesto: {nombre: Puesto de prueba, municipio: X}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="codigo_habilitacion, nit_prestador, eps, grupos_formatos_por_eps"):
        cargar_perfil(ruta)
    with pytest.raises(ValueError, match="puesto.dane"):
        valor({"puesto": {}}, "puesto.dane")


def _cadenas_del_puesto() -> set[str]:
    perfil = yaml.safe_load(EJEMPLO.read_text(encoding="utf-8"))
    p = perfil["puesto"]
    cadenas = {p["codigo_habilitacion"], p["nit_prestador"], p["dane_municipio"], p["municipio"],
               para_nombre_archivo(p["municipio"]), p["institucion"], perfil["responsable_formatos"]["nombre"]}
    cadenas |= {x["nombre"] for x in perfil["profesionales"]}
    for eps in perfil["eps"]:
        cadenas.add(eps["nombre"])
        cadenas |= {c for codigos in eps["codigos_rips"].values() for c in codigos}
    return {c for c in cadenas if c}


def test_p30_sin_datos_del_puesto_en_el_codigo():
    patrones = [re.compile(rf"(?<![\w]){re.escape(c)}(?![\w])", re.IGNORECASE) for c in _cadenas_del_puesto()]
    hallados = []
    for carpeta in CARPETAS_CODIGO:
        for ruta in (RAIZ / carpeta).rglob("*"):
            if ruta.suffix not in EXTENSIONES or "node_modules" in ruta.parts or not ruta.is_file():
                continue
            texto = ruta.read_text(encoding="utf-8", errors="replace")
            hallados += [f"{ruta.relative_to(RAIZ)}: {p.pattern}" for p in patrones if p.search(texto)]
    assert not hallados, "Datos del puesto en el código (deben ir en el perfil):\n" + "\n".join(hallados)
