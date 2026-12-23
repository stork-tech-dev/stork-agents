import json
import unittest
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "config" / "sandbox.json"


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.sandbox = json.loads(RUTA.read_text(encoding="utf-8"))["sandbox"]

    def test_esta_prendido_y_no_corre_sin_sandbox(self):
        self.assertIs(self.sandbox["enabled"], True)
        self.assertIs(self.sandbox["failIfUnavailable"], True)

    def test_no_hay_escape_del_sandbox(self):
        self.assertIs(self.sandbox["allowUnsandboxedCommands"], False)

    def test_la_red_esta_cerrada(self):
        red = self.sandbox["network"]
        self.assertEqual(red["allowedDomains"], [])
        self.assertIs(red["strictAllowlist"], True)

    def test_no_hay_mas_claves_de_red_de_las_que_conocemos(self):
        # Una clave nueva de red (proxy propio, binding local, …) tiene que pasar por una revisión.
        self.assertEqual(set(self.sandbox["network"]), {"allowedDomains", "strictAllowlist"})
