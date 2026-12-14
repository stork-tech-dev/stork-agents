"""Qué intento se publica y si el PR va en borrador."""
import sys


def decidir(ok1, v1, ok2, v2):
    if ok2:
        return 2, v2 != "aprobado"
    if ok1:
        return 1, v1 != "aprobado"
    return None


if __name__ == "__main__":
    ok1, v1, ok2, v2 = sys.argv[1:]
    resultado = decidir(ok1 == "true", v1, ok2 == "true", v2)
    if resultado is None:
        sys.exit(1)
    print(resultado[0], "si" if resultado[1] else "no")
