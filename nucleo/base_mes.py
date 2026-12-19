"""Base del mes: una persona por documento con sus consultas de medicina, cruzadas con la historia del mismo documento
y fecha (cada historia se usa una sola vez), y los hallazgos del cruce. Nunca corrige datos: los reporta."""

import re
import unicodedata
from dataclasses import dataclass, field

from nucleo.historias import Historia, LecturaHistorias
from nucleo.rips import CUPS_MEDICINA, LecturaRips

ENTIDADES_NUEVA_EPS = {"EPS037", "EPS041", "EPSS37", "EPSS41"}  # contributivo y subsidiado (RIPS de octubre)
REGIMEN = {"1": "Contributivo", "2": "Subsidiado", "3": "Vinculado", "4": "Particular", "5": "Otro"}
_DX_DENTAL = re.compile(r"K0\d|K1[0-4]")  # K00-K14: enfermedades de la cavidad bucal


@dataclass
class Atencion:
    fecha: str
    codigo: str
    factura: str
    historia: Historia | None = None
    procedimientos: list[dict] = field(default_factory=list)


@dataclass
class Persona:
    tipo_documento: str
    documento: str
    apellido1: str
    apellido2: str
    nombre1: str
    nombre2: str
    sexo: str
    nacimiento: str | None
    entidad: str
    regimen: str
    grupo_eps: str
    curso_vida: str
    atenciones: list[Atencion] = field(default_factory=list)


@dataclass(frozen=True)
class Hallazgo:
    tipo: str
    documento: str
    fecha: str
    detalle: str


@dataclass
class BaseMes:
    periodo: str = ""  # AAAA-MM
    personas: list[Persona] = field(default_factory=list)
    hallazgos: list[Hallazgo] = field(default_factory=list)


def grupo_eps(entidad: str, tipo_usuario: str) -> str:
    if entidad in ENTIDADES_NUEVA_EPS:
        return "NUEVA_EPS"
    return "OTRAS_CONTRIBUTIVO" if tipo_usuario == "1" else "OTRAS_SUBSIDIADO"


def curso_vida(edad_anios: int) -> str:
    """Cursos de vida de la Res. 3280 de 2018."""
    for limite, nombre in ((5, "Primera infancia"), (11, "Infancia"), (17, "Adolescencia"), (28, "Juventud"), (59, "Adultez")):
        if edad_anios <= limite:
            return nombre
    return "Vejez"


def _edad(us: dict, historia: Historia | None) -> int:
    if historia and historia.edad_anios is not None:
        return historia.edad_anios
    # RIPS: unidad 1 = años, 2 = meses, 3 = días; menos de un año cuenta como 0.
    return int(us.get("edad") or 0) if us.get("unidad_edad") == "1" else 0


def _comparable(texto: str) -> str:
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    return " ".join(sorted(sin_tildes.upper().split()))


def _es_medicina(ac: dict) -> bool:
    if ac["codigo"] not in CUPS_MEDICINA:
        return False
    diagnosticos = [ac.get(c, "") for c in ("dx_principal", "dx_relacionado1", "dx_relacionado2", "dx_relacionado3")]
    diagnosticos = [d for d in diagnosticos if d]
    # Odontología facturada con el código de urgencias (890701): todos sus diagnósticos son dentales.
    return not (ac["codigo"] == "890701" and diagnosticos and all(_DX_DENTAL.match(d) for d in diagnosticos))


def armar_base(rips: LecturaRips, historias: LecturaHistorias, anio: int, mes: int) -> BaseMes:
    base = BaseMes(periodo=f"{anio:04d}-{mes:02d}")
    prefijo = f"{base.periodo}-"
    usuarios = {u["documento"]: u for u in rips.us}
    libres = {(h.documento, h.fecha_atencion): h for h in historias.historias}
    consultas = sorted((ac for ac in rips.ac if _es_medicina(ac)), key=lambda a: (a["documento"], a["fecha"]))
    personas: dict[str, Persona] = {}

    for ac in consultas:
        documento, fecha = ac["documento"], ac["fecha"]
        historia = libres.pop((documento, fecha), None)
        us = usuarios.get(documento, {})
        persona = personas.get(documento)
        if persona is None:
            persona = personas[documento] = Persona(
                tipo_documento=ac["tipo_documento"], documento=documento,
                apellido1=us.get("apellido1", ""), apellido2=us.get("apellido2", ""),
                nombre1=us.get("nombre1", ""), nombre2=us.get("nombre2", ""), sexo=us.get("sexo", ""),
                nacimiento=None, entidad=us.get("entidad", ""), regimen=REGIMEN.get(us.get("tipo_usuario", ""), ""),
                grupo_eps=grupo_eps(us.get("entidad", ""), us.get("tipo_usuario", "")), curso_vida="")
        procedimientos = [ap for ap in rips.ap if ap["documento"] == documento and ap["fecha"].startswith(prefijo)]
        persona.atenciones.append(Atencion(fecha, ac["codigo"], ac["factura"], historia,
                                           procedimientos if not persona.atenciones else []))
        if historia:
            persona.nacimiento = persona.nacimiento or historia.nacimiento or None
            if historia.sexo and persona.sexo and historia.sexo != persona.sexo:
                base.hallazgos.append(Hallazgo("identidad", documento, fecha, "El sexo de la historia no coincide con el de los RIPS (US)"))
            nombre_us = " ".join(filter(None, (persona.nombre1, persona.nombre2, persona.apellido1, persona.apellido2)))
            if historia.nombre and nombre_us and _comparable(historia.nombre) != _comparable(nombre_us):
                base.hallazgos.append(Hallazgo("identidad", documento, fecha, "El nombre de la historia no coincide con el de los RIPS (US)"))
        if not fecha.startswith(prefijo):
            base.hallazgos.append(Hallazgo("otro_mes", documento, fecha, "Consulta de otro mes facturada en los RIPS de este mes"))
        if ac["codigo"] == "890701":
            base.hallazgos.append(Hallazgo("urgencias", documento, fecha, "Consulta de medicina facturada como urgencias (890701)"))

    for persona in personas.values():
        persona.curso_vida = curso_vida(_edad(usuarios.get(persona.documento, {}),
                                              next((a.historia for a in persona.atenciones if a.historia), None)))
        for atencion in persona.atenciones:
            if atencion.historia:
                continue
            otra = next((h for (d, _), h in libres.items() if d == persona.documento), None)
            if otra:  # mismo paciente con historia de otra fecha: no se cruzan, se reporta
                libres.pop((otra.documento, otra.fecha_atencion))
                base.hallazgos.append(Hallazgo("fecha_distinta", persona.documento, atencion.fecha,
                                               f"Los RIPS tienen fecha {atencion.fecha} y la historia {otra.fecha_atencion}"))
            else:
                base.hallazgos.append(Hallazgo("facturada_sin_historia", persona.documento, atencion.fecha,
                                               "Consulta facturada en los RIPS sin historia clínica cargada"))

    for historia in libres.values():
        base.hallazgos.append(Hallazgo("historia_sin_rips", historia.documento, historia.fecha_atencion,
                                       "Historia de medicina sin consulta en los RIPS del mes"))
    base.personas = sorted(personas.values(), key=lambda p: p.documento)
    for persona in base.personas:
        persona.atenciones.sort(key=lambda a: a.fecha)
    return base
