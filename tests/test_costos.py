import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import costos  # noqa: E402

# Contrato con stork-server (app/panel/costos.py): el mismo texto está en sus tests.
LITERAL = ("<!-- stork-costos:eyJ2IjoxLCJwYXNvcyI6W3siZXRhcGEiOiJwcm9ncmFtYXIiLCJwYXJ0ZSI6MCwiaW50ZW50byI6MSwiY29ycmlkYSI6IjEwMCIsImhvcmEiOiIyMDI2LTEyLTE3VDEzOjA5OjAwKzAwOjAwIiwibW9kZWxvIjoiaGFpa3UiLCJ0b2tlbnNfaW4iOjEyMDAsInRva2Vuc19vdXQiOjMwMCwidXNkIjowLjAyLCJtcyI6NjAwMDAsInJlc3VsdGFkbyI6ImZhbGxvIn1dfQ== -->")
PASO = {"etapa": "programar", "parte": 0, "intento": 1, "corrida": "100", "hora": "2026-12-17T13:09:00+00:00",
        "modelo": "haiku", "tokens_in": 1200, "tokens_out": 300, "usd": 0.02, "ms": 60000, "resultado": "fallo"}
# Contrato con stork-server: el mismo texto está en sus tests.
LITERAL_DETALLE = "<!-- stork-costos:eyJ2IjoxLCJwYXNvcyI6W3siZXRhcGEiOiJxYSIsInBhcnRlIjowLCJpbnRlbnRvIjoxLCJjb3JyaWRhIjoiMTAwIiwiaG9yYSI6IjIwMjYtMTItMTdUMTM6MTA6MDArMDA6MDAiLCJtb2RlbG8iOiJzb25uZXQiLCJ0b2tlbnNfaW4iOjkwMCwidG9rZW5zX291dCI6MTAwLCJ1c2QiOjAuMDYsIm1zIjo0NTAwMCwicmVzdWx0YWRvIjoib2JzZXJ2YWNpb25lcyIsImRldGFsbGUiOiJGYWx0YSB2YWxpZGFyIGVsIGVtYWlsIHZhY1x1MDBlZG8uIn1dfQ== -->"

# Contrato con stork-server: el mismo texto está en sus tests.
LITERAL_ARRANQUE = "<!-- stork-costos:eyJ2IjoxLCJwYXNvcyI6W3siZXRhcGEiOiJwcm9ncmFtYXIiLCJwYXJ0ZSI6MCwiaW50ZW50byI6MSwiY29ycmlkYSI6IjEwMCIsImhvcmEiOiIyMDI2LTEyLTE3VDEzOjEwOjAwKzAwOjAwIiwibW9kZWxvIjoiaGFpa3UiLCJ0b2tlbnNfaW4iOjkwMCwidG9rZW5zX291dCI6MTAwLCJ1c2QiOjAuMDIsIm1zIjo0NTAwMCwicmVzdWx0YWRvIjoib2siLCJhcnJhbnF1ZSI6Im5vIiwiZGV0YWxsZSI6IkZBTExcdTAwZDMgZW46IGVzcGVyYXIgbGEgYXBwIn1dfQ== -->"


def claude(modelo="claude-haiku-4-5-20251001", usd=0.02):
    return {"total_cost_usd": usd, "duration_ms": 60000,
            "usage": {"input_tokens": 1000, "cache_read_input_tokens": 200, "output_tokens": 300},
            "modelUsage": {modelo: {"costUSD": usd}}}


class Costos(unittest.TestCase):
    def carpeta(self, archivos):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for ruta, datos in archivos.items():
            p = Path(tmp.name) / ruta
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(datos if isinstance(datos, str) else json.dumps(datos), encoding="utf-8")
        return tmp.name

    def test_modelo_corto(self):
        self.assertEqual(costos.modelo_corto({"claude-haiku-4-5-20251001": {"costUSD": 1}}), "haiku")
        self.assertEqual(costos.modelo_corto({"claude-haiku-4-5": {"costUSD": 1}, "claude-opus-5-5": {"costUSD": 3}}), "opus")
        self.assertEqual(costos.modelo_corto({}), "")
        self.assertEqual(costos.modelo_corto({"otro-modelo": {}}), "otro-modelo")

    def test_entrada_suma_tokens_y_redondea(self):
        e = costos.entrada(claude(), "qa", 0, 2, 7, "2026-12-17T10:00:00+00:00", "aprobado")
        self.assertEqual((e["tokens_in"], e["tokens_out"], e["usd"], e["corrida"], e["modelo"]), (1200, 300, 0.02, "7", "haiku"))

    def test_tarea_simple_con_reintento(self):
        c = self.carpeta({"programado-1/claude.json": claude(), "programado-2/claude.json": claude("claude-sonnet-5-5", 0.19),
                          "revision-2/qa.json": claude("claude-sonnet-5-5", 0.11), "revision-2/veredicto": "aprobado\n"})
        pasos = costos.pasos_de(c, {1: "false", 2: "true", 3: ""}, 9, "h")
        self.assertEqual([(p["etapa"], p["intento"], p["resultado"]) for p in pasos],
                         [("programar", 1, "fallo"), ("programar", 2, "ok"), ("qa", 2, "aprobado")])
        self.assertEqual({p["parte"] for p in pasos}, {0})

    def test_parte_de_un_plan_y_arquitecto_y_supervisor(self):
        c = self.carpeta({"tarea/plan.json": {"k": 2}, "programado-1/claude.json": claude(),
                          "supervisor/supervisor.json": claude("claude-opus-5-5", 0.2), "supervisor/estado": "falta\n",
                          "arquitecto/claude.json": claude("claude-opus-5-5", 0.4)})
        pasos = {p["etapa"]: p for p in costos.pasos_de(c, {1: "false"}, 9, "h")}
        self.assertEqual((pasos["programar"]["parte"], pasos["supervisor"]["resultado"], pasos["supervisor"]["intento"]), (2, "falta", 0))
        self.assertEqual((pasos["arquitecto"]["parte"], pasos["arquitecto"]["modelo"]), (0, "opus"))

    def test_la_ficha_es_un_paso(self):
        c = self.carpeta({"ficha/claude.json": claude("claude-sonnet-5-5", 0.06)})
        pasos = costos.pasos_de(c, {}, 9, "h")
        self.assertEqual([(p["etapa"], p["parte"], p["intento"], p["modelo"], p["resultado"]) for p in pasos],
                         [("ficha", 0, 1, "sonnet", "ok")])

    def test_pasos_de_la_revision_profunda(self):
        with tempfile.TemporaryDirectory() as t:
            ok = {"subtype": "success", "is_error": False, "total_cost_usd": 0.05, "usage": {"input_tokens": 10, "output_tokens": 5},
                  "modelUsage": {"claude-sonnet-5-5": {"costUSD": 0.05}}, "duration_ms": 1000}
            for foco in ("logica", "seguridad"):
                (Path(t) / f"revisor-{foco}").mkdir()
                (Path(t) / f"revisor-{foco}" / "claude.json").write_text(json.dumps(ok))
            (Path(t) / "revisor-pruebas").mkdir()
            (Path(t) / "revisor-pruebas" / "claude.json").write_text("{}")   # falló
            (Path(t) / "aprobador").mkdir()
            (Path(t) / "aprobador" / "claude.json").write_text(json.dumps({**ok, "modelUsage": {"claude-opus-5-5": {"costUSD": 0.2}}}))
            pasos = costos.pasos_de(t, {}, "9", "2026-12-18T10:00:00Z")
        revisores = [(p["foco"], p["resultado"]) for p in pasos if p["etapa"] == "revisor"]
        self.assertEqual(revisores, [("logica", "ok"), ("seguridad", "ok"), ("pruebas", "fallo")])
        aprobador = next(p for p in pasos if p["etapa"] == "aprobador")
        self.assertEqual((aprobador["modelo"], aprobador["resultado"]), ("opus", "ok"))

    def test_los_cuatro_revisores_no_se_pisan_al_agregar(self):
        def paso(foco):
            return {"etapa": "revisor", "parte": 0, "intento": 1, "corrida": "9", "foco": foco, "usd": 0.05}
        # Al reanotar un revisor, no se pierden los otros de la misma corrida.
        resultado = costos.agregar([paso("logica"), paso("seguridad")], [{**paso("logica"), "usd": 0.09}])
        self.assertEqual(sorted((p["foco"], p["usd"]) for p in resultado), [("logica", 0.09), ("seguridad", 0.05)])

    def test_carpeta_vacia(self):
        self.assertEqual(costos.pasos_de(self.carpeta({}), {}, 1, "h"), [])

    def test_agregar_reemplaza_sin_duplicar(self):
        nuevo = dict(PASO, usd=0.5)
        otro = dict(PASO, corrida="101")
        self.assertEqual(costos.agregar([PASO], [nuevo]), [nuevo])
        self.assertEqual(len(costos.agregar([PASO], [otro])), 2)

    def test_comentario_y_leer(self):
        cuerpo = costos.comentario([PASO])
        self.assertTrue(cuerpo.startswith(LITERAL))
        self.assertEqual(costos.leer(cuerpo), [PASO])
        self.assertIn("US$ 0.02", cuerpo)

    def test_leer_contrato(self):
        self.assertEqual(costos.leer(LITERAL), [PASO])

    def test_leer_dañado_o_ajeno(self):
        for texto in ["", "hola", "<!-- stork-costos:@@@ -->", "<!-- stork-costos:e30= -->"]:
            self.assertEqual(costos.leer(texto), [], texto)

    def test_cli(self):
        c = self.carpeta({"programado-1/claude.json": claude(), "existente.md": costos.comentario([PASO])})
        salida = Path(c) / "salida.md"
        self.assertEqual(costos.main(["anotar", c, str(Path(c) / "existente.md"), str(salida), "200", "true", "", ""]), 0)
        self.assertEqual(len(costos.leer(salida.read_text())), 2)
        vacia = self.carpeta({})
        self.assertEqual(costos.main(["anotar", vacia, "no-existe", str(Path(vacia) / "s.md"), "1", "", "", ""]), 0)
        self.assertFalse((Path(vacia) / "s.md").exists())

    def test_contrato_con_detalle(self):
        self.assertEqual(costos.leer(LITERAL_DETALLE)[0]["detalle"], "Falta validar el email vacío.")

    def test_qa_y_supervisor_guardan_detalle_recortado(self):
        c = self.carpeta({"programado-1/claude.json": claude(), "revision-1/qa.json": claude(),
                          "revision-1/veredicto": "observaciones", "revision-1/observaciones.md": "x" * 2000,
                          "supervisor/supervisor.json": claude(), "supervisor/diagnostico.md": "Falta una clave.\n"})
        pasos = {p["etapa"]: p for p in costos.pasos_de(c, {1: "true"}, 9, "h")}
        self.assertEqual(len(pasos["qa"]["detalle"]), 1500)
        self.assertEqual(pasos["supervisor"]["detalle"], "Falta una clave.")
        self.assertNotIn("detalle", pasos["programar"])

    def test_sin_texto_no_hay_detalle(self):
        c = self.carpeta({"revision-1/qa.json": claude(), "revision-1/observaciones.md": ""})
        self.assertNotIn("detalle", costos.pasos_de(c, {}, 9, "h")[0])

    def test_el_comentario_grande_pierde_los_detalles_mas_viejos(self):
        pasos = [dict(PASO, corrida=str(n), detalle="x" * 1500) for n in range(40)]
        cuerpo = costos.comentario(pasos)
        leidos = costos.leer(cuerpo)
        self.assertLessEqual(len(cuerpo), costos.LIMITE_COMENTARIO)
        self.assertEqual(len(leidos), 40)
        self.assertNotIn("detalle", leidos[0])
        self.assertIn("detalle", leidos[-1])
        self.assertIn("detalle", pasos[0])  # no se modifica la lista recibida

    def test_contrato_del_arranque(self):
        self.assertEqual(costos.leer(LITERAL_ARRANQUE)[0]["arranque"], "no")

    def test_el_dev_guarda_si_levanto(self):
        c = self.carpeta({"programado-1/claude.json": claude(), "arranque-1/arranca": "no\n",
                          "arranque-1/arranque.log": "a" * 2000 + "FIN",
                          "programado-2/claude.json": claude(), "arranque-2/arranca": "si\n"})
        uno, dos = costos.pasos_de(c, {1: "true", 2: "true"}, 9, "h")
        self.assertEqual((uno["arranque"], len(uno["detalle"]), uno["detalle"][-3:]), ("no", 1500, "FIN"))
        self.assertEqual(dos["arranque"], "si")
        self.assertNotIn("detalle", dos)


if __name__ == "__main__":
    unittest.main()
