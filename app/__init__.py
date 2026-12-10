"""Root-level package shim so `uvicorn app.main:app` works when Render runs from repo root."""
import sys
from pathlib import Path

_backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
