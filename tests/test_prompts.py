import unittest
from pathlib import Path

PROMPT = Path(__file__).resolve().parents[1] / "prompt"


class SinTestsParaDocumentacion(unittest.TestCase):
    """El agente que programa y el QA que revisa tienen que coincidir: si el QA exigiera un test para un cambio de solo texto,
    el agente lo escribiría, rompería el criterio «no tocar otros archivos» y la tarea terminaría con intentos de más."""

    def test_el_agente_no_escribe_tests_para_documentacion_ni_alcance(self):
        texto = (PROMPT / "agente.md").read_text(encoding="utf-8")
        self.assertIn("No escribas tests para cambios de solo documentación o texto", texto)
        self.assertIn("«no tocar otros archivos»", texto)

    def test_el_qa_no_pide_tests_para_documentacion_ni_alcance(self):
        texto = (PROMPT / "qa.md").read_text(encoding="utf-8")
        self.assertIn("No pidas tests para cambios de solo documentación o texto", texto)
        self.assertIn("«no tocar otros archivos»", texto)
        self.assertIn("agregó un archivo de tests cuando se pidió tocar solo el README", texto)


if __name__ == "__main__":
    unittest.main()
