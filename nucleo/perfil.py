"""Perfil del puesto (RF-73): código de habilitación, municipio, EPS con sus códigos RIPS y grupos de los formatos. Nada
del puesto se escribe en el código (RF-74): todo sale de config/puestos/<código>.yaml."""

import unicodedata
from pathlib import Path

import yaml

OBLIGATORIOS = ("codigo_habilitacion", "nombre", "municipio", "nit_prestador")


def cargar_perfil(ruta: Path) -> dict:
    ruta = Path(ruta)
    perfil = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
    puesto = perfil.get("puesto") or {}
    faltan = [c for c in OBLIGATORIOS if not str(puesto.get(c) or "").strip()]
    if not perfil.get("eps"):
        faltan.append("eps")
    if not perfil.get("grupos_formatos_por_eps"):
        faltan.append("grupos_formatos_por_eps")
    if faltan:
        raise ValueError(f"Al perfil del puesto ({ruta.name}) le falta: {', '.join(faltan)}. Complételo en Administración.")
    return perfil


def valor(perfil: dict, clave: str) -> str:
    """Valor del perfil por su ruta con puntos, por ejemplo "puesto.codigo_habilitacion" (marca @perfil.CLAVE)."""
    dato = perfil
    for parte in clave.split("."):
        if not isinstance(dato, dict) or parte not in dato:
            raise ValueError(f"El perfil del puesto no tiene el dato «{clave}». Complételo en Administración.")
        dato = dato[parte]
    return str(dato)


def grupo_eps(perfil: dict, entidad: str, tipo_usuario: str) -> str:
    """Grupo de los formatos por EPS: la EPS con archivo propio va en su grupo; las demás, por régimen (RIPS tipo de
    usuario 1 = contributivo)."""
    for eps in perfil["eps"]:
        if eps.get("archivo_propio") and any(entidad in codigos for codigos in eps["codigos_rips"].values()):
            return eps["grupo"]
    return "OTRAS_CONTRIBUTIVO" if tipo_usuario == "1" else "OTRAS_SUBSIDIADO"


def para_nombre_archivo(texto: str) -> str:
    """Mayúsculas sin tildes ni espacios, para nombres de archivo: "Peñón Alto" -> "PENON_ALTO"."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return "_".join(sin_tildes.upper().split())
