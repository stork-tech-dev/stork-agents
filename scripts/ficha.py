"""Ficha de un encargo: validar lo que escribe el agente, publicarla, leerla y usarla al aprobar.

El agente solo describe qué se pide y cómo se prueba. El modelo con el que se construye lo fija el código."""
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

MARCA = "<!-- stork-ficha:"
COMPLEJIDAD = ("baja", "media", "alta")
MODELOS = ("haiku", "sonnet")
PEDIDO_CAMBIO = "El pedido cambió después de la ficha: pedí otra con la etiqueta `ficha`"


def normalizar(texto):
    return str(texto or "").replace("\r\n", "\n").strip()


def huella(titulo, cuerpo):
    return hashlib.sha256(f"{normalizar(titulo)}\n{normalizar(cuerpo)}".encode()).hexdigest()[:16]


def _texto(valor, maximo, campo, una_linea=False, recortar=False):
    if not isinstance(valor, str):
        raise ValueError(f"{campo}: formato inválido")
    limpio = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]+", " ", valor)
    limpio = re.sub(r"sk-ant-[A-Za-z0-9_-]+", "[token oculto]", limpio).strip()
    if una_linea:
        limpio = " ".join(limpio.split())
    if recortar and len(limpio) > maximo:
        limpio = limpio[:maximo - 1].rstrip() + "…"
    if not limpio or len(limpio) > maximo:
        raise ValueError(f"{campo} vacío o demasiado largo")
    return limpio


def _lista(valor, minimo, maximo, largo, campo, recortar=False):
    """`recortar` es solo para texto que no cambia de sentido si se acorta (las dudas); los criterios y las rutas se rechazan."""
    if not isinstance(valor, list) or not minimo <= len(valor) <= maximo:
        raise ValueError(f"{campo}: tiene que tener de {minimo} a {maximo} elementos")
    return [_texto(x, largo, campo, True, recortar) for x in valor]


def _campos(d):
    if not isinstance(d, dict):
        raise ValueError("La ficha no tiene el formato esperado")
    if d.get("complejidad") not in COMPLEJIDAD:
        raise ValueError("La complejidad tiene que ser baja, media o alta")
    if d.get("sugerido") not in MODELOS:
        raise ValueError("El modelo sugerido tiene que ser haiku o sonnet")
    grande = d.get("grande", False)
    if not isinstance(grande, bool):
        raise ValueError("grande tiene que ser verdadero o falso")
    return {"que": _texto(d.get("que"), 1500, "que"), "prueba": _lista(d.get("prueba"), 1, 8, 300, "prueba"),
            "dudas": _lista(d.get("dudas", []), 0, 6, 300, "dudas", recortar=True), "alcance": _lista(d.get("alcance", []), 0, 15, 200, "alcance"),
            "complejidad": d["complejidad"], "sugerido": d["sugerido"], "grande": grande}


def validar(texto):
    bloque = re.search(r"```(?:json)?[ \t]*\n(.*)\n```", texto, re.S)
    try:
        datos = json.loads(bloque.group(1) if bloque else texto)
    except (ValueError, TypeError):
        raise ValueError("La respuesta no es una ficha en JSON") from None
    return _campos(datos)


def construir(ficha, titulo, cuerpo, etiqueta):
    modelo = "sonnet" if etiqueta == "dev:sonnet" or ficha["sugerido"] == "sonnet" else "haiku"
    return {"v": 1, **ficha, "modelo": modelo, "pedido": huella(titulo, cuerpo)}


def comentario(d):
    cod = base64.b64encode(json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode()).decode()
    lineas = [f"{MARCA}{cod} -->", "## Ficha", "", f"**Qué se pide:** {d['que']}", "", "**Cómo se prueba:**"]
    lineas += [f"- {x}" for x in d["prueba"]]
    lineas += ["", "**Dudas:**"] + ([f"- {x}" for x in d["dudas"]] or ["- Ninguna."])
    if d["alcance"]:
        lineas += ["", "**Alcance estimado:** " + ", ".join(f"`{x}`" for x in d["alcance"])]
    lineas += ["", f"**Complejidad:** {d['complejidad']} · se haría con {d['modelo'].capitalize()}"]
    if d["grande"]:
        lineas.append("**Se recomienda partirlo en un plan** (botón «Que la planifique el arquitecto» o etiqueta `plan`).")
    lineas += ["", "Para construirlo, aprobá la ficha (botón Aprobar o etiqueta `aprobada`). "
                   "Para otra ficha, respondé las dudas en un comentario y poné `ficha`."]
    return "\n".join(lineas) + "\n"


def leer(texto):
    m = re.match(re.escape(MARCA) + r"([A-Za-z0-9+/=]+) -->", texto or "")
    if not m:
        raise ValueError("No es una ficha")
    try:
        d = json.loads(base64.b64decode(m.group(1)).decode())
    except ValueError:
        raise ValueError("La ficha está dañada") from None
    if (not isinstance(d, dict) or d.get("v") != 1 or d.get("modelo") not in MODELOS
            or not re.fullmatch(r"[0-9a-f]{16}", str(d.get("pedido", "")))):
        raise ValueError("La ficha está dañada")
    return {"v": 1, **_campos(d), "modelo": d["modelo"], "pedido": d["pedido"]}


def especificacion(d):
    criterios = [f"- C{i}: {x}" for i, x in enumerate(d["prueba"], 1)]
    lineas = ["## Ficha aprobada", "", f"Qué se pide: {d['que']}", "",
              "Criterios de prueba (cada uno tiene que tener su test):"] + criterios
    if d["alcance"]:
        lineas += ["", "Alcance estimado: " + ", ".join(d["alcance"])]
    return "\n".join(lineas)


def respuesta(ruta):
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("No hay respuesta del agente") from None
    if not isinstance(datos, dict) or datos.get("subtype") != "success" or datos.get("is_error"):
        raise ValueError("El agente no terminó de escribir la ficha")
    return str(datos.get("result") or "")


def aprobar(texto, issue_ruta, carpeta):
    """Arma el pedido del constructor con la ficha aprobada. Si el issue cambió después de la ficha, no aprueba."""
    d = leer(texto)
    try:
        issue = json.loads(Path(issue_ruta).read_text(encoding="utf-8"))
        titulo, cuerpo = issue["title"], issue.get("body")
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError("No se pudo leer el issue") from None
    if huella(titulo, cuerpo) != d["pedido"]:
        raise ValueError(PEDIDO_CAMBIO)
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "titulo").write_text(normalizar(titulo) + "\n", encoding="utf-8")
    (carpeta / "cuerpo").write_text(normalizar(cuerpo) + "\n\n" + especificacion(d) + "\n", encoding="utf-8")
    segundo = "sonnet" if d["modelo"] == "haiku" else "opus"
    return f"modelo1={d['modelo']}\nmodelo2={segundo}"


def publicar(claude_json, salida, titulo, cuerpo, etiqueta):
    datos = construir(validar(respuesta(claude_json)), titulo, cuerpo, etiqueta)
    Path(salida).write_text(comentario(datos), encoding="utf-8")


def main(argv, env):
    if argv[0] == "publicar":
        publicar(argv[1], argv[2], env.get("TITULO", ""), env.get("CUERPO", ""), env.get("ETIQUETA", ""))
        return ""
    if argv[0] == "aprobar":
        return aprobar(Path(argv[1]).read_text(encoding="utf-8"), argv[2], argv[3])
    raise SystemExit(f"Orden desconocida: {argv[0]}")


if __name__ == "__main__":
    import os
    try:
        print(main(sys.argv[1:], os.environ))
    except ValueError as error:
        print(error)
        sys.exit(1)
