import sys
from pathlib import Path


def get_resource_path(relative_path: str) -> str:
    """Return a filesystem path to bundled or local resources."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_path = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    else:
        base_path = Path(__file__).resolve().parent.parent.parent
    return str(base_path / relative_path)
