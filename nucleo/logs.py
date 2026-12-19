"""Logs de cargue de Fénix (202) y SIGIRES (gestantes): qué pasó con cada registro y qué regla del programa lo explica.
Un error que ninguna regla explica queda como regla candidata para agregar a reglas/*.yaml."""

import re
from dataclasses import dataclass, field
from pathlib import Path

from nucleo.reglas import Regla


@dataclass(frozen=True)
class ErrorPlataforma:
    registro: int
    campo: int | None
    tipo: str  # CA rechaza el cargue; CE y CD rechazan la línea; WA es alerta
    mensaje: str


@dataclass
class LogPlataforma:
    plataforma: str  # "FENIX" o "SIGIRES"
    radicado: str
    estado: str
    errores: list[ErrorPlataforma] = field(default_factory=list)


@dataclass(frozen=True)
class Explicacion:
    error: ErrorPlataforma
    regla: Regla | None
    mensaje: str
    correccion: str


def _filas(hoja) -> list[tuple]:
    return [f for f in hoja.iter_rows(values_only=True) if any(v not in (None, "") for v in f)]


def leer_log(xlsx: Path) -> LogPlataforma:
    import openpyxl

    # Sin read_only: estos archivos declaran mal el tamaño de la hoja y en ese modo solo se ve la primera fila.
    libro = openpyxl.load_workbook(xlsx, data_only=True)
    resumen = _filas(libro.worksheets[0])
    # Subtítulo: "Resolución 202 de 2021 - Fénix — Generado el ..." o "Sistema de carga de Gestantes MSPS V2 — ..."
    plataforma = "SIGIRES" if "Gestantes" in str(resumen[1][0]) else "FENIX"
    i = next(n for n, f in enumerate(resumen) if f[0] == "RADICADO")
    encabezado, datos = resumen[i], resumen[i + 1]
    radicado, estado = (str(datos[encabezado.index(c)]).strip() for c in ("RADICADO", "ESTADO"))

    errores = []
    hoja = libro["Errores"] if "Errores" in libro.sheetnames else libro.worksheets[1]
    filas = _filas(hoja)
    columnas = {str(t).split(" ")[0]: n for n, t in enumerate(filas[0]) if t}  # Tipo, Registro, Campo, Descripción
    for fila in filas[1:]:
        campo = re.match(r"(?:Campo\s*)?(\d+)", str(fila[columnas["Campo"]] or ""))
        errores.append(ErrorPlataforma(int(fila[columnas["Registro"]]), int(campo[1]) if campo else None,
                                       str(fila[columnas["Tipo"]]).strip(), str(fila[columnas["Descripción"]]).strip()))
    libro.close()
    return LogPlataforma(plataforma, radicado, estado, errores)


def _palabras(texto: str) -> set[str]:
    return {p for p in re.findall(r"\w{4,}", texto.lower())}


def explicar(errores: list[ErrorPlataforma], reglas: list[Regla]) -> list[Explicacion]:
    """Para cada error, la regla del programa sobre el mismo campo que más se parece al mensaje de la plataforma."""
    salida = []
    for error in errores:
        candidatas = [r for r in reglas if error.campo is not None and error.campo in r.campos]
        regla = max(candidatas, key=lambda r: len(_palabras(r.mensaje) & _palabras(error.mensaje)), default=None)
        if regla:
            salida.append(Explicacion(error, regla, regla.mensaje, regla.correccion))
        else:
            donde = f"el campo {error.campo}" if error.campo is not None else "el archivo"
            salida.append(Explicacion(
                error, None,
                f"La plataforma marcó {donde} del registro {error.registro}: {error.mensaje}. "
                "Ninguna regla del programa lo revisa todavía (regla candidata).",
                "Corregir el dato según el mensaje y avisar al administrador para agregar la regla."))
    return salida
