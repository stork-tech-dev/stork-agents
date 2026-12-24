import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ficha  # noqa: E402
import plan  # noqa: E402
from respuesta import objeto_json  # noqa: E402

PARTES = {"partes": [
    {"titulo": "API", "instrucciones": "Usar `{}` y llaves { sueltas }", "listo": "Hay tests", "modelo": "sonnet"},
    {"titulo": "Pantalla", "instrucciones": "Mostrar el paginador", "listo": "Se ve", "modelo": "haiku"}]}
FICHA = {"que": "Algo", "prueba": ["Se ve"], "dudas": [], "alcance": ["a.py"], "complejidad": "baja", "sugerido": "haiku", "grande": False}


class ObjetoJson(unittest.TestCase):
    def test_solo_el_json(self):
        self.assertEqual(objeto_json(json.dumps(PARTES)), PARTES)

    def test_con_bloque_de_codigo(self):
        self.assertEqual(objeto_json("Va:\n```json\n" + json.dumps(PARTES) + "\n```\nListo."), PARTES)

    def test_con_una_frase_antes_sin_bloque(self):
        # Lo que respondió el arquitecto en la tarea #91: prosa y después el JSON pelado.
        self.assertEqual(objeto_json("Ya leí el repo. Armo el plan en dos partes.\n\n" + json.dumps(PARTES, ensure_ascii=False)), PARTES)

    def test_con_comentario_despues_que_tiene_llaves(self):
        self.assertEqual(objeto_json(json.dumps(PARTES) + "\n\nNota: el formato es {titulo, instrucciones}."), PARTES)

    def test_con_llaves_sueltas_antes(self):
        self.assertEqual(objeto_json("Uso {llaves} en el texto. " + json.dumps(PARTES)), PARTES)

    def test_sin_json_falla(self):
        for texto in ("", "no hay nada", "{ roto", "["):
            with self.assertRaises(ValueError, msg=texto):
                objeto_json(texto)


class PlanYFichaToleranTexto(unittest.TestCase):
    def test_el_plan_con_una_frase_antes_se_acepta(self):
        partes = plan.validar_plan("Ya leí todo. Armo el plan:\n\n" + json.dumps(PARTES))
        self.assertEqual([p["titulo"] for p in partes], ["API", "Pantalla"])

    def test_la_ficha_con_una_frase_antes_se_acepta(self):
        self.assertEqual(ficha.validar("Esta es la ficha:\n" + json.dumps(FICHA))["que"], "Algo")

    def test_un_plan_sin_partes_sigue_rechazado(self):
        with self.assertRaises(ValueError):
            plan.validar_plan("Armo el plan: " + json.dumps({"otra": 1}))


if __name__ == "__main__":
    unittest.main()
