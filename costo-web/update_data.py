"""Compatibilidad: delega la generación del catálogo al script de la raíz."""

import runpy
from pathlib import Path


ROOT_SCRIPT = Path(__file__).resolve().parent.parent / "update_data.py"
runpy.run_path(str(ROOT_SCRIPT), run_name="__main__")
