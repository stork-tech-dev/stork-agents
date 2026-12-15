"""Texto de los avisos de Telegram. Solo viaja título, número y enlace."""
import json
import re
import sys

ETIQUETAS = {"plan": "Plan para revisar", "pr": "PR listo",
             "borrador": "PR en borrador", "bloqueada": "Bloqueada"}


def mensaje(evento, numero, titulo, url):
    limpio = re.sub(r"[\x00-\x1f\x7f]+", " ", titulo).strip()[:100]
    return f"{ETIQUETAS[evento]}: #{numero} {limpio}\n{url}"

ACCIONES = {"plan": [("Ejecutar", "e"), ("Descartar", "d")], "pr": [("Mergear", "m")],
            "borrador": [], "bloqueada": [("Reintentar", "r"), ("Descartar", "d")]}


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
