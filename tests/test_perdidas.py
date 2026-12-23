import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from perdidas import candidatas, comentario  # noqa: E402


def corrida(id_, titulo, conclusion, creada):
    return {"databaseId": id_, "displayTitle": titulo, "conclusion": conclusion, "createdAt": creada}


class Perdidas(unittest.TestCase):
    def test_una_cancelada_sola_es_candidata(self):
        corridas = [corrida(2, "#66 B", "cancelled", "2026-12-23T13:39:56Z"),
                    corrida(1, "#65 A", "success", "2026-12-23T13:39:54Z")]
        self.assertEqual(candidatas(corridas), [(2, 66)])

    def test_si_hubo_una_corrida_posterior_no_es_candidata(self):
        for conclusion in ("success", "failure", ""):
            corridas = [corrida(3, "#66 B", conclusion, "2026-12-23T14:00:00Z"),
                        corrida(2, "#66 B", "cancelled", "2026-12-23T13:39:56Z")]
            self.assertEqual(candidatas(corridas), [], conclusion)

    def test_una_posterior_cancelada_o_skipped_no_la_tapa(self):
        for conclusion in ("cancelled", "skipped"):
            corridas = [corrida(3, "#66 B", conclusion, "2026-12-23T14:00:00Z"),
                        corrida(2, "#66 B", "cancelled", "2026-12-23T13:39:56Z")]
            self.assertIn((2, 66), candidatas(corridas), conclusion)

    def test_una_posterior_de_otro_issue_no_la_tapa(self):
        corridas = [corrida(3, "#67 C", "success", "2026-12-23T14:00:00Z"),
                    corrida(2, "#66 B", "cancelled", "2026-12-23T13:39:56Z")]
        self.assertEqual(candidatas(corridas), [(2, 66)])

    def test_un_titulo_sin_numero_se_ignora(self):
        corridas = [corrida(2, "Algo sin número", "cancelled", "2026-12-23T13:39:56Z"),
                    corrida(3, "", "cancelled", "2026-12-23T13:40:00Z"),
                    corrida(4, None, "cancelled", "2026-12-23T13:41:00Z")]
        self.assertEqual(candidatas(corridas), [])

    def test_varias_canceladas_del_mismo_issue(self):
        corridas = [corrida(3, "#66 B", "cancelled", "2026-12-23T14:00:00Z"),
                    corrida(2, "#66 B", "cancelled", "2026-12-23T13:39:56Z")]
        self.assertEqual(candidatas(corridas), [(2, 66), (3, 66)])

    def test_el_comentario_lleva_el_marcador(self):
        texto = comentario(51346233005)
        self.assertTrue(texto.startswith("<!-- stork-perdida:51346233005 -->\n"))
        self.assertIn("se perdió de la cola", texto)
