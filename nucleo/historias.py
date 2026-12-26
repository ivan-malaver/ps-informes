"""Lectura de historias clínicas en PDF (Dinámica Gerencial): identidad, ingreso, signos, diagnósticos CIE-11_CIE-10,
exámenes ordenados y resultados con fecha. El texto clínico libre no se guarda."""

import io
import logging
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

registro = logging.getLogger(__name__)
logging.getLogger("pdfminer").setLevel(logging.ERROR)  # pdfminer avisa por cada fuente rara del PDF

# Líneas del encabezado y del pie que se repiten en cada página.
_ENCABEZADO = re.compile(
    r"Hospital Universitario De La Samaritana N|Fecha de Registro:|Historia Clinica Consulta Externa|^\s*Folio:"
    r"|^\s*MEDICINA GENERAL CONSULTA EXTERNA\s*$|Pagina \d+/\d+|^\s*\d+ - CENTRO SALUD|^\s*GIRARDOT\s*$"
    r"|^\s*NAR\w+-\d+ - |LICENCIADO A:")
# El código CIE-10 puede quedar partido en cualquier punto ("M5" + "4.5", "G40" + ".0"): se toma el pedazo y se completa.
_DIAGNOSTICO = re.compile(r"^\s*([0-9A-Z]{2,4}(?:\.[0-9A-Z]{1,3})?)_([A-Z][0-9.]*X?)(.*)$")
_CIE10 = re.compile(r"[A-Z]\d{2}(?:\.[0-9X])?")
_CONTINUACION = re.compile(r"\s*[0-9X.]{1,4}\s*")
_EXAMEN = re.compile(r"^\s*(\d{6}) - (.+?)\s{2,}(?:Cantidad:\s*)?\d+\s*$")
_FECHA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


@dataclass(frozen=True)
class Diagnostico:
    cie11: str
    cie10: str
    descripcion: str
    principal: bool


@dataclass
class Historia:
    archivo: str
    documento: str = ""
    nombre: str = ""
    sexo: str = ""
    nacimiento: str = ""
    fecha_ingreso: str = ""
    hora_ingreso: str = ""
    # Día de la atención: la "Fecha de Registro" del folio. El ingreso puede haberse abierto meses antes.
    fecha_atencion: str = ""
    hora_atencion: str = ""
    edad_anios: int | None = None
    telefono: str = ""
    direccion: str = ""
    procedencia: str = ""
    ocupacion: str = ""
    entidad: str = ""
    regimen: str = ""
    nivel: str = ""
    tipo_historia: str = ""
    finalidad: str = ""
    causa_externa: str = ""
    tas: int | None = None
    tad: int | None = None
    peso: float | None = None
    talla_cm: float | None = None
    imc: float | None = None
    diagnosticos: list[Diagnostico] = field(default_factory=list)
    examenes: list[tuple[str, str]] = field(default_factory=list)
    resultados: list[tuple[str, str]] = field(default_factory=list)
    profesional: str = ""


@dataclass(frozen=True)
class Excluida:
    archivo: str
    documento: str
    fecha: str
    motivo: str


@dataclass
class LecturaHistorias:
    historias: list[Historia] = field(default_factory=list)
    excluidas: list[Excluida] = field(default_factory=list)


def extraer_texto(pdf) -> str:
    """Texto de todas las páginas con la disposición de la hoja; cadena vacía si el PDF no tiene texto (escaneado).
    pdf puede ser una ruta o un archivo abierto en memoria."""
    with pdfplumber.open(pdf) as documento:
        return "\n".join(pagina.extract_text(layout=True) or "" for pagina in documento.pages)


def _iso(fecha: str) -> str:
    m = _FECHA.search(fecha or "")
    return f"{m[3]}-{int(m[2]):02d}-{int(m[1]):02d}" if m else ""


def _numero(valor: str | None) -> float | None:
    try:
        return float(valor.replace(",", ".")) if valor else None
    except ValueError:
        return None


def _entero(valor: str | None) -> int | None:
    numero = _numero(valor)
    return int(numero) if numero is not None else None


def _campo(texto: str, patron: str) -> str:
    m = re.search(patron, texto, re.MULTILINE)
    return m[1].strip() if m and m[1] else ""


def _seccion(lineas: list[str], inicio: str, fin: str) -> list[str]:
    """Líneas entre la que contiene `inicio` y la siguiente que contiene `fin` (expresiones regulares)."""
    dentro, salida = False, []
    for linea in lineas:
        if not dentro and re.search(inicio, linea):
            dentro = True
        elif dentro and re.search(fin, linea):
            break
        elif dentro:
            salida.append(linea)
    return salida


def _diagnosticos(lineas: list[str]) -> list[Diagnostico]:
    salida = []
    seccion = _seccion(lineas, r"^\s*Diagn.sticos\s*$", r"An.lisis y definici.n")
    for i, linea in enumerate(seccion):
        m = _DIAGNOSTICO.match(linea)
        if not m:
            continue
        cie11, codigo, resto = m[1], m[2], m[3]
        if i + 1 < len(seccion) and _CONTINUACION.fullmatch(seccion[i + 1]):
            codigo += seccion[i + 1].strip()
        completo = _CIE10.match(codigo)
        cie10 = completo[0] if completo else codigo
        resto = codigo[len(cie10):] + resto
        principal = bool(re.search(r"\bPpal\b", resto))
        descripcion = re.split(r"\s{2,}|\s+Ppal\b", resto.strip())[0].strip()
        salida.append(Diagnostico(cie11, cie10, descripcion, principal))
    return salida


def _resultados(lineas: list[str]) -> list[tuple[str, str]]:
    salida = []
    for linea in _seccion(lineas, r"Resultados de apoyo Diagnostico", r"Examen Fisico"):
        texto = linea.strip()
        m = re.match(r"(\d{2}/\d{2}/\d{4})\s+(.*)", texto)
        if m:
            salida.append((_iso(m[1]), m[2].strip()))
        elif texto and salida:
            salida[-1] = (salida[-1][0], f"{salida[-1][1]} {texto}")
    return salida


def analizar_texto(texto: str, archivo: str) -> Historia:
    registro_folio = re.search(r"Fecha de Registro:\s*(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", texto)  # está en el encabezado
    lineas = [linea for linea in texto.splitlines() if not _ENCABEZADO.search(linea)]
    limpio = "\n".join(lineas)
    talla = _numero(_campo(limpio, r"Talla(?: metros)?:\s*([\d.,]+)"))
    # Plantilla del programa de crónicos: "Sentado: 145/90". Sin barra solo hay sistólica; la diastólica no se supone.
    sentado = re.search(r"Tensiones:.*?Sentado:\s*(\d{2,3})(?:/(\d{2,3}))?", limpio)
    genero = _campo(limpio, r"Genero:\s*(\w+)")
    ingreso = re.search(r"Fecha de Ingreso:\s*(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", limpio)
    return Historia(
        archivo=archivo,
        documento=_campo(limpio, r"Identificaci.n:\s*(\d+)"),
        nombre=_campo(limpio, r"Nombre del Paciente:\s*(.+?)\s+Identificaci.n:"),
        sexo={"Femenino": "F", "Masculino": "M"}.get(genero, genero[:1]),
        nacimiento=_iso(_campo(limpio, r"Fecha Nacimiento:\s*(\d{1,2}/\d{1,2}/\d{4})")),
        fecha_ingreso=_iso(ingreso[1]) if ingreso else "",
        hora_ingreso=ingreso[2] if ingreso else "",
        fecha_atencion=_iso((registro_folio or ingreso)[1]) if (registro_folio or ingreso) else "",
        hora_atencion=(registro_folio or ingreso)[2] if (registro_folio or ingreso) else "",
        edad_anios=_entero(_campo(limpio, r"Edad:\s*(\d+)\s*A")),
        telefono=_campo(limpio, r"^\s*Tel.fono:\s*(.*?)\s*Direcci.n Residencia:"),
        direccion=_campo(limpio, r"Direcci.n Residencia:\s*(.*?)\s*Cama:"),
        procedencia=_campo(limpio, r"Procedencia:\s*(.*?)\s*Ocupaci.n:"),
        ocupacion=_campo(limpio, r"Ocupaci.n:\s*(.*?)\s*Religi.n:"),
        entidad=_campo(limpio, r"Entidad:\s*(.+?)\s*$"),
        regimen=_campo(limpio, r"Tipo R.gimen:\s*(\S+)"),
        nivel=_campo(limpio, r"Nivel Estrato:\s*(.+?)\s*$"),
        tipo_historia=_campo(limpio, r"Historia Clinica:\s*(.*?)\s*Especialidad:"),
        finalidad=_campo(limpio, r"Finalidad de Consulta:\s*(.+?)\s*$"),
        causa_externa=_campo(limpio, r"Causa Externa:\s*(\S+)"),
        tas=_entero(_campo(limpio, r"Sist.lica:\s*([\d.,]+)")) or (int(sentado[1]) if sentado else None),
        tad=_entero(_campo(limpio, r"Diast.lica:\s*([\d.,]+)")) or (int(sentado[2]) if sentado and sentado[2] else None),
        peso=_numero(_campo(limpio, r"Peso(?: Kg)?:\s*([\d.,]+)")),
        talla_cm=round(talla * 100, 1) if talla is not None and talla < 3 else talla,
        imc=_numero(_campo(limpio, r"Masa Corporal:\s*([\d.,]+)")),
        diagnosticos=_diagnosticos(lineas),
        examenes=[(m[1], m[2].strip()) for m in map(_EXAMEN.match, lineas) if m],
        resultados=_resultados(lineas),
        profesional=_campo(limpio, r"^\s*Profesional\s+(.+?)\s*$"),
    )


def _en_memoria(nombre: str, contenido: bytes):
    fuente = io.BytesIO(contenido)
    fuente.name = Path(nombre).name
    return Path(nombre).name, fuente


def _pdfs(origen: Path | dict[str, bytes]):
    """(nombre, fuente para extraer_texto) de cada PDF de una carpeta (recursiva), de un zip o de archivos en memoria
    ({nombre: contenido}, que pueden ser PDF o zip)."""
    if isinstance(origen, dict):
        for nombre, contenido in origen.items():
            if nombre.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(contenido)) as z:
                    yield from (_en_memoria(n, z.read(n)) for n in z.namelist() if n.lower().endswith(".pdf"))
            elif nombre.lower().endswith(".pdf"):
                yield _en_memoria(nombre, contenido)
        return
    origen = Path(origen)
    if origen.suffix.lower() == ".zip":
        with zipfile.ZipFile(origen) as z:
            nombres = [n for n in z.namelist() if n.lower().endswith(".pdf")]
            contenidos = {n: z.read(n) for n in nombres}
        for n in nombres:
            yield _en_memoria(n, contenidos[n])
    else:
        for ruta in origen.rglob("*"):
            if ruta.suffix.lower() == ".pdf":
                yield ruta.name, ruta


def leer_historias(origen: Path | dict[str, bytes], anio: int, mes: int) -> LecturaHistorias:
    lectura, vistas = LecturaHistorias(), set()
    prefijo_mes = f"{anio:04d}-{mes:02d}-"
    # Los nombres sin sufijo (" (2)", " - copia") van primero: entre duplicadas se conserva la original.
    for nombre, fuente in sorted(_pdfs(origen), key=lambda p: (not Path(p[0]).stem.isdigit(), p[0])):
        try:
            texto = extraer_texto(fuente)
        except Exception as error:  # un PDF dañado no detiene la lectura de los demás (RNF-10)
            registro.warning("No se pudo leer un PDF de historia: %s", type(error).__name__)
            lectura.excluidas.append(Excluida(nombre, "", "", "No se pudo leer"))
            continue
        if not texto.strip():
            lectura.excluidas.append(Excluida(nombre, "", "", "Sin texto (escaneada)"))
            continue
        historia = analizar_texto(texto, nombre)
        motivo = None
        documento_archivo = re.match(r"\d*", Path(nombre).stem)[0]
        if documento_archivo and documento_archivo != historia.documento:
            motivo = "Nombre de archivo distinto al documento"
        elif not historia.fecha_atencion.startswith(prefijo_mes):
            motivo = "Fuera del mes"
        elif (historia.documento, historia.fecha_atencion) in vistas:
            motivo = "Duplicada"
        if motivo:
            lectura.excluidas.append(Excluida(nombre, historia.documento, historia.fecha_atencion, motivo))
            continue
        vistas.add((historia.documento, historia.fecha_atencion))
        lectura.historias.append(historia)
    return lectura
