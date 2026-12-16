import sys
from pathlib import Path

# Permite importar "nucleo" desde la raíz del proyecto al correr pytest.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
