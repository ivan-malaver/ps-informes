"""Pendientes: datos que ninguna fuente trae y que alguien del puesto debe responder antes de entregar."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Pendiente:
    documento: str
    campo: int
    dato: str
    formato: str
    fuente_revisada: str
    pregunta: str
    responsable: str
    bloqueante: bool
