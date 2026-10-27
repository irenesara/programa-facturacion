"""Módulo de numeración correlativa y validación de fechas no decrecientes."""

import re
from typing import List, Tuple, Optional
from app.calculos import parse_fecha, formato_fecha


def calcular_siguiente_numero_memoria(
    facturas_año: List[Tuple[str, str]], fecha_emision_iso: str
) -> str:
    """Calcula el siguiente número de factura dado un listado de (numero, fecha_iso)

    de facturas emitidas del mismo año.
    Lanza ValueError si la fecha de emisión es anterior a la de la última factura emitida.
    """
    año = fecha_emision_iso.split("-")[0]

    # Filtrar solo facturas válidas del año con formato AAAA-NNNN
    patron = re.compile(rf"^{año}-(\d{{4}})$")
    facturas_validas = []

    for num, f_iso in facturas_año:
        if num and patron.match(num):
            m = patron.match(num)
            secuencia = int(m.group(1))
            facturas_validas.append((secuencia, num, f_iso))

    if not facturas_validas:
        return f"{año}-0001"

    # Ordenar por secuencia
    facturas_validas.sort(key=lambda x: x[0])
    ultimo_sec, ultimo_num, ultima_fecha = facturas_validas[-1]

    # Regla: Las fechas de las facturas emitidas de un mismo año deben ser no decrecientes
    if fecha_emision_iso < ultima_fecha:
        raise ValueError(
            f"La fecha de la factura ({formato_fecha(fecha_emision_iso)}) no puede ser anterior "
            f"a la de la última factura emitida del año {año} ({formato_fecha(ultima_fecha)}, {ultimo_num})."
        )

    siguiente_sec = ultimo_sec + 1
    return f"{año}-{siguiente_sec:04d}"


def obtener_siguiente_numero(conn, fecha_emision: str) -> str:
    """Consulta la base de datos y calcula el siguiente número de factura para la fecha dada."""
    fecha_iso = parse_fecha(fecha_emision)
    año = fecha_iso.split("-")[0]

    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT numero, fecha 
        FROM facturas 
        WHERE estado IN ('emitida', 'cobrada') 
          AND numero LIKE ?
        ORDER BY numero ASC
        """,
        (f"{año}-%",),
    )
    filas = cursor.fetchall()
    return calcular_siguiente_numero_memoria(filas, fecha_iso)

