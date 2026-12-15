"""Lee la salida del QA: aprobado, observaciones o sin-revisar."""
import json
import re
import sys


def veredicto(datos):
    if datos.get("subtype") != "success" or datos.get("is_error"):
        return "sin-revisar", ""
    lineas = str(datos.get("result") or "").strip().splitlines()
    if not lineas:
        return "sin-revisar", ""
    primera = lineas[0].strip(" *#`:.").upper()
    resto = "\n".join(lineas[1:]).strip()
    if primera == "APROBADO":
        return "aprobado", ""
    if primera == "OBSERVACIONES" and resto:
        return "observaciones", resto
    return "sin-revisar", ""


def incompleto(datos):
    """El agente avisó que no pudo hacer la tarea."""
    texto = str(datos.get("result") or "").lstrip(" *#`\n")
    if not texto.startswith("BLOQUEADO"):
        return False
    # "BLOQUEADO: no." quiere decir lo contrario.
    return not re.match(r"[:*\s]*no[* \t]*(\.|\n|$)", texto[len("BLOQUEADO"):], re.I)


if __name__ == "__main__":
    if sys.argv[1] == "incompleto":
        with open(sys.argv[2], encoding="utf-8") as f:
            sys.exit(0 if incompleto(json.load(f)) else 1)
    ruta_json, ruta_observaciones = sys.argv[1:]
    try:
        with open(ruta_json, encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        datos = {}
    estado, observaciones = veredicto(datos)
    with open(ruta_observaciones, "w", encoding="utf-8") as f:
        f.write(observaciones)
    print(estado)
