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


class LaFichaDiceSusLimites(unittest.TestCase):
    """Los criterios no se pueden recortar sin cambiar de sentido, así que el analista tiene que conocer el tope: si no, la ficha se rechaza."""

    def test_el_prompt_de_la_ficha_nombra_el_tope_de_cada_criterio(self):
        texto = (PROMPT / "ficha.md").read_text(encoding="utf-8")
        self.assertIn("300 caracteres como máximo", texto.split("- prueba:")[1].split("- dudas:")[0])


class ElArquitectoDiceSusLimites(unittest.TestCase):
    def test_el_prompt_del_arquitecto_nombra_los_topes_de_cada_parte(self):
        texto = (PROMPT / "arquitecto.md").read_text(encoding="utf-8")
        for tope in ("hasta 100 caracteres", "hasta 4000 caracteres", "listo hasta 500"):
            self.assertIn(tope, texto)


if __name__ == "__main__":
    unittest.main()
