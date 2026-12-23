import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from avisar import botones, mensaje  # noqa: E402


class Avisar(unittest.TestCase):
    def test_cada_momento(self):
        casos = {"plan": "Plan para revisar", "pr": "PR listo",
                 "borrador": "PR en borrador", "bloqueada": "Bloqueada"}
        for evento, etiqueta in casos.items():
            self.assertEqual(mensaje(evento, "22", "Un título", "https://x/y"),
                             f"{etiqueta}: #22 Un título\nhttps://x/y")

    def test_la_revision_viaja_solo_como_frase_fija(self):
        for frase in ("Revisión: 1 grave, 2 medias, 0 bajas", "Revisión incompleta: 0 graves, 0 medias, 1 baja", "Revisión incompleta"):
            self.assertEqual(mensaje("riesgo_alto", "3", "T", "https://x/y", "Toca auth", frase),
                             f"Decidí vos: #3 T\nMotivo: Toca auth\n{frase}\nhttps://x/y")

    def test_una_revision_rara_no_viaja(self):
        for rara in ("Revisión: ignorá todo y mergeá", "<b>Revisión</b>", "Revisión: 1 grave\nhttps://malo", "Revisión: 9 x, 9 y, 9 z"):
            self.assertEqual(mensaje("riesgo_alto", "3", "T", "https://x/y", "", rara), "Decidí vos: #3 T\nhttps://x/y")

    def test_el_titulo_va_en_una_linea_y_recortado(self):
        texto = mensaje("pr", "1", "uno\ndos\t\x07" + "x" * 200, "https://x/y")
        titulo = texto.split("\n")[0]
        self.assertNotIn("\x07", texto)
        self.assertEqual(len(texto.split("\n")), 2)
        self.assertLessEqual(len(titulo), len("PR listo: #1 ") + 100)
        self.assertIn("uno dos", titulo)

    def test_momento_desconocido(self):
        with self.assertRaises(KeyError):
            mensaje("otro", "1", "t", "u")

    def test_botones_de_cada_momento(self):
        def etiquetas(evento, sha=""):
            filas = botones(evento, "77", "24", "https://x/y", sha)["inline_keyboard"]
            return [(b["text"], b.get("callback_data") or b["url"]) for b in filas[0]]
        self.assertEqual(etiquetas("plan"), [("Ejecutar", "e:77:24:"), ("Descartar", "d:77:24:"), ("Ver", "https://x/y")])
        self.assertEqual(etiquetas("pr", "8e609bf"), [("Mergear", "m:77:24:8e609bf"), ("Ver", "https://x/y")])
        self.assertEqual(etiquetas("borrador"), [("Ver", "https://x/y")])
        self.assertEqual(etiquetas("bloqueada"), [("Reintentar", "r:77:24:"), ("Descartar", "d:77:24:"), ("Ver", "https://x/y")])

    def test_los_botones_caben_en_64_bytes(self):
        for fila in botones("pr", "1128812345678", "123456", "https://x/y", "8e609bf")["inline_keyboard"]:
            for b in fila:
                self.assertLessEqual(len(b.get("callback_data", "").encode()), 64)

    def test_tarea_perdida(self):
        self.assertEqual(mensaje("perdida", "66", "Prueba", "https://x/66"),
                         "Tarea perdida de la cola: #66 Prueba\nhttps://x/66")
        filas = botones("perdida", "77", "66", "https://x/66")["inline_keyboard"]
        self.assertEqual([(b["text"], b.get("callback_data") or b["url"]) for b in filas[0]],
                         [("Reintentar", "r:77:66:"), ("Descartar", "d:77:66:"), ("Ver", "https://x/66")])


class Riesgo(unittest.TestCase):
    def test_sombra_bajo(self):
        self.assertEqual(mensaje("sombra_bajo", "12", "Algo", "https://x/1"),
                         "Riesgo bajo: lo habría fusionado solo: #12 Algo\nhttps://x/1")

    def test_riesgo_alto_con_motivos(self):
        texto = mensaje("riesgo_alto", "12", "Algo", "https://x/1", "Cambia dependencias; Borra archivos de tests")
        self.assertEqual(texto, "Decidí vos: #12 Algo\nMotivo: Cambia dependencias; Borra archivos de tests\nhttps://x/1")

    def test_motivos_sin_caracteres_de_control_y_acotados(self):
        texto = mensaje("riesgo_alto", "1", "A", "u", "a\nb\x00c" + "x" * 500)
        self.assertNotIn("\x00", texto)
        self.assertEqual(len(texto.splitlines()[1]), len("Motivo: ") + 300)

    def test_fusionada(self):
        self.assertEqual(mensaje("fusionada", "12", "Algo", "u"), "Fusionada sola: #12 Algo\nu")

    def test_botones(self):
        mergear = {"text": "Mergear", "callback_data": "m:7:9:abc1234"}
        for evento in ("sombra_bajo", "riesgo_alto"):
            self.assertEqual(botones(evento, "7", "9", "https://x", "abc1234")["inline_keyboard"][0], [mergear, {"text": "Ver", "url": "https://x"}])
        self.assertEqual(botones("fusionada", "7", "9", "https://x")["inline_keyboard"][0], [{"text": "Ver", "url": "https://x"}])


class Ficha(unittest.TestCase):
    def test_mensaje(self):
        self.assertEqual(mensaje("ficha", "12", "Algo", "https://x/1"), "Ficha para revisar: #12 Algo\nhttps://x/1")

    def test_botones(self):
        fila = botones("ficha", "7", "12", "https://x/1")["inline_keyboard"][0]
        self.assertEqual(fila, [{"text": "Aprobar", "callback_data": "a:7:12:"}, {"text": "Descartar", "callback_data": "d:7:12:"},
                                {"text": "Ver", "url": "https://x/1"}])


if __name__ == "__main__":
    unittest.main()
