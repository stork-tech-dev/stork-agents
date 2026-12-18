"""Anota el costo de cada paso del flujo en un comentario del issue (dinero equivalente, no facturado)."""
import base64
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

MARCA = "<!-- stork-costos:"
LIMITE_DETALLE = 1500
FOCOS = ("logica", "seguridad", "consistencia", "pruebas")
LIMITE_COMENTARIO = 60000  # GitHub corta en 65536


def _texto(ruta):
    try:
        return Path(ruta).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _json(ruta):
    try:
        datos = json.loads(_texto(ruta))
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def modelo_corto(uso_modelos):
    if not uso_modelos:
        return ""
    nombre = max(uso_modelos, key=lambda k: (uso_modelos[k] or {}).get("costUSD", 0))
    for corto in ("opus", "sonnet", "haiku"):
        if corto in nombre.lower():
            return corto
    return nombre[:40]


def _suma(uso, claves):
    return sum(uso[k] for k in claves if isinstance(uso.get(k), int))


def entrada(datos, etapa, parte, intento, corrida, hora, resultado):
    uso = datos.get("usage") or {}
    return {"etapa": etapa, "parte": parte, "intento": intento, "corrida": str(corrida), "hora": hora,
            "modelo": modelo_corto(datos.get("modelUsage") or {}),
            "tokens_in": _suma(uso, ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "tokens_out": _suma(uso, ("output_tokens",)),
            "usd": round(float(datos.get("total_cost_usd") or 0), 4),
            "ms": int(datos.get("duration_ms") or 0), "resultado": resultado}


def _con_detalle(paso, ruta):
    texto = _texto(ruta)
    if texto:
        paso["detalle"] = texto[:LIMITE_DETALLE]
    return paso


def _resultado(datos):
    return "ok" if datos.get("subtype") == "success" and not datos.get("is_error") else "fallo"


def pasos_de(carpeta, ok, corrida, hora):
    """ok: {1: 'true'|'false'|'', ...} resultado de cada intento (los `ok` de los trabajos del motor)."""
    c = Path(carpeta)
    k = _json(c / "tarea/plan.json").get("k")
    parte = k if isinstance(k, int) else 0
    pasos = []
    if (c / "ficha/claude.json").is_file():
        pasos.append(entrada(_json(c / "ficha/claude.json"), "ficha", 0, 1, corrida, hora, "ok"))
    if (c / "arquitecto/claude.json").is_file():
        pasos.append(entrada(_json(c / "arquitecto/claude.json"), "arquitecto", 0, 1, corrida, hora, "ok"))
    for n in (1, 2, 3):
        if (c / f"programado-{n}/claude.json").is_file():
            paso = entrada(_json(c / f"programado-{n}/claude.json"), "programar", parte, n, corrida, hora,
                           "ok" if ok.get(n) == "true" else "fallo")
            arranque = _texto(c / f"arranque-{n}/arranca")
            if arranque in ("si", "no"):
                paso["arranque"] = arranque
                registro = _texto(c / f"arranque-{n}/arranque.log")[-LIMITE_DETALLE:]
                if arranque == "no" and registro:
                    paso["detalle"] = registro
            pasos.append(paso)
        if (c / f"revision-{n}/qa.json").is_file():
            paso = entrada(_json(c / f"revision-{n}/qa.json"), "qa", parte, n, corrida, hora,
                           _texto(c / f"revision-{n}/veredicto") or "omitido")
            pasos.append(_con_detalle(paso, c / f"revision-{n}/observaciones.md"))
    for foco in FOCOS:
        if (c / f"revisor-{foco}/claude.json").is_file():
            datos = _json(c / f"revisor-{foco}/claude.json")
            paso = entrada(datos, "revisor", parte, 1, corrida, hora, _resultado(datos))
            paso["foco"] = foco
            pasos.append(paso)
    if (c / "aprobador/claude.json").is_file():
        datos = _json(c / "aprobador/claude.json")
        pasos.append(entrada(datos, "aprobador", parte, 1, corrida, hora, _resultado(datos)))
    if (c / "supervisor/supervisor.json").is_file():
        paso = entrada(_json(c / "supervisor/supervisor.json"), "supervisor", parte, 0, corrida, hora,
                       _texto(c / "supervisor/estado") or "sin-diagnostico")
        pasos.append(_con_detalle(paso, c / "supervisor/diagnostico.md"))
    return pasos


def _clave(p):
    return (p["etapa"], p["parte"], p["intento"], p["corrida"], p.get("foco", ""))


def agregar(pasos, nuevos):
    claves = {_clave(n) for n in nuevos}
    return [p for p in pasos if _clave(p) not in claves] + list(nuevos)


def _armar(pasos):
    codigo = base64.b64encode(json.dumps({"v": 1, "pasos": pasos}, separators=(",", ":")).encode()).decode()
    filas = ["| Paso | Parte | Intento | Modelo | Tokens | US$ equiv. |", "|---|---|---|---|---|---|"]
    for p in pasos:
        filas.append(f"| {p['etapa']} | {p['parte']} | {p['intento']} | {p['modelo'] or 'sin datos'} | "
                     f"{p['tokens_in'] + p['tokens_out']} | {p['usd']:.2f} |")
    total = sum(p["usd"] for p in pasos)
    return "\n".join([f"{MARCA}{codigo} -->", "## Costos (equivalente al precio de la API, no lo facturado)", "",
                      *filas, "", f"**Total: US$ {total:.2f}**"])


def comentario(pasos):
    pasos = [dict(p) for p in pasos]
    cuerpo = _armar(pasos)
    for paso in pasos:  # los más viejos primero
        if len(cuerpo) <= LIMITE_COMENTARIO:
            break
        if paso.pop("detalle", None) is not None:
            cuerpo = _armar(pasos)
    return cuerpo


def leer(cuerpo):
    marca = re.match(re.escape(MARCA) + r"([A-Za-z0-9+/=]+) -->", cuerpo or "")
    if not marca:
        return []
    try:
        pasos = json.loads(base64.b64decode(marca.group(1)).decode())["pasos"]
    except (ValueError, KeyError, TypeError):
        return []
    return [p for p in pasos if isinstance(p, dict) and {"etapa", "parte", "intento", "corrida", "usd"} <= set(p)]


def main(argv):
    _, carpeta, existente, salida, corrida, *oks = argv  # anotar CARPETA EXISTENTE SALIDA CORRIDA OK1 OK2 OK3
    hora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    nuevos = pasos_de(carpeta, dict(zip((1, 2, 3), oks)), corrida, hora)
    if not nuevos:
        print("nada")
        return 0
    Path(salida).write_text(comentario(agregar(leer(_texto(existente)), nuevos)), encoding="utf-8")
    print(len(nuevos))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
