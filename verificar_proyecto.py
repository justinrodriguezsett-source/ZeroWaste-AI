"""Ejecutar junto a asistente_ia.py. No modifica datos ni instala paquetes."""
from pathlib import Path
from unittest.mock import patch
import importlib
import os
import sys
import unittest

BASE = Path(__file__).resolve().parent
DATOS = BASE / "datos"


class Revision(unittest.TestCase):
    def test_01_motor_y_plan(self):
        import motor
        import simulador
        import pandas as pd
        ventas = pd.read_excel(DATOS / "cafeteria.xlsx")
        for nombre, unidad in [("MUFFIN", "unidades"), ("LIMONADA", "L"), ("GRANOLA", "kg")]:
            with self.subTest(producto=nombre):
                r = motor.analizar_producto(ventas, nombre, 7, unidad)
                print(nombre, r["total"], unidad, r["metodo"], "MAE", round(r["mae"], 3))
                self.assertEqual(len(r["pronostico"]), 7)
                self.assertGreaterEqual(r["dias_evaluados"], 7)
                self.assertAlmostEqual(r["mae"], min(r["errores"].values()))
                if nombre == "MUFFIN":
                    self.assertEqual(r["total"], 168)
                for stock in (0, 20, 10000):
                    plan = simulador.planificar_produccion(r["pronostico"], stock, unidad)
                    self.assertAlmostEqual(plan["total_produccion"], max(0, r["total"]-stock))
                    self.assertAlmostEqual(plan["inventario_restante"], max(0, stock-r["total"]))

    def test_02_simulador(self):
        from simulador import simular_escenario
        r = simular_escenario(620, 700, 1.25, 100.5, "kg")
        self.assertEqual((r["excedentes"], r["costo_riesgo"]), (180.5, 225.63))
        for invalido in [-1, 2.5, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                simular_escenario(10, invalido, 1)

    def test_03_archivos_locales(self):
        for archivo in ("asistente_ia.py", "numeros.py", "motor.py", "adaptador.py", "simulador.py",
                        "datos/Bakery sales.csv", "datos/supermercado_84_dias.xlsx", "datos/cafeteria.xlsx"):
            with self.subTest(archivo=archivo):
                self.assertTrue((BASE/archivo).is_file(), archivo)
        for nombre in ("rapidfuzz", "openpyxl", "ollama", "prophet", "pandas", "numpy", "httpx"):
            with self.subTest(paquete=nombre):
                importlib.import_module(nombre)

    def test_04_carga_real(self):
        from adaptador import cargar_datos
        from motor import analizar_producto
        for archivo, producto, unidad, total in [
            ("Bakery sales.csv", "CROISSANT", "unidades", 270),
            ("supermercado_84_dias.xlsx", "ARROZ", "kg", 620),
            ("cafeteria.xlsx", "MUFFIN", "unidades", 168)
        ]:
            with self.subTest(archivo=archivo):
                tabla = cargar_datos(DATOS/archivo)
                r = analizar_producto(tabla, producto, 7, unidad)
                self.assertAlmostEqual(r["total"], total, places=2)

    def test_05_validacion(self):
        import asistente_ia as a
        for archivo, patron in [("falta_medida.csv", "Faltan medidas"), ("mezcla_medidas.csv", "mezcla varias")]:
            with self.subTest(archivo=archivo):
                with self.assertRaisesRegex(ValueError, patron):
                    a.elegir_unidad("LIMONADA", a.leer_medidas(DATOS/archivo))

    def test_06_preguntas(self):
        import asistente_ia as a
        import pandas as pd
        r = dict(producto="ARROZ", unidad="kg", total=620., metodo="Original", mae=0,
                 dias_evaluados=28, pronostico=pd.DataFrame({"Fecha":pd.date_range("2026-11-30", periods=7),
                                                          "Demanda estimada":[80]*5+[110]*2}))
        casos = [
            ("ke pasa si konpro 700 kilos", "225.63"),
            ("¿Y si compro el doble de lo recomendado?", "649.38"),
            ("¿Qué pasa si mi inventario aumenta en 200 kg?", "319.5"),
            ("¿Qué pasa si compro 50 gatos?", "No reconozco"),
            ("¿Puedes garantizar que no perderé dinero?", "No puedo garantizar"),
            ("¿Qué modelo de inteligencia artificial utilizas?", "Prophet"),
            ("¿De dónde obtienes tus predicciones?", "históricas"),
            ("¿Cuál es la capital de Francia?", "inventario"),
            ("¿Qué pasa si compro -0,5 kg?", "negativa"),
            ("¿Cuánto dinero perdería si me sobran 25 kg?", "31.25"),
            ("¿Cuánto perdería si me sobran 25 kg de harina?", "cambia de producto"),
            ("si compro 999999999999999999999999999999 kg", "larga"),
            ("si compro 10 kg y la demanda aumenta un 15%", "por separado"),
            ("si compro 700 kg", "180.5"),
            ("si compro 2 litros", "registrado"),
            ("si aumenta la demanda un 15%", "612.5"),
            ("cómo distribuirías mi reposición semanal", "519.5"),
        ]
        if not pd.Timestamp("2026-11-30") <= pd.Timestamp.today().normalize()+pd.Timedelta(days=1) <= pd.Timestamp("2026-12-06"):
            casos.append(("¿Qué pasa si mañana vendo el doble?", "fuera"))
        for pregunta, esperado in casos:
            with self.subTest(pregunta=pregunta):
                respuesta = a.consultar_simulacion(pregunta, r, 1.25, 100.5, "reponer")
                self.assertIn(esperado, respuesta or "")
        self.assertEqual(r["total"], 620)

    def test_07_numeros(self):
        from numeros import convertir_numeros
        self.assertIn("2350", convertir_numeros("compro dos mil trescientas cincuenta unidades"))

    def test_08_ollama_desconectado(self):
        import asistente_ia as a
        historial = []
        with patch.object(a.ollama, "chat", side_effect=ConnectionError("prueba")):
            self.assertIn("Ollama", a.responder_ia("hola", historial))
        self.assertEqual(historial, [])

    def test_09_ollama_local(self):
        import ollama
        from asistente_ia import MODELO
        cliente = ollama.Client(host="http://127.0.0.1:11434", timeout=90)
        respuesta = cliente.chat(model=MODELO, messages=[{"role":"user", "content":"Responde en español con un saludo breve."}], options={"num_predict":32})
        self.assertTrue(respuesta["message"]["content"].strip())

if __name__ == "__main__":
    os.chdir(BASE)
    print("Python", sys.version.split()[0], "en", sys.executable)
    print("Pruebas de consola y modelo local. La interfaz web se comprueba por separado.")
    unittest.main(verbosity=2)
