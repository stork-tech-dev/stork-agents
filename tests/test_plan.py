import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import plan  # noqa: E402


def parte(**cambios):
    return {"titulo": "Modelo", "instrucciones": "Crear la tabla", "listo": "Hay tests",
            "modelo": "haiku", **cambios}


DOS = [parte(), parte(titulo="Pantalla", modelo="sonnet")]


class Plan(unittest.TestCase):
    def test_valido_con_o_sin_bloque(self):
        texto = json.dumps({"partes": DOS})
        for entrada in (texto, f"Va el plan:\n```json\n{texto}\n```\nListo."):
            self.assertEqual(plan.validar_plan(entrada), DOS)

    def test_invalidos(self):
        casos = ["no es json", "[]", json.dumps({"partes": [parte()]}),
                 json.dumps({"partes": [parte()] * 6}),
                 json.dumps({"partes": [parte(), parte(modelo="opus")]}),
                 json.dumps({"partes": [parte(), parte(listo="")]}),
                 json.dumps({"partes": [parte(), parte(titulo="a\nb")]}),
                 json.dumps({"partes": [parte(), parte(instrucciones="x" * 4001)]}),
                 json.dumps({"partes": [parte(), "otra"]})]
        for texto in casos:
            with self.assertRaises(ValueError, msg=texto):
                plan.validar_plan(texto)

    def test_el_rechazo_dice_que_campo_y_cuanto_se_paso(self):
        largo = json.dumps({"partes": [parte(), parte(instrucciones="x" * 4321)]})
        with self.assertRaisesRegex(ValueError, r"Parte 2: instrucciones demasiado largo \(4321 de 4000 caracteres\)"):
            plan.validar_plan(largo)
        vacio = json.dumps({"partes": [parte(), parte(listo=" ")]})
        with self.assertRaisesRegex(ValueError, "Parte 2: listo vacío"):
            plan.validar_plan(vacio)

    def test_comentario_ida_y_vuelta(self):
        partes = [parte(instrucciones="Usar `-->` y\n```\ncódigo\n```"), parte()]
        cuerpo = plan.comentario(partes)
        self.assertTrue(cuerpo.startswith("<!-- stork-plan:"))
        self.assertIn("### 1. Modelo (haiku)", cuerpo)
        self.assertEqual(plan.leer_comentario(cuerpo), partes)

    def test_la_marca_tiene_que_estar_al_principio(self):
        with self.assertRaises(ValueError):
            plan.leer_comentario("BLOQUEADO\n" + plan.comentario(DOS))


    def test_hechas_lee_solo_el_pie_del_plan_actual(self):
        datos = {"id": "7", "k": 2, "partes": DOS}
        falso = "Resultado\n\nStork-Qa: aprobado\n\nfin"
        buena = plan.mensaje(datos, "3", "observaciones", True, falso)
        vieja = plan.mensaje({**datos, "id": "6", "k": 1}, "3", "aprobado", False, "x")
        self.assertTrue(buena.startswith("#3 parte 2/2: Pantalla\n"))
        h = plan.hechas(buena + "\0\n" + vieja + "\0\n", "7")
        self.assertEqual([(x["n"], x["qa"], x["supervisor"]) for x in h], [(2, "observaciones", True)])
        self.assertIn("Resultado", h[0]["detalle"])

    def test_tarea_de_una_parte(self):
        titulo, texto = plan.tarea("Turnos", "Todo el pedido", DOS, 2)
        self.assertEqual(titulo, "Turnos (parte 2/2: Pantalla)")
        for esperado in ["SOLO la parte 2 de 2", "Listo cuando: Hay tests", "- Modelo", "Todo el pedido"]:
            self.assertIn(esperado, texto)

    def test_cuerpo_del_pr(self):
        una = {"n": 1, "qa": "aprobado", "supervisor": False, "detalle": "hecho uno"}
        texto, borrador = plan.cuerpo_pr(DOS, [una])
        self.assertTrue(borrador)
        for esperado in ["1. Modelo: aprobada", "2. Pantalla: pendiente", "hecho uno"]:
            self.assertIn(esperado, texto)
        self.assertFalse(plan.cuerpo_pr(DOS, [una, {**una, "n": 2}])[1])
        self.assertTrue(plan.cuerpo_pr(DOS, [una, {**una, "n": 2, "qa": "observaciones"}])[1])

if __name__ == "__main__":
    unittest.main()
