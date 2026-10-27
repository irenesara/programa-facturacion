import unittest
from app.numeracion import calcular_siguiente_numero_memoria


class TestNumeracion(unittest.TestCase):
    def test_primera_factura_del_año(self):
        """Criterio 7: El contador empieza en 0001 cada año."""
        num = calcular_siguiente_numero_memoria([], "2026-01-15")
        self.assertEqual(num, "2026-0001")

    def test_facturas_consecutivas(self):
        """Criterio 7: Las facturas emitidas en 2026 se numeran 2026-0001, 2026-0002..."""
        existentes = [("2026-0001", "2026-01-10")]
        num2 = calcular_siguiente_numero_memoria(existentes, "2026-01-15")
        self.assertEqual(num2, "2026-0002")

        existentes.append(("2026-0002", "2026-01-15"))
        num3 = calcular_siguiente_numero_memoria(existentes, "2026-01-20")
        self.assertEqual(num3, "2026-0003")

    def test_cambio_de_año_reinicia_contador(self):
        existentes_2026 = [("2026-0001", "2026-01-10"), ("2026-0002", "2026-05-10")]
        # Emisión en 2027 debe empezar en 2027-0001
        num_2027 = calcular_siguiente_numero_memoria(existentes_2026, "2027-01-05")
        self.assertEqual(num_2027, "2027-0001")

    def test_fechas_no_decrecientes(self):
        """No se puede emitir una factura con fecha anterior a la última emitida del año."""
        existentes = [
            ("2026-0001", "2026-03-01"),
            ("2026-0002", "2026-03-15"),
        ]
        # Misma fecha que la última es válido
        num3 = calcular_siguiente_numero_memoria(existentes, "2026-03-15")
        self.assertEqual(num3, "2026-0003")

        # Fecha posterior es válido
        num4 = calcular_siguiente_numero_memoria(existentes, "2026-03-20")
        self.assertEqual(num4, "2026-0003")

        # Fecha anterior a la última emitida debe lanzar ValueError
        with self.assertRaises(ValueError):
            calcular_siguiente_numero_memoria(existentes, "2026-03-10")


if __name__ == "__main__":
    unittest.main()

