"""Configuración del servidor interno. Solo escucha en el mismo equipo (127.0.0.1)."""

import json
import os
import sys
import uuid
from pathlib import Path

EMPAQUETADO = getattr(sys, "frozen", False)
APP = Path(__file__).resolve().parents[2]  # apps/puesto
RAIZ = Path(__file__).resolve().parents[4]  # raíz del proyecto

# Empaquetado: los recursos van dentro de la carpeta del programa.
RECURSOS = Path(sys._MEIPASS) if EMPAQUETADO else RAIZ
PANTALLAS_DIR = RECURSOS / "pantallas" if EMPAQUETADO else APP / "pantallas" / "dist" / "pantallas" / "browser"


def _se_puede_escribir(carpeta: Path) -> bool:
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
        prueba = carpeta / f".prueba-escritura-{uuid.uuid4().hex}"
        prueba.write_bytes(b"ok")
        prueba.unlink()
        return True
    except OSError:
        return False


def _carpeta_datos() -> tuple[Path, str]:
    """Los datos van FUERA de la carpeta del programa: reemplazar o actualizar el programa nunca los toca.

    1. PS_DATOS, si se definió.
    2. Portable: Informes_PS_datos/, al lado de la carpeta del programa (en desarrollo, datos/ en la raíz).
    3. Si ahí no se puede escribir: %LOCALAPPDATA%/Informes_PS/datos.
    """
    if os.environ.get("PS_DATOS"):
        return Path(os.environ["PS_DATOS"]), "variable PS_DATOS"
    portable = Path(sys.executable).parent.parent / "Informes_PS_datos" if EMPAQUETADO else RAIZ / "datos"
    if _se_puede_escribir(portable):
        return portable, "portable"
    return Path(os.environ["LOCALAPPDATA"]) / "Informes_PS" / "datos", "sin permiso de escritura junto al programa: se usa la carpeta del usuario"


DATOS_DIR, DATOS_MODO = _carpeta_datos()
DATOS_DIR.mkdir(parents=True, exist_ok=True)

# Versión y fecha de compilación: el empaquetado graba version.json; en desarrollo no existe.
_version = RECURSOS / "version.json"
COMPILACION = json.loads(_version.read_text(encoding="utf-8")) if _version.is_file() else {"compilacion": "desarrollo"}

# shortcut: clave fija y sin usuarios; en la etapa 5 se genera una clave por equipo y se agregan usuarios y permisos.
SECRET_KEY = "solo-desarrollo-etapa-0"
DEBUG = not EMPAQUETADO
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

INSTALLED_APPS = ["rest_framework", "api"]
MIDDLEWARE = ["django.middleware.common.CommonMiddleware", "api.base_local.BloqueoMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
# Base cifrada con SQLCipher; la llave está en el llavero, cifrada con la contraseña y con la clave de recuperación.
DATABASES = {"default": {"ENGINE": "basecifrada", "NAME": DATOS_DIR / "puesto.sqlite3"}}
LLAVERO = DATOS_DIR / "llavero.json"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "America/Bogota"
LANGUAGE_CODE = "es-co"

# Los errores quedan en registro.log de la carpeta de datos: en el .exe no hay consola donde verlos.
# Todo pasa antes por el filtro de datos personales (nucleo/privacidad.py).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "filters": {"sin_datos_personales": {"()": "nucleo.privacidad.FiltroDatosPersonales"}},
    "handlers": {"archivo": {
        "class": "logging.FileHandler", "filename": DATOS_DIR / "registro.log", "encoding": "utf-8",
        "formatter": "simple", "filters": ["sin_datos_personales"],
    }},
    "root": {"handlers": ["archivo"], "level": "WARNING"},
}

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
}
