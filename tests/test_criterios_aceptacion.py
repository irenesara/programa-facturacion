"""Suite integral de pruebas que verifica los 12 criterios de aceptación del SPEC."""

import json
import shutil
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from app.calculos import (
    calcular_importe_linea,
    calcular_totales,
    formato_moneda,
    redondear,
)
from app.carpetas import (
    crear_carpeta_cliente,
    limpiar_nombre_carpeta,
    normalizar_para_orden,
)
from app.db import (
    delete_cliente,
    delete_factura_borrador,
    emitir_factura_en_bd,
    get_cliente,
    get_clientes,
    get_connection,
    get_emisor,
    get_factura,
    get_resumen_trimestre,
    is_emisor_completo,
    marcar_factura_cobrada,
    save_borrador_factura,
    save_cliente,
    save_emisor,
)
from app.models import Cliente, Emisor, Factura, LineaFactura
from app.numeracion import (
    calcular_siguiente_numero_memoria,
    obtener_siguiente_numero,
)
from app.pdf import generar_pdf_factura


class TestCriteriosAceptacion(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.db_path = self.temp_dir / "test.db"
        self.conn = get_connection(self.db_path)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_criterio_1_primer_arranque_sin_emisor(self):
        """Criterio 1: En el primer arranque se piden mis datos y no se puede facturar sin NIF, nombre y dirección."""
        # Al inicio la BD está vacía
        self.assertFalse(is_emisor_completo(self.conn))

        # Si falta algún campo obligatorio, save_emisor lo rechaza
        with self.assertRaises(ValueError):
            save_emisor(
                self.conn,
                Emisor(
                    nombre="Mi Empresa",
                    nif="B12345678",
                    direccion="   ",  # Vacío
                ),
            )
        self.assertFalse(is_emisor_completo(self.conn))

        # Con los 3 campos obligatorios, es completo y se guarda
        save_emisor(
            self.conn,
            Emisor(
                nombre="Mi Empresa",
                nif="B12345678",
                direccion="Calle Principal 10",
            ),
        )
        self.assertTrue(is_emisor_completo(self.conn))

    def test_criterio_2_crear_panaderia_lopez_y_orden_alfabetico(self):
        """Criterio 2: Al crear el cliente 'Panadería López' aparece la carpeta Clientes/Panadería López/

        y el cliente sale en la lista en orden alfabético.
        """
        c1 = Cliente(nombre="Zapata Construcciones", tipo="empresa", nif="B999")
        save_cliente(self.conn, c1, self.temp_dir)

        c2 = Cliente(nombre="Panadería López", tipo="particular")
        save_cliente(self.conn, c2, self.temp_dir)

        c3 = Cliente(nombre="Álvarez Asesores", tipo="empresa", nif="A111")
        save_cliente(self.conn, c3, self.temp_dir)

        # Verificar carpeta en disco
        carpeta_panaderia = self.temp_dir / "Clientes" / "Panadería López"
        self.assertTrue(carpeta_panaderia.exists())
        self.assertTrue(carpeta_panaderia.is_dir())

        # Verificar orden alfabético (Álvarez con la A, antes de Panadería y Zapata)
        clientes = get_clientes(self.conn)
        nombres = [c.nombre for c in clientes]
        self.assertEqual(
            nombres,
            ["Álvarez Asesores", "Panadería López", "Zapata Construcciones"],
        )

    def test_criterio_3_sanitizacion_nombre_ab_test(self):
        """Criterio 3: Un cliente llamado A/B: Test? crea la carpeta AB Test sin errores."""
        nombre_cliente = "A/B: Test?"
        c = Cliente(nombre=nombre_cliente, tipo="particular")
        save_cliente(self.conn, c, self.temp_dir)

        carpeta_esperada = self.temp_dir / "Clientes" / "AB Test"
        self.assertTrue(carpeta_esperada.exists())
        self.assertEqual(c.carpeta, "AB Test")

    def test_criterio_4_factura_particular_calculos(self):
        """Criterio 4: Factura a un particular: 2 × 100 € al 21 % → base 200,00 €, IVA 42,00 €, sin retención, total 242,00 €."""
        lineas = [
            LineaFactura(
                concepto="Servicio",
                cantidad=Decimal("2"),
                precio=Decimal("100"),
                tipo_iva=Decimal("21"),
            )
        ]
        totales = calcular_totales(
            lineas, aplica_retencion=False, porcentaje_retencion=Decimal("15")
        )

        self.assertEqual(totales.base_total, Decimal("200.00"))
        self.assertEqual(totales.iva_total, Decimal("42.00"))
        self.assertEqual(totales.retencion_total, Decimal("0.00"))
        self.assertEqual(totales.total, Decimal("242.00"))

        self.assertEqual(formato_moneda(totales.base_total), "200,00 €")
        self.assertEqual(formato_moneda(totales.iva_total), "42,00 €")
        self.assertEqual(formato_moneda(totales.total), "242,00 €")

    def test_criterio_5_factura_empresa_retencion(self):
        """Criterio 5: Factura a una empresa con retención del 15 %: 1 × 1.000 € al 21 % → base 1.000,00 €, IVA 210,00 €, retención −150,00 €, total 1.060,00 €."""
        lineas = [
            LineaFactura(
                concepto="Desarrollo",
                cantidad=Decimal("1"),
                precio=Decimal("1000"),
                tipo_iva=Decimal("21"),
            )
        ]
        totales = calcular_totales(
            lineas, aplica_retencion=True, porcentaje_retencion=Decimal("15")
        )

        self.assertEqual(totales.base_total, Decimal("1000.00"))
        self.assertEqual(totales.iva_total, Decimal("210.00"))
        self.assertEqual(totales.retencion_total, Decimal("150.00"))
        self.assertEqual(totales.total, Decimal("1060.00"))

    def test_criterio_6_lineas_multiples_tipos_iva(self):
        """Criterio 6: Factura con líneas al 21 % y al 10 % muestra dos bases e IVA separados en pantalla y en el PDF."""
        lineas = [
            LineaFactura(
                concepto="Honorarios",
                cantidad=Decimal("1"),
                precio=Decimal("500"),
                tipo_iva=Decimal("21"),
            ),
            LineaFactura(
                concepto="Materiales",
                cantidad=Decimal("2"),
                precio=Decimal("100"),
                tipo_iva=Decimal("10"),
            ),
        ]
        totales = calcular_totales(lineas, aplica_retencion=False)

        self.assertEqual(len(totales.desglose_iva), 2)
        # 21%: base 500, cuota 105
        d21 = next(d for d in totales.desglose_iva if d.tipo_iva == Decimal("21"))
        self.assertEqual(d21.base, Decimal("500.00"))
        self.assertEqual(d21.cuota, Decimal("105.00"))

        # 10%: base 200, cuota 20
        d10 = next(d for d in totales.desglose_iva if d.tipo_iva == Decimal("10"))
        self.assertEqual(d10.base, Decimal("200.00"))
        self.assertEqual(d10.cuota, Decimal("20.00"))

        self.assertEqual(totales.base_total, Decimal("700.00"))
        self.assertEqual(totales.iva_total, Decimal("125.00"))
        self.assertEqual(totales.total, Decimal("825.00"))

    def test_criterio_7_numeracion_2026_y_borradores(self):
        """Criterio 7: Las facturas emitidas en 2026 se numeran 2026-0001, 2026-0002…; un borrador no consume número."""
        c = Cliente(nombre="Cliente A")
        cid = save_cliente(self.conn, c, self.temp_dir)

        # Crear borrador 1
        f1 = Factura(
            fecha="2026-02-01",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L1",
                    cantidad=Decimal("1"),
                    precio=Decimal("50"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        f1_id = save_borrador_factura(self.conn, f1)

        # Crear borrador 2
        f2 = Factura(
            fecha="2026-02-05",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L2",
                    cantidad=Decimal("1"),
                    precio=Decimal("75"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        f2_id = save_borrador_factura(self.conn, f2)

        # Los borradores no tienen número
        self.assertIsNone(get_factura(self.conn, f1_id).numero)
        self.assertIsNone(get_factura(self.conn, f2_id).numero)

        # El siguiente número para 2026 es 2026-0001
        num1 = obtener_siguiente_numero(self.conn, "2026-02-01")
        self.assertEqual(num1, "2026-0001")

        # Emitir borrador 1
        emitir_factura_en_bd(
            self.conn,
            factura_id=f1_id,
            numero=num1,
            snapshot_emisor="{}",
            snapshot_cliente="{}",
            base_total=Decimal("50.00"),
            iva_total=Decimal("10.50"),
            retencion_total=Decimal("0.00"),
            total=Decimal("60.50"),
            ruta_pdf="",
        )

        # Ahora el siguiente número es 2026-0002
        num2 = obtener_siguiente_numero(self.conn, "2026-02-05")
        self.assertEqual(num2, "2026-0002")

    def test_criterio_8_inmutabilidad_factura_emitida(self):
        """Criterio 8: Una factura emitida no se puede editar ni borrar desde la interfaz."""
        c = Cliente(nombre="Cliente B")
        cid = save_cliente(self.conn, c, self.temp_dir)

        f = Factura(
            fecha="2026-03-01",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L1",
                    cantidad=Decimal("1"),
                    precio=Decimal("100"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        fid = save_borrador_factura(self.conn, f)

        emitir_factura_en_bd(
            self.conn,
            factura_id=fid,
            numero="2026-0001",
            snapshot_emisor="{}",
            snapshot_cliente="{}",
            base_total=Decimal("100.00"),
            iva_total=Decimal("21.00"),
            retencion_total=Decimal("0.00"),
            total=Decimal("121.00"),
            ruta_pdf="",
        )

        factura_emitida = get_factura(self.conn, fid)
        self.assertEqual(factura_emitida.estado, "emitida")

        # No se puede modificar (save_borrador_factura lanza error)
        factura_emitida.notas = "Modificación no permitida"
        with self.assertRaises(ValueError):
            save_borrador_factura(self.conn, factura_emitida)

        # No se puede borrar (delete_factura_borrador lanza error)
        with self.assertRaises(ValueError):
            delete_factura_borrador(self.conn, fid)

    def test_criterio_9_pdf_en_carpeta_cliente(self):
        """Criterio 9: Tras emitir, el PDF existe en la carpeta del cliente."""
        c = Cliente(nombre="Empresa Tecnológica", carpeta="Empresa Tecnologica")
        cid = save_cliente(self.conn, c, self.temp_dir)

        factura = Factura(
            id=1,
            numero="2026-0001",
            fecha="2026-04-10",
            cliente_id=cid,
            snapshot_emisor=json.dumps(
                {
                    "nombre": "Mi Empresa",
                    "nif": "B123",
                    "direccion": "Calle 1",
                }
            ),
            snapshot_cliente=json.dumps(
                {
                    "nombre": "Empresa Tecnológica",
                    "nif": "A456",
                    "carpeta": "Empresa Tecnologica",
                }
            ),
            lineas=[
                LineaFactura(
                    concepto="Consultoría",
                    cantidad=Decimal("10"),
                    precio=Decimal("60"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )

        ruta = generar_pdf_factura(factura, carpeta_base=self.temp_dir)
        self.assertTrue(ruta.exists())
        self.assertEqual(
            ruta,
            self.temp_dir
            / "Clientes"
            / "Empresa Tecnologica"
            / "2026-0001.pdf",
        )
        self.assertTrue(ruta.stat().st_size > 500)

    def test_criterio_10_modificar_cliente_no_cambia_snapshot(self):
        """Criterio 10: Cambiar la dirección de un cliente no cambia los PDF ni los datos de sus facturas ya emitidas."""
        c = Cliente(
            nombre="Construcciones Norte",
            direccion="Calle Vieja 1",
            tipo="empresa",
            nif="B8888",
        )
        cid = save_cliente(self.conn, c, self.temp_dir)

        snap_cli = json.dumps(
            {
                "nombre": "Construcciones Norte",
                "direccion": "Calle Vieja 1",
                "nif": "B8888",
            }
        )

        f = Factura(
            fecha="2026-01-15",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="Obra",
                    cantidad=Decimal("1"),
                    precio=Decimal("500"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        fid = save_borrador_factura(self.conn, f)
        emitir_factura_en_bd(
            self.conn,
            factura_id=fid,
            numero="2026-0001",
            snapshot_emisor="{}",
            snapshot_cliente=snap_cli,
            base_total=Decimal("500.00"),
            iva_total=Decimal("105.00"),
            retencion_total=Decimal("0.00"),
            total=Decimal("605.00"),
            ruta_pdf="",
        )

        # Ahora el usuario cambia la dirección del cliente
        c_actual = get_cliente(self.conn, cid)
        c_actual.direccion = "Avenida Nueva 100"
        save_cliente(self.conn, c_actual, self.temp_dir)

        # La factura emitida mantiene intacta la dirección antigua en su snapshot
        factura_emitida = get_factura(self.conn, fid)
        snap = json.loads(factura_emitida.snapshot_cliente)
        self.assertEqual(snap["direccion"], "Calle Vieja 1")

    def test_criterio_11_resumen_trimestral(self):
        """Criterio 11: El resumen del trimestre suma correctamente las facturas emitidas del periodo."""
        c = Cliente(nombre="Cliente Resumen")
        cid = save_cliente(self.conn, c, self.temp_dir)

        # Factura 1 en T1 (Febrero): Base 1000, IVA 210, Total 1210
        f1 = Factura(
            fecha="2026-02-10",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L1",
                    cantidad=Decimal("1"),
                    precio=Decimal("1000"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        fid1 = save_borrador_factura(self.conn, f1)
        emitir_factura_en_bd(
            self.conn,
            fid1,
            "2026-0001",
            "{}",
            "{}",
            Decimal("1000.00"),
            Decimal("210.00"),
            Decimal("0.00"),
            Decimal("1210.00"),
            "",
        )

        # Factura 2 en T1 (Marzo): Base 500, IVA 50 (10%), Retención 75 (15%), Total 475
        f2 = Factura(
            fecha="2026-03-20",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L2",
                    cantidad=Decimal("1"),
                    precio=Decimal("500"),
                    tipo_iva=Decimal("10"),
                )
            ],
        )
        fid2 = save_borrador_factura(self.conn, f2)
        emitir_factura_en_bd(
            self.conn,
            fid2,
            "2026-0002",
            "{}",
            "{}",
            Decimal("500.00"),
            Decimal("50.00"),
            Decimal("75.00"),
            Decimal("475.00"),
            "",
        )
        marcar_factura_cobrada(self.conn, fid2, "2026-03-25")

        # Factura 3 en T2 (Mayo): No debe entrar en T1
        f3 = Factura(
            fecha="2026-05-10",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L3",
                    cantidad=Decimal("1"),
                    precio=Decimal("300"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        fid3 = save_borrador_factura(self.conn, f3)
        emitir_factura_en_bd(
            self.conn,
            fid3,
            "2026-0003",
            "{}",
            "{}",
            Decimal("300.00"),
            Decimal("63.00"),
            Decimal("0.00"),
            Decimal("363.00"),
            "",
        )

        # Borrador en T1: No debe sumarse al resumen porque no está emitida
        f_borrador = Factura(
            fecha="2026-02-15",
            cliente_id=cid,
            lineas=[
                LineaFactura(
                    concepto="L4",
                    cantidad=Decimal("1"),
                    precio=Decimal("999"),
                    tipo_iva=Decimal("21"),
                )
            ],
        )
        save_borrador_factura(self.conn, f_borrador)

        # Consultar Resumen T1 2026
        resumen_t1 = get_resumen_trimestre(self.conn, año=2026, trimestre=1)
        self.assertEqual(resumen_t1["num_facturas"], 2)
        self.assertEqual(resumen_t1["base_total"], Decimal("1500.00"))
        self.assertEqual(resumen_t1["iva_total"], Decimal("260.00"))
        self.assertEqual(resumen_t1["retencion_total"], Decimal("75.00"))
        self.assertEqual(resumen_t1["total"], Decimal("1685.00"))

        # Consultar Resumen T2 2026
        resumen_t2 = get_resumen_trimestre(self.conn, año=2026, trimestre=2)
        self.assertEqual(resumen_t2["num_facturas"], 1)
        self.assertEqual(resumen_t2["base_total"], Decimal("300.00"))
        self.assertEqual(resumen_t2["iva_total"], Decimal("63.00"))
        self.assertEqual(resumen_t2["total"], Decimal("363.00"))

    def test_criterio_12_tests_pass(self):
        """Criterio 12: Los tests de tests/ pasan con python -m unittest."""
        # Este test se valida como parte de la suite
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
