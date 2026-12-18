import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import revision  # noqa: E402

# Contrato con stork-server (app/panel/revision.py): el mismo texto está en sus tests.
LITERAL = ("<!-- stork-revision:eyJ2IjoxLCJzaGEiOiJhYmMxMjM0IiwiZXN0YWRvIjoiY29tcGxldGEiLCJyZXZpc29yZXMiOjQsInJlZnV0YWRvcyI6MSwiaGFsbGF6Z29zIjpbeyJzZXYiOiJncmF2ZSIsImFyY2hpdm8iOiJhcHAvYXV0aC5weSIsImxpbmVhIjoxMiwidGl0dWxvIjoiTGEgY2xhdmUgc2UgY29tcGFyYSBzaW4gdGllbXBvIGNvbnN0YW50ZSIsImV2aWRlbmNpYSI6ImlmIGNsYXZlID09IGd1YXJkYWRhOiBlbiBsYSBsw61uZWEgMTIiLCJmb2NvIjoic2VndXJpZGFkIn1dfQ== -->")
DATOS = {"v": 1, "sha": "abc1234", "estado": "completa", "revisores": 4, "refutados": 1,
         "hallazgos": [{"sev": "grave", "archivo": "app/auth.py", "linea": 12, "titulo": "La clave se compara sin tiempo constante",
                        "evidencia": "if clave == guardada: en la línea 12", "foco": "seguridad"}]}


def claude(resultado, **k):
    return {"subtype": "success", "is_error": False, "result": resultado, **k}


def crudo(**k):
    return {"severidad": "media", "archivo": "app/x.py", "linea": 3, "titulo": "Titulo", "evidencia": "Evidencia", **k}


def salida(hallazgos):
    return claude("```json\n" + json.dumps({"hallazgos": hallazgos}) + "\n```")


class Validar(unittest.TestCase):
    def test_hallazgo_valido_con_cerco_de_codigo(self):
        ok, lista = revision.hallazgos_de(salida([crudo()]), "logica")
        self.assertTrue(ok)
        self.assertEqual(lista, [{"sev": "media", "archivo": "app/x.py", "linea": 3, "titulo": "Titulo", "evidencia": "Evidencia", "foco": "logica"}])

    def test_sin_hallazgos_es_valido(self):
        self.assertEqual(revision.hallazgos_de(salida([]), "logica"), (True, []))

    def test_si_claude_falla_no_termino(self):
        for datos in ({}, {"subtype": "error_max_turns"}, claude("x", is_error=True), claude("no es json"), claude('{"otra": 1}')):
            self.assertEqual(revision.hallazgos_de(datos, "logica"), (False, []), datos)

    def test_descarta_lo_que_no_cumple_el_formato(self):
        malos = [crudo(severidad="critica"), crudo(linea="3"), crudo(linea=True), crudo(linea=-1), crudo(archivo=""),
                 crudo(titulo=None), crudo(evidencia="  "), "texto", 5]
        ok, lista = revision.hallazgos_de(salida(malos + [crudo(titulo="Bueno")]), "logica")
        self.assertTrue(ok)
        self.assertEqual([h["titulo"] for h in lista], ["Bueno"])

    def test_quita_duplicados_y_recorta(self):
        ok, lista = revision.hallazgos_de(salida([crudo(), crudo(), crudo(titulo="t" * 300, evidencia="e" * 900)]), "logica")
        self.assertEqual(len(lista), 2)
        self.assertEqual((len(lista[1]["titulo"]), len(lista[1]["evidencia"])), (100, 400))

    def test_maximo_por_revisor(self):
        ok, lista = revision.hallazgos_de(salida([crudo(titulo=f"t{i}") for i in range(20)]), "logica")
        self.assertEqual(len(lista), 8)

    def test_borra_tokens_y_controles(self):
        sucio = crudo(evidencia="clave sk-ant-api03-ABCdef_123 y ghp_" + "a" * 30 + "\nfin\x07")
        ok, lista = revision.hallazgos_de(salida([sucio]), "logica")
        self.assertNotIn("sk-ant", lista[0]["evidencia"])
        self.assertNotIn("ghp_", lista[0]["evidencia"])
        self.assertNotIn("\n", lista[0]["evidencia"])
        self.assertNotIn("\x07", lista[0]["evidencia"])


class Unir(unittest.TestCase):
    def escribir(self, carpeta, foco, ok, hallazgos):
        d = Path(carpeta) / f"revisor-{foco}"
        d.mkdir()
        (d / "hallazgos.json").write_text(json.dumps({"ok": ok, "foco": foco, "hallazgos": hallazgos}))

    def h(self, foco, **k):
        return {"sev": "media", "archivo": "a.py", "linea": 1, "titulo": "T", "evidencia": "E", "foco": foco, **k}

    def test_une_numera_y_quita_repetidos_entre_revisores(self):
        with tempfile.TemporaryDirectory() as t:
            self.escribir(t, "logica", True, [self.h("logica"), self.h("logica", titulo="Otro")])
            self.escribir(t, "seguridad", True, [self.h("seguridad")])   # igual al primero: se queda el de lógica
            self.escribir(t, "pruebas", False, [self.h("pruebas", titulo="No cuenta")])
            revisores, lista = revision.unir(t)
        self.assertEqual(revisores, 2)
        self.assertEqual([(h["id"], h["titulo"]) for h in lista], [(1, "T"), (2, "Otro")])

    def test_carpeta_inexistente(self):
        self.assertEqual(revision.unir("/no/existe"), (0, []))

    def test_ignora_hallazgos_con_forma_rara(self):
        with tempfile.TemporaryDirectory() as t:
            self.escribir(t, "logica", True, [{"sev": "enorme"}, "x", self.h("logica")])
            self.assertEqual(len(revision.unir(t)[1]), 1)


class Aprobador(unittest.TestCase):
    def unidos(self):
        return [{"id": i, **{"sev": s, "archivo": "a.py", "linea": i, "titulo": f"T{i}", "evidencia": "E", "foco": "logica"}}
                for i, s in ((1, "baja"), (2, "grave"), (3, "media"))]

    def respuesta(self, *pares):
        return claude(json.dumps({"veredictos": [{"id": i, "resultado": r, "motivo": "m"} for i, r in pares]}))

    def test_quedan_los_que_resisten_ordenados_por_gravedad(self):
        r = revision.armar("abc1234def", 4, self.unidos(), self.respuesta((1, "refutado"), (2, "confirmado"), (3, "confirmado")))
        self.assertEqual([h["titulo"] for h in r["hallazgos"]], ["T2", "T3"])
        self.assertEqual((r["estado"], r["refutados"], r["sha"], r["revisores"]), ("completa", 1, "abc1234", 4))
        self.assertEqual(set(r["hallazgos"][0]), {"sev", "archivo", "linea", "titulo", "evidencia", "foco"})

    def test_lo_que_el_aprobador_omite_queda(self):
        r = revision.armar("abc1234", 4, self.unidos(), self.respuesta((1, "refutado")))
        self.assertEqual(len(r["hallazgos"]), 2)
        self.assertEqual(r["estado"], "completa")

    def test_un_veredicto_invalido_cuenta_como_confirmado(self):
        r = revision.armar("abc1234", 4, self.unidos(), claude(json.dumps({"veredictos": [{"id": 1, "resultado": "quizás"}, {"id": "2", "resultado": "refutado"}]})))
        self.assertEqual(len(r["hallazgos"]), 3)

    def test_si_el_aprobador_falla_quedan_todos_e_incompleta(self):
        for datos in ({}, {"subtype": "error_max_turns"}, claude("sin json")):
            r = revision.armar("abc1234", 4, self.unidos(), datos)
            self.assertEqual((len(r["hallazgos"]), r["refutados"], r["estado"]), (3, 0, "incompleta"), datos)

    def test_sin_hallazgos_no_hace_falta_el_aprobador(self):
        r = revision.armar("abc1234", 4, [], {})
        self.assertEqual((r["estado"], r["hallazgos"]), ("completa", []))

    def test_con_menos_de_cuatro_revisores_es_incompleta(self):
        self.assertEqual(revision.armar("abc1234", 3, [], {})["estado"], "incompleta")
        self.assertEqual(revision.armar("abc1234", 0, [], {})["estado"], "incompleta")


class Informe(unittest.TestCase):
    def test_contrato_con_stork_server(self):
        self.assertEqual(revision.comentario(DATOS).splitlines()[0], LITERAL)

    def test_resumen(self):
        def con(*sevs, estado="completa"):
            return {"estado": estado, "hallazgos": [{**DATOS["hallazgos"][0], "sev": s} for s in sevs]}
        self.assertEqual(revision.resumen(con("grave", "media", "media")), "Revisión: 1 grave, 2 medias, 0 bajas")
        self.assertEqual(revision.resumen(con("baja", estado="incompleta")), "Revisión incompleta: 0 graves, 0 medias, 1 baja")
        self.assertEqual(revision.resumen(con(estado="incompleta")), "Revisión incompleta")

    def test_el_texto_legible(self):
        texto = revision.comentario(DATOS)
        self.assertIn("**Revisión: 1 grave, 0 medias, 0 bajas** (commit `abc1234`)", texto)
        self.assertIn("app/auth.py:12", texto)
        self.assertIn("1 hallazgo refutado", texto)
        self.assertIn("no cambia el riesgo", texto)

    def test_el_texto_dice_si_es_incompleta(self):
        self.assertIn("incompleta", revision.comentario({**DATOS, "estado": "incompleta", "revisores": 3}))


class Linea(unittest.TestCase):
    def test_lista_para_el_aprobador(self):
        texto = revision.lista([{"id": 7, "sev": "grave", "archivo": "a.py", "linea": 2, "titulo": "Titulo", "evidencia": "Prueba", "foco": "logica"}])
        self.assertIn("[7] grave · a.py:2 · Titulo", texto)
        self.assertIn("Prueba", texto)

    def test_cli_de_punta_a_punta(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "claude.json").write_text(json.dumps(salida([crudo()])))
            revision.main(["validar", str(t / "claude.json"), "logica", str(t / "revisor-logica.json")])
            self.assertTrue(json.loads((t / "revisor-logica.json").read_text())["ok"])
            carpeta = t / "rev"
            (carpeta / "revisor-logica").mkdir(parents=True)
            (carpeta / "revisor-logica" / "hallazgos.json").write_text((t / "revisor-logica.json").read_text())
            self.assertEqual(revision.main(["unir", str(carpeta), str(t / "unidos.json")]), "1")
            (t / "aprobador.json").write_text(json.dumps(claude(json.dumps({"veredictos": [{"id": 1, "resultado": "refutado"}]}))))
            resumen = revision.main(["informe", str(t / "unidos.json"), str(t / "aprobador.json"), "abc1234",
                                     str(t / "revision.json"), str(t / "comentario.md")])
            self.assertEqual(resumen, "Revisión incompleta")   # solo terminó 1 de 4 revisores
            self.assertEqual(json.loads((t / "revision.json").read_text())["refutados"], 1)
            self.assertTrue((t / "comentario.md").read_text().startswith("<!-- stork-revision:"))

    def test_informe_sin_nada(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            resumen = revision.main(["informe", str(t / "no.json"), str(t / "tampoco.json"), "abc1234",
                                     str(t / "revision.json"), str(t / "c.md")])
            self.assertEqual(resumen, "Revisión incompleta")

    def test_foco_desconocido(self):
        with self.assertRaises(SystemExit):
            revision.main(["validar", "a", "otro", "b"])


if __name__ == "__main__":
    unittest.main()
