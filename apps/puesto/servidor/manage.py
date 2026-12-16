"""Comandos de Django para desarrollo (por ejemplo, makemigrations). El programa empaquetado no lo usa."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # raíz del proyecto (núcleo)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.management import execute_from_command_line

execute_from_command_line(sys.argv)
