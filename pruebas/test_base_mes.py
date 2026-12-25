"""Base del mes: cruce de RIPS e historias por documento + fecha. Datos sintéticos inventados; la prueba real usa octubre."""

import collections
from pathlib import Path

from nucleo.base_mes import armar_base, curso_vida
from nucleo.historias import Diagnostico, Historia, LecturaHistorias, leer_historias
from nucleo.perfil import cargar_perfil, grupo_eps
from nucleo.rips import LecturaRips, leer_rips

PERFIL = cargar_perfil(Path(__file__).resolve().parents[1] / "config/puestos/254830299025.ejemplo.yaml")


def _ac(documento, fecha, codigo="890201", dx="", factura="F1"):
    return {"factura": factura, "tipo_documento": "CC", "documento": documento, "fecha": fecha, "codigo": codigo,
            "dx_principal": dx, "dx_relacionado1": "", "dx_relacionado2": "", "dx_relacionado3": "", "archivo": "AC000001"}


def _us(documento, sexo="F", entidad="EPSS05", tipo_usuario="2", nombres=("PRUEBA", "UNO", "ANA", "")):
    return {"tipo_documento": "CC", "documento": documento, "entidad": entidad, "tipo_usuario": tipo_usuario,
            "apellido1": nombres[0], "apellido2": nombres[1], "nombre1": nombres[2], "nombre2": nombres[3],
            "edad": "30", "unidad_edad": "1", "sexo": sexo, "archivo": "US000001"}


def _hc(documento, fecha, sexo="F", nombre="ANA PRUEBA UNO"):
    return Historia(archivo=f"{documento}.pdf", documento=documento, nombre=nombre, sexo=sexo, nacimiento="1996-02-25",
                    fecha_ingreso=fecha, fecha_atencion=fecha, edad_anios=30, diagnosticos=[Diagnostico("GA0Z", "N76.8", "X", True)])


def _base(ac, us, hcs, ap=()):
    return armar_base(LecturaRips(ac=list(ac), us=list(us), ap=list(ap)), LecturaHistorias(historias=list(hcs)), 2026, 10, PERFIL)


def test_cruza_por_documento_y_fecha():
    hc = _hc("1000000001", "2026-10-15")
    base = _base([_ac("1000000001", "2026-10-15")], [_us("1000000001")], [hc])
    persona = base.personas[0]
    assert persona.atenciones[0].historia is hc
    assert (persona.apellido1, persona.nombre1, persona.nacimiento) == ("PRUEBA", "ANA", "1996-02-25")
    assert (persona.regimen, persona.grupo_eps, persona.curso_vida) == ("Subsidiado", "OTRAS_SUBSIDIADO", "Adultez")
    assert base.hallazgos == []


def test_dos_consultas_misma_persona():
    hcs = [_hc("1000000001", "2026-10-10"), _hc("1000000001", "2026-10-20")]
    base = _base([_ac("1000000001", "2026-10-20"), _ac("1000000001", "2026-10-10")], [_us("1000000001")], hcs)
    assert len(base.personas) == 1
    assert [a.historia.fecha_atencion for a in base.personas[0].atenciones] == ["2026-10-10", "2026-10-20"]


def test_historia_usada_una_vez():
    base = _base([_ac("1000000001", "2026-10-15", factura="F1"), _ac("1000000001", "2026-10-15", factura="F2")],
                 [_us("1000000001")], [_hc("1000000001", "2026-10-15")])
    assert sum(a.historia is not None for a in base.personas[0].atenciones) == 1


def test_hallazgos():
    ac = [_ac("1000000001", "2026-10-15"),                   # sexo distinto en la historia
          _ac("1000000002", "2026-10-16"),                   # sin historia
          _ac("1000000003", "2026-09-30", codigo="890701")]  # de otro mes y por urgencias
    us = [_us("1000000001"), _us("1000000002"), _us("1000000003")]
    hcs = [_hc("1000000001", "2026-10-15", sexo="M"), _hc("1000000004", "2026-10-17")]  # la segunda sin RIPS
    tipos = sorted(h.tipo for h in _base(ac, us, hcs).hallazgos)
    assert tipos == ["facturada_sin_historia", "facturada_sin_historia", "historia_sin_rips", "identidad", "otro_mes", "urgencias"]


def test_fecha_distinta_entre_rips_e_historia():
    # Mismo documento, RIPS del 16 e historia del 29: no se cruzan (regla documento + fecha); se reporta la diferencia.
    base = _base([_ac("1000000001", "2026-10-16")], [_us("1000000001")], [_hc("1000000001", "2026-10-29")])
    assert [h.tipo for h in base.hallazgos] == ["fecha_distinta"]
    assert base.personas[0].atenciones[0].historia is None


def test_nombre_igual_sin_tildes_no_es_hallazgo():
    us = _us("1000000001", nombres=("MUÑOZ", "PEÑA", "ANA", "MARIA"))
    base = _base([_ac("1000000001", "2026-10-15")], [us], [_hc("1000000001", "2026-10-15", nombre="ana maría muñoz peña")])
    assert base.hallazgos == []


def test_odontologia_no_entra():
    ac = [_ac("1000000001", "2026-10-15", codigo="890203"),
          _ac("1000000002", "2026-10-15", codigo="890701", dx="K021")]  # odontología facturada como urgencias
    base = _base(ac, [_us("1000000001"), _us("1000000002")], [])
    assert base.personas == [] and base.hallazgos == []


def test_procedimientos_del_mes():
    ap = [{"documento": "1000000001", "fecha": "2026-10-20", "codigo": "903426", "factura": "F9"}]
    base = _base([_ac("1000000001", "2026-10-15")], [_us("1000000001")], [_hc("1000000001", "2026-10-15")], ap)
    assert base.personas[0].atenciones[0].procedimientos == ap


def test_grupo_eps():
    assert [grupo_eps(PERFIL, e, t) for e, t in (("EPSS41", "2"), ("EPS037", "1"), ("EPSS05", "2"), ("EPS002", "1"),
                                                  ("EAS048", "5"))] == ["NUEVA_EPS", "NUEVA_EPS", "OTRAS_SUBSIDIADO", "OTRAS_CONTRIBUTIVO", "OTRAS_SUBSIDIADO"]


def test_curso_vida_limites():
    assert [curso_vida(e) for e in (0, 5, 6, 11, 12, 17, 18, 28, 29, 59, 60)] == [
        "Primera infancia", "Primera infancia", "Infancia", "Infancia", "Adolescencia", "Adolescencia",
        "Juventud", "Juventud", "Adultez", "Adultez", "Vejez"]


def test_octubre_real(puesto):
    # Cifras del COMPARATIVO RIPS vs HISTORIAS vs PRODUCTIVIDAD OCTUBRE 2026 entregado (hoja RESUMEN).
    mes = puesto / "DOCUEMNTACION DILIGENCIADA Y ENVIADA/02. OCTUBRE 2026/10-11-2026"
    base = armar_base(leer_rips(mes / "rips"), leer_historias(mes / "HISTORIAS CLINICAS OCT 26", 2026, 10), 2026, 10, PERFIL)
    conteo = collections.Counter(h.tipo for h in base.hallazgos)
    assert sum(len(p.atenciones) for p in base.personas) == 161   # consultas de medicina general
    assert conteo["urgencias"] == 37
    assert conteo["otro_mes"] == 2
    assert conteo["historia_sin_rips"] == 3
    assert conteo["facturada_sin_historia"] == 18
    # El comparativo marcó 1 caso de fecha distinta; la app marca 2 porque también reporta un paciente cuya historia
    # del 14 no se emparejó con su RIPS del 22 (detalle en docs/fase-1/registros/base_octubre.txt).
    assert conteo["fecha_distinta"] == 2


def test_cruza_por_fecha_de_atencion_no_de_ingreso():
    hc = _hc("1000000001", "2026-10-02")
    hc.fecha_ingreso = "2026-08-25"  # ingreso abierto antes; la atención es la del registro
    base = _base([_ac("1000000001", "2026-10-02")], [_us("1000000001")], [hc])
    assert base.personas[0].atenciones[0].historia is hc and base.hallazgos == []
