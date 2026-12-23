import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ficha  # noqa: E402

# Contrato con stork-server (app/panel/ficha.py): el mismo texto está en sus tests.
LITERAL = ("<!-- stork-ficha:eyJ2IjoxLCJxdWUiOiJBZ3JlZ2FyIHVuYSBub3RhIGFsIFJFQURNRSIsInBydWViYSI6WyJFbCBSRUFETUUgdGVybWluYSBjb24gbGEgbm90YSJdLCJkdWRhcyI6W10sImFsY2FuY2UiOlsiUkVBRE1FLm1kIl0sImNvbXBsZWppZGFkIjoiYmFqYSIsInN1Z2VyaWRvIjoiaGFpa3UiLCJncmFuZGUiOmZhbHNlLCJtb2RlbG8iOiJoYWlrdSIsInBlZGlkbyI6ImJkMThiMWEwYmM4NWQ5ZjQifQ== -->")
BASE = {"que": "Agregar una nota al README", "prueba": ["El README termina con la nota"], "dudas": [],
        "alcance": ["README.md"], "complejidad": "baja", "sugerido": "haiku", "grande": False}
TITULO, CUERPO = "Título", "Cuerpo\r\ncon línea "


def con_cambios(**k):
    return {**BASE, **k}


class Validar(unittest.TestCase):
    def test_json_directo_y_con_bloque(self):
        self.assertEqual(ficha.validar(json.dumps(BASE)), BASE)
        self.assertEqual(ficha.validar("```json\n" + json.dumps(BASE) + "\n```"), BASE)

    def test_grande_es_opcional(self):
        sin = {k: v for k, v in BASE.items() if k != "grande"}
        self.assertFalse(ficha.validar(json.dumps(sin))["grande"])

    def test_una_duda_demasiado_larga_se_recorta_y_no_tira_la_ficha(self):
        larga = "¿" + "x" * 400 + "?"
        dudas = ficha.validar(json.dumps(con_cambios(dudas=["corta", larga])))["dudas"]
        self.assertEqual(dudas[0], "corta")
        self.assertEqual(len(dudas[1]), 300)
        self.assertTrue(dudas[1].startswith("¿xxx") and dudas[1].endswith("…"))

    def test_una_duda_de_300_no_se_toca_y_una_vacia_sigue_rechazada(self):
        justa = "x" * 300
        self.assertEqual(ficha.validar(json.dumps(con_cambios(dudas=[justa])))["dudas"], [justa])
        with self.assertRaises(ValueError):
            ficha.validar(json.dumps(con_cambios(dudas=[""])))

    def test_lo_demas_largo_sigue_rechazado(self):
        for malo in (con_cambios(prueba=["x" * 301]), con_cambios(alcance=["x" * 201]), con_cambios(que="x" * 1501)):
            with self.assertRaises(ValueError):
                ficha.validar(json.dumps(malo))

    def test_rechaza_lo_invalido(self):
        for malo in ("no es json", "[]", json.dumps(con_cambios(que="")), json.dumps(con_cambios(que="x" * 1501)),
                     json.dumps(con_cambios(prueba=[])), json.dumps(con_cambios(prueba=["a"] * 9)),
                     json.dumps(con_cambios(prueba=[""])), json.dumps(con_cambios(prueba=[1])),
                     json.dumps(con_cambios(prueba=["x" * 301])), json.dumps(con_cambios(dudas=["a"] * 7)),
                     json.dumps(con_cambios(dudas="x")), json.dumps(con_cambios(alcance=["a"] * 16)),
                     json.dumps(con_cambios(complejidad="enorme")), json.dumps(con_cambios(sugerido="opus")),
                     json.dumps(con_cambios(grande="si"))):
            with self.assertRaises(ValueError, msg=malo):
                ficha.validar(malo)

    def test_limpia_el_texto(self):
        f = ficha.validar(json.dumps(con_cambios(prueba=["uno\ndos   tres"], que="a\x00b sk-ant-abc123 c")))
        self.assertEqual(f["prueba"], ["uno dos tres"])
        self.assertEqual(f["que"], "a b [token oculto] c")


class Construir(unittest.TestCase):
    def test_el_modelo_lo_fija_el_codigo(self):
        self.assertEqual(ficha.construir(BASE, TITULO, CUERPO, "dev")["modelo"], "haiku")
        self.assertEqual(ficha.construir(BASE, TITULO, CUERPO, "dev:sonnet")["modelo"], "sonnet")
        self.assertEqual(ficha.construir(con_cambios(sugerido="sonnet"), TITULO, CUERPO, "dev")["modelo"], "sonnet")
        self.assertEqual(ficha.construir(con_cambios(sugerido="sonnet"), TITULO, CUERPO, "ficha")["modelo"], "sonnet")
        self.assertEqual(ficha.construir(BASE, TITULO, CUERPO, "ficha")["modelo"], "haiku")

    def test_huella_ignora_saltos_de_linea_y_bordes(self):
        self.assertEqual(ficha.huella(TITULO, CUERPO), "bd18b1a0bc85d9f4")
        self.assertEqual(ficha.huella(" Título ", "Cuerpo\ncon línea"), "bd18b1a0bc85d9f4")
        self.assertNotEqual(ficha.huella(TITULO, "otro"), "bd18b1a0bc85d9f4")
        self.assertEqual(ficha.huella(None, None), ficha.huella("", ""))


class Comentario(unittest.TestCase):
    def test_contrato_con_stork_server(self):
        texto = ficha.comentario(ficha.construir(BASE, TITULO, CUERPO, "dev"))
        self.assertTrue(texto.startswith(LITERAL + "\n"))

    def test_se_puede_leer_de_vuelta(self):
        datos = ficha.construir(BASE, TITULO, CUERPO, "dev")
        self.assertEqual(ficha.leer(ficha.comentario(datos)), datos)

    def test_texto_visible(self):
        texto = ficha.comentario(ficha.construir(con_cambios(dudas=["¿Qué versión?"], grande=True), TITULO, CUERPO, "dev"))
        for esperado in ("**Qué se pide:** Agregar una nota al README", "- El README termina con la nota", "- ¿Qué versión?",
                         "`README.md`", "**Complejidad:** baja · se haría con Haiku", "Se recomienda partirlo en un plan", "`aprobada`"):
            self.assertIn(esperado, texto)
        self.assertIn("- Ninguna.", ficha.comentario(ficha.construir(BASE, TITULO, CUERPO, "dev")))

    def test_leer_rechaza_lo_danado(self):
        for malo in ("hola", "<!-- stork-ficha:%%% -->", "<!-- stork-ficha:e30= -->"):
            with self.assertRaises(ValueError, msg=malo):
                ficha.leer(malo)
        datos = ficha.construir(BASE, TITULO, CUERPO, "dev")
        for roto in ({**datos, "v": 2}, {**datos, "modelo": "opus"}, {**datos, "pedido": "xyz"}, {**datos, "prueba": []}):
            import base64
            cod = base64.b64encode(json.dumps(roto).encode()).decode()
            with self.assertRaises(ValueError, msg=roto):
                ficha.leer(f"<!-- stork-ficha:{cod} -->")


class Aprobar(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.comentario = ficha.comentario(ficha.construir(BASE, TITULO, CUERPO, "dev"))

    def issue(self, titulo=TITULO, cuerpo=CUERPO):
        ruta = self.dir / "issue.json"
        ruta.write_text(json.dumps({"title": titulo, "body": cuerpo, "state": "OPEN"}), encoding="utf-8")
        return str(ruta)

    def test_arma_el_pedido_del_constructor(self):
        salida = ficha.aprobar(self.comentario, self.issue(), self.dir / "pedido")
        self.assertEqual(salida, "modelo1=haiku\nmodelo2=sonnet")
        self.assertEqual((self.dir / "pedido/titulo").read_text(encoding="utf-8"), "Título\n")
        cuerpo = (self.dir / "pedido/cuerpo").read_text(encoding="utf-8")
        self.assertTrue(cuerpo.startswith("Cuerpo\ncon línea\n\n## Ficha aprobada"))
        self.assertIn("- C1: El README termina con la nota", cuerpo)
        self.assertIn("Alcance estimado: README.md", cuerpo)

    def test_los_criterios_van_numerados_en_orden(self):
        datos = {**BASE, "prueba": ["Primero", "Segundo", "Tercero"]}
        texto = ficha.especificacion(datos)
        self.assertIn("- C1: Primero\n- C2: Segundo\n- C3: Tercero", texto)
        self.assertIn("cada uno tiene que tener su test", texto)
        self.assertIn("Qué se pide: Agregar una nota al README", texto)

    def test_sonnet_escala_a_opus(self):
        c = ficha.comentario(ficha.construir(BASE, TITULO, CUERPO, "dev:sonnet"))
        self.assertEqual(ficha.aprobar(c, self.issue(), self.dir / "p"), "modelo1=sonnet\nmodelo2=opus")

    def test_si_el_pedido_cambio_no_aprueba(self):
        with self.assertRaises(ValueError) as e:
            ficha.aprobar(self.comentario, self.issue(cuerpo="Otro cuerpo"), self.dir / "pedido")
        self.assertIn("pedí otra con la etiqueta `ficha`", str(e.exception))
        self.assertFalse((self.dir / "pedido").exists())

    def test_issue_ilegible(self):
        with self.assertRaises(ValueError):
            ficha.aprobar(self.comentario, str(self.dir / "no-existe.json"), self.dir / "pedido")


class Publicar(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def claude(self, resultado, **k):
        ruta = self.dir / "claude.json"
        ruta.write_text(json.dumps({"subtype": "success", "is_error": False, "result": resultado, **k}), encoding="utf-8")
        return str(ruta)

    def test_publica(self):
        salida = str(self.dir / "c.md")
        env = {"TITULO": TITULO, "CUERPO": CUERPO, "ETIQUETA": "dev"}
        self.assertEqual(ficha.main(["publicar", self.claude(json.dumps(BASE)), salida], env), "")
        self.assertTrue(Path(salida).read_text(encoding="utf-8").startswith(LITERAL))

    def test_motivos_de_rechazo(self):
        env = {"TITULO": TITULO, "CUERPO": CUERPO, "ETIQUETA": "dev"}
        for ruta in (self.claude("no es json"), self.claude(json.dumps(BASE), subtype="error_max_turns"),
                     self.claude(json.dumps(BASE), is_error=True), str(self.dir / "no-existe.json")):
            with self.assertRaises(ValueError, msg=ruta):
                ficha.main(["publicar", ruta, str(self.dir / "c.md")], env)

    def test_aprobar_por_linea_de_comandos(self):
        comentario = self.dir / "ficha.md"
        comentario.write_text(ficha.comentario(ficha.construir(BASE, TITULO, CUERPO, "dev")), encoding="utf-8")
        issue = self.dir / "issue.json"
        issue.write_text(json.dumps({"title": TITULO, "body": CUERPO}), encoding="utf-8")
        self.assertEqual(ficha.main(["aprobar", str(comentario), str(issue), str(self.dir / "pedido")], {}), "modelo1=haiku\nmodelo2=sonnet")


if __name__ == "__main__":
    unittest.main()
