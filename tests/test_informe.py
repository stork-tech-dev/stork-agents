import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from informe import informe  # noqa: E402


class Informe(unittest.TestCase):
    def test_completo(self):
        r = {"result": "Listo.", "num_turns": 12,
             "usage": {"input_tokens": 10, "output_tokens": 5,
                       "cache_read_input_tokens": 100, "cache_creation_input_tokens": 1}}
        t = informe(r, "haiku", "..\n148 passed in 9s\n\n", ["backend/app/x.py"])
        for esperado in ["haiku", "12", "116", "148 passed in 9s", "Listo."]:
            self.assertIn(esperado, t)
        self.assertNotIn("Revisar con cuidado", t)

    def test_avisa_si_cambian_tests(self):
        t = informe({}, "sonnet", "", ["backend/tests/test_x.py"])
        self.assertIn("Revisar con cuidado", t)
        self.assertIn("backend/tests/test_x.py", t)
        self.assertIn("sin datos", t)


if __name__ == "__main__":
    unittest.main()
