import unittest
import tempfile
import shutil
from pathlib import Path
from app.carpetas import (
    limpiar_nombre_carpeta,
    asignar_nombre_carpeta,
    crear_carpeta_cliente,
    renombrar_carpeta_cliente,
    borrar_carpeta_cliente_si_vacia,
    normalizar_para_orden,
)


class TestCarpetas(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_criterio_2_panaderia_lopez(self):
        """Criterio 2: Panadería López -> carpeta 'Panadería López'."""
        nombre = "Panadería López"
        limpio = limpiar_nombre_carpeta(nombre)
        self.assertEqual(limpio, "Panadería López")

        dir_creado = crear_carpeta_cliente(self.temp_dir, limpio)
        self.assertTrue(dir_creado.exists())
        self.assertTrue(dir_creado.is_dir())
        self.assertEqual(dir_creado.name, "Panadería López")

    def test_criterio_3_ab_test(self):
        """Criterio 3: 'A/B: Test?' crea la carpeta 'AB Test' sin errores."""
        nombre = "A/B: Test?"
        limpio = limpiar_nombre_carpeta(nombre)
        self.assertEqual(limpio, "AB Test")

        dir_creado = crear_carpeta_cliente(self.temp_dir, limpio)
        self.assertTrue(dir_creado.exists())
        self.assertEqual(dir_creado.name, "AB Test")

    def test_nombre_con_caracteres_prohibidos_variados(self):
        nombre = '  Empresa * "Super" <1> | 2.0: / \\ ? .  '
        limpio = limpiar_nombre_carpeta(nombre)
        # Quita * " < > | : / \ ? y puntos/espacios al extremo
        self.assertEqual(limpio, "Empresa Super 1 2.0")

    def test_nombre_completamente_invalido_usa_fallback(self):
        limpio = limpiar_nombre_carpeta("???:***", fallback_id=42)
        self.assertEqual(limpio, "Cliente_42")

        limpio_sin_id = limpiar_nombre_carpeta("   ...   ")
        self.assertEqual(limpio_sin_id, "Cliente")

    def test_sufijos_cuando_ya_existe_carpeta(self):
        crear_carpeta_cliente(self.temp_dir, "Construcciones")
        nombre_asignado = asignar_nombre_carpeta(self.temp_dir, "Construcciones")
        self.assertEqual(nombre_asignado, "Construcciones (2)")

        crear_carpeta_cliente(self.temp_dir, "Construcciones (2)")
        nombre_asignado_3 = asignar_nombre_carpeta(self.temp_dir, "Construcciones")
        self.assertEqual(nombre_asignado_3, "Construcciones (3)")

    def test_renombrar_carpeta(self):
        crear_carpeta_cliente(self.temp_dir, "Antiguo")
        archivo_test = self.temp_dir / "Clientes" / "Antiguo" / "test.txt"
        archivo_test.write_text("datos")

        renombrar_carpeta_cliente(self.temp_dir, "Antiguo", "Nuevo")
        self.assertFalse((self.temp_dir / "Clientes" / "Antiguo").exists())
        self.assertTrue((self.temp_dir / "Clientes" / "Nuevo").exists())
        self.assertTrue((self.temp_dir / "Clientes" / "Nuevo" / "test.txt").exists())

    def test_borrar_carpeta_solo_si_vacia(self):
        crear_carpeta_cliente(self.temp_dir, "Vacia")
        crear_carpeta_cliente(self.temp_dir, "ConArchivos")
        (self.temp_dir / "Clientes" / "ConArchivos" / "factura.pdf").write_text("pdf")

        # La vacía se borra
        self.assertTrue(borrar_carpeta_cliente_si_vacia(self.temp_dir, "Vacia"))
        self.assertFalse((self.temp_dir / "Clientes" / "Vacia").exists())

        # La que tiene archivos NO se borra
        self.assertFalse(borrar_carpeta_cliente_si_vacia(self.temp_dir, "ConArchivos"))
        self.assertTrue((self.temp_dir / "Clientes" / "ConArchivos").exists())

    def test_orden_alfabetico_sin_distinguir_tildes_ni_mayusculas(self):
        """Álvarez va con la A."""
        nombres = ["Zapata", "álvarez", "Benítez", "Álvarez", "antonio"]
        nombres_ordenados = sorted(nombres, key=normalizar_para_orden)
        # Ambos Álvarez/álvarez y antonio deben ir antes de Benítez y Zapata
        self.assertIn(nombres_ordenados[0].lower(), ["álvarez", "antonio"])
        self.assertIn(nombres_ordenados[1].lower(), ["álvarez", "antonio"])
        self.assertIn(nombres_ordenados[2].lower(), ["álvarez", "antonio"])
        self.assertEqual(nombres_ordenados[3], "Benítez")
        self.assertEqual(nombres_ordenados[4], "Zapata")


if __name__ == "__main__":
    unittest.main()

