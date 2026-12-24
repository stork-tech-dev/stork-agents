import unittest
from pathlib import Path

MOTOR = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "motor.yml"


class SupervisorYRiesgo(unittest.TestCase):
    def test_el_riesgo_solo_cuenta_al_supervisor_si_diagnosticó(self):
        """El job supervisor termina en success aunque decida que no hace falta (el segundo intento ya pasó).
        Si el riesgo lo contara igual, toda tarea que llega al segundo intento saldría de riesgo alto."""
        linea = next(l for l in MOTOR.read_text(encoding="utf-8").splitlines() if l.strip().startswith("SUPERVISOR:"))
        self.assertIn("needs.supervisor.result == 'success'", linea)
        self.assertIn("needs.supervisor.outputs.estado != ''", linea)


if __name__ == "__main__":
    unittest.main()
