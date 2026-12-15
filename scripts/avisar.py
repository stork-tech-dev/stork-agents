"""Texto de los avisos de Telegram. Solo viaja título, número y enlace."""
import re
import sys

ETIQUETAS = {"plan": "Plan para revisar", "pr": "PR listo",
             "borrador": "PR en borrador", "bloqueada": "Bloqueada"}


def mensaje(evento, numero, titulo, url):
    limpio = re.sub(r"[\x00-\x1f\x7f]+", " ", titulo).strip()[:100]
    return f"{ETIQUETAS[evento]}: #{numero} {limpio}\n{url}"


if __name__ == "__main__":
    print(mensaje(*sys.argv[1:]))
