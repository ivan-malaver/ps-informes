"""Archivos planos para las plataformas: TXT del 202 para Fénix (Windows-1252 sin BOM, separador |, CRLF), dentro de un
zip con el nombre oficial <código de habilitación>_DDMMAAAA."""

import datetime
import hashlib
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from nucleo.perfil import valor
from nucleo.reglas import Resultado, cargar_listas, cargar_reglas, evaluar, evaluar_archivo

RAIZ = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ArchivoPlano:
    ruta: Path
    tamano: int
    huella: str


def _texto(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, (datetime.datetime, datetime.date)):
        return valor.strftime("%Y-%m-%d")
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def leer_202_diligenciado(xlsx: Path) -> list[list[str]]:
    """Filas del 202 diligenciado: 119 valores por fila, ubicados por la huella del encabezado (AJ-07)."""
    import openpyxl

    from nucleo.formatos.f202 import encabezado_202

    libro = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    filas = list(libro.worksheets[0].iter_rows(values_only=True))
    libro.close()
    inicio, columnas = encabezado_202(filas)
    return [[_texto(fila[c] if c < len(fila) else None) for c in columnas]
            for fila in filas[inicio + 1:] if any(v not in (None, "") for v in fila)]


def txt_fenix(filas: list[list[str]]) -> bytes:
    """Una línea por fila con el consecutivo 1 a N en el campo 1. Un carácter que no existe en Windows-1252 es un error:
    nunca se reemplaza por "?"."""
    salida = bytearray()
    for numero, fila in enumerate(filas, start=1):
        valores = list(fila)
        valores[1] = str(numero)
        for campo, valor in enumerate(valores):
            try:
                valor.encode("cp1252")
            except UnicodeEncodeError:
                raise ValueError(f"El 202 tiene un carácter que Fénix no acepta (línea {numero}, campo {campo}). "
                                 "Escríbalo sin ese carácter, por ejemplo sin tildes especiales.") from None
        salida += ("|".join(valores) + "\r\n").encode("cp1252")
    return bytes(salida)


def validar_fenix(filas: list[list[str]], fecha_corte: str) -> list[tuple[int, Resultado]]:
    """Reglas del 202 sobre cada línea: (número de línea desde 1, resultado). Con un resultado crítico no se entrega."""
    reglas = cargar_reglas(RAIZ / "reglas/202.yaml")
    listas = cargar_listas(RAIZ / "reglas/listas_prevalidador.yaml")
    return [(numero, r) for numero, fila in enumerate(filas, start=1)
            for r in evaluar(reglas, dict(enumerate(fila)), fecha_corte, listas)]


def guardar_zip_fenix(contenido: bytes, carpeta: Path, fecha: date, perfil: dict) -> ArchivoPlano:
    """Guarda el zip y lo revisa con las reglas de forma `archivo` del 202; si falla, lo borra y no se entrega."""
    nombre = f"{valor(perfil, 'puesto.codigo_habilitacion')}_{fecha:%d%m%Y}"
    ruta = Path(carpeta) / f"{nombre}.zip"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{nombre}.txt", contenido)
    fallas = [r for regla in cargar_reglas(RAIZ / "reglas/202.yaml") if regla.forma == "archivo"
              for r in evaluar_archivo(regla, ruta, perfil)]
    if fallas:
        ruta.unlink()
        raise ValueError(f"{fallas[0].mensaje}. {fallas[0].correccion}.")
    datos = ruta.read_bytes()
    return ArchivoPlano(ruta, len(datos), hashlib.sha256(datos).hexdigest())
