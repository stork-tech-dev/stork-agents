"""Texto de los avisos de Telegram. Viaja título, número, enlace y, a veces, motivos de riesgo (frases fijas del motor)."""
import json
import re
import sys

ETIQUETAS = {"plan": "Plan para revisar", "pr": "PR listo", "borrador": "PR en borrador", "bloqueada": "Bloqueada",
             "sombra_bajo": "Riesgo bajo: lo habría fusionado solo", "riesgo_alto": "Decidí vos", "fusionada": "Fusionada sola", "ficha": "Ficha para revisar", "perdida": "Tarea perdida de la cola"}


FRASE_REVISION = re.compile(r"Revisión( incompleta)?(: \d+ graves?, \d+ medias?, \d+ bajas?)?")


def mensaje(evento, numero, titulo, url, motivos="", revision=""):
    limpio = re.sub(r"[\x00-\x1f\x7f]+", " ", titulo).strip()[:100]
    texto = f"{ETIQUETAS[evento]}: #{numero} {limpio}"
    if motivos:
        texto += "\nMotivo: " + re.sub(r"[\x00-\x1f\x7f]+", " ", motivos).strip()[:300]
    # Solo viaja la frase fija del motor; cualquier otra cosa se ignora.
    if FRASE_REVISION.fullmatch(revision or ""):
        texto += "\n" + revision
    return f"{texto}\n{url}"

ACCIONES = {"plan": [("Ejecutar", "e"), ("Descartar", "d")], "pr": [("Mergear", "m")],
            "borrador": [], "bloqueada": [("Reintentar", "r"), ("Descartar", "d")],
            "sombra_bajo": [("Mergear", "m")], "riesgo_alto": [("Mergear", "m")], "fusionada": [], "ficha": [("Aprobar", "a"), ("Descartar", "d")],
            "perdida": [("Reintentar", "r"), ("Descartar", "d")]}


def botones(evento, repo_id, numero, url, sha=""):
    """Teclado de Telegram. `numero` es el del PR en "pr" y el del issue en los demás.
    El formato de callback_data tiene que coincidir con app/botones.py de stork-server."""
    fila = [{"text": texto, "callback_data": f"{tipo}:{repo_id}:{numero}:{sha if tipo == 'm' else ''}"}
            for texto, tipo in ACCIONES[evento]]
    return {"inline_keyboard": [fila + [{"text": "Ver", "url": url}]]}


if __name__ == "__main__":
    if sys.argv[1] == "botones":
        print(json.dumps(botones(*sys.argv[2:]), ensure_ascii=False))
    else:
        print(mensaje(*sys.argv[1:]))
