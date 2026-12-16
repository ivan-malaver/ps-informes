"""Llavero y cifrado de la base local."""

import hashlib
import json
import sqlite3

import pytest
from sqlcipher3 import dbapi2 as sqlcipher

from nucleo.cifrado import (
    LlaveIncorrecta,
    abrir_llavero,
    cambiar_contrasena,
    cifrar_base_existente,
    crear_llavero,
    es_base_sin_cifrar,
    pragma_llave,
)

CONTRASENA = "Puesto Nariño 2026"


@pytest.fixture
def llavero(tmp_path):
    ruta = tmp_path / "llavero.json"
    llave, recuperacion = crear_llavero(ruta, CONTRASENA)
    return ruta, llave, recuperacion


def test_contrasena_y_recuperacion_abren_la_misma_llave(llavero):
    ruta, llave, recuperacion = llavero
    assert len(llave) == 32
    assert abrir_llavero(ruta, contrasena=CONTRASENA) == llave
    assert abrir_llavero(ruta, recuperacion=recuperacion) == llave
    assert abrir_llavero(ruta, recuperacion=recuperacion.lower().replace("-", " ")) == llave  # se acepta como la escriban


def test_llave_incorrecta(llavero):
    ruta, _, recuperacion = llavero
    with pytest.raises(LlaveIncorrecta):
        abrir_llavero(ruta, contrasena="otra contraseña")
    with pytest.raises(LlaveIncorrecta):
        abrir_llavero(ruta, recuperacion="AAAA-AAAA-AAAA-AAAA-AAAA-AAAA")


def test_el_llavero_no_guarda_secretos_en_claro(llavero):
    ruta, llave, recuperacion = llavero
    texto = ruta.read_text(encoding="utf-8")
    assert CONTRASENA not in texto
    assert recuperacion.replace("-", "") not in texto
    assert llave.hex() not in texto and llave.hex().upper() not in texto


def test_contrasena_corta_se_rechaza(tmp_path):
    with pytest.raises(ValueError):
        crear_llavero(tmp_path / "l.json", "corta")


def test_no_sobrescribe_un_llavero(llavero):
    with pytest.raises(FileExistsError):
        crear_llavero(llavero[0], CONTRASENA)


def test_cambiar_contrasena_conserva_la_llave(llavero):
    ruta, llave, recuperacion = llavero
    cambiar_contrasena(ruta, llave, "nueva contraseña segura")
    assert abrir_llavero(ruta, contrasena="nueva contraseña segura") == llave
    assert abrir_llavero(ruta, recuperacion=recuperacion) == llave
    with pytest.raises(LlaveIncorrecta):
        abrir_llavero(ruta, contrasena=CONTRASENA)


def _base_cifrada(ruta, llave):
    conexion = sqlcipher.connect(str(ruta))
    conexion.execute(pragma_llave(llave))
    return conexion


def test_base_ilegible_sin_la_llave(tmp_path, llavero):
    _, llave, _ = llavero
    ruta = tmp_path / "base.sqlite3"
    conexion = _base_cifrada(ruta, llave)
    conexion.execute("CREATE TABLE perfil (responsable TEXT)")
    conexion.execute("INSERT INTO perfil VALUES ('DATO-SENSIBLE-DE-PRUEBA')")
    conexion.commit()
    conexion.close()

    assert not es_base_sin_cifrar(ruta)
    assert b"DATO-SENSIBLE-DE-PRUEBA" not in ruta.read_bytes()
    with pytest.raises(sqlite3.DatabaseError):
        sqlite3.connect(ruta).execute("SELECT * FROM perfil").fetchall()  # SQLite normal no la puede leer

    huella = hashlib.sha256(ruta.read_bytes()).hexdigest()
    with pytest.raises(sqlcipher.DatabaseError):
        _base_cifrada(ruta, bytes(32)).execute("SELECT * FROM perfil").fetchall()  # llave equivocada
    assert hashlib.sha256(ruta.read_bytes()).hexdigest() == huella, "una llave equivocada no debe tocar la base"

    assert _base_cifrada(ruta, llave).execute("SELECT * FROM perfil").fetchall() == [("DATO-SENSIBLE-DE-PRUEBA",)]


def test_cifrar_base_existente_conserva_los_datos(tmp_path, llavero):
    _, llave, _ = llavero
    ruta = tmp_path / "antigua.sqlite3"
    conexion = sqlite3.connect(ruta)
    conexion.execute("CREATE TABLE perfil (nombre TEXT)")
    conexion.execute("INSERT INTO perfil VALUES ('Puesto de Salud Nariño')")
    conexion.commit()
    conexion.close()
    assert es_base_sin_cifrar(ruta)

    cifrar_base_existente(ruta, llave)

    assert not es_base_sin_cifrar(ruta)
    assert "Nariño".encode("utf-8") not in ruta.read_bytes()
    assert _base_cifrada(ruta, llave).execute("SELECT nombre FROM perfil").fetchall() == [("Puesto de Salud Nariño",)]
    assert not list(tmp_path.glob("*.cifrando"))


def test_llavero_es_json_con_version(llavero):
    contenido = json.loads(llavero[0].read_text(encoding="utf-8"))
    assert contenido["version"] == 1 and {"contrasena", "recuperacion"} <= contenido.keys()
