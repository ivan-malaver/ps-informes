"""Servidor interno del puesto: estado, perfil guardado en la base local y carpeta de datos."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "apps" / "puesto" / "servidor"))
os.environ["PS_DATOS"] = tempfile.mkdtemp(prefix="ps-datos-prueba-")  # nunca la carpeta de datos real
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402
from django.db.migrations.executor import MigrationExecutor  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

import nucleo  # noqa: E402
from config import settings as configuracion  # noqa: E402


@pytest.fixture(scope="module")
def cliente():
    ejecutor = MigrationExecutor(connection)
    ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())
    return APIClient(HTTP_HOST="127.0.0.1")


def test_arranque_prepara_la_base():
    sys.path.insert(0, str(RAIZ / "apps" / "puesto"))
    from arranque import preparar_base

    preparar_base()  # se detendría con RuntimeError si las migraciones no estuvieran
    with connection.cursor() as cursor:
        assert "api_perfilpuesto" in connection.introspection.table_names(cursor)


def test_rechaza_nombres_de_servidor_ajenos(cliente):
    # Protección contra páginas web que intenten hablarle al servidor local con otro nombre (DNS rebinding).
    assert cliente.get("/api/estado", HTTP_HOST="malicioso.example").status_code == 400


def test_estado_informa_version_y_datos(cliente):
    datos = cliente.get("/api/estado").json()
    assert datos["version"] == nucleo.VERSION
    assert datos["datos"] == os.environ["PS_DATOS"]
    assert datos["django"] == django.get_version()


def test_perfil_se_guarda_y_se_recupera(cliente):
    perfil = {"nombre_puesto": "Puesto de Salud Nariño", "codigo_habilitacion": "254830299025", "responsable": "Prueba"}
    assert cliente.put("/api/perfil", perfil, format="json").status_code == 200
    leido = cliente.get("/api/perfil").json()
    assert {k: leido[k] for k in perfil} == perfil
    assert leido["actualizado"]
    assert Path(settings.DATABASES["default"]["NAME"]).is_file()


def test_perfil_rechaza_datos_invalidos(cliente):
    respuesta = cliente.put("/api/perfil", {"codigo_habilitacion": "x" * 50}, format="json")
    assert respuesta.status_code == 400


def test_sin_permiso_de_escritura_usa_carpeta_del_usuario(monkeypatch):
    monkeypatch.delenv("PS_DATOS")
    monkeypatch.setattr(configuracion, "_se_puede_escribir", lambda carpeta: False)
    carpeta, modo = configuracion._carpeta_datos()
    assert carpeta == Path(os.environ["LOCALAPPDATA"]) / "Informes_PS" / "datos"
    assert "sin permiso" in modo


def test_ruta_desconocida_devuelve_las_pantallas(cliente):
    if not settings.PANTALLAS_DIR.is_dir():
        pytest.skip("Pantallas sin compilar")
    assert b"<app-root" in b"".join(cliente.get("/mi-puesto").streaming_content)
