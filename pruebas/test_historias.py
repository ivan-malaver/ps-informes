"""Lector de historias clínicas en PDF (Dinámica Gerencial). El texto sintético copia la estructura que entrega
pdfplumber con layout=True; todos los datos son inventados. La prueba real lee octubre de PS_PUESTO."""

import collections
import unicodedata
from pathlib import Path

import pytest

from nucleo import historias
from nucleo.historias import Diagnostico, analizar_texto, leer_historias

ENCABEZADO = """\
                 Hospital Universitario De La Samaritana Nº Historia Clínica 1000000001
                                                    Fecha de Registro: {fecha} 15:00
                    Historia Clinica Consulta Externa
                                                    Folio:                   2
                    MEDICINA GENERAL CONSULTA EXTERNA
                                                                         Pagina {pagina}/1
                 08 - CENTRO SALUD NARIÑO - HOSPITAL SAN RAFAL
                                 GIRARDOT
                           NAR410H-1 - MEDICINA GENERAL
"""

PAGINA_1 = """\
   Datos Personales Nombre del Paciente: ANA MARIA PRUEBA UNO Identificación: {documento}
   Genero: Femenino Fecha Nacimiento: 25/02/1996 3:12:31 Edad: 30 Años \\ 7 Meses \\ 18 Días Estado Civil: UnionLibre
   Teléfono: 3000000000    Dirección Residencia: VEREDA DE PRUEBA Cama:
   Procedencia:NARIÑO         Ocupación: HOGAR              Religión:
   Datos de Afiliación Entidad: RS002 - SALUD TOTAL ENTIDAD PROMOTORA DE SALUD DEL REGIMEN SUBSIDIADO-GIRARDOT
   Tipo Régimen: Subsidiado           Nivel Estrato: NIVEL I SUBSIDIADO
   Datos del Ingreso: Nombre del Acudiente:        Teléfono del Acudiente: 3111111111
   Dirección Acudiente:                               Ingreso: 2000000001
   Nombre del acompañante:                     Telefono del acompañante:
   Fecha de Ingreso: {fecha} 14:28 Causa Externa: Enfermedad_general Finalidad de Consulta:Tratamiento
   Historia Clinica: Control Especialidad: 106
    Hemoclasificación: A+ El paciente tiene algún tipo de discapacidad ? No Visual (Ciego)
   Motivo de consulta:
   "texto libre de prueba"
   Resultados de apoyo Diagnostico
   09/10/2026 eco tejidos blandos region de prueba: estudio dentro de parametros normales
   segunda linea del mismo resultado
   20/09/2026 hemoglobina 13,5
                                  Examen Fisico
   Estado General: Bueno
   Signos Vitales
   Sistólica: 115 mmHg Diastólica: 70 mmHg Media: 85 Frecuencia Cardiaca: 74 L*m
   Frecuencia respiratoria: 18 R*m Peso: 70,90 Kg Talla: 1,56 metros Indice De Masa Corporal: 29,0 Kg/m2
   Dolor:          Temperatura: 36
   Hallazgos del examen Fisico
    LICENCIADO A: [E.S.E. HOSPITAL UNIVERSITARIO DE LA SAMARITANA] NIT [800000000-5]
"""

PAGINA_2 = """\
   cabeza: normocéfalo
                                  Diagnósticos
     Código                        Descripción                    Dx Principal
   {diagnostico}
   Análisis y definición de la conducta
   texto libre de prueba
    LICENCIADO A: [E.S.E. HOSPITAL UNIVERSITARIO DE LA SAMARITANA] NIT [800000000-5]
"""

PAGINA_3 = """\
                                  Medicamentos
            Nombre                                Cantidad                Duración (días) Administración
   METRONIDAZOL 500mg TABLETA                       14                    7           Oral
                                    Exámenes
                                                        Nombre                        Cantidad
   892901 - TOMA NO QUIRURGICA DE MUESTRA O TEJIDO VAGINAL PARA ESTUDIO CITOLOGICO                                  1
   908890 - DETECCION VIRUS DEL PAPILOMA HUMANO POR PRUEBAS MOLECULARES (ESPECIFICO)                                1
                                  Solicitud de Patologias
   898001 - ESTUDIO DE COLORACION BASICA EN CITOLOGIA DE LIQUIDO CORPORAL O SECRECION                    Cantidad: 1
   Profesional           MEDICO DE PRUEBA UNO
   Registro Profesional  0000000
"""

DX_SIMPLE = "GA0Z_N76.8 TRASTORNOS INFLAMATORIOS DEL APARATO GENITAL FEMENINO, SIN ESPECIFICACION      Ppal F"
DX_PARTIDO = "FB56.2_M79.MIALGIA                                            Ppal F\n      1"


def _texto(documento="1000000001", fecha="15/10/2026", diagnostico=DX_SIMPLE):
    return (ENCABEZADO.format(pagina=1, fecha=fecha) + PAGINA_1.format(documento=documento, fecha=fecha)
            + ENCABEZADO.format(pagina=2, fecha=fecha) + PAGINA_2.format(diagnostico=diagnostico)
            + ENCABEZADO.format(pagina=3, fecha=fecha) + PAGINA_3)


def test_identidad_y_signos():
    h = analizar_texto(_texto(), "1000000001.pdf")
    assert (h.documento, h.nombre, h.sexo, h.nacimiento) == ("1000000001", "ANA MARIA PRUEBA UNO", "F", "1996-02-25")
    assert (h.fecha_ingreso, h.hora_ingreso, h.edad_anios) == ("2026-10-15", "14:28", 30)
    assert (h.tas, h.tad, h.peso, h.talla_cm, h.imc) == (115, 70, 70.9, 156.0, 29.0)
    assert (h.telefono, h.direccion, h.procedencia, h.ocupacion) == ("3000000000", "VEREDA DE PRUEBA", "NARIÑO", "HOGAR")
    assert h.entidad.startswith("RS002 - SALUD TOTAL")
    assert (h.regimen, h.nivel) == ("Subsidiado", "NIVEL I SUBSIDIADO")
    assert (h.tipo_historia, h.finalidad, h.causa_externa) == ("Control", "Tratamiento", "Enfermedad_general")
    assert h.profesional == "MEDICO DE PRUEBA UNO"


def test_diagnostico_cie11_cie10():
    h = analizar_texto(_texto(), "1000000001.pdf")
    assert h.diagnosticos == [Diagnostico("GA0Z", "N76.8", "TRASTORNOS INFLAMATORIOS DEL APARATO GENITAL FEMENINO, SIN ESPECIFICACION", True)]


def test_diagnostico_partido_en_dos_lineas():
    h = analizar_texto(_texto(diagnostico=DX_PARTIDO), "1000000001.pdf")
    assert h.diagnosticos == [Diagnostico("FB56.2", "M79.1", "MIALGIA", True)]


def test_varios_diagnosticos_y_principal():
    dx = "CA00_J00.X RINOFARINGITIS AGUDA      \n   QA42.0_Z34.0 SUPERVISION DE EMBARAZO NORMAL       Ppal F"
    h = analizar_texto(_texto(diagnostico=dx), "1000000001.pdf")
    assert [(d.cie10, d.principal) for d in h.diagnosticos] == [("J00.X", False), ("Z34.0", True)]


def test_examenes_ordenados():
    h = analizar_texto(_texto(), "1000000001.pdf")
    assert h.examenes == [
        ("892901", "TOMA NO QUIRURGICA DE MUESTRA O TEJIDO VAGINAL PARA ESTUDIO CITOLOGICO"),
        ("908890", "DETECCION VIRUS DEL PAPILOMA HUMANO POR PRUEBAS MOLECULARES (ESPECIFICO)"),
        ("898001", "ESTUDIO DE COLORACION BASICA EN CITOLOGIA DE LIQUIDO CORPORAL O SECRECION"),
    ]


def test_resultados_con_fecha():
    h = analizar_texto(_texto(), "1000000001.pdf")
    assert h.resultados == [
        ("2026-10-09", "eco tejidos blandos region de prueba: estudio dentro de parametros normales segunda linea del mismo resultado"),
        ("2026-09-20", "hemoglobina 13,5"),
    ]


def test_encabezado_repetido_no_duplica():
    h = analizar_texto(_texto(), "1000000001.pdf")
    assert len(h.diagnosticos) == 1 and h.fecha_ingreso == "2026-10-15" and h.documento == "1000000001"


TEXTOS = {
    "1000000001.pdf": _texto("1000000001", "15/10/2026"),
    "1000000004.pdf": _texto("1000000004", "20/09/2026"),
    "1000000005.pdf": _texto("1000000005", "21/10/2026"),
    "1000000005 (2).pdf": _texto("1000000005", "21/10/2026"),
    "1000000002.pdf": _texto("1000000003", "22/10/2026"),
    "1000000006.pdf": "   \n  ",
}


def test_excluidas(tmp_path, monkeypatch):
    for nombre in TEXTOS:
        (tmp_path / nombre).write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(historias, "extraer_texto", lambda pdf: TEXTOS[Path(pdf.name).name])
    lectura = leer_historias(tmp_path, 2026, 10)
    motivos = sorted(e.motivo for e in lectura.excluidas)
    assert motivos == ["Duplicada", "Fuera del mes", "Nombre de archivo distinto al documento", "Sin texto (escaneada)"]
    assert sorted(h.archivo for h in lectura.historias) == ["1000000001.pdf", "1000000005.pdf"]


def test_excluidas_en_memoria_y_en_zip(tmp_path, monkeypatch):
    import io
    import zipfile

    monkeypatch.setattr(historias, "extraer_texto", lambda pdf: TEXTOS[Path(pdf.name).name])
    en_memoria = {nombre: b"%PDF-1.4" for nombre in TEXTOS}
    paquete = io.BytesIO()
    with zipfile.ZipFile(paquete, "w") as z:
        for nombre in TEXTOS:
            z.writestr(f"historias/{nombre}", b"%PDF-1.4")
    for origen in (en_memoria, {"historias.zip": paquete.getvalue()}):
        lectura = leer_historias(origen, 2026, 10)
        assert sorted(h.archivo for h in lectura.historias) == ["1000000001.pdf", "1000000005.pdf"]
        assert len(lectura.excluidas) == 4


def test_pdf_danado_no_detiene(tmp_path, monkeypatch):
    (tmp_path / "1000000001.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "1000000009.pdf").write_bytes(b"esto no es un pdf")
    real = historias.extraer_texto
    monkeypatch.setattr(historias, "extraer_texto", lambda pdf: TEXTOS["1000000001.pdf"] if pdf.name == "1000000001.pdf" else real(pdf))
    lectura = leer_historias(tmp_path, 2026, 10)
    assert [e.motivo for e in lectura.excluidas] == ["No se pudo leer"]
    assert len(lectura.historias) == 1


def _sin_tildes(texto) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn").upper()


def _cie10_principal(celda) -> str:
    return str(celda or "").split(" - ")[0].replace(".", "").strip()


def test_octubre_real(puesto):
    import openpyxl

    carpeta = puesto / "DOCUEMNTACION DILIGENCIADA Y ENVIADA/02. OCTUBRE 2026/10-11-2026/HISTORIAS CLINICAS OCT 26"
    lectura = leer_historias(carpeta, 2026, 10)
    assert len(lectura.historias) + len(lectura.excluidas) == 153

    base = puesto.parent / "INFORMES OCT26/informacion inteligencia artificial/BASE HISTORIAS CLINICAS MEDICINA PS NARIÑO OCTUBRE 2026.xlsx"
    filas = list(openpyxl.load_workbook(base, read_only=True)["HISTORIAS OCTUBRE"].iter_rows(values_only=True))[1:]
    esperado = {(str(f[3]), "-".join(reversed(str(f[1]).split("/")))): f for f in filas}

    causas, comparadas = collections.Counter(), 0
    for h in lectura.historias:
        fila = esperado.get((h.documento, h.fecha_atencion))
        if fila is None:
            continue
        comparadas += 1
        principal = next((d for d in h.diagnosticos if d.principal), None)
        obtenido = {"sexo": h.sexo, "nacimiento": h.nacimiento, "tas": h.tas, "tad": h.tad, "peso": h.peso,
                    "talla": h.talla_cm, "cie10": principal.cie10.replace(".", "") if principal else ""}
        entregado = {"sexo": fila[5], "nacimiento": "-".join(reversed(str(fila[6]).split("/"))),
                     "tas": int(fila[20]) if fila[20] not in (None, "") else None,
                     "tad": int(fila[21]) if fila[21] not in (None, "") else None,
                     "peso": float(fila[18]) if fila[18] not in (None, "") else None,
                     "talla": float(fila[19]) if fila[19] not in (None, "") else None,
                     "cie10": _cie10_principal(fila[16])}
        distintos = [c for c in obtenido if _sin_tildes(obtenido[c]) != _sin_tildes(entregado[c])]
        if not distintos:
            continue
        # Cada diferencia se explica; si ninguna explicación aplica queda "sin clasificar" y la prueba falla.
        if "cie10" in distintos and {"peso", "tas"} & set(distintos):
            causas["la base entregada tomó otra atención del mismo día, que no está en esta carpeta"] += 1
            continue
        for campo in distintos:
            if campo == "talla" and obtenido["talla"] and 30 <= obtenido["talla"] <= 220 and not (entregado["talla"] or 0) >= 30:
                causas["talla errada o vacía en la base entregada; el PDF tiene una talla válida"] += 1
            elif campo == "talla" and obtenido["talla"] is None and (entregado["talla"] or 0) < 30:
                causas["talla imposible en la base entregada (menos de 30 cm); el PDF no la tiene"] += 1
            elif campo == "tad" and obtenido["tad"] is None and obtenido["tas"] == entregado["tas"]:
                causas["diastólica supuesta en la base entregada; el PDF solo trae la sistólica"] += 1
            else:
                causas[f"sin clasificar: {campo}"] += 1

    sin_fila = len(lectura.historias) - comparadas
    registro = Path(__file__).resolve().parents[1] / "docs/fase-1/registros/historias_octubre.txt"
    registro.parent.mkdir(parents=True, exist_ok=True)
    motivos = collections.Counter(e.motivo for e in lectura.excluidas)
    lineas = ["Lector de historias - octubre de 2026 (solo conteos)", "PDF en la carpeta: 153",
              f"Historias de octubre leídas: {len(lectura.historias)}"]
    lineas += [f"Excluidas - {m}: {c}" for m, c in sorted(motivos.items())]
    lineas += [f"Comparadas con la base entregada: {comparadas}", f"Sin fila en la base entregada: {sin_fila}",
               f"Filas de la base sin historia en la carpeta: {len(esperado) - comparadas}",
               "Campos comparados: sexo, nacimiento, TAS, TAD, peso, talla y CIE-10 principal"]
    lineas += [f"Diferencia - {c}: {n}" for c, n in sorted(causas.items())]
    registro.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    assert comparadas > 0
    sin_clasificar = {c: n for c, n in causas.items() if c.startswith("sin clasificar")}
    assert not sin_clasificar, f"Diferencias sin explicar: {sin_clasificar}"


def test_nacimiento_con_dia_de_un_digito():
    texto = _texto().replace("Fecha Nacimiento: 25/02/1996 3:12:31", "Fecha Nacimiento: 6/06/2006 8:32:50 a.")
    assert analizar_texto(texto, "1000000001.pdf").nacimiento == "2006-06-06"


@pytest.mark.parametrize("linea, cie10", [
    ("8A61.4Y_G40OTROS SINDROMES EPILEPTICOS      Ppal F\n      .0", "G40.0"),
    ("ME84.2Z_M5DOLOR LUMBAR, SIN ESPECIFICACION      Ppal F\n      4.5", "M54.5"),
    ("BA00.Z_I10.XHIPERTENSION ESENCIAL, SIN ESPECIFICACION      Ppal F", "I10.X"),
])
def test_cie10_partido_en_cualquier_punto(linea, cie10):
    h = analizar_texto(_texto(diagnostico=linea), "1000000001.pdf")
    assert [d.cie10 for d in h.diagnosticos] == [cie10]
    assert not h.diagnosticos[0].descripcion[:1].isdigit()


SIGNOS = ("   Sistólica: 115 mmHg Diastólica: 70 mmHg Media: 85 Frecuencia Cardiaca: 74 L*m\n"
          "   Frecuencia respiratoria: 18 R*m Peso: 70,90 Kg Talla: 1,56 metros Indice De Masa Corporal: 29,0 Kg/m2\n")


def test_plantilla_programa_cronicos():
    cronicos = ("    Peso: 66 Kg. Talla: 1,70 Mts IMC 22,84 Peso Adecuado FC FR   Temp:\n"
                "    Tensiones: A los 5 Min: Acostado: Sentado: 145/90 Ambos Brazos:\n")
    h = analizar_texto(_texto().replace(SIGNOS, cronicos), "1000000001.pdf")
    assert (h.tas, h.tad, h.peso, h.talla_cm) == (145, 90, 66.0, 170.0)


def test_plantilla_pediatrica_y_adulto():
    pediatrica = "         Signos Vitales         Peso Kg: 10,30 Talla metros: ,82 IMC: 15,32\n"
    adulto = ("        Temperatura: 36,5000 °C       Peso Kg: 65,000 Talla cm: IMC:\n"
              "        Tensión Sistolica: 135,0000 mmHg\n        Tensión Diastolica: 84,0000 tableCell156\n")
    h = analizar_texto(_texto().replace(SIGNOS, pediatrica), "1000000001.pdf")
    assert (h.peso, h.talla_cm, h.tas) == (10.3, 82.0, None)
    h = analizar_texto(_texto().replace(SIGNOS, adulto), "1000000001.pdf")
    assert (h.peso, h.talla_cm, h.tas, h.tad) == (65.0, None, 135, 84)


def test_tension_sentado_sin_barra_no_supone_diastolica():
    # El médico escribió la sistólica en "Sentado" y otro número en "Ambos Brazos": la diastólica no se supone.
    cronicos = "    Tensiones: A los 5 Min: Acostado: Sentado: 170 Ambos Brazos: 100\n"
    h = analizar_texto(_texto().replace(SIGNOS, cronicos), "1000000001.pdf")
    assert (h.tas, h.tad) == (170, None)


def test_fecha_de_atencion_es_la_de_registro():
    # El ingreso se abrió en agosto y la atención (folio) se registró el 2 de octubre: cuenta como atención de octubre.
    texto = (_texto().replace("Fecha de Registro: 15/10/2026 15:00", "Fecha de Registro: 02/10/2026 8:00")
             .replace("Fecha de Ingreso: 15/10/2026 14:28", "Fecha de Ingreso: 25/08/2026 9:04"))
    h = analizar_texto(texto, "1000000001.pdf")
    assert (h.fecha_atencion, h.hora_atencion) == ("2026-10-02", "8:00")
    assert (h.fecha_ingreso, h.hora_ingreso) == ("2026-08-25", "9:04")


def test_atencion_de_octubre_con_ingreso_anterior_no_se_excluye(tmp_path, monkeypatch):
    texto = (_texto().replace("Fecha de Registro: 15/10/2026 15:00", "Fecha de Registro: 02/10/2026 8:00")
             .replace("Fecha de Ingreso: 15/10/2026 14:28", "Fecha de Ingreso: 25/08/2026 9:04"))
    (tmp_path / "1000000001.pdf").write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(historias, "extraer_texto", lambda pdf: texto)
    lectura = leer_historias(tmp_path, 2026, 10)
    assert [h.fecha_atencion for h in lectura.historias] == ["2026-10-02"] and lectura.excluidas == []


def test_no_guarda_texto_clinico_libre():
    # Motivo de consulta, enfermedad actual, examen físico, análisis y medicamentos no se guardan en la Historia.
    # Sí se guardan los resultados de apoyo diagnóstico con su fecha, porque los formatos piden laboratorios.
    from dataclasses import asdict
    texto = (_texto().replace('"texto libre de prueba"', '"MOTIVO SECRETO"')
             .replace("cabeza: normocéfalo", "EXAMEN SECRETO")
             .replace("   texto libre de prueba\n", "   ANALISIS SECRETO\n"))
    guardado = repr(asdict(analizar_texto(texto, "1000000001.pdf")))
    for secreto in ("MOTIVO SECRETO", "EXAMEN SECRETO", "ANALISIS SECRETO", "METRONIDAZOL"):
        assert secreto not in guardado
