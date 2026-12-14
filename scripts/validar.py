"""Rechaza parches que tocan lo que el agente no puede modificar."""
import re
import sys

CARPETAS = {".github", ".claude"}
# Archivos que deciden cómo se construye y despliega: solo los cambia una persona.
DESPLIEGUE = re.compile(
    r"dockerfile(\..+)?|.+\.dockerfile|\.dockerignore|(docker-)?compose(\..+)?\.ya?ml"
    r"|railway\.(json|toml)|nixpacks\.toml|procfile")


def _prohibida(ruta):
    partes = ruta.lower().split("/")
    nombre = partes[-1]
    es_env = nombre == ".env" or (nombre.startswith(".env.") and nombre != ".env.example")
    despliegue = bool(DESPLIEGUE.fullmatch(nombre)) or (len(partes) > 1 and partes[0] == "deploy")
    return bool(CARPETAS & set(partes)) or nombre == "claude.md" or es_env or despliegue


def problemas(raw):
    lineas = [x for x in raw.splitlines() if x.startswith(":")]
    if not lineas:
        return ["El parche está vacío."]
    salida = []
    for x in lineas:
        meta, ruta = x.split("\t", 1)
        modo_nuevo = meta.split()[1]
        if ruta.startswith('"'):
            salida.append(f"Nombre de archivo no admitido: {ruta}")
        elif modo_nuevo in ("120000", "160000"):
            salida.append(f"No se admiten enlaces ni submódulos: {ruta}")
        elif _prohibida(ruta):
            salida.append(f"Ruta protegida: {ruta}")
    return salida


if __name__ == "__main__":
    encontrados = problemas(sys.stdin.read())
    print("\n".join(encontrados))
    sys.exit(1 if encontrados else 0)
