"""Plan del arquitecto: validarlo, publicarlo y seguir su avance."""
import base64
import json
import re
import sys
from pathlib import Path

from informe import tabla

MARCA = "<!-- stork-plan:"
CAMPOS = {"titulo": 100, "instrucciones": 4000, "listo": 500}


def validar_plan(texto):
    bloque = re.search(r"```(?:json)?[ \t]*\n(.*)\n```", texto, re.S)
    try:
        partes = json.loads(bloque.group(1) if bloque else texto)["partes"]
    except (ValueError, TypeError, KeyError):
        raise ValueError("La respuesta no es un plan en JSON") from None
    if not isinstance(partes, list) or not 2 <= len(partes) <= 5:
        raise ValueError("El plan tiene que tener de 2 a 5 partes")
    limpias = []
    for i, p in enumerate(partes, 1):
        if not isinstance(p, dict):
            raise ValueError(f"Parte {i}: formato inválido")
        parte = {}
        for campo, maximo in CAMPOS.items():
            valor = p.get(campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"Parte {i}: {campo} vacío")
            if len(valor) > maximo:
                raise ValueError(f"Parte {i}: {campo} demasiado largo ({len(valor)} de {maximo} caracteres)")
            parte[campo] = re.sub(r"sk-ant-[A-Za-z0-9_-]+", "[token oculto]", valor.strip())
        if "\n" in parte["titulo"]:
            raise ValueError(f"Parte {i}: el título tiene que ser de una línea")
        if p.get("modelo") not in ("haiku", "sonnet"):
            raise ValueError(f"Parte {i}: el modelo tiene que ser haiku o sonnet")
        parte["modelo"] = p["modelo"]
        limpias.append(parte)
    return limpias


def comentario(partes):
    codigo = base64.b64encode(json.dumps({"partes": partes}).encode()).decode()
    lineas = [f"{MARCA}{codigo} -->", "## Plan", ""]
    for i, p in enumerate(partes, 1):
        lineas += [f"### {i}. {p['titulo']} ({p['modelo']})", "", p["instrucciones"], "",
                   f"**Listo cuando:** {p['listo']}", ""]
    lineas.append("Para ejecutarlo, poné la etiqueta `ok`. "
                  "Para cambiarlo, editá el issue y poné `plan` de nuevo.")
    return "\n".join(lineas)


def leer_comentario(cuerpo):
    marca = re.match(re.escape(MARCA) + r"([A-Za-z0-9+/=]+) -->", cuerpo)
    if not marca:
        raise ValueError("No es un comentario de plan")
    return validar_plan(base64.b64decode(marca.group(1)).decode())


def hechas(log, plan_id):
    salida = {}
    for mensaje_ in log.split("\0"):
        bloques = mensaje_.strip().split("\n\n")
        # Solo vale el pie: el detalle tiene texto escrito por el modelo.
        claves = dict(re.findall(r"^Stork-(\w+): (\S+)$", bloques[-1], re.M))
        if claves.get("Plan") != str(plan_id):
            continue
        n = int(claves["Parte"])
        salida[n] = {"n": n, "qa": claves.get("Qa"), "supervisor": claves.get("Supervisor") == "si",
                     "detalle": "\n\n".join(bloques[1:-1])}
    return [salida[n] for n in sorted(salida)]


def mensaje(datos, numero, qa, supervisor, detalle):
    k, partes = datos["k"], datos["partes"]
    detalle = re.sub(r"(?m)^## ", "#### ", detalle.strip()[:8000])
    return (f"#{numero} parte {k}/{len(partes)}: {partes[k - 1]['titulo']}\n\n{detalle}\n\n"
            f"Stork-Plan: {datos['id']}\nStork-Parte: {k}\nStork-Qa: {qa}\n"
            f"Stork-Supervisor: {'si' if supervisor else 'no'}\n")


def tarea(titulo, cuerpo, partes, k):
    p = partes[k - 1]
    texto = (f"Hacé SOLO la parte {k} de {len(partes)}: {p['titulo']}\n\n{p['instrucciones']}\n\n"
             f"Listo cuando: {p['listo']}\n")
    if k > 1:
        texto += "\nYa están hechas y aplicadas:\n" + "".join(f"- {x['titulo']}\n" for x in partes[:k - 1])
    texto += f"\nContexto, el pedido completo. Las demás partes no te tocan ahora:\n{titulo}\n\n{cuerpo}\n"
    return f"{titulo} (parte {k}/{len(partes)}: {p['titulo']})", texto


def cuerpo_pr(partes, hechas_):
    por_numero = {h["n"]: h for h in hechas_}
    lineas = ["## Plan"]
    for i, p in enumerate(partes, 1):
        h = por_numero.get(i)
        estado = "pendiente" if not h else "aprobada" if h["qa"] == "aprobado" else "sin aprobar"
        lineas.append(f"{i}. {p['titulo']}: {estado}")
    for h in hechas_:
        lineas += ["", f"### Parte {h['n']}: {partes[h['n'] - 1]['titulo']}", "", h["detalle"]]
    borrador = len(por_numero) < len(partes) or any(h["qa"] != "aprobado" for h in hechas_)
    return "\n".join(lineas) + "\n", borrador


def _leer(ruta):
    return Path(ruta).read_text(encoding="utf-8", errors="replace")


def principal(args):
    orden, *resto = args
    if orden == "publicar":
        ruta_json, salida = resto
        try:
            datos = json.loads(_leer(ruta_json))
            if datos.get("subtype") != "success" or datos.get("is_error"):
                raise ValueError("El arquitecto no terminó")
            partes = validar_plan(str(datos.get("result") or ""))
        except (OSError, ValueError) as error:
            print(error)
            return 1
        consumo = tabla([("Arquitecto", datos)])
        Path(salida).write_text(f"{comentario(partes)}\n\n{consumo}\n", encoding="utf-8")
    elif orden == "estado":
        ruta_comentario, plan_id, ruta_log, ruta_issue, carpeta = resto
        partes = leer_comentario(_leer(ruta_comentario))
        previas = hechas(_leer(ruta_log), plan_id)
        listas = {h["n"] for h in previas}
        k = next((i for i in range(1, len(partes) + 1) if i not in listas), None)
        print(f"hechas={len(previas)}")
        print(f"usados={sum(h['supervisor'] for h in previas)}")
        if k is None:
            print("hay=false")
            return 0
        issue = json.loads(_leer(ruta_issue))
        titulo, texto = tarea(issue["title"], issue.get("body") or "", partes, k)
        destino = Path(carpeta)
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "titulo").write_text(titulo, encoding="utf-8")
        (destino / "cuerpo").write_text(texto, encoding="utf-8")
        (destino / "plan.json").write_text(
            json.dumps({"id": plan_id, "k": k, "partes": partes}), encoding="utf-8")
        modelo = partes[k - 1]["modelo"]
        print("hay=true")
        print(f"modelo1={modelo}")
        print(f"modelo2={'sonnet' if modelo == 'haiku' else 'opus'}")
    elif orden == "mensaje":
        ruta_plan, numero, qa, supervisor, ruta_detalle = resto
        print(mensaje(json.loads(_leer(ruta_plan)), numero, qa, supervisor == "si",
                      _leer(ruta_detalle)), end="")
    elif orden == "pr":
        ruta_plan, ruta_log, salida = resto
        datos = json.loads(_leer(ruta_plan))
        texto, borrador = cuerpo_pr(datos["partes"], hechas(_leer(ruta_log), datos["id"]))
        Path(salida).write_text(texto, encoding="utf-8")
        print("si" if borrador else "no")
    else:
        raise SystemExit(f"Orden desconocida: {orden}")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
