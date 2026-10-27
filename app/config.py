"""Gestión de la configuración de la aplicación (ruta base por defecto y persistencia)."""

import json
from pathlib import Path

CONFIG_FILE = Path(__file__).resolve().parent.parent / "config.json"


def get_default_carpeta_base() -> Path:
    """Devuelve la ruta por defecto: Documentos/Facturación."""
    docs = Path.home() / "Documents"
    if not docs.exists():
        # En caso de sistemas en español donde la carpeta física fuera Documentos
        docs_es = Path.home() / "Documentos"
        if docs_es.exists():
            docs = docs_es
        else:
            docs.mkdir(parents=True, exist_ok=True)
    return docs / "Facturación"


def get_carpeta_base() -> Path:
    """Lee la carpeta_base configurada o devuelve la ruta por defecto."""
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            ruta = data.get("carpeta_base")
            if ruta and Path(ruta).is_absolute():
                return Path(ruta)
        except Exception:
            pass

    return get_default_carpeta_base()


def set_carpeta_base(nueva_ruta: Path) -> None:
    """Guarda la nueva carpeta base en config.json."""
    data = {}
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}

    data["carpeta_base"] = str(nueva_ruta.resolve())
    CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

