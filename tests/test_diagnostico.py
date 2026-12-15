import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from diagnostico import diagnostico  # noqa: E402


def salida(texto, **extra):
    return {"subtype": "success", "result": texto, **extra}


class Diagnostico(unittest.TestCase):
    def test_estados(self):
        casos = [
            (salida("INTENTAR\n1. Corregí x"), ("intentar", "1. Corregí x")),
            (salida("**FALTA**\n\nLa clave de la API"), ("falta", "La clave de la API")),
            (salida("INTENTAR"), ("sin-diagnostico", "")),           # sin instrucciones
            (salida("Creo que habría que probar"), ("sin-diagnostico", "")),
            (salida("FALTA\nalgo", is_error=True), ("sin-diagnostico", "")),
            ({}, ("sin-diagnostico", "")),
        ]
        for entrada, esperado in casos:
            self.assertEqual(diagnostico(entrada), esperado, entrada)

    def test_oculta_el_token_y_recorta(self):
        _, texto = diagnostico(salida("FALTA\nsk-ant-oat01-AbC_1-x " + "a" * 5000))
        self.assertNotIn("sk-ant-", texto)
        self.assertEqual(len(texto), 4000)


if __name__ == "__main__":
    unittest.main()
