import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from skills import elegir  # noqa: E402

DIFF = """diff --git a/app/services/x.py b/app/services/x.py
--- a/app/services/x.py
+++ b/app/services/x.py
@@ -1,2 +1,2 @@
 contexto_intacto()
-viejo()
+consulta.with_for_update()
"""


def carpeta(**skills):
    d = tempfile.TemporaryDirectory()
    for nombre, texto in skills.items():
        (Path(d.name) / f"{nombre}.md").write_text(texto, encoding="utf-8")
    return d


def nombres(diff, d):
    return [n for n, _ in elegir(diff, [d])]


class Skills(unittest.TestCase):
    def test_por_contenido_ruta_y_sin_cabecera(self):
        with carpeta(bloqueo="---\ncontenido: with_for_update\n---\nMirá locks.",
                     servicios="---\nrutas: services/\n---\nMirá servicios.",
                     siempre="Siempre.",
                     otra="---\nrutas: \\.js$\ncontenido: innerHTML\n---\nJS.") as d:
            self.assertEqual(nombres(DIFF, d), ["bloqueo", "servicios", "siempre"])
            self.assertEqual(elegir(DIFF, [d])[0][1], "Mirá locks.")
            self.assertEqual(len(nombres(None, d)), 4)

    def test_no_mira_el_contexto_ni_los_encabezados(self):
        with carpeta(a="---\ncontenido: contexto_intacto\n---\nx",
                     b="---\ncontenido: b/app\n---\nx") as d:
            self.assertEqual(nombres(DIFF, d), [])

    def test_carpeta_inexistente(self):
        self.assertEqual(elegir(DIFF, ["/no/existe"]), [])

    def test_cabecera_invalida_falla(self):
        for texto in ["---\nruta: x\n---\nx", "---\ncontenido: (\n---\nx"]:
            with carpeta(mala=texto) as d, self.assertRaises(Exception):
                elegir(DIFF, [d])

    def test_las_skills_del_repo_se_leen_y_eligen(self):
        generales = Path(__file__).resolve().parents[1] / "skills"
        self.assertEqual(len(elegir(None, [generales])), 3)
        self.assertIn("bloqueos", nombres(DIFF, generales))


if __name__ == "__main__":
    unittest.main()
