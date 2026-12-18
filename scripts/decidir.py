"""Qué intento se publica, cuándo entra el supervisor y desde dónde sigue."""
import sys
from pathlib import Path


def decidir(ok1, v1, ok2, v2, ok3=False, v3=""):
    """Entre los intentos con tests en verde, uno que levanta le gana a uno que no; entre iguales, el último."""
    con_tests = [(n, v) for n, ok, v in ((3, ok3, v3), (2, ok2, v2), (1, ok1, v1)) if ok]
    if not con_tests:
        return None
    n, v = next((c for c in con_tests if c[1] != "no-arranca"), con_tests[0])
    return n, v != "aprobado"


def supervisar(ok1, v1, ok2, v2, usados=0):
    if usados >= 2:
        return False
    elegido = decidir(ok1, v1, ok2, v2)
    return elegido is None or (v1, v2)[elegido[0] - 1] in ("observaciones", "no-arranca")


def partida(ok1, ok2, rechazado1, rechazado2):
    """Último intento que pasó los tests; si ninguno, el último no rechazado."""
    if ok2:
        return 2
    if ok1:
        return 1
    if not rechazado2:
        return 2
    return 0 if rechazado1 else 1


def principal(args):
    if args[0] == "supervisar":
        carpeta, ok1, v1, ok2, v2, *usados = args[1:]
        ok1, ok2 = ok1 == "true", ok2 == "true"
        rechazados = [Path(carpeta, f"intento-{n}", "rechazado").exists() for n in (1, 2)]
        hacer = supervisar(ok1, v1, ok2, v2, int(usados[0]) if usados else 0)
        print(f"hacer={'true' if hacer else 'false'}")
        print(f"anterior={partida(ok1, ok2, *rechazados)}")
        return 0
    ok1, v1, ok2, v2, ok3, v3 = args
    resultado = decidir(ok1 == "true", v1, ok2 == "true", v2, ok3 == "true", v3)
    if resultado is None:
        return 1
    print(resultado[0], "si" if resultado[1] else "no")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
