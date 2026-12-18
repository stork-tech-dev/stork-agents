"""Revisión profunda: valida lo que dicen los revisores, une los hallazgos, aplica los veredictos del aprobador
y arma el informe. El formato del comentario es un contrato con stork-server (app/panel/revision.py)."""
import base64
import json
import re
import sys
from pathlib import Path

MARCA = "<!-- stork-revision:"
FOCOS = ("logica", "seguridad", "consistencia", "pruebas")
SEVERIDADES = ("grave", "media", "baja")
MAXIMO_POR_REVISOR = 8
TOKENS = re.compile(r"sk-ant-[A-Za-z0-9_-]+|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")
CAMPOS = ("sev", "archivo", "linea", "titulo", "evidencia", "foco")


def _limpio(texto, limite):
    texto = TOKENS.sub("[token]", texto)
    return re.sub(r"[\x00-\x1f\x7f]+", " ", texto).strip()[:limite]


def _objeto(texto):
    """El primer objeto JSON del texto (los modelos a veces lo rodean de un cerco de código)."""
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin < inicio:
        return {}
    try:
        datos = json.loads(texto[inicio:fin + 1])
    except ValueError:
        return {}
    return datos if isinstance(datos, dict) else {}


def _exitoso(datos):
    return isinstance(datos, dict) and datos.get("subtype") == "success" and not datos.get("is_error")


def _entero(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _normalizar(h, foco):
    if not isinstance(h, dict) or h.get("severidad") not in SEVERIDADES:
        return None
    texto = [h.get(k) for k in ("archivo", "titulo", "evidencia")]
    if not all(isinstance(x, str) and x.strip() for x in texto) or not _entero(h.get("linea")) or h["linea"] < 0:
        return None
    return {"sev": h["severidad"], "archivo": _limpio(texto[0], 200), "linea": h["linea"],
            "titulo": _limpio(texto[1], 100), "evidencia": _limpio(texto[2], 400), "foco": foco}


def hallazgos_de(datos, foco):
    """(terminó, hallazgos) de la salida de claude de un revisor."""
    if not _exitoso(datos):
        return False, []
    crudo = _objeto(str(datos.get("result") or "")).get("hallazgos")
    if not isinstance(crudo, list):
        return False, []
    lista, vistos = [], set()
    for h in crudo:
        item = _normalizar(h, foco)
        clave = item and (item["archivo"], item["linea"], item["titulo"])
        if item is None or clave in vistos:
            continue
        vistos.add(clave)
        lista.append(item)
        if len(lista) == MAXIMO_POR_REVISOR:
            break
    return True, lista


def _forma_ok(h):
    return (isinstance(h, dict) and h.get("sev") in SEVERIDADES and _entero(h.get("linea"))
            and all(isinstance(h.get(k), str) for k in ("archivo", "titulo", "evidencia")))


def _leer_json(ruta):
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return datos if isinstance(datos, dict) else {}


def unir(carpeta):
    """(revisores que terminaron, hallazgos numerados) de revisor-*/hallazgos.json."""
    revisores, vistos, unidos = 0, set(), []
    for foco in FOCOS:
        datos = _leer_json(Path(carpeta) / f"revisor-{foco}" / "hallazgos.json")
        if datos.get("ok") is not True:
            continue
        revisores += 1
        for h in datos.get("hallazgos") or []:
            if not _forma_ok(h):
                continue
            clave = (h["archivo"], h["linea"], h["titulo"])
            if clave in vistos:
                continue
            vistos.add(clave)
            unidos.append({**{k: h.get(k) for k in CAMPOS if k != "foco"}, "foco": foco, "id": len(unidos) + 1})
    return revisores, unidos


def lista(hallazgos):
    """Texto de los hallazgos para el aprobador."""
    return "\n\n".join(f"[{h['id']}] {h['sev']} · {h['archivo']}:{h['linea']} · {h['titulo']} (revisor: {h['foco']})\n"
                       f"Evidencia: {h['evidencia']}" for h in hallazgos)


def _veredictos(datos):
    """{id: resultado} o None si el aprobador no respondió bien."""
    if not _exitoso(datos):
        return None
    crudo = _objeto(str(datos.get("result") or "")).get("veredictos")
    if not isinstance(crudo, list):
        return None
    return {v["id"]: v["resultado"] for v in crudo
            if isinstance(v, dict) and _entero(v.get("id")) and v.get("resultado") in ("confirmado", "refutado")}


def armar(sha, revisores, hallazgos, aprobador):
    """Los hallazgos que quedan. Ante la duda (omitido o inválido) el hallazgo queda."""
    if hallazgos:
        veredictos = _veredictos(aprobador)
        aprobador_ok, veredictos = veredictos is not None, veredictos or {}
    else:
        aprobador_ok, veredictos = True, {}
    refutados = {h["id"] for h in hallazgos if veredictos.get(h["id"]) == "refutado"}
    quedan = sorted((h for h in hallazgos if h["id"] not in refutados),
                    key=lambda h: (SEVERIDADES.index(h["sev"]), h["archivo"], h["linea"]))
    return {"v": 1, "sha": sha[:7], "estado": "completa" if revisores == len(FOCOS) and aprobador_ok else "incompleta",
            "revisores": revisores, "refutados": len(refutados), "hallazgos": [{k: h[k] for k in CAMPOS} for h in quedan]}


def _plural(n, uno, varios):
    return f"{n} {uno if n == 1 else varios}"


def resumen(datos):
    """Frase fija con números. Es lo único que viaja a Telegram."""
    cuenta = {s: sum(1 for h in datos["hallazgos"] if h["sev"] == s) for s in SEVERIDADES}
    texto = (f"{_plural(cuenta['grave'], 'grave', 'graves')}, {_plural(cuenta['media'], 'media', 'medias')}, "
             f"{_plural(cuenta['baja'], 'baja', 'bajas')}")
    if datos["estado"] == "completa":
        return f"Revisión: {texto}"
    return f"Revisión incompleta: {texto}" if datos["hallazgos"] else "Revisión incompleta"


def comentario(datos):
    """Comentario del issue. La primera línea es el contrato con stork-server."""
    cod = base64.b64encode(json.dumps(datos, separators=(",", ":"), ensure_ascii=False).encode()).decode()
    lineas = [f"{MARCA}{cod} -->", f"**{resumen(datos)}** (commit `{datos['sha']}`)"]
    for h in datos["hallazgos"]:
        lineas.append(f"- **{h['sev']}** · `{h['archivo']}:{h['linea']}` · {h['titulo']} ({h['foco']})")
        lineas.append(f"  Evidencia: {h['evidencia']}")
    if not datos["hallazgos"]:
        lineas.append("Ningún hallazgo sobrevivió.")
    if datos["refutados"]:
        lineas.append(f"{_plural(datos['refutados'], 'hallazgo refutado', 'hallazgos refutados')} por el aprobador.")
    if datos["estado"] == "incompleta":
        lineas.append(f"Revisión incompleta: terminaron {datos['revisores']} de {len(FOCOS)} revisores o el aprobador no respondió; "
                      "lo que no se pudo filtrar queda a la vista.")
    lineas.append("La revisión es informativa: no cambia el riesgo ni decide nada. Los hallazgos los escribieron agentes.")
    return "\n".join(lineas) + "\n"


def main(argv):
    orden = argv[0]
    if orden == "validar":
        if argv[2] not in FOCOS:
            raise SystemExit(f"Foco desconocido: {argv[2]}")
        ok, hallazgos = hallazgos_de(_leer_json(argv[1]), argv[2])
        Path(argv[3]).write_text(json.dumps({"ok": ok, "foco": argv[2], "hallazgos": hallazgos}, ensure_ascii=False), encoding="utf-8")
        return ""
    if orden == "unir":
        revisores, hallazgos = unir(argv[1])
        Path(argv[2]).write_text(json.dumps({"revisores": revisores, "hallazgos": hallazgos}, ensure_ascii=False), encoding="utf-8")
        return str(len(hallazgos))
    if orden == "lista":
        return lista(_leer_json(argv[1]).get("hallazgos") or [])
    if orden == "informe":
        unidos = _leer_json(argv[1])
        revisores = unidos.get("revisores")
        datos = armar(argv[3], revisores if _entero(revisores) else 0, unidos.get("hallazgos") or [], _leer_json(argv[2]))
        Path(argv[4]).write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
        Path(argv[5]).write_text(comentario(datos), encoding="utf-8")
        return resumen(datos)
    raise SystemExit(f"Orden desconocida: {orden}")


if __name__ == "__main__":
    print(main(sys.argv[1:]), end="")
