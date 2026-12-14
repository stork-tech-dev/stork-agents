import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from decidir import decidir  # noqa: E402


class Decidir(unittest.TestCase):
    def test_tabla(self):
        casos = [
            ((True, "aprobado", False, ""), (1, False)),
            ((True, "observaciones", True, "aprobado"), (2, False)),
            ((True, "observaciones", True, "observaciones"), (2, True)),
            ((True, "observaciones", False, ""), (1, True)),    # la corrección rompió los tests
            ((False, "", True, "aprobado"), (2, False)),
            ((False, "", True, "observaciones"), (2, True)),    # no hay tercer desarrollo
            ((True, "sin-revisar", False, ""), (1, True)),
            ((True, "", False, ""), (1, True)),                 # el trabajo de QA se cayó
            ((True, "omitido", False, ""), (1, True)),          # BLOQUEADO
            ((False, "", False, ""), None),
        ]
        for entrada, esperado in casos:
            self.assertEqual(decidir(*entrada), esperado, entrada)


if __name__ == "__main__":
    unittest.main()
