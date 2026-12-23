"""Tareas perdidas de la cola: corridas canceladas porque otra llegó al mismo grupo antes de que empezaran."""
import json
import re
import sys


def candidatas(corridas):
    """(id_corrida, numero_issue) de cada corrida cancelada sin una posterior del mismo issue que haya seguido adelante.
    «Seguir adelante» es cualquier conclusión que no sea cancelled ni skipped (una skipped sale de cualquier otra etiqueta)."""
    por_issue = {}
    for c in corridas:
        m = re.match(r"#(\d+)\b", c.get("displayTitle") or "")
        if m:
            por_issue.setdefault(int(m.group(1)), []).append(c)
    salida = []
    for numero, lista in por_issue.items():
        for c in lista:
            if c.get("conclusion") != "cancelled":
                continue
            if any(o.get("conclusion") not in ("cancelled", "skipped") and o["createdAt"] > c["createdAt"] for o in lista):
                continue
            salida.append((c["databaseId"], numero))
    return sorted(salida)


def comentario(id_corrida):
    return (f"<!-- stork-perdida:{id_corrida} -->\n"
            "Esta tarea se perdió de la cola: llegó otra antes de que empezara su corrida y GitHub canceló esta. "
            "Reintentala con el botón del aviso o sacándole y poniéndole de nuevo la etiqueta.")


if __name__ == "__main__":
    if sys.argv[1] == "candidatas":
        with open(sys.argv[2], encoding="utf-8") as f:
            for id_corrida, numero in candidatas(json.load(f)):
                print(id_corrida, numero)
    else:
        print(comentario(sys.argv[2]))
