import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from veredicto import incompleto, veredicto  # noqa: E402


def salida(texto, **extra):
    return {"subtype": "success", "is_error": False, "result": texto, **extra}


class Veredicto(unittest.TestCase):
    def test_aprobado(self):
        for texto in ["APROBADO", "**APROBADO**", "## Aprobado.\nTodo bien."]:
            self.assertEqual(veredicto(salida(texto)), ("aprobado", ""))

    def test_observaciones(self):
        self.assertEqual(veredicto(salida("OBSERVACIONES:\n- falta un test")),
                         ("observaciones", "- falta un test"))

    def test_sin_revisar(self):
        casos = [{}, salida(""), salida("OBSERVACIONES"), salida("Me parece bien, APROBADO"),
                 salida("APROBADO", is_error=True), {"subtype": "error_max_turns"}]
        for caso in casos:
            self.assertEqual(veredicto(caso), ("sin-revisar", ""), caso)

    def test_trabajo_incompleto(self):
        for texto in ["BLOQUEADO: falta la clave", "**BLOQUEADO:** falta un acceso",
                      "BLOQUEADO: no puedo tocar el Dockerfile"]:
            self.assertTrue(incompleto(salida(texto)), texto)
        # Caso real del 15/12: el agente contestó que no estaba bloqueado.
        for texto in ["BLOQUEADO: no. La tarea está hecha.", "BLOQUEADO: no\nListo.",
                      "BLOQUEADO: no", "Listo.", ""]:
            self.assertFalse(incompleto(salida(texto)), texto)


if __name__ == "__main__":
    unittest.main()
