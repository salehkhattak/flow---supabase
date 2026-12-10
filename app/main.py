"""Re-export FastAPI `app` from `backend/app/main.py` for root-directory deployments."""
import importlib.util
import sys
from pathlib import Path

_backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))

# Evict this shim module from sys.modules['app'] so `from app.config import ...` inside backend resolves to backend/app
sys.modules.pop("app", None)
sys.modules.pop("app.main", None)

_spec = importlib.util.spec_from_file_location(
    "backend_main", _backend_dir / "app" / "main.py"
)
_mod = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
assert _spec and _spec.loader
_spec.loader.exec_module(_mod)
app = _mod.app
