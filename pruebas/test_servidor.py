"""Servidor interno del puesto: bloqueo y llave de la base cifrada, estado, perfil y carpeta de datos."""

import os
import sqlite3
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
from django.db import connection, connections  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

import basecifrada  # noqa: E402
import nucleo  # noqa: E402
from api import base_local  # noqa: E402
from config import settings as configuracion  # noqa: E402
from nucleo.cifrado import es_base_sin_cifrar  # noqa: E402

CONTRASENA = "Contraseña de prueba 2026"


@pytest.fixture(scope="module")
def cliente():
    return APIClient(HTTP_HOST="127.0.0.1")


@pytest.fixture(scope="module")
def desbloqueado(cliente):
    """Crea la contraseña una vez para el módulo. Antes se deja una base sin cifrar, como la que dejó la etapa 0."""
    ruta = Path(settings.DATABASES["default"]["NAME"])
    antigua = sqlite3.connect(ruta)
    antigua.execute("CREATE TABLE prueba_etapa0 (nombre TEXT)")
    antigua.execute("INSERT INTO prueba_etapa0 VALUES ('Puesto de Salud Nariño')")
    antigua.commit()
    antigua.close()

    assert cliente.get("/api/llave").json() == {"existe": False, "desbloqueada": False}
    assert cliente.get("/api/perfil").status_code == 423  # bloqueada antes de crear la contraseña
    respuesta = cliente.post("/api/llave/crear", {"contrasena": CONTRASENA}, format="json")
    assert respuesta.status_code == 201
    return respuesta.json()["recuperacion"]


def test_la_base_antigua_quedo_cifrada_con_sus_datos(desbloqueado):
    ruta = Path(settings.DATABASES["default"]["NAME"])
    assert not es_base_sin_cifrar(ruta)
    assert "Nariño".encode("utf-8") not in ruta.read_bytes()
    with connection.cursor() as cursor:
        cursor.execute("SELECT nombre FROM prueba_etapa0")
        assert cursor.fetchall() == [("Puesto de Salud Nariño",)]
        assert "api_perfilpuesto" in connection.introspection.table_names(cursor)


def test_rechaza_nombres_de_servidor_ajenos(cliente):
    # Protección contra páginas web que intenten hablarle al servidor local con otro nombre (DNS rebinding).
    assert cliente.get("/api/estado", HTTP_HOST="malicioso.example").status_code == 400


def test_estado_responde_aun_bloqueada(cliente):
    datos = cliente.get("/api/estado").json()
    assert datos["version"] == nucleo.VERSION
    assert datos["datos"] == os.environ["PS_DATOS"]
    assert datos["django"] == django.get_version()


def test_perfil_se_guarda_y_se_recupera(cliente, desbloqueado):
    perfil = {"nombre_puesto": "Puesto de Salud Nariño", "codigo_habilitacion": "254830299025", "responsable": "Prueba"}
    assert cliente.put("/api/perfil", perfil, format="json").status_code == 200
    leido = cliente.get("/api/perfil").json()
    assert {k: leido[k] for k in perfil} == perfil
    assert leido["actualizado"]


def test_perfil_rechaza_datos_invalidos(cliente, desbloqueado):
    assert cliente.put("/api/perfil", {"codigo_habilitacion": "x" * 50}, format="json").status_code == 400


def test_no_se_crea_dos_veces(cliente, desbloqueado):
    assert cliente.post("/api/llave/crear", {"contrasena": "otra contraseña larga"}, format="json").status_code == 409


def test_contrasena_equivocada_no_abre_y_no_queda_en_el_registro(cliente, desbloqueado, monkeypatch):
    monkeypatch.setattr(base_local, "ESPERA_TRAS_FALLO", 0)
    secreto = "CLAVE-QUE-NO-DEBE-QUEDAR-EN-EL-REGISTRO"
    assert cliente.post("/api/llave/abrir", {"contrasena": secreto}, format="json").status_code == 401
    registro = Path(os.environ["PS_DATOS"]) / "registro.log"
    assert not registro.exists() or secreto not in registro.read_text(encoding="utf-8")


def test_bloquear_y_abrir_con_contrasena_o_con_recuperacion(cliente, desbloqueado):
    for credencial in ({"contrasena": CONTRASENA}, {"recuperacion": desbloqueado}):
        connections.close_all()
        basecifrada._llave = None  # como al cerrar y volver a abrir el programa
        assert cliente.get("/api/perfil").status_code == 423
        assert cliente.post("/api/llave/abrir", credencial, format="json").status_code == 200
        assert cliente.get("/api/perfil").json()["nombre_puesto"] == "Puesto de Salud Nariño"


def test_cambiar_contrasena(cliente, desbloqueado):
    assert cliente.post("/api/llave/cambiar", {"nueva": "corta"}, format="json").status_code == 400
    assert cliente.post("/api/llave/cambiar", {"nueva": "Nueva contraseña 2027"}, format="json").status_code == 200
    connections.close_all()
    basecifrada._llave = None
    assert cliente.post("/api/llave/abrir", {"contrasena": "Nueva contraseña 2027"}, format="json").status_code == 200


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


_PROGRAMA_NUEVO = """
import os, sys, tempfile, json
sys.path[:0] = [sys.argv[1], sys.argv[2]]
os.environ["PS_DATOS"] = tempfile.mkdtemp(prefix="ps-datos-prueba-")
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
import django
django.setup()
from rest_framework.test import APIClient
c = APIClient(HTTP_HOST="127.0.0.1")
print(json.dumps({"estado": c.get("/api/estado").json().get("modo_desarrollo"), "llave": c.get("/api/llave").json(),
                  "perfil": c.get("/api/perfil").status_code}))
"""


def _abrir_programa_nuevo(**variables) -> dict:
    """Arranca el servidor en un proceso aparte, con carpeta de datos nueva, como al abrir el programa."""
    import json
    import subprocess

    entorno = {k: v for k, v in os.environ.items() if k not in ("PS_DATOS", "PS_LLAVE_DESARROLLO")} | variables
    salida = subprocess.run([sys.executable, "-c", _PROGRAMA_NUEVO, str(RAIZ / "apps/puesto/servidor"), str(RAIZ)],
                            capture_output=True, text=True, env=entorno, timeout=300)
    assert salida.returncode == 0, salida.stderr[-2000:]
    return json.loads(salida.stdout.strip().splitlines()[-1])


def test_modo_desarrollo_abre_sin_llavero():
    r = _abrir_programa_nuevo(PS_LLAVE_DESARROLLO="ab" * 32)
    assert r == {"estado": True, "llave": {"existe": True, "desbloqueada": True}, "perfil": 200}


def test_sin_variable_sigue_pidiendo_contrasena():
    r = _abrir_programa_nuevo()
    assert r == {"estado": False, "llave": {"existe": False, "desbloqueada": False}, "perfil": 423}


def test_original_se_guarda_cifrado(desbloqueado):
    from api.archivos import guardar_original, leer_original

    contenido = "AC|1000000001|PRUEBA UNO|MUÑOZ".encode("latin-1")
    ruta = guardar_original(contenido, 2026, 10, "..\..\AC000001.txt")
    assert ruta.parent == Path(settings.DATOS_DIR) / "originales/2026/10"  # el nombre no puede sacar el archivo de ahí
    assert b"PRUEBA UNO" not in ruta.read_bytes() and b"1000000001" not in ruta.read_bytes()
    assert leer_original(ruta) == contenido
