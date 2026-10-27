#!/usr/bin/env python3
"""Punto de entrada principal para el programa de facturación."""

import sys
from pathlib import Path

# Asegurar que el directorio raíz de la aplicación esté en sys.path
CARPETA_RAIZ = Path(__file__).resolve().parent
if str(CARPETA_RAIZ) not in sys.path:
    sys.path.insert(0, str(CARPETA_RAIZ))

from app.db import get_connection
from app.config import get_carpeta_base
from app.ui.ventana_principal import ejecutar_aplicacion


def main():
    # Inicializar carpeta base y base de datos SQLite si aún no existen
    carpeta_base = get_carpeta_base()
    carpeta_base.mkdir(parents=True, exist_ok=True)
    (carpeta_base / "Clientes").mkdir(parents=True, exist_ok=True)

    # Inicializar base de datos
    conn = get_connection()
    conn.close()

    # Abrir la ventana principal de la aplicación
    ejecutar_aplicacion()


if __name__ == "__main__":
    main()

