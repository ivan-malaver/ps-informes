"""Logs de cargue de Fénix y SIGIRES: lectura y explicación con las reglas del programa. Los logs reales están en
PS_PUESTO y su carpeta superior (FORMATOS); los errores sintéticos son inventados."""

from pathlib import Path

from nucleo.logs import ErrorPlataforma, explicar, leer_log
from nucleo.reglas import cargar_reglas

RAIZ = Path(__file__).resolve().parents[1]
REGLAS = cargar_reglas(RAIZ / "reglas/202.yaml")


def test_log_18832(puesto):
    log = leer_log(puesto.parent / "FORMATOS/SistemaDeCargaDeFenix_18832.xlsx")
    assert (log.plataforma, log.radicado, log.estado) == ("FENIX", "18832", "Exitoso")
    assert sum(e.tipo == "WA" for e in log.errores) == 17
    assert not any(e.tipo in {"CA", "CE", "CD"} for e in log.errores)


def test_wa_tsh_explicada(puesto):
    log = leer_log(puesto.parent / "FORMATOS/SistemaDeCargaDeFenix_18832.xlsx")
    [tsh] = [e for e in log.errores if e.campo == 84]
    [explicacion] = explicar([tsh], REGLAS)
    assert tsh.registro == 6 and explicacion.regla.codigo == "R202-TSH-2-DIAS"
    escala = next(e for e in log.errores if e.campo == 43)
    assert explicar([escala], REGLAS)[0].regla.codigo == "R202-NINOS-0-7"


def test_error_desconocido_es_candidato():
    error = ErrorPlataforma(registro=3, campo=12, tipo="CD", mensaje="Ocupación no coherente con la edad")
    [explicacion] = explicar([error], REGLAS)
    assert explicacion.regla is None
    assert "campo 12" in explicacion.mensaje and "candidata" in explicacion.mensaje


def test_log_sigires(puesto):
    log = leer_log(puesto / "DOCUEMNTACION DILIGENCIADA Y ENVIADA/SistemaDeCargaDeGestantesMSPSV2_233562.xlsx")
    assert (log.plataforma, log.estado) == ("SIGIRES", "Rechazado")
    assert [(e.tipo, e.campo) for e in log.errores] == [("CA", None)]


def test_mensajes_en_espanol(puesto):
    log = leer_log(puesto.parent / "FORMATOS/SistemaDeCargaDeFenix_18832.xlsx")
    errores = log.errores + [ErrorPlataforma(1, None, "CA", "Archivo sin nombre oficial")]
    assert all(x.mensaje.strip() and x.correccion.strip() for x in explicar(errores, REGLAS))
