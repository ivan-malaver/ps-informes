"""Desbloqueo y preparación de la base local cifrada."""

import time
from pathlib import Path

from django.conf import settings
from django.db import connections
from django.http import JsonResponse

from basecifrada import desbloquear, desbloqueada
from nucleo.cifrado import cifrar_base_existente, es_base_sin_cifrar

ESPERA_TRAS_FALLO = 2  # segundos: frena a quien intente adivinar la contraseña


def preparar_base():
    """Aplica las migraciones pendientes. Se hace con el ejecutor y no con manage.py: en el .exe no hay comandos de consola."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    ejecutor = MigrationExecutor(connection)
    # Sin migraciones la base queda sin tablas y todo falla después con error 500: mejor detenerse aquí y decirlo.
    if "api" not in ejecutor.loader.migrated_apps:
        raise RuntimeError("No se encontraron las migraciones de la base local: el programa está mal empaquetado")
    ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())


def abrir_base(llave: bytes) -> None:
    """Entrega la llave al motor, cifra una base antigua sin cifrar si la hay (etapa 0) y aplica las migraciones."""
    ruta = Path(settings.DATABASES["default"]["NAME"])
    if ruta.exists() and es_base_sin_cifrar(ruta):
        cifrar_base_existente(ruta, llave)
    connections.close_all()
    desbloquear(llave)
    preparar_base()


def esperar_tras_fallo():
    time.sleep(ESPERA_TRAS_FALLO)


class BloqueoMiddleware:
    """Mientras la base esté bloqueada, solo responden el estado y las rutas de la llave."""

    LIBRES = ("/api/estado", "/api/llave")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/") and not request.path.startswith(self.LIBRES) and not desbloqueada():
            return JsonResponse({"detail": "La base está bloqueada: escriba la contraseña."}, status=423)
        return self.get_response(request)
