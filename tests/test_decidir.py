import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from decidir import decidir, partida, supervisar  # noqa: E402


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

    def test_con_tercer_intento(self):
        casos = [
            ((True, "observaciones", True, "observaciones", True, "aprobado"), (3, False)),
            ((False, "", False, "", True, "observaciones"), (3, True)),
            ((True, "observaciones", False, "", False, ""), (1, True)),   # el tercero rompió
            ((False, "", False, "", False, ""), None),
        ]
        for entrada, esperado in casos:
            self.assertEqual(decidir(*entrada), esperado, entrada)

    def test_cuando_entra_el_supervisor(self):
        casos = [
            ((False, "", False, ""), True),
            ((True, "observaciones", False, ""), True),
            ((True, "observaciones", True, "observaciones"), True),
            ((False, "", True, "observaciones"), True),
            ((True, "observaciones", True, "aprobado"), False),
            ((False, "", True, "aprobado"), False),
            ((False, "", True, "sin-revisar"), False),   # el QA no observó nada
            ((False, "", True, "omitido"), False),
        ]
        for entrada, esperado in casos:
            self.assertEqual(supervisar(*entrada), esperado, entrada)

    def test_desde_donde_sigue(self):
        casos = [
            ((True, True, False, False), 2),
            ((True, False, False, False), 1),    # el que pasa los tests gana al más nuevo
            ((False, False, False, False), 2),
            ((False, False, False, True), 1),
            ((False, False, True, True), 0),
        ]
        for entrada, esperado in casos:
            self.assertEqual(partida(*entrada), esperado, entrada)

    def test_dos_supervisores_por_plan(self):
        self.assertTrue(supervisar(False, "", False, "", 1))
        self.assertFalse(supervisar(False, "", False, "", 2))

    def test_uno_que_levanta_le_gana_a_uno_que_no(self):
        casos = [
            ((True, "no-arranca", False, ""), (1, True)),
            ((True, "no-arranca", True, "aprobado"), (2, False)),
            ((True, "observaciones", True, "no-arranca"), (1, True)),
            ((True, "no-arranca", True, "no-arranca"), (2, True)),
            ((True, "observaciones", True, "no-arranca", True, "no-arranca"), (1, True)),
        ]
        for entrada, esperado in casos:
            self.assertEqual(decidir(*entrada), esperado, entrada)

    def test_el_supervisor_entra_si_no_levanta(self):
        self.assertTrue(supervisar(True, "no-arranca", True, "no-arranca"))
        self.assertFalse(supervisar(True, "no-arranca", True, "aprobado"))


if __name__ == "__main__":
    unittest.main()
