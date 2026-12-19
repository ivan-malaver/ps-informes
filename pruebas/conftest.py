import os
import sys
from pathlib import Path

import pytest

# Permite importar "nucleo" desde la raíz del proyecto al correr pytest.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope="session")
def puesto() -> Path:
    """Carpeta con los datos reales del puesto (variable PS_PUESTO). Sin ella, la prueba se omite."""
    if "PS_PUESTO" not in os.environ:
        pytest.skip("Sin datos reales: defina PS_PUESTO")
    return Path(os.environ["PS_PUESTO"])
