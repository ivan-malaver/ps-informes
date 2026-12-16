"""Llave de la base local: se crea al azar y se guarda cifrada con la contraseña y con una clave de recuperación.

La base se cifra con SQLCipher usando la llave de datos (32 bytes). Esa llave nunca se guarda en claro: el llavero
(llavero.json) la guarda dos veces, cifrada con una llave derivada de la contraseña y con otra derivada de la clave
de recuperación (Argon2id + XSalsa20-Poly1305 de libsodium). Cambiar la contraseña no toca la base.
"""

import base64
import json
import secrets
from pathlib import Path

import nacl.pwhash
import nacl.secret
import nacl.utils
from nacl.exceptions import CryptoError
from sqlcipher3 import dbapi2 as sqlcipher

LARGO_MINIMO_CONTRASENA = 10
_ALFABETO_RECUPERACION = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I/L: se dicta y se copia sin confusiones
_OPS, _MEM = nacl.pwhash.argon2id.OPSLIMIT_MODERATE, nacl.pwhash.argon2id.MEMLIMIT_MODERATE


class LlaveIncorrecta(Exception):
    """La contraseña o la clave de recuperación no abren el llavero."""


def _b64(datos: bytes) -> str:
    return base64.b64encode(datos).decode("ascii")


def _envolver(llave_datos: bytes, secreto: str) -> dict:
    sal = nacl.utils.random(nacl.pwhash.argon2id.SALTBYTES)
    clave = nacl.pwhash.argon2id.kdf(nacl.secret.SecretBox.KEY_SIZE, secreto.encode("utf-8"), sal, opslimit=_OPS, memlimit=_MEM)
    return {"sal": _b64(sal), "ops": _OPS, "mem": _MEM, "llave": _b64(nacl.secret.SecretBox(clave).encrypt(llave_datos))}


def _desenvolver(envoltura: dict, secreto: str) -> bytes:
    clave = nacl.pwhash.argon2id.kdf(
        nacl.secret.SecretBox.KEY_SIZE, secreto.encode("utf-8"), base64.b64decode(envoltura["sal"]),
        opslimit=envoltura["ops"], memlimit=envoltura["mem"],
    )
    try:
        return nacl.secret.SecretBox(clave).decrypt(base64.b64decode(envoltura["llave"]))
    except CryptoError:
        raise LlaveIncorrecta() from None


def _normalizar_recuperacion(codigo: str) -> str:
    return "".join(c for c in codigo.upper() if c.isalnum())


def validar_contrasena(contrasena: str) -> None:
    if len(contrasena) < LARGO_MINIMO_CONTRASENA:
        raise ValueError(f"La contraseña debe tener al menos {LARGO_MINIMO_CONTRASENA} caracteres")


def crear_llavero(ruta: Path, contrasena: str) -> tuple[bytes, str]:
    """Crea la llave de datos y el llavero. Devuelve (llave de datos, clave de recuperación). La clave de recuperación
    se muestra una sola vez: no queda guardada en ninguna parte."""
    validar_contrasena(contrasena)
    if Path(ruta).exists():
        raise FileExistsError(f"Ya existe un llavero en {ruta}: no se sobrescribe")
    llave = nacl.utils.random(32)
    recuperacion = "".join(secrets.choice(_ALFABETO_RECUPERACION) for _ in range(24))  # 120 bits
    llavero = {"version": 1, "contrasena": _envolver(llave, contrasena), "recuperacion": _envolver(llave, recuperacion)}
    Path(ruta).write_text(json.dumps(llavero, indent=2), encoding="utf-8")
    return llave, "-".join(recuperacion[i:i + 4] for i in range(0, 24, 4))


def abrir_llavero(ruta: Path, contrasena: str = None, recuperacion: str = None) -> bytes:
    """Devuelve la llave de datos con la contraseña o con la clave de recuperación. LlaveIncorrecta si no corresponde."""
    llavero = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if recuperacion is not None:
        return _desenvolver(llavero["recuperacion"], _normalizar_recuperacion(recuperacion))
    return _desenvolver(llavero["contrasena"], contrasena)


def cambiar_contrasena(ruta: Path, llave: bytes, nueva: str) -> None:
    """Vuelve a cifrar la llave de datos con la nueva contraseña. La base y la clave de recuperación no cambian."""
    validar_contrasena(nueva)
    llavero = json.loads(Path(ruta).read_text(encoding="utf-8"))
    llavero["contrasena"] = _envolver(llave, nueva)
    temporal = Path(ruta).with_suffix(".tmp")
    temporal.write_text(json.dumps(llavero, indent=2), encoding="utf-8")
    temporal.replace(ruta)  # reemplazo de una sola vez: nunca queda un llavero a medio escribir


def pragma_llave(llave: bytes) -> str:
    return f"PRAGMA key = \"x'{llave.hex()}'\""


def es_base_sin_cifrar(ruta: Path) -> bool:
    with open(ruta, "rb") as f:
        return f.read(16) == b"SQLite format 3\x00"


def cifrar_base_existente(ruta: Path, llave: bytes) -> None:
    """Convierte una base SQLite sin cifrar en una cifrada con la llave, conservando todos sus datos.
    El original se sobrescribe con ceros antes de borrarlo (en discos de estado sólido no se garantiza el borrado físico)."""
    ruta = Path(ruta)
    cifrada = ruta.with_suffix(".cifrando")
    cifrada.unlink(missing_ok=True)
    conexion = sqlcipher.connect(str(ruta))
    try:
        conexion.execute(f"ATTACH DATABASE ? AS cifrada KEY \"x'{llave.hex()}'\"", (str(cifrada),))
        conexion.execute("SELECT sqlcipher_export('cifrada')")
        conexion.execute("DETACH DATABASE cifrada")
    finally:
        conexion.close()
    tamano = ruta.stat().st_size
    with open(ruta, "r+b") as f:
        f.write(b"\x00" * tamano)
    cifrada.replace(ruta)
