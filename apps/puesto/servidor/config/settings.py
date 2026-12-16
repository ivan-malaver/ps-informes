"""Configuración del servidor interno. Solo escucha en el mismo equipo (127.0.0.1)."""

import sys
from pathlib import Path

EMPAQUETADO = getattr(sys, "frozen", False)
APP = Path(__file__).resolve().parents[2]  # apps/puesto
RAIZ = Path(__file__).resolve().parents[4]  # raíz del proyecto

# Empaquetado: los recursos van dentro de la carpeta del programa y los datos al lado del .exe (portable).
PANTALLAS_DIR = Path(sys._MEIPASS) / "pantallas" if EMPAQUETADO else APP / "pantallas" / "dist" / "pantallas" / "browser"
DATOS_DIR = (Path(sys.executable).parent if EMPAQUETADO else RAIZ) / "datos"

# shortcut: clave fija y sin usuarios; en la etapa 5 se genera una clave por equipo y se agregan usuarios y permisos.
SECRET_KEY = "solo-desarrollo-etapa-0"
DEBUG = not EMPAQUETADO
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

INSTALLED_APPS = ["rest_framework"]
MIDDLEWARE = ["django.middleware.common.CommonMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {}
USE_TZ = True
TIME_ZONE = "America/Bogota"
LANGUAGE_CODE = "es-co"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
}
