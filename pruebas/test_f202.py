"""Filas del 202 desde la base del mes con la receta recetas/202.yaml. Datos sintéticos inventados; la prueba real
compara con el 202 de octubre entregado y deja en el registro solo conteos por campo y causa."""

import collections
import re
from pathlib import Path

from nucleo.base_mes import Atencion, BaseMes, Persona
import pytest

from nucleo.formatos.f202 import cargar_receta, encabezado_202, filas_202, valores_laboratorio
from nucleo.historias import Diagnostico, Historia
from nucleo.perfil import cargar_perfil
from nucleo.reglas import cargar_listas, cargar_reglas, evaluar

RAIZ = Path(__file__).resolve().parents[1]
CORTE = "2026-11-10"
PERFIL = cargar_perfil(RAIZ / "config/puestos/254830299025.ejemplo.yaml")


def _persona(documento="1000000001", nacimiento="1980-01-01", sexo="F", historia=True, tipo="CC", **historia_extra):
    datos = dict(archivo=f"{documento}.pdf", documento=documento, nacimiento=nacimiento, sexo=sexo,
                 fecha_atencion="2026-10-15", peso=70.5, talla_cm=160.0)
    datos.update(historia_extra)
    hc = Historia(**datos) if historia else None
    return Persona(tipo_documento=tipo, documento=documento, apellido1="PRUEBA", apellido2="", nombre1="ANA",
                   nombre2="", sexo=sexo, nacimiento=nacimiento if historia else None, entidad="EPSS05",
                   regimen="Subsidiado", grupo_eps="OTRAS_SUBSIDIADO", curso_vida="Adultez",
                   atenciones=[Atencion("2026-10-15", "890201", "F1", hc)])


def _fila(persona, **kwargs):
    filas, pendientes = filas_202(BaseMes(personas=[persona]), CORTE, PERFIL, **kwargs)
    return filas[0], pendientes


def test_receta_cubre_119_campos_una_vez():
    assert sorted(cargar_receta().campos()) == list(range(119))


def test_una_fila_por_persona():
    persona = _persona()
    persona.atenciones.append(Atencion("2026-10-20", "890301", "F2", None))
    filas, _ = filas_202(BaseMes(personas=[persona, _persona("1000000002")]), CORTE, PERFIL)
    assert [(f.documento, f.campos[1]) for f in filas] == [("1000000001", "1"), ("1000000002", "2")]


def test_119_campos_y_constantes():
    fila, _ = _fila(_persona())
    assert sorted(fila.campos) == list(range(119))
    assert (fila.campos[0], fila.campos[2], fila.campos[3], fila.campos[4]) == ("2", "254830299025", "CC", "1000000001")
    assert (fila.campos[6], fila.campos[8], fila.campos[9], fila.campos[10]) == ("NONE", "NONE", "1980-01-01", "F")
    assert (fila.campos[29], fila.campos[30], fila.campos[32]) == ("2026-10-15", "70.5", "160")
    assert fila.origen[4] == "rips" and fila.origen[30] == "historia" and fila.grupo_eps == "OTRAS_SUBSIDIADO"


def test_sin_dato_con_pareja_y_pendiente():
    fila, pendientes = _fila(_persona(peso=None))
    assert (fila.campos[29], fila.campos[30], fila.origen[29], fila.origen[30]) == ("1800-01-01", "999", "comodin", "comodin")
    [pendiente] = pendientes
    assert (pendiente.documento, pendiente.campo, pendiente.formato, pendiente.bloqueante) == ("1000000001", 29, "202", False)
    assert pendiente.pregunta.startswith("¿") and "peso" in pendiente.pregunta


def test_tipo_documento_faltante_bloquea():
    fila, pendientes = _fila(_persona(tipo=""))
    assert fila.campos[3] == ""
    assert [(p.campo, p.bloqueante) for p in pendientes] == [(3, True)]


def test_respuesta_del_usuario():
    fila, pendientes = _fila(_persona(tipo=""), respuestas={("1000000001", 3): "CC"})
    assert (fila.campos[3], fila.origen[3]) == ("CC", "usuario")
    assert pendientes == []


def test_respuesta_de_nacimiento_cambia_lo_que_aplica():
    persona = _persona(historia=False)
    fila, pendientes = _fila(persona, respuestas={("1000000001", 9): "1960-03-01", ("1000000001", 29): "2026-10-15",
                                                   ("1000000001", 30): "60", ("1000000001", 31): "2026-10-15",
                                                   ("1000000001", 32): "150"})
    assert pendientes == []
    assert fila.campos[16] == "21"  # mini-mental: 66 años


def test_peso_y_talla_de_relleno_no_cuentan():
    fila, pendientes = _fila(_persona(peso=1.0, talla_cm=100.0, imc=1.0))
    assert (fila.campos[29], fila.campos[30], fila.campos[32]) == ("1800-01-01", "999", "999")
    assert [p.campo for p in pendientes] == [29, 31]


def test_persona_solo_con_consulta_de_otro_mes_no_va():
    otra = _persona("1000000002")
    otra.atenciones[0].fecha = "2026-09-28"
    filas, _ = filas_202(BaseMes(periodo="2026-10", personas=[_persona(), otra]), CORTE, PERFIL)
    assert [f.documento for f in filas] == ["1000000001"]


def test_tsh_regla_84():
    fila, _ = _fila(_persona(nacimiento="2026-08-05", sexo="M"))
    assert (fila.campos[84], fila.campos[85]) == ("1845-01-01", "0")
    assert (fila.campos[37], fila.campos[69]) == ("21", "1800-01-01")  # tamizaje auditivo neonatal: menor de un año


def test_gestante_por_diagnostico():
    fila, _ = _fila(_persona(nacimiento="2000-01-01", diagnosticos=[Diagnostico("JA65", "Z34.8", "X", True)]))
    assert (fila.campos[14], fila.campos[58], fila.campos[33], fila.campos[103]) == ("1", "2026-10-15", "1800-01-01", "1800-01-01")


def test_laboratorios_de_la_historia():
    texto = ("hemograma: hemoglobina 13.9, hto 40.2, colesterol total 194, creatinina 0.64, glucosa 96, colesterol hdl 50, "
             "ldl 120, trigliceridos 150, hemoglobina glicosilada 5.3%")
    assert valores_laboratorio(texto) == {"hemoglobina": "13.9", "creatinina": "0.64", "glicemia": "96", "hdl": "50",
                                          "ldl": "120", "trigliceridos": "150"}
    fila, _ = _fila(_persona(resultados=[("2026-08-20", texto)]))
    assert (fila.campos[105], fila.campos[57], fila.origen[57]) == ("2026-08-20", "96", "historia")
    assert (fila.campos[103], fila.campos[104]) == ("2026-08-20", "13.9")


def test_cop_de_odontologia():
    fila, _ = _fila(_persona(), cop={"1000000001": ("2026-10-03", "010203040506")})
    assert (fila.campos[76], fila.campos[102], fila.origen[102]) == ("2026-10-03", "010203040506", "cop")


def test_filas_cumplen_reglas():
    reglas, listas = cargar_reglas(RAIZ / "reglas/202.yaml"), cargar_listas(RAIZ / "reglas/listas_prevalidador.yaml")
    personas = [_persona("1000000001", "2026-08-05", "M"), _persona("1000000002", "2021-03-01"),
                _persona("1000000003", "2000-01-01", diagnosticos=[Diagnostico("JA65", "Z34.8", "X", True)]),
                _persona("1000000004", "1965-06-01", "M"), _persona("1000000005", "1940-06-01")]
    filas, _ = filas_202(BaseMes(personas=personas), CORTE, PERFIL)
    for fila in filas:
        assert evaluar(reglas, fila.campos, CORTE, listas) == [], fila.documento


# --- Comparación con el 202 de octubre entregado ---
LABORATORIOS = {105: 57, 72: 92, 111: 95, 118: 98, 106: 107, 103: 104}  # fecha de toma -> resultado
GESTACION = {14, 33, 35, 51, 56, 58, 59, 60, 61, 80, 81, 82, 83, 103, 104}
# Campos que lo entregado llenó con datos que no están en los RIPS ni en las historias (p. ej. el riesgo cardiovascular
# del programa de crónicos o la agudeza visual): la app pone el comodín.
FUERA_DE_FUENTES = {13, 18, 19, 23, 27, 28, 40, 52, 62, 63, 112, 113, 114, 117}


def _real(valor: str) -> bool:
    return bool(re.fullmatch(r"(19|20)\d\d-\d\d-\d\d", valor))


def _igual(a: str, b: str) -> bool:
    try:
        return a == b or float(a) == float(b)
    except ValueError:
        return False


def _causa(campo: int, entregado: list[str], fila) -> str:
    e, origen = entregado[campo], fila.origen[campo]
    if fila.campos[9] == "":
        return "falta dato: fecha de nacimiento (pendiente bloqueante)"
    if entregado[10] != fila.campos[10]:  # también cambian los campos que dependen del sexo
        return "fuentes en desacuerdo: sexo de la historia frente a los RIPS (hallazgo de identidad)"
    if campo in GESTACION and entregado[14] != fila.campos[14]:
        return "fuentes en desacuerdo: gestación según el diagnóstico de la historia"
    if campo == 102 and fila.campos[76] == "1800-01-01":
        return "regla posterior a octubre: R202-COP-1800 (sin fecha de salud bucal el COP es 21)"
    if campo == 76 and _real(e):
        return "regla posterior a octubre: R202-COP-REAL (fecha real exige COP real, que no está en las fuentes)"
    if campo in (88, 89, 90) and e == "999":
        return "regla posterior a octubre: R202-CUELLO-21 (además 999 no está en la lista del campo 88)"
    if campo in (84, 85):
        return "regla posterior a octubre: R202-TSH-2-DIAS"
    if campo == 104 and e == "998" and fila.campos[103].startswith("18"):
        return "regla posterior a octubre: R202-HB-SIN-FECHA (sin fecha de hemoglobina el resultado es 0)"
    fecha = campo if campo in LABORATORIOS else next((f for f, r in LABORATORIOS.items() if r == campo), None)
    if fecha is not None:
        if fila.origen[fecha] == "historia":
            return "error del entregado: no reportó el resultado que trae la historia"
        if _real(entregado[fecha]):
            return "regla posterior a octubre: R202-LAB (fecha real sin resultado real; era la fecha de la orden)"
    if campo in FUERA_DE_FUENTES or (campo in (29, 30, 31, 32) and origen == "comodin"):
        return "dato fuera de las fuentes: lo entregado tiene un valor que no está en los RIPS ni en la historia"
    if campo in (29, 30, 31, 32) and origen == "historia":
        return "error del entregado: descartó la medida que trae la historia"
    return "sin clasificar"


def comparar_202(filas, xlsx: Path) -> tuple[collections.Counter, list[str]]:
    """Conteo por (causa, campo) de las diferencias con el 202 entregado, y el texto del registro (sin datos personales)."""
    import openpyxl

    libro = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    entregado = {}
    for fila in list(libro.worksheets[0].iter_rows(values_only=True))[1:]:
        if any(v not in (None, "") for v in fila):
            valores = ["" if v is None else str(v) for i, v in enumerate(fila) if i not in (10, 11)]  # K y L vacías
            entregado[valores[4]] = valores
    libro.close()
    app = {f.documento: f for f in filas}
    conteo = collections.Counter()
    for documento in sorted(set(app) & set(entregado)):
        for campo in range(119):
            if campo != 1 and not _igual(app[documento].campos[campo], entregado[documento][campo]):
                conteo[(_causa(campo, entregado[documento], app[documento]), campo)] += 1
    lineas = ["202 de octubre de 2026: filas de la app frente al 202 entregado. Solo conteos; sin datos personales.",
              f"Personas: app {len(app)}, entregado {len(entregado)}, en los dos {len(set(app) & set(entregado))}, "
              f"solo en la app {len(set(app) - set(entregado))}, solo en lo entregado {len(set(entregado) - set(app))}.",
              "Solo en la app: consultas facturadas sin historia cargada (la app las incluye y pide los datos que faltan).",
              "Solo en lo entregado: historias sin consulta en los RIPS (hallazgo historia_sin_rips de la base del mes).",
              "", "causa | campo | diferencias"]
    lineas += [f"{causa} | {campo} | {n}" for (causa, campo), n in sorted(conteo.items())]
    return conteo, lineas


def test_octubre_real(puesto):
    from nucleo.base_mes import armar_base
    from nucleo.historias import leer_historias
    from nucleo.rips import leer_rips

    mes = puesto / "DOCUEMNTACION DILIGENCIADA Y ENVIADA/02. OCTUBRE 2026/10-11-2026"
    base = armar_base(leer_rips(mes / "rips"), leer_historias(mes / "HISTORIAS CLINICAS OCT 26", 2026, 10), 2026, 10, PERFIL)
    filas, _ = filas_202(base, CORTE, PERFIL)
    conteo, lineas = comparar_202(filas, mes / "diligenciados ia 10-11-2026/202_VINCULADO_NARINO_OCTUBRE_2026.xlsx")
    (RAIZ / "docs/fase-1/registros/202_octubre.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    sin_clasificar = {campo: n for (causa, campo), n in conteo.items() if causa == "sin clasificar"}
    assert sin_clasificar == {}, sin_clasificar
    assert not any(c.startswith("error de la app") for c, _ in conteo)


def test_encabezado_por_huella():
    # Título en la primera fila, encabezado en la segunda, columnas vacías y campos 10 y 11 intercambiados (AJ-07).
    titulos = [f"{c}. Campo {c}" for c in range(119)]
    titulos[10], titulos[11] = "11 OTRO", "10 GENERO"
    filas = [("202 VINCULADO",), tuple(titulos[:10] + [None, None] + titulos[10:])]
    indice, columnas = encabezado_202(filas)
    assert indice == 1 and columnas[9] == 9 and columnas[10] == 13 and columnas[11] == 12 and columnas[118] == 120
    with pytest.raises(ValueError, match="plantilla oficial del 202"):
        encabezado_202([tuple(titulos[:50])])


def test_lab_sin_dato_formato():
    # LAB-10 / AJ-09: los grupos de laboratorio de la receta usan el código «sin dato» del 202 de reglas/laboratorios.yaml.
    import yaml

    tabla = yaml.safe_load((RAIZ / "reglas/laboratorios.yaml").read_text(encoding="utf-8"))["sin_dato_por_formato"]["202"]
    revisados = 0
    for grupo in cargar_receta().grupos:
        fuente = (grupo.get("dato") or {}).get("fuente", "")
        if not fuente.startswith("laboratorio:"):
            continue
        examen = fuente.removeprefix("laboratorio:")
        campo_fecha = next(c for c, v in grupo["dato"].items() if v == "fecha")
        campo_valor = next(c for c, v in grupo["dato"].items() if v == "valor")
        resultado = tabla.get("excepciones", {}).get(examen, {}).get("resultado", tabla["resultado"])
        assert grupo["sin_dato"] == {campo_fecha: tabla["fecha"], campo_valor: resultado}, examen
        assert grupo["no_aplica"] == {campo_fecha: tabla["no_aplica_fecha"], campo_valor: tabla["no_aplica_resultado"]}, examen
        revisados += 1
    assert revisados == 6
