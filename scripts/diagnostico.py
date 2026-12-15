"""Lee la salida del supervisor: intentar, falta o sin-diagnostico."""
import json
import re
import sys


def diagnostico(datos):
    if datos.get("subtype") != "success" or datos.get("is_error"):
        return "sin-diagnostico", ""
    lineas = str(datos.get("result") or "").strip().splitlines()
    if not lineas:
        return "sin-diagnostico", ""
    primera = lineas[0].strip(" *#`:.").upper()
    resto = "\n".join(lineas[1:]).strip()
    if primera not in ("INTENTAR", "FALTA") or not resto:
        return "sin-diagnostico", ""
    # El texto termina en un issue o PR que puede ser público.
    resto = re.sub(r"sk-ant-[A-Za-z0-9_-]+", "[token oculto]", resto)
    return primera.lower(), resto[:4000]


if __name__ == "__main__":
    ruta_json, ruta_texto = sys.argv[1:]
    try:
        with open(ruta_json, encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        datos = {}
    estado, texto = diagnostico(datos)
    with open(ruta_texto, "w", encoding="utf-8") as f:
        f.write(texto)
    print(estado)
