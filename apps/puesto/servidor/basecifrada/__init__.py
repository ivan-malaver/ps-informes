"""Motor de base de datos de Django sobre SQLCipher. La base no se puede abrir hasta que se entrega la llave."""

import threading

from django.db.utils import OperationalError

_llave: bytes | None = None
_cerrojo = threading.Lock()


class BaseBloqueada(OperationalError):
    """La base cifrada todavía no tiene su llave: hay que escribir la contraseña. Para Django es una base no disponible."""


def desbloquear(llave: bytes) -> None:
    global _llave
    with _cerrojo:
        _llave = llave


def llave_activa() -> bytes:
    if _llave is None:
        raise BaseBloqueada()
    return _llave


def desbloqueada() -> bool:
    return _llave is not None
