import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from informe import corridas_de, informe  # noqa: E402


def corrida(texto, **extra):
    return json.dumps({"result": texto, "num_turns": 12, "duration_ms": 180000,
                       "total_cost_usd": 0.1234, "modelUsage": {"modelo-x": {}},
                       "usage": {"input_tokens": 10, "output_tokens": 5,
                                 "cache_read_input_tokens": 100,
                                 "cache_creation_input_tokens": 1}, **extra})


def armar(archivos):
    d = tempfile.TemporaryDirectory()
    for ruta, texto in archivos.items():
        p = Path(d.name) / ruta
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
    return d


class Informe(unittest.TestCase):
    def test_aprobado(self):
        with armar({"programado-1/claude.json": corrida("Listo."),
                    "intento-1/tests.log": "..\n148 passed in 9s\n\n",
                    "revision-1/qa.json": corrida("APROBADO"),
                    "revision-1/veredicto": "aprobado\n",
                    "revision-1/skills": "bloqueos, permisos"}) as d:
            t = informe(d, 1, ["backend/app/x.py"])
        for esperado in ["Listo.", "148 passed in 9s", "QA: APROBADO", "Guías del QA: bloqueos, permisos",
                         "| Desarrollo 1 | modelo-x | 12 | 116 | 3.0 | 0.12 |", "| QA 1 |"]:
            self.assertIn(esperado, t)
        self.assertNotIn("Revisar con cuidado", t)

    def test_correccion_que_no_paso_los_tests(self):
        with armar({"programado-1/claude.json": corrida("Listo."),
                    "programado-2/claude.json": corrida("Corregido."),
                    "revision-1/veredicto": "observaciones\n",
                    "revision-1/observaciones.md": "- falta un test"}) as d:
            t = informe(d, 1, ["backend/tests/test_x.py"])
        for esperado in ["QA: OBSERVACIONES", "- falta un test", "El intento 2 no pasó",
                         "| Desarrollo 2 |", "Revisar con cuidado", "backend/tests/test_x.py"]:
            self.assertIn(esperado, t)
        self.assertNotIn("Corregido.", t)

    def test_tercer_intento_con_supervisor(self):
        with armar({"programado-1/claude.json": corrida("Uno."),
                    "programado-2/claude.json": corrida("Dos."),
                    "supervisor/supervisor.json": corrida("INTENTAR"),
                    "supervisor/diagnostico.md": "1. Usar la otra función",
                    "supervisor/estado": "intentar\n",
                    "programado-3/claude.json": corrida("Tres."),
                    "revision-3/qa.json": corrida("APROBADO"),
                    "revision-3/veredicto": "aprobado\n"}) as d:
            t = informe(d, 3, [])
        for esperado in ["Tres.", "## Supervisor\n", "1. Usar la otra función",
                         "| Supervisor |", "| Desarrollo 3 |", "| QA 3 |"]:
            self.assertIn(esperado, t)
        self.assertLess(t.index("| Supervisor |"), t.index("| Desarrollo 3 |"))
        self.assertNotIn("no pasó los tests", t)

    def test_supervisor_pide_algo(self):
        with armar({"programado-1/claude.json": corrida("Uno."),
                    "supervisor/diagnostico.md": "Falta la clave",
                    "supervisor/estado": "falta\n"}) as d:
            t = informe(d, 1, [])
        self.assertIn("## Supervisor: falta algo tuyo\nFalta la clave", t)

    def test_consumo_del_arquitecto(self):
        with armar({"arquitecto/claude.json": corrida("plan")}) as d:
            self.assertEqual([rol for rol, _ in corridas_de(d)], ["Arquitecto"])

    def test_sin_datos_y_sin_token(self):
        with armar({"programado-1/claude.json": corrida("sk-ant-oat01-AbC_123-x")}) as d:
            t = informe(d, 1, [])
        self.assertIn("QA: sin revisar", t)
        self.assertIn("[token oculto]", t)
        self.assertNotIn("sk-ant-", t)

    def test_el_informe_dice_si_levanto(self):
        with armar({"programado-1/claude.json": corrida("Listo."), "arranque-1/arranca": "no\n",
                    "arranque-1/arranque.log": "FALLÓ en: esperar la app\n```raro"}) as d:
            t = informe(d, 1, ["a.py"])
        self.assertIn("## Arranque: la app NO levanta", t)
        self.assertIn("FALLÓ en: esperar la app\n'''raro", t)
        with armar({"programado-1/claude.json": corrida("Listo."), "arranque-1/arranca": "si\n"}) as d:
            self.assertIn("## Arranque: la app levantó", informe(d, 1, ["a.py"]))
        with armar({"programado-1/claude.json": corrida("Listo.")}) as d:
            self.assertNotIn("Arranque", informe(d, 1, ["a.py"]))


if __name__ == "__main__":
    unittest.main()
