"""Arma la descripción del PR con la evidencia de la corrida."""
import json
import sys


def informe(resultado, modelo, tests, archivos):
    uso = resultado.get("usage") or {}
    tokens = sum(v for k, v in uso.items() if k.endswith("_tokens") and isinstance(v, int))
    ultimas = [x for x in tests.splitlines() if x.strip()]
    partes = [
        "## Resultado del agente",
        str(resultado.get("result") or "sin datos")[:3000],
        "## Evidencia",
        f"- Modelo: {modelo}",
        f"- Turnos: {resultado.get('num_turns', 'sin datos')}",
        f"- Tokens: {tokens or 'sin datos'}",
        f"- Última línea de los tests: `{ultimas[-1] if ultimas else 'sin datos'}`",
    ]
    de_tests = [a for a in archivos if "test" in a.lower()]
    if de_tests:
        partes += ["## Revisar con cuidado", "El cambio toca tests:"] + [f"- {a}" for a in de_tests]
    return "\n".join(partes) + "\n"


if __name__ == "__main__":
    ruta_json, modelo, ruta_tests, ruta_archivos = sys.argv[1:]

    def leer(ruta):
        try:
            with open(ruta, encoding="utf-8", errors="replace") as f:
                return f.read()
        except OSError:
            return ""

    try:
        datos = json.loads(leer(ruta_json))
    except ValueError:
        datos = {}
    print(informe(datos, modelo, leer(ruta_tests), leer(ruta_archivos).split()), end="")
