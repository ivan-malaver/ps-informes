"""Motor de reglas: las reglas viven en archivos YAML editables (reglas/*.yaml), no en el código.

Una regla dice: si la persona está en un rango de edad (opcional) y ciertos campos tienen ciertos valores (`si`),
entonces otros campos deben tener valores permitidos (`entonces`). Los valores se escriben literales o con marcas:
  @fecha_real      fecha AAAA-MM-DD de 1900 en adelante (no un comodín 18xx)
  rango:MIN:MAX    número entre MIN y MAX
  re:EXPRESION     expresión regular
  distinto:VALOR   cualquier valor salvo VALOR
  vacio, no_vacio  celda vacía o con valor
Formas especiales: `cantidad_campos`, `fila_con_dato_real`, `lista` (valores del prevalidador oficial) y `obligatorio`.
`unico` compara varias filas (evaluar_unico) y `archivo` revisa el archivo entregable (evaluar_archivo).
Ciclo de vida (sección 7.3): una regla `candidata` solo informa (advertencia) y una `derogada` no se carga.
"""

import re
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

_FECHA = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
FORMAS = {"cantidad_campos", "lista", "fila_con_dato_real", "pareja", "edad", "rango", "obligatorio", "unico", "archivo"}
_GENERALES = {"codigo", "forma", "campos", "severidad", "mensaje", "correccion", "fuente", "version"}


@dataclass(frozen=True)
class Regla:
    codigo: str
    forma: str
    campos: tuple[int, ...]
    severidad: str
    mensaje: str
    correccion: str
    fuente: str
    version: int
    datos: dict = field(default_factory=dict, compare=False, hash=False)


@dataclass(frozen=True)
class Resultado:
    codigo: str
    severidad: str
    mensaje: str
    campos: tuple[int, ...]
    correccion: str


def cargar_reglas(ruta: Path) -> list[Regla]:
    contenido = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    version = contenido.get("version", 1)
    reglas = []
    for r in contenido["reglas"]:
        if r["severidad"] not in ("critico", "error", "advertencia"):
            raise ValueError(f"La regla {r['codigo']} tiene una severidad desconocida: {r['severidad']}")
        if r["forma"] not in FORMAS:
            raise ValueError(f"La regla {r['codigo']} usa la forma «{r['forma']}», que este programa todavía no sabe "
                             "aplicar. Actualice el programa o deje la regla fuera del archivo.")
        estado = r.get("estado", "vigente")
        if estado == "derogada":
            continue
        severidad = "advertencia" if estado == "candidata" else r["severidad"]
        datos = {k: v for k, v in r.items() if k not in _GENERALES}
        reglas.append(Regla(r["codigo"], r["forma"], tuple(r.get("campos", ())), severidad, r["mensaje"],
                            r["correccion"], r["fuente"], r.get("version", version), datos))
    return reglas


def cargar_listas(ruta: Path) -> dict[int, dict]:
    return {int(k): v for k, v in yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))["campos"].items()}


def _es_fecha_real(valor: str) -> bool:
    m = _FECHA.match(valor or "")
    if not m or int(m[1]) < 1900:
        return False
    try:
        date(int(m[1]), int(m[2]), int(m[3]))
        return True
    except ValueError:
        return False


def _numero(valor: str) -> float | None:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _dato(fila: dict, campo) -> str:
    """Campo por número (planos: 0, "104") o por nombre del diccionario de datos ("persona.documento")."""
    clave = int(campo) if isinstance(campo, int) or str(campo).isdigit() else campo
    valor = fila.get(clave)
    return "" if valor is None else str(valor)


def _cumple(valor: str, esperado) -> bool:
    opciones = esperado if isinstance(esperado, list) else [esperado]
    for opcion in map(str, opciones):
        if opcion == "@fecha_real" and _es_fecha_real(valor):
            return True
        if opcion == "vacio" and not valor.strip():
            return True
        if opcion == "no_vacio" and valor.strip():
            return True
        if opcion.startswith("rango:"):
            _, minimo, maximo = opcion.split(":")
            numero = _numero(valor)
            if numero is not None and float(minimo) <= numero <= float(maximo):
                return True
        elif opcion.startswith("re:") and re.fullmatch(opcion[3:], valor or ""):
            return True
        elif opcion.startswith("distinto:") and valor != opcion[9:]:
            return True
        elif opcion == valor:
            return True
    return False


def edad_a_corte(nacimiento: str, corte: date) -> tuple[int, int, int] | None:
    """(días, meses cumplidos, años cumplidos) a la fecha de corte."""
    if not _es_fecha_real(nacimiento):
        return None
    n = date.fromisoformat(nacimiento)
    meses = (corte.year - n.year) * 12 + corte.month - n.month - (corte.day < n.day)
    return (corte - n).days, meses, meses // 12


def _en_rango(edad: int, rango) -> bool:
    return rango[0] <= edad <= rango[1]


def _resultado(regla: Regla, campos=None) -> Resultado:
    return Resultado(regla.codigo, regla.severidad, regla.mensaje, tuple(campos or regla.campos), regla.correccion)


def _valor_en_lista(valor: str, lista: dict) -> bool:
    tipo, valores = lista.get("tipo"), lista.get("valores", [])
    if valor in valores:
        return True
    if tipo == "Lista":
        return not valores  # una lista vacía en el prevalidador no restringe
    if tipo == "Fecha":
        return _es_fecha_real(valor)
    if tipo == "Resultado":
        return _numero(valor) is not None
    return True  # Codigo y campos libres: el prevalidador solo lista los comodines


def evaluar(reglas: list[Regla], fila: dict[int, str], fecha_corte: str, listas: dict[int, dict]) -> list[Resultado]:
    corte = date.fromisoformat(fecha_corte)
    edad = edad_a_corte(fila.get(9, ""), corte)
    salida = []
    for regla in reglas:
        d = regla.datos
        if regla.forma == "cantidad_campos":
            if sorted(fila) != list(range(d["cantidad"])):
                salida.append(_resultado(regla))
            continue
        if regla.forma == "fila_con_dato_real":
            if not any(_es_fecha_real(v) for c, v in fila.items() if c >= d["desde"]):
                salida.append(_resultado(regla))
            continue
        if regla.forma == "lista":
            fuera = tuple(c for c in sorted(fila) if c in listas and not _valor_en_lista(fila[c], listas[c]))
            if fuera:
                salida.append(_resultado(regla, fuera))
            continue
        if regla.forma in ("unico", "archivo"):
            continue  # se evalúan con evaluar_unico y evaluar_archivo
        if regla.forma == "obligatorio":
            if all(_cumple(_dato(fila, c), v) for c, v in d.get("si", {}).items()):
                faltan = tuple(c for c in regla.campos if not _dato(fila, c).strip()
                               or ("valores" in d and not _cumple(_dato(fila, c), d["valores"])))
                if faltan:
                    salida.append(_resultado(regla, faltan))
            continue
        # pareja, rango y edad: condición de edad (opcional) + condiciones `si` -> valores permitidos `entonces`
        if any(k in d for k in ("edad_dias", "edad_meses", "edad_anios")):
            if edad is None:
                continue
            if "edad_dias" in d and not _en_rango(edad[0], d["edad_dias"]):
                continue
            if "edad_meses" in d and not _en_rango(edad[1], d["edad_meses"]):
                continue
            if "edad_anios" in d and not _en_rango(edad[2], d["edad_anios"]):
                continue
        if all(_cumple(_dato(fila, c), v) for c, v in d.get("si", {}).items()):
            if not all(_cumple(_dato(fila, c), v) for c, v in d["entonces"].items()):
                salida.append(_resultado(regla))
    return salida


def evaluar_unico(regla: Regla, filas: list[dict]) -> list[tuple[int, Resultado]]:
    """Filas (índice desde 0) cuya clave `campos` ya apareció en una fila anterior. Una clave con algún campo vacío no
    se compara: eso lo reporta la regla `obligatorio`."""
    vistas, repetidas = set(), []
    for indice, fila in enumerate(filas):
        clave = tuple(_dato(fila, c) for c in regla.campos)
        if not all(clave):
            continue
        if clave in vistas:
            repetidas.append((indice, _resultado(regla)))
        vistas.add(clave)
    return repetidas


def _con_perfil(patron: str, perfil: dict | None) -> str:
    """Cambia @perfil.CLAVE por el dato del puesto (escapado para la expresión regular)."""
    puesto = (perfil or {}).get("puesto", {})
    for clave in sorted(puesto, key=len, reverse=True):
        patron = patron.replace(f"@perfil.{clave}", re.escape(str(puesto[clave])))
    if "@perfil." in patron:
        raise ValueError(f"La regla necesita un dato del perfil del puesto que no está: {patron}")
    return patron


_EXIGENCIAS = {"codificacion", "bom", "separador", "fin_linea", "linea_vacia_final", "nombre", "largo_maximo_ruta",
               "zip_solo_txt"}


def evaluar_archivo(regla: Regla, ruta: Path, perfil: dict | None = None) -> list[Resultado]:
    """Exigencias (`exigir`) de un archivo entregable: codificacion, bom, separador, fin_linea, linea_vacia_final,
    nombre (re: con @perfil.CLAVE), largo_maximo_ruta y zip_solo_txt. De un zip se revisa el texto que lleva dentro.
    El mensaje dice qué exigencia falló."""
    ruta, exigir, fallas = Path(ruta), regla.datos.get("exigir", {}), []
    if set(exigir) - _EXIGENCIAS:
        raise ValueError(f"La regla {regla.codigo} pide revisar {sorted(set(exigir) - _EXIGENCIAS)} en el archivo, y "
                         "este programa todavía no sabe hacerlo.")
    if "largo_maximo_ruta" in exigir and len(str(ruta)) > exigir["largo_maximo_ruta"]:
        fallas.append("largo_maximo_ruta")
    if "nombre" in exigir and not re.fullmatch(_con_perfil(str(exigir["nombre"]).removeprefix("re:"), perfil), ruta.name):
        fallas.append("nombre")
    contenido = ruta.read_bytes()
    if ruta.suffix.lower() == ".zip":
        with zipfile.ZipFile(ruta) as z:
            nombres = z.namelist()
            if exigir.get("zip_solo_txt") and (len(nombres) != 1 or not nombres[0].lower().endswith(".txt")):
                fallas.append("zip_solo_txt")
            contenido = z.read(nombres[0]) if nombres else b""
    if "bom" in exigir and contenido.startswith(b"\xef\xbb\xbf") != exigir["bom"]:
        fallas.append("bom")
    codificacion = exigir.get("codificacion", "utf-8")
    try:
        texto = contenido.decode(codificacion)
    except UnicodeDecodeError:
        if "codificacion" in exigir:
            fallas.append("codificacion")
        texto = contenido.decode(codificacion, errors="replace")
    if exigir.get("fin_linea") == "CRLF" and re.search(r"(?<!\r)\n|\r(?!\n)", texto):
        fallas.append("fin_linea")
    if exigir.get("linea_vacia_final") is False and re.search(r"(\r?\n){2,}$", texto):
        fallas.append("linea_vacia_final")
    if "separador" in exigir and any(exigir["separador"] not in linea for linea in texto.splitlines() if linea):
        fallas.append("separador")
    if not fallas:
        return []
    return [Resultado(regla.codigo, regla.severidad, f"{regla.mensaje} (falla: {', '.join(fallas)})", regla.campos,
                      regla.correccion)]


def extraer_listas_prevalidador(xlsb: Path) -> dict[int, dict]:
    """Lee la hoja Datos del prevalidador: columna N = campo N, fila 1 = tipo, fila 2 = nombre, debajo los valores
    permitidos y al final el conteo de valores (un número)."""
    from pyxlsb import open_workbook

    with open_workbook(str(xlsb)) as libro, libro.get_sheet("Datos") as hoja:
        filas = [[c.v for c in fila] for fila in hoja.rows()]
    listas = {}
    for campo in range(119):
        columna = [f[campo] for f in filas[2:] if campo < len(f) and f[campo] not in (None, "")]
        if columna and isinstance(columna[-1], float) and columna[-1] == len(columna) - 1:
            columna = columna[:-1]  # el último valor es el conteo
        valores = [str(int(v)) if isinstance(v, float) and v.is_integer() else str(v) for v in columna]
        listas[campo] = {"tipo": filas[0][campo], "valores": valores}
    return listas
