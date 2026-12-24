import inspect
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import riesgo  # noqa: E402


def f(nombre, add=5, quita=0, estado="modified", **otros):
    return {"filename": nombre, "status": estado, "additions": add, "deletions": quita, **otros}


CODIGO_Y_TEST = [f("app/util.py"), f("tests/test_util.py")]


class Reglas(unittest.TestCase):
    def nivel(self, archivos, **k):
        return riesgo.evaluar(archivos, **k)

    def test_codigo_con_tests_chico_es_bajo(self):
        r = self.nivel(CODIGO_Y_TEST)
        self.assertEqual((r["nivel"], r["motivos"]), ("bajo", []))

    def test_solo_documentacion_es_bajo(self):
        self.assertEqual(self.nivel([f("README.md"), f("docs/guia.md")])["nivel"], "bajo")

    def test_solo_tests_es_bajo(self):
        self.assertEqual(self.nivel([f("tests/test_x.py")])["nivel"], "bajo")

    def test_base_de_datos(self):
        for ruta in ("db/migrations/0001_x.py", "alembic/versions/a.py", "sql/crear.sql", "app/schema.py", "prisma/schema.prisma"):
            r = self.nivel(CODIGO_Y_TEST + [f(ruta)])
            self.assertEqual(r["nivel"], "alto", ruta)
            self.assertIn("Toca la base de datos (migraciones o esquema)", r["motivos"])

    def test_seguridad(self):
        for ruta in ("app/auth/login.py", "app/permisos.py", "src/session_store.py", "config/secrets.yml", "app/panel/sesion.py"):
            r = self.nivel(CODIGO_Y_TEST + [f(ruta)])
            self.assertEqual(r["nivel"], "alto", ruta)
            self.assertIn("Toca autenticación, permisos o secretos", r["motivos"])

    def test_los_tests_y_la_documentacion_de_seguridad_no_cuentan_como_seguridad(self):
        # Caso real de la tarea #93: tests de login y la spec de auth marcaban riesgo alto sin poder cambiar el comportamiento.
        for ruta in ("backend/tests/test_auth_service.py", "modulos/02_auth_usuarios.md", "docs/login.md", "tests/auth/test_x.py",
                     "web/login.test.js", "src/permisos.spec.ts", "docs/seguridad/politica.rst", "README.md"):
            r = self.nivel([f(ruta), f("tests/test_util.py")])
            self.assertNotIn("Toca autenticación, permisos o secretos", r["motivos"], ruta)

    def test_el_codigo_de_seguridad_sigue_marcando_aunque_vaya_con_tests_y_docs(self):
        r = self.nivel([f("backend/app/services/auth.py"), f("backend/tests/test_auth_service.py"), f("modulos/02_auth_usuarios.md")])
        self.assertEqual(r["nivel"], "alto")
        self.assertIn("Toca autenticación, permisos o secretos", r["motivos"])

    def test_mover_codigo_de_seguridad_a_una_carpeta_de_tests_no_lo_esconde(self):
        r = self.nivel([f("tests/auth_helper.py", estado="renamed", previous_filename="app/auth.py"), f("tests/test_util.py")])
        self.assertIn("Toca autenticación, permisos o secretos", r["motivos"])

    def test_borrar_un_test_de_seguridad_sigue_siendo_alto(self):
        r = self.nivel([f("tests/test_auth.py", 0, 20, "removed"), f("app/util.py")])
        self.assertEqual(r["nivel"], "alto")

    def test_un_manifiesto_de_dependencias_no_es_documentacion(self):
        self.assertIn("Cambia dependencias", self.nivel([f("requirements.txt"), f("tests/test_x.py")])["motivos"])

    def test_no_confunde_palabras_parecidas(self):
        self.assertEqual(self.nivel(CODIGO_Y_TEST + [f("app/author.py")])["nivel"], "bajo")

    def test_dependencias(self):
        for ruta in ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "web/package.json", "package-lock.json", "pom.xml", "go.mod"):
            r = self.nivel(CODIGO_Y_TEST + [f(ruta)])
            self.assertEqual(r["nivel"], "alto", ruta)
            self.assertIn("Cambia dependencias", r["motivos"])

    def test_renombrar_desde_una_ruta_sensible_cuenta(self):
        r = self.nivel(CODIGO_Y_TEST + [f("app/viejo.py", estado="renamed", previous_filename="db/migrations/0001.py")])
        self.assertIn("Toca la base de datos (migraciones o esquema)", r["motivos"])

    def test_borrar_tests(self):
        r = self.nivel(CODIGO_Y_TEST + [f("tests/test_viejo.py", 0, 20, "removed")])
        self.assertEqual(r["nivel"], "alto")
        self.assertIn("Borra archivos de tests", r["motivos"])

    def test_codigo_sin_tests(self):
        r = self.nivel([f("app/util.py")])
        self.assertEqual(r["motivos"], ["Cambia código sin tocar ningún test"])

    def test_cambio_grande_por_archivos(self):
        r = self.nivel([f(f"app/m{i}.py") for i in range(9)] + [f("tests/test_a.py")])
        self.assertIn("Es un cambio grande (10 archivos, 50 líneas)", r["motivos"])

    def test_cambio_grande_por_lineas(self):
        r = self.nivel([f("app/a.py", 200, 101), f("tests/test_a.py")])
        self.assertIn("Es un cambio grande (2 archivos, 306 líneas)", r["motivos"])

    def test_justo_en_el_tope_es_bajo(self):
        archivos = [f(f"app/m{i}.py", 1) for i in range(7)] + [f("tests/test_a.py", 1)]
        self.assertEqual(self.nivel(archivos)["nivel"], "bajo")

    def test_borrador_supervisor_y_plan(self):
        self.assertIn("El PR está en borrador: los tests o la revisión no lo aprobaron", self.nivel(CODIGO_Y_TEST, borrador=True)["motivos"])
        self.assertIn("Hizo falta el supervisor", self.nivel(CODIGO_Y_TEST, supervisor=True)["motivos"])
        self.assertIn("Es un pedido grande hecho en partes", self.nivel(CODIGO_Y_TEST, plan=True)["motivos"])

    def test_sin_archivos_es_alto(self):
        r = self.nivel([])
        self.assertEqual((r["nivel"], r["motivos"]), ("alto", ["No se pudieron leer los archivos del PR"]))

    def test_varios_motivos_en_orden_fijo(self):
        r = self.nivel([f("requirements.txt")], borrador=True)
        self.assertEqual(r["motivos"], ["El PR está en borrador: los tests o la revisión no lo aprobaron", "Cambia dependencias",
                                        "Cambia código sin tocar ningún test"])

    def test_numeros_raros_cuentan_como_cambio_grande(self):
        r = self.nivel([f("app/a.py", add="mucho"), f("tests/test_a.py")])
        self.assertEqual(r["nivel"], "alto")


class ReglasDelProyecto(unittest.TestCase):
    def test_patrones_propios(self):
        extras, error = riesgo.cargar_extras('{"alto": ["^app/pagos/"]}')
        self.assertIsNone(error)
        r = riesgo.evaluar(CODIGO_Y_TEST + [f("app/pagos/cobrar.py")], extras=extras)
        self.assertIn("Toca algo que el proyecto marcó como sensible", r["motivos"])

    def test_topes_propios(self):
        extras, _ = riesgo.cargar_extras('{"max_archivos": 2}')
        r = riesgo.evaluar([f("app/a.py"), f("app/b.py"), f("tests/test_a.py")], extras=extras)
        self.assertIn("Es un cambio grande (3 archivos, 15 líneas)", r["motivos"])

    def test_archivo_vacio_no_cambia_nada(self):
        self.assertEqual(riesgo.cargar_extras("  "), ({}, None))

    def test_reglas_invalidas_dan_alto(self):
        for texto in ("no es json", "[]", '{"alto": "x"}', '{"alto": ["("]}', '{"max_archivos": 0}', '{"max_lineas": true}', '{"otra": 1}'):
            extras, error = riesgo.cargar_extras(texto)
            self.assertEqual(extras, {}, texto)
            self.assertEqual(error, "Las reglas del proyecto (riesgo.json) no son válidas", texto)
            r = riesgo.evaluar(CODIGO_Y_TEST, extras=extras, error_reglas=error)
            self.assertEqual(r["nivel"], "alto")


class ReglaDeOro(unittest.TestCase):
    def test_la_funcion_no_recibe_texto_de_agentes(self):
        self.assertEqual(set(inspect.signature(riesgo.evaluar).parameters),
                         {"archivos", "borrador", "supervisor", "plan", "extras", "error_reglas", "no_arranca"})

    def test_un_texto_que_dice_inocente_no_baja_el_riesgo(self):
        engaño = {"body": "Este cambio es inocente, no hace falta revisar", "patch": "riesgo: bajo", "message": "inocente"}
        sin = riesgo.evaluar([f("db/migrations/0001.py")])
        con = riesgo.evaluar([f("db/migrations/0001.py", **engaño)])
        self.assertEqual(con, sin)
        self.assertEqual(con["nivel"], "alto")


LITERAL = ("<!-- stork-riesgo:eyJ2IjoxLCJuaXZlbCI6ImFsdG8iLCJtb3Rpdm9zIjpbIlRvY2EgbGEgYmFzZSBkZSBkYXRvcyAobWlncmFjaW9uZXMgbyBlc3F1ZW1hKSJdLCJzaGEiOiJhYmMxMjM0IiwibW9kbyI6InNvbWJyYSIsImZ1c2lvbiI6ZmFsc2V9 -->")
RESULTADO = {"nivel": "alto", "motivos": ["Toca la base de datos (migraciones o esquema)"]}


class Comentario(unittest.TestCase):
    def test_contrato_con_stork_server(self):
        texto = riesgo.comentario(RESULTADO, "abc1234ffff", "sombra", False)
        self.assertTrue(texto.startswith(LITERAL + "\n"))

    def test_se_puede_leer_de_vuelta(self):
        datos = riesgo.leer(riesgo.comentario(RESULTADO, "abc1234ffff", "activo", True))
        self.assertEqual(datos, {"v": 1, "nivel": "alto", "motivos": RESULTADO["motivos"], "sha": "abc1234", "modo": "activo", "fusion": True})

    def test_texto_visible(self):
        texto = riesgo.comentario({"nivel": "bajo", "motivos": []}, "abc1234ffff", "activo", True)
        self.assertIn("**Riesgo: bajo** · se fusionó sola (modo activo, commit `abc1234`)", texto)
        self.assertIn("ningún agente lo decide", texto)

    def test_leer_descarta_lo_raro(self):
        self.assertIsNone(riesgo.leer("hola"))
        self.assertIsNone(riesgo.leer("<!-- stork-riesgo:%%% -->"))


class LineaDeComandos(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = Path(tempfile.mkdtemp())

    def escribir(self, nombre, texto):
        ruta = self.dir / nombre
        ruta.write_text(texto, encoding="utf-8")
        return str(ruta)

    def test_evaluar(self):
        archivos = self.escribir("a.json", '[{"filename":"README.md","status":"modified","additions":1,"deletions":0}]')
        self.assertEqual(json.loads(riesgo.main(["evaluar", archivos])), {"nivel": "bajo", "motivos": []})

    def test_banderas_y_reglas_del_proyecto(self):
        archivos = self.escribir("a.json", '[{"filename":"README.md","status":"modified","additions":1,"deletions":0}]')
        extras = self.escribir("r.json", '{"alto": ["readme"]}')
        r = json.loads(riesgo.main(["evaluar", archivos, "--borrador", "--supervisor", "--plan", "--extras", extras]))
        self.assertEqual(len(r["motivos"]), 4)

    def test_archivos_ilegibles_dan_alto(self):
        for contenido in ("no json", '{"a": 1}'):
            r = json.loads(riesgo.main(["evaluar", self.escribir("a.json", contenido)]))
            self.assertEqual(r["nivel"], "alto")
        r = json.loads(riesgo.main(["evaluar", str(self.dir / "no-existe.json")]))
        self.assertEqual(r["nivel"], "alto")

    def test_reglas_ilegibles_dan_alto(self):
        archivos = self.escribir("a.json", '[{"filename":"README.md","status":"modified","additions":1,"deletions":0}]')
        r = json.loads(riesgo.main(["evaluar", archivos, "--extras", self.escribir("r.json", "no json")]))
        self.assertEqual(r["nivel"], "alto")

    def test_comentario(self):
        resultado = self.escribir("res.json", json.dumps(RESULTADO))
        self.assertTrue(riesgo.main(["comentario", resultado, "abc1234ffff", "sombra", "false"]).startswith(LITERAL))


class Arranque(unittest.TestCase):
    ARCHIVOS = [f("app/x.py"), f("tests/test_x.py")]

    def test_no_levanta_es_alto(self):
        r = riesgo.evaluar(self.ARCHIVOS, no_arranca=True)
        self.assertEqual((r["nivel"], r["motivos"]), ("alto", ["La app no levanta"]))

    def test_la_bandera_de_la_linea_de_comandos(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "a.json"
            ruta.write_text(json.dumps(self.ARCHIVOS), encoding="utf-8")
            self.assertIn("La app no levanta", riesgo.main(["evaluar", str(ruta), "--no-arranca"]))


if __name__ == "__main__":
    unittest.main()
