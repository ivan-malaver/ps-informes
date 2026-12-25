"""Filas del 202 (Res. 202 de 2021): una por persona atendida en medicina, con los 119 campos según recetas/202.yaml.
Lo que ninguna fuente trae va con el comodín del prevalidador y su pareja; si la receta lo pide, queda un pendiente."""

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

from nucleo.base_mes import BaseMes, Persona
from nucleo.pendientes import Pendiente
from nucleo.perfil import para_nombre_archivo, valor
from nucleo.reglas import Resultado, cargar_listas, cargar_reglas, edad_a_corte, evaluar

RAIZ = Path(__file__).resolve().parents[2]
_GESTANTE = re.compile(r"O\d|Z3[345]|Z32\.1")  # CIE-10: capítulo O, supervisión de embarazo, embarazo confirmado
_NUMERO = r"[\s:=]*(\d+(?:[.,]\d+)?)"
# shortcut: expresiones sobre el texto libre de "Resultados de apoyo"; si un examen viene escrito de otra forma no se
# toma y va el comodín. Ampliar con los textos que no se reconozcan.
_LABORATORIOS = {
    "hemoglobina": r"\bh\w{0,2}moglobina",  # "hemoglobina glicosilada 5.3" no cuenta: después del nombre no hay número
    "glicemia": r"\b(?:glucosa|glicemia)(?:\s+basal)?",
    "ldl": r"\b(?:colesterol\s+)?ldl",
    "hdl": r"\b(?:colesterol\s+)?hdl",
    "trigliceridos": r"\btrigl[ií]c[eé]ridos",
    "creatinina": r"\bcreat(?:inina)?",
}


@dataclass
class Fila202:
    documento: str
    grupo_eps: str
    campos: dict[int, str]
    origen: dict[int, str]  # "rips", "historia", "comodin", "usuario", "cop" o "fijo" (constante o "no aplica")
    resultados: list[Resultado] = field(default_factory=list)


@dataclass(frozen=True)
class Receta:
    fijos: dict[int, str]
    datos: dict[int, dict]
    grupos: list[dict]

    def campos(self) -> list[int]:
        salida = list(self.fijos) + list(self.datos)
        for grupo in self.grupos:
            salida += list(grupo["sin_dato"])
        return salida


def cargar_receta(ruta: Path = RAIZ / "recetas/202.yaml") -> Receta:
    contenido = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    receta = Receta({int(k): str(v) for k, v in contenido["fijos"].items()},
                    {int(k): v for k, v in contenido["datos"].items()}, contenido["grupos"])
    for grupo in receta.grupos:
        grupo["sin_dato"] = {int(k): str(v) for k, v in grupo["sin_dato"].items()}
        grupo["no_aplica"] = {int(k): str(v) for k, v in grupo["no_aplica"].items()}
        if set(grupo["sin_dato"]) != set(grupo["no_aplica"]):
            raise ValueError(f"Receta del 202: el grupo {grupo['nombre']} no tiene los mismos campos en sin_dato y no_aplica")
    campos = receta.campos()
    if sorted(campos) != list(range(119)):
        raise ValueError("Receta del 202: cada campo de 0 a 118 debe aparecer una sola vez")
    return receta


def valores_laboratorio(texto: str) -> dict[str, str]:
    salida = {}
    for examen, patron in _LABORATORIOS.items():
        m = re.search(patron + _NUMERO, texto, re.IGNORECASE)
        if m:
            salida[examen] = m[1].replace(",", ".")
    return salida


def _numero(valor: float) -> str:
    return f"{valor:g}"


def _fuentes(persona: Persona, cop: dict) -> dict[str, dict]:
    """Datos de la persona para los grupos de la receta: fuente -> {"fecha", "valor"}."""
    salida = {}
    atenciones = sorted(persona.atenciones, key=lambda a: a.fecha)
    historias = [a.historia for a in atenciones if a.historia]
    for h in historias:  # la última atención con dato manda
        relleno = h.imc is not None and 0 < h.imc < 10  # "Peso 1 Kg, Talla 1,00": valores de relleno, no medidas
        if h.peso and not relleno:
            salida["peso"] = {"fecha": h.fecha_atencion, "valor": _numero(h.peso)}
        if h.talla_cm and not relleno:
            salida["talla"] = {"fecha": h.fecha_atencion, "valor": _numero(round(h.talla_cm))}
        if any(_GESTANTE.match(d.cie10) for d in h.diagnosticos):
            salida["gestante"] = {"valor": "1"}
        for fecha, texto in sorted(h.resultados):
            for examen, valor in valores_laboratorio(texto).items():
                salida[f"laboratorio:{examen}"] = {"fecha": fecha, "valor": valor}
    if atenciones:
        salida["consulta"] = {"fecha": atenciones[-1].fecha}
    if persona.documento in cop:
        fecha, valor = cop[persona.documento]
        salida["cop"] = {"fecha": fecha, "valor": valor}
    return salida


def _aplica(condicion: dict, sexo: str, edad: tuple[int, int, int] | None, gestante: bool) -> bool:
    if "sexo" in condicion and condicion["sexo"] != sexo:
        return False
    if condicion.get("gestante") and not gestante:
        return False
    for clave, posicion in (("edad_dias", 0), ("edad_meses", 1), ("edad_anios", 2)):
        if clave in condicion:
            if edad is None or not condicion[clave][0] <= edad[posicion] <= condicion[clave][1]:
                return False
    return True


def _origen_fuente(fuente: str) -> str:
    return {"consulta": "rips", "cop": "cop"}.get(fuente, "historia")


def _fila(receta: Receta, persona: Persona, consecutivo: int, corte: date, cop: dict,
          respuestas: dict) -> tuple[Fila202, list[Pendiente]]:
    doc = persona.documento
    campos, origen, pendientes = {}, {}, []

    def pendiente(campo: int, dato: str, p: dict):
        pendientes.append(Pendiente(doc, campo, dato, "202", p["fuente"], p["pregunta"], p["responsable"], p.get("bloquea", False)))

    for campo, valor in receta.fijos.items():
        campos[campo], origen[campo] = valor, "fijo"
    for campo, d in receta.datos.items():
        valor = str(consecutivo) if d["dato"] == "consecutivo" else (getattr(persona, d["dato"]) or "")
        campos[campo] = valor or d.get("vacio", "")
        origen[campo] = "fijo" if d["dato"] == "consecutivo" else ("historia" if d["dato"] == "nacimiento" else "rips")
        if not valor and "pendiente" in d:
            pendiente(campo, d["dato"], d["pendiente"])

    # Lo que la persona respondió sobre sexo, nacimiento o gestación cambia qué grupos aplican.
    sexo = respuestas.get((doc, 10), campos[10])
    edad = edad_a_corte(respuestas.get((doc, 9), campos[9]), corte)
    fuentes = _fuentes(persona, cop)
    gestante = respuestas.get((doc, 14), fuentes.get("gestante", {}).get("valor")) == "1"
    if gestante and "consulta" in fuentes:
        fuentes["control_prenatal"] = fuentes["consulta"]
    for grupo in receta.grupos:
        dato = grupo.get("dato", {})
        encontrado = fuentes.get(dato.get("fuente"))
        if encontrado:
            for campo, clave in dato.items():
                if campo != "fuente":
                    campos[int(campo)], origen[int(campo)] = encontrado[clave], _origen_fuente(dato["fuente"])
            for campo in set(grupo["sin_dato"]) - {int(c) for c in dato if c != "fuente"}:
                campos[campo], origen[campo] = grupo["sin_dato"][campo], "comodin"
        elif _aplica(grupo["aplica"], sexo, edad, gestante):
            for campo, valor in grupo["sin_dato"].items():
                campos[campo], origen[campo] = valor, "comodin"
            if "pendiente" in grupo:
                pendiente(min(grupo["sin_dato"]), grupo["nombre"], grupo["pendiente"])
        else:
            for campo, valor in grupo["no_aplica"].items():
                campos[campo], origen[campo] = valor, "fijo"

    for (documento, campo), valor in respuestas.items():
        if documento == doc:
            campos[campo], origen[campo] = valor, "usuario"
    pendientes = [p for p in pendientes if (doc, p.campo) not in respuestas]
    return Fila202(doc, persona.grupo_eps, dict(sorted(campos.items())), origen), pendientes


def filas_202(base: BaseMes, fecha_corte: str, perfil: dict, cop: dict[str, tuple[str, str]] | None = None,
              respuestas: dict[tuple[str, int], str] | None = None) -> tuple[list[Fila202], list[Pendiente]]:
    """cop: documento -> (fecha de la atención de salud bucal, COP de 12 dígitos).
    respuestas: (documento, campo) -> valor que dio la persona del puesto."""
    receta = cargar_receta()
    for campo, fijo in receta.fijos.items():
        if fijo.startswith("@perfil."):
            receta.fijos[campo] = valor(perfil, fijo.removeprefix("@perfil."))
    reglas, listas = cargar_reglas(RAIZ / "reglas/202.yaml"), cargar_listas(RAIZ / "reglas/listas_prevalidador.yaml")
    corte = date.fromisoformat(fecha_corte)
    filas, pendientes = [], []
    # Solo personas con alguna consulta del mes: la de otro mes facturada ahora ya se reportó en su mes.
    personas = [p for p in base.personas if any(a.fecha.startswith(base.periodo) for a in p.atenciones)]
    for numero, persona in enumerate(personas, start=1):
        fila, suyos = _fila(receta, persona, numero, corte, cop or {}, respuestas or {})
        fila.resultados = evaluar(reglas, fila.campos, fecha_corte, listas)
        filas.append(fila)
        pendientes += suyos
    return filas, pendientes


# --- 202 VINCULADO en la plantilla oficial ---

HOJA_APOYO = "APOYO (BORRAR ANTES DE ENVIAR)"
# RF-18 (ARGB): salmón = verificar, amarillo fuerte = manual.
SALMON = "FFF8CBAD"
AMARILLO_FUERTE = "FFFFFF00"


@dataclass(frozen=True)
class Generado:
    formato: str
    grupo: str  # "CONSOLIDADO", un grupo del perfil del puesto, o "REVISION" (todas las filas con colores y hoja de apoyo; no se entrega)
    ruta: Path
    filas: int
    huella: str


_TITULO_CAMPO = re.compile(r"\s*(\d{1,3})(?!\d)")  # "0. Tipo De Registro", "10 GENERO", "16- Resultado", "24Resultado"


def encabezado_202(filas: list[tuple]) -> tuple[int, list[int]]:
    """Huella del encabezado (RF-36, AJ-07): la fila (desde 0, entre las 10 primeras) cuyos títulos empiezan con los
    números de campo 0 a 118, y la columna (desde 0) de cada campo según su número, no según su posición."""
    for indice, fila in enumerate(filas[:10]):
        columnas = {}
        for columna, titulo in enumerate(fila):
            m = _TITULO_CAMPO.match(str(titulo)) if isinstance(titulo, str) else None
            if m:
                columnas.setdefault(int(m[1]), columna)
        if sorted(columnas) == list(range(119)):
            return indice, [columnas[c] for c in range(119)]
    raise ValueError("No se encontró el encabezado del 202: en las 10 primeras filas no hay una con los títulos de los "
                     "campos 0 a 118. Revise que el archivo sea la plantilla oficial del 202.")


def disposicion(plantilla: Path) -> tuple[str, int, list[int]]:
    """Hoja de datos, fila donde empiezan los datos (la siguiente a la última con contenido) y columna (desde 0) de cada
    campo 0 a 118 según la huella del encabezado (las columnas sin título, K y L en la plantilla actual, se saltan)."""
    import openpyxl

    libro = openpyxl.load_workbook(plantilla, read_only=True)
    hoja = libro.sheetnames[0]
    filas = list(libro.worksheets[0].iter_rows(values_only=True))
    libro.close()
    _, columnas = encabezado_202(filas)
    ultima = max(i for i, f in enumerate(filas) if any(v not in (None, "") for v in f))
    return hoja, ultima + 2, columnas


def _bloque(filas: list[Fila202], columnas: list[int]) -> list[list]:
    bloque = []
    for numero, fila in enumerate(filas, start=1):
        valores = {**fila.campos, 1: str(numero)}  # consecutivo propio de cada archivo
        linea = [None] * (columnas[-1] + 1)
        for campo, columna in enumerate(columnas):
            linea[columna] = "'" + valores[campo]  # ' = texto: Excel no convierte fechas, códigos ni ceros a la izquierda
        bloque.append(linea)
    return bloque


def _huella(ruta: Path) -> str:
    import hashlib

    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def _revision(ruta: Path, filas: list[Fila202], columnas: list[int], inicio: int, pendientes: list[Pendiente]) -> None:
    from nucleo.verificacion.celdas import _letras

    preguntas = {(p.documento, p.campo): p.pregunta for p in pendientes}
    colores, apoyo = {SALMON: [], AMARILLO_FUERTE: []}, [["Fila", "Documento", "Campo", "Valor", "Fuente", "Observación"]]
    for i, fila in enumerate(filas):
        avisos = {c: r.mensaje for r in fila.resultados for c in r.campos}
        for campo, valor in fila.campos.items():
            observacion = avisos.get(campo) or preguntas.get((fila.documento, campo), "")
            ref = f"{_letras(columnas[campo] + 1)}{inicio + i}"
            if fila.origen[campo] == "usuario":
                colores[AMARILLO_FUERTE].append(ref)
            elif observacion:
                colores[SALMON].append(ref)
            if fila.origen[campo] != "fijo" or observacion:
                apoyo.append([inicio + i, fila.documento, campo, valor, fila.origen[campo], observacion])
    _marcar_revision(ruta, colores, apoyo)


def _marcar_revision(ruta: Path, colores: dict[str, list[str]], apoyo: list[list]) -> None:
    """Colores y hoja de apoyo con openpyxl, después de que Excel llenó y verificó el archivo. El de revisión no se
    entrega; hacerlo por COM dejaba a xlwings apuntando a un Excel cerrado y fallaban las siguientes aperturas."""
    import openpyxl
    from openpyxl.styles import PatternFill

    libro = openpyxl.load_workbook(ruta)
    hoja = libro.worksheets[0]
    for color, refs in colores.items():
        relleno = PatternFill("solid", fgColor=color)
        for ref in refs:
            hoja[ref].fill = relleno
    hoja_apoyo = libro.create_sheet(HOJA_APOYO)
    for fila in apoyo:
        hoja_apoyo.append(fila)
    libro.save(ruta)


def generar_202(filas: list[Fila202], plantilla: Path, carpeta: Path, mes_texto: str, perfil: dict,
                pendientes: list[Pendiente] = ()) -> list[Generado]:
    """Un archivo por grupo de EPS y el consolidado, cada uno verificado contra la plantilla (RF-16, RF-21). Una fila con
    resultado crítico (por ejemplo, sin tipo de documento) no se escribe y su grupo y el consolidado no se generan.
    Además, un archivo _REVISION con todas las filas, los colores de RF-18 y la hoja de apoyo con la fuente de cada dato."""
    from nucleo.excel import llenar_plantilla

    hoja, inicio, columnas = disposicion(plantilla)
    base = f"202_VINCULADO_{para_nombre_archivo(valor(perfil, 'puesto.municipio'))}_{mes_texto}"
    grupos_perfil = perfil["grupos_formatos_por_eps"]
    bloqueada = {f.documento for f in filas if any(r.severidad == "critico" for r in f.resultados)}
    grupos = {"CONSOLIDADO": filas, **{g: [f for f in filas if f.grupo_eps == g] for g in grupos_perfil}}
    generados = []
    for grupo, suyas in grupos.items():
        if not suyas or any(f.documento in bloqueada for f in suyas):
            continue
        ruta = Path(carpeta) / (f"{base}.xlsx" if grupo == "CONSOLIDADO" else f"{base}_{grupo}.xlsx")
        llenar_plantilla(plantilla, ruta, {hoja: {f"A{inicio}": _bloque(suyas, columnas)}})
        generados.append(Generado("202", grupo, ruta, len(suyas), _huella(ruta)))
    partes = sum(g.filas for g in generados if g.grupo in grupos_perfil)
    consolidado = next((g.filas for g in generados if g.grupo == "CONSOLIDADO"), None)
    if consolidado is not None and consolidado != partes:
        raise ValueError(f"RF-21: el consolidado tiene {consolidado} filas y la suma de los grupos {partes}")
    if filas:
        ruta = Path(carpeta) / f"{base}_REVISION.xlsx"
        llenar_plantilla(plantilla, ruta, {hoja: {f"A{inicio}": _bloque(filas, columnas)}})
        _revision(ruta, filas, columnas, inicio, list(pendientes))
        generados.append(Generado("202", "REVISION", ruta, len(filas), _huella(ruta)))
    return generados
