"""Abre el programa: prepara la base local, enciende el servidor interno en un puerto libre y muestra la ventana."""

import os
import sys
import threading
from pathlib import Path

if not getattr(sys, "frozen", False):
    aqui = Path(__file__).resolve().parent
    sys.path[:0] = [str(aqui / "servidor"), str(aqui.parents[1])]  # servidor del puesto y raíz (núcleo)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import webview
from waitress import create_server

from config.wsgi import application  # también ejecuta django.setup()


def preparar_base():
    """Aplica las migraciones pendientes. Se hace con el ejecutor y no con manage.py: en el .exe no hay comandos de consola."""
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor

    ejecutor = MigrationExecutor(connection)
    # Sin migraciones la base queda sin tablas y todo falla después con error 500: mejor detenerse aquí y decirlo.
    if "api" not in ejecutor.loader.migrated_apps:
        raise RuntimeError("No se encontraron las migraciones de la base local: el programa está mal empaquetado")
    ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())


def main():
    preparar_base()
    # Solo 127.0.0.1: nadie de la red del hospital puede entrar. Puerto 0 = Windows asigna uno libre.
    servidor = create_server(application, host="127.0.0.1", port=0)
    threading.Thread(target=servidor.run, daemon=True).start()
    webview.create_window("Asistente de Informes PS", f"http://127.0.0.1:{servidor.effective_port}/", width=1100, height=750)
    webview.start()
    servidor.close()  # al cerrar la ventana se libera el puerto


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import logging

        logging.getLogger("arranque").exception("El programa no pudo abrir")  # va a registro.log
        raise
