"""Lectura de RIPS en archivos de texto (Res. 3374 de 2000): CT, AC, AP, US y AF, en latin-1 y separados por coma."""

import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

CUPS_MEDICINA = {"890201", "890301", "890701"}  # consulta de medicina general, primera vez, control y urgencias

CAMPOS = {
    "AC": ("factura", "prestador", "tipo_documento", "documento", "fecha", "autorizacion", "codigo", "finalidad",
           "causa_externa", "dx_principal", "dx_relacionado1", "dx_relacionado2", "dx_relacionado3", "tipo_dx",
           "valor", "cuota_moderadora", "valor_neto"),
    "AP": ("factura", "prestador", "tipo_documento", "documento", "fecha", "autorizacion", "codigo", "ambito",
           "finalidad", "personal", "dx_principal", "dx_relacionado", "complicacion", "forma_acto", "valor"),
    "US": ("tipo_documento", "documento", "entidad", "tipo_usuario", "apellido1", "apellido2", "nombre1", "nombre2",
           "edad", "unidad_edad", "sexo", "departamento", "municipio", "zona"),
    "AF": ("prestador", "razon_social", "tipo_id", "nit", "factura", "fecha_factura", "fecha_inicio", "fecha_final",
           "entidad", "nombre_entidad", "contrato", "plan", "poliza", "copago", "comision", "descuentos", "valor_neto"),
}
FECHAS = {"fecha", "fecha_factura", "fecha_inicio", "fecha_final"}


@dataclass(frozen=True)
class Envio:
    ct: str
    fecha_remision: str
    declarados: dict[str, int]


@dataclass
class LecturaRips:
    ac: list[dict] = field(default_factory=list)
    ap: list[dict] = field(default_factory=list)
    us: list[dict] = field(default_factory=list)
    af: list[dict] = field(default_factory=list)
    envios: list[Envio] = field(default_factory=list)
    problemas: list[str] = field(default_factory=list)
    repetidos: list[dict] = field(default_factory=list)


def _fecha(valor: str) -> str:
    """dd/mm/aaaa -> AAAA-MM-DD; lo que no tenga esa forma se deja igual para que la revisión lo detecte."""
    partes = valor.split("/")
    return f"{partes[2]}-{partes[1]}-{partes[0]}" if len(partes) == 3 else valor


def _lineas(contenido: bytes) -> list[str]:
    return [linea for linea in contenido.decode("latin-1").splitlines() if linea.strip()]


def _archivos(origen: Path | dict[str, bytes]) -> dict[str, bytes]:
    """{"AC000001": contenido} desde una carpeta, un zip o archivos en memoria ({nombre: contenido}, como los entrega
    el servidor sin dejarlos en claro en disco); el nombre va sin extensión y en mayúsculas."""
    if isinstance(origen, dict):
        salida = {}
        for nombre, contenido in origen.items():
            if nombre.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(contenido)) as z:
                    salida |= {Path(n).stem.upper(): z.read(n) for n in z.namelist() if n.lower().endswith(".txt")}
            elif nombre.lower().endswith(".txt"):
                salida[Path(nombre).stem.upper()] = contenido
        return salida
    origen = Path(origen)
    if origen.suffix.lower() == ".zip":
        with zipfile.ZipFile(origen) as z:
            return {Path(n).stem.upper(): z.read(n) for n in z.namelist() if n.lower().endswith(".txt")}
    return {f.stem.upper(): f.read_bytes() for f in origen.iterdir() if f.suffix.lower() == ".txt"}


def clave_negocio(registro: dict) -> tuple:
    return (registro["factura"], registro["tipo_documento"], registro["documento"], registro["fecha"], registro["codigo"])


def leer_rips(origen: Path | dict[str, bytes]) -> LecturaRips:
    archivos = _archivos(origen)
    lectura = LecturaRips()
    for nombre in sorted(archivos):
        tipo = nombre[:2]
        if tipo == "CT":
            filas = [linea.split(",") for linea in _lineas(archivos[nombre])]
            lectura.envios.append(Envio(nombre, _fecha(filas[0][1]) if filas else "", {f[2].upper(): int(f[3]) for f in filas}))
        elif tipo in CAMPOS:
            for linea in _lineas(archivos[nombre]):
                registro = dict(zip(CAMPOS[tipo], (v.strip() for v in linea.split(","))))
                for campo in FECHAS & registro.keys():
                    registro[campo] = _fecha(registro[campo])
                registro["archivo"] = nombre
                getattr(lectura, tipo.lower()).append(registro)

    for envio in lectura.envios:
        for nombre, anunciados in envio.declarados.items():
            if nombre not in archivos:
                if anunciados:
                    lectura.problemas.append(f"Falta el archivo {nombre} que anuncia {envio.ct}")
                continue
            encontrados = len(_lineas(archivos[nombre]))
            if encontrados != anunciados:
                lectura.problemas.append(f"{nombre} tiene {encontrados} registros y el {envio.ct} anuncia {anunciados}")

    vistos = set()
    for registro in lectura.ac + lectura.ap:
        clave = (registro["archivo"][:2], *clave_negocio(registro))
        if clave in vistos:
            lectura.repetidos.append(registro)
        vistos.add(clave)
    return lectura
