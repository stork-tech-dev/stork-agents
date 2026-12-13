import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validar import problemas  # noqa: E402


def linea(ruta, modo="100644"):
    return f":100644 {modo} aaaaaaa bbbbbbb M\t{ruta}\n"


class Validar(unittest.TestCase):
    def test_codigo_normal_pasa(self):
        self.assertEqual(problemas(linea("backend/app/x.py") + linea(".env.example")), [])

    def test_rutas_prohibidas(self):
        for ruta in [".github/workflows/a.yml", ".claude/settings.json", "CLAUDE.md",
                     "backend/CLAUDE.md", ".env", "backend/.env.local", ".GitHub/a"]:
            with self.subTest(ruta=ruta):
                self.assertEqual(len(problemas(linea(ruta))), 1)

    def test_enlaces_y_submodulos(self):
        for modo in ["120000", "160000"]:
            self.assertEqual(len(problemas(linea("backend/x", modo))), 1)

    def test_borrar_prohibido_tambien(self):
        self.assertEqual(len(problemas(":100644 000000 aaaaaaa 0000000 D\tCLAUDE.md\n")), 1)

    def test_ruta_entre_comillas_se_rechaza(self):
        self.assertEqual(len(problemas(linea('"raro\\n.py"'))), 1)

    def test_parche_vacio(self):
        self.assertEqual(problemas(""), ["El parche está vacío."])


if __name__ == "__main__":
    unittest.main()
