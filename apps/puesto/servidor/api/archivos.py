"""Originales cargados (RIPS, historias, Excel de apoyo): se guardan cifrados con la llave de la base, en
datos/originales/AAAA/MM/. En disco nunca queda el contenido en claro."""

import hashlib
import re
from pathlib import Path

import nacl.secret
from django.conf import settings

from basecifrada import llave_activa


def huella(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def guardar_original(contenido: bytes, anio: int, mes: int, nombre: str) -> Path:
    carpeta = settings.DATOS_DIR / "originales" / f"{anio:04d}" / f"{mes:02d}"
    carpeta.mkdir(parents=True, exist_ok=True)
    seguro = re.sub(r"[^\w.\- ]", "_", Path(nombre).name)  # el nombre llega del navegador: sin rutas ni caracteres raros
    ruta = carpeta / f"{huella(contenido)[:16]}_{seguro}.cifrado"
    ruta.write_bytes(nacl.secret.SecretBox(llave_activa()).encrypt(contenido))
    return ruta


def leer_original(ruta: Path) -> bytes:
    return nacl.secret.SecretBox(llave_activa()).decrypt(Path(ruta).read_bytes())
