"""registro.log nunca guarda los campos prohibidos: se intenta escribir cada uno de varias formas y se busca en el archivo."""

import logging
import logging.config

import pytest

from nucleo.privacidad import CAMPOS_PROHIBIDOS, OCULTO, sin_datos_personales

# Un valor de prueba por campo prohibido. "libre": también debe ocultarse escrito sin el nombre del campo.
VALORES = {
    "contraseña": ("Puesto Nariño 2026!", False),
    "clave de recuperación": ("KC2T-MLHX-QD5E-4WPC-4MTG-TA5Z", True),
    "documento": ("1099999999", True),
    "nombres": ("Paciente De Prueba", False),
    "diagnóstico": ("FB55.0_M77.0", True),
    "teléfono": ("3001234567", True),
    "correo": ("paciente.prueba@example.com", True),
}


def test_hay_un_valor_de_prueba_por_campo_prohibido():
    assert VALORES.keys() == CAMPOS_PROHIBIDOS.keys()


@pytest.fixture
def registro(tmp_path):
    """La misma configuración de registro que usa el servidor, apuntando a un archivo temporal."""
    archivo = tmp_path / "registro.log"
    logging.config.dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"simple": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
        "filters": {"sin_datos_personales": {"()": "nucleo.privacidad.FiltroDatosPersonales"}},
        "handlers": {"archivo": {"class": "logging.FileHandler", "filename": archivo, "encoding": "utf-8",
                                 "formatter": "simple", "filters": ["sin_datos_personales"]}},
        "loggers": {"prueba": {"handlers": ["archivo"], "level": "INFO", "propagate": False}},
    })
    yield logging.getLogger("prueba"), archivo
    logging.getLogger("prueba").handlers.clear()


def _escribir_de_todas_las_formas(registrador, campo, valor, libre):
    for etiqueta in CAMPOS_PROHIBIDOS[campo]:
        registrador.warning("Dato recibido %s=%s", etiqueta, valor)       # clave=valor con argumentos
        registrador.warning(f"{etiqueta}: {valor}, siguiente campo")      # clave: valor ya formateado
        registrador.warning("Cuerpo %s", {etiqueta: valor})                # diccionario
        try:
            raise ValueError(f"No se pudo procesar {etiqueta}={valor}")
        except ValueError:
            registrador.exception("Fallo al procesar")                     # dentro del detalle del error
    if libre:
        registrador.warning("Valor sin nombre de campo: %s", valor)
        try:
            raise RuntimeError(f"fila con {valor}")
        except RuntimeError:
            registrador.exception("Fallo sin nombre de campo")


@pytest.mark.parametrize("campo", VALORES)
def test_el_campo_no_llega_al_registro(registro, campo):
    registrador, archivo = registro
    valor, libre = VALORES[campo]
    _escribir_de_todas_las_formas(registrador, campo, valor, libre)
    for manejador in registrador.handlers:
        manejador.flush()
    texto = archivo.read_text(encoding="utf-8")
    assert valor not in texto, f"{campo} quedó en registro.log"
    assert OCULTO in texto


def test_lo_que_si_sirve_para_diagnosticar_se_conserva():
    # Rutas, hojas, celdas, códigos HTTP y horas no son datos personales y hacen falta para soporte.
    texto = "2026-12-16 14:02:41 WARNING django.request: Unauthorized: /api/llave/abrir; celda KARDEX!B12 bloqueada"
    assert sin_datos_personales(texto) == texto


def test_el_servidor_usa_el_filtro():
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "puesto" / "servidor"))
    from config import settings

    assert settings.LOGGING["filters"]["sin_datos_personales"]["()"] == "nucleo.privacidad.FiltroDatosPersonales"
    assert "sin_datos_personales" in settings.LOGGING["handlers"]["archivo"]["filters"]
