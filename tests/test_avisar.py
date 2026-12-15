import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from avisar import mensaje  # noqa: E402


class Avisar(unittest.TestCase):
    def test_cada_momento(self):
        casos = {"plan": "Plan para revisar", "pr": "PR listo",
                 "borrador": "PR en borrador", "bloqueada": "Bloqueada"}
        for evento, etiqueta in casos.items():
            self.assertEqual(mensaje(evento, "22", "Un título", "https://x/y"),
                             f"{etiqueta}: #22 Un título\nhttps://x/y")

    def test_el_titulo_va_en_una_linea_y_recortado(self):
        texto = mensaje("pr", "1", "uno\ndos\t\x07" + "x" * 200, "https://x/y")
        titulo = texto.split("\n")[0]
        self.assertNotIn("\x07", texto)
        self.assertEqual(len(texto.split("\n")), 2)
        self.assertLessEqual(len(titulo), len("PR listo: #1 ") + 100)
        self.assertIn("uno dos", titulo)

    def test_momento_desconocido(self):
        with self.assertRaises(KeyError):
            mensaje("otro", "1", "t", "u")


if __name__ == "__main__":
    unittest.main()
