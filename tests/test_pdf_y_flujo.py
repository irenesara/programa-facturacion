import unittest
import tempfile
import shutil
import json
from pathlib import Path
from decimal import Decimal
from app.models import Factura, LineaFactura, Emisor, Cliente
from app.pdf import generar_pdf_factura
from app.db import (
    get_connection,
    save_emisor,
    save_cliente,
    save_borrador_factura,
    emitir_factura_en_bd,
    get_factura,
    get_resumen_trimestre,
)
from app.numeracion import obtener_siguiente_numero
from app.calculos import calcular_totales


class TestPdfYFlujo(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.db_path = self.temp_dir / "test.db"
        self.conn = get_connection(self.db_path)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_generacion_pdf_criterios_6_9_10(self):
        """Criterio 6, 9, 10:

        - Factura con líneas al 21% y 10%.
        - PDF generado en la carpeta del cliente.
        - Inmutabilidad: cambiar el cliente no altera el snapshot ni el PDF.
        """
        emisor = Emisor(
            nombre="Juan Autónomo",
            nif="12345678Z",
            direccion="Calle Mayor 1",
            codigo_postal="28001",
            ciudad="Madrid",
            provincia="Madrid",
            iban="ES9121000418450200051332",
            porcentaje_retencion=Decimal("15"),
        )
        save_emisor(self.conn, emisor)

        cliente = Cliente(
            nombre="Panadería López",
            tipo="empresa",
            nif="B12345678",
            direccion="Plaza España 4",
            ciudad="Madrid",
        )
        cliente_id = save_cliente(self.conn, cliente, self.temp_dir)

        factura = Factura(
            fecha="2026-03-15",
            cliente_id=cliente_id,
            aplica_retencion=1,
            porcentaje_retencion=Decimal("15"),
            lineas=[
                LineaFactura(
                    concepto="Desarrollo Web",
                    cantidad=Decimal("1"),
                    precio=Decimal("1000"),
                    tipo_iva=Decimal("21"),
                ),
                LineaFactura(
                    concepto="Manual de usuario impreso",
                    cantidad=Decimal("2"),
                    precio=Decimal("50"),
                    tipo_iva=Decimal("10"),
                ),
            ],
        )

        # 1. Guardar borrador
        factura_id = save_borrador_factura(self.conn, factura)
        self.assertIsNotNone(factura_id)

        # 2. Emitir
        factura_cargada = get_factura(self.conn, factura_id)
        self.assertEqual(factura_cargada.estado, "borrador")
        self.assertIsNone(factura_cargada.numero)

        numero = obtener_siguiente_numero(self.conn, factura_cargada.fecha)
        self.assertEqual(numero, "2026-0001")

        totales = calcular_totales(
            factura_cargada.lineas,
            aplica_retencion=bool(factura_cargada.aplica_retencion),
            porcentaje_retencion=factura_cargada.porcentaje_retencion,
        )

        snapshot_emisor = json.dumps(
            {
                "nombre": emisor.nombre,
                "nif": emisor.nif,
                "direccion": emisor.direccion,
                "codigo_postal": emisor.codigo_postal,
                "ciudad": emisor.ciudad,
                "provincia": emisor.provincia,
                "telefono": emisor.telefono,
                "email": emisor.email,
                "iban": emisor.iban,
                "porcentaje_retencion": str(emisor.porcentaje_retencion),
                "ruta_logo": emisor.ruta_logo,
            }
        )

        snapshot_cliente = json.dumps(
            {
                "nombre": cliente.nombre,
                "tipo": cliente.tipo,
                "nif": cliente.nif,
                "direccion": cliente.direccion,
                "codigo_postal": cliente.codigo_postal,
                "ciudad": cliente.ciudad,
                "provincia": cliente.provincia,
                "carpeta": "Panadería López",
            }
        )

        factura_cargada.numero = numero
        factura_cargada.snapshot_emisor = snapshot_emisor
        factura_cargada.snapshot_cliente = snapshot_cliente

        ruta_pdf = generar_pdf_factura(
            factura_cargada,
            carpeta_base=self.temp_dir,
            cliente_carpeta="Panadería López",
        )

        self.assertTrue(ruta_pdf.exists())
        self.assertEqual(ruta_pdf.name, "2026-0001.pdf")
        self.assertTrue(ruta_pdf.stat().st_size > 1000)

        emitir_factura_en_bd(
            self.conn,
            factura_id=factura_id,
            numero=numero,
            snapshot_emisor=snapshot_emisor,
            snapshot_cliente=snapshot_cliente,
            base_total=totales.base_total,
            iva_total=totales.iva_total,
            retencion_total=totales.retencion_total,
            total=totales.total,
            ruta_pdf=str(ruta_pdf),
        )

        # 3. Comprobar que está emitida y no se puede borrar ni guardar como borrador
        factura_emitida = get_factura(self.conn, factura_id)
        self.assertEqual(factura_emitida.estado, "emitida")
        self.assertEqual(factura_emitida.numero, "2026-0001")

        # Criterio 8: No se puede editar ni borrar
        with self.assertRaises(ValueError):
            save_borrador_factura(self.conn, factura_emitida)

        # Criterio 10: Cambiar datos del cliente no cambia el snapshot de la factura emitida
        cliente.direccion = "Nueva Avenida 999"
        save_cliente(self.conn, cliente, self.temp_dir)

        factura_reconsultada = get_factura(self.conn, factura_id)
        cli_snap = json.loads(factura_reconsultada.snapshot_cliente)
        self.assertEqual(cli_snap["direccion"], "Plaza España 4")

        # Criterio 11: Resumen del trimestre T1 2026
        resumen = get_resumen_trimestre(self.conn, 2026, 1)
        self.assertEqual(resumen["num_facturas"], 1)
        self.assertEqual(resumen["base_total"], Decimal("1100.00"))
        # IVA: 1000 * 0.21 = 210, 100 * 0.10 = 10 -> 220.00
        self.assertEqual(resumen["iva_total"], Decimal("220.00"))
        # Retención: 1100 * 0.15 = 165.00
        self.assertEqual(resumen["retencion_total"], Decimal("165.00"))
        # Total: 1100 + 220 - 165 = 1155.00
        self.assertEqual(resumen["total"], Decimal("1155.00"))


if __name__ == "__main__":
    unittest.main()

