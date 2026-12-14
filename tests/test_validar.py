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

    def test_archivos_de_despliegue_prohibidos(self):
        for ruta in ["Dockerfile", "backend/Dockerfile", "Dockerfile.prod", "api.Dockerfile",
                     "backend/.dockerignore", "docker-compose.yml", "docker-compose.prod.yaml",
                     "compose.yaml", "railway.json", "railway.toml", "nixpacks.toml",
                     "Procfile", "deploy/run.sh"]:
            with self.subTest(ruta=ruta):
                self.assertEqual(len(problemas(linea(ruta))), 1)

    def test_nombres_parecidos_pasan(self):
        for ruta in ["backend/app/deploy/x.py", "docs/dockerfile-notas.md", "compose.py", "deploy.md"]:
            with self.subTest(ruta=ruta):
                self.assertEqual(problemas(linea(ruta)), [])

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
