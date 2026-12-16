"""Abre el programa: enciende el servidor interno en un puerto libre y muestra la ventana.
La base local está cifrada: se prepara cuando la persona escribe la contraseña (api/base_local.py)."""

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


def main():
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
