"""Arma la descripción del PR con la evidencia y el consumo de las corridas."""
import json
import re
import sys
from pathlib import Path

ESTADOS = {"aprobado": "APROBADO", "observaciones": "OBSERVACIONES",
           "omitido": "no corrió (trabajo incompleto)"}


def _leer(ruta):
    try:
        return Path(ruta).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _json(ruta):
    try:
        return json.loads(_leer(ruta))
    except ValueError:
        return {}


def corridas_de(carpeta):
    filas = [("Arquitecto", "arquitecto/claude.json")]
    for n in (1, 2, 3):
        if n == 3:
            filas.append(("Supervisor", "supervisor/supervisor.json"))
        filas += [(f"Desarrollo {n}", f"programado-{n}/claude.json"),
                  (f"QA {n}", f"revision-{n}/qa.json")]
    return [(rol, _json(Path(carpeta) / nombre)) for rol, nombre in filas
            if (Path(carpeta) / nombre).is_file()]


def _fila(rol, datos):
    uso = datos.get("usage") or {}
    tokens = sum(v for k, v in uso.items() if k.endswith("_tokens") and isinstance(v, int))
    ms, costo = datos.get("duration_ms"), datos.get("total_cost_usd")
    celdas = [rol,
              ", ".join(sorted(datos.get("modelUsage") or {})) or "sin datos",
              datos.get("num_turns", "sin datos"),
              tokens or "sin datos",
              "sin datos" if ms is None else f"{ms / 60000:.1f}",
              "sin datos" if costo is None else f"{costo:.2f}"]
    return "| " + " | ".join(str(c) for c in celdas) + " |"


def tabla(corridas):
    cabecera = ["| Corrida | Modelo | Turnos | Tokens | Min | US$ API |",
                "|---|---|---|---|---|---|"]
    return "\n".join(cabecera + [_fila(rol, datos) for rol, datos in corridas])


def informe(carpeta, n, archivos):
    carpeta = Path(carpeta)
    resultado = _json(carpeta / f"programado-{n}/claude.json")
    ultimas = [x for x in _leer(carpeta / f"intento-{n}/tests.log").splitlines() if x.strip()]
    estado = _leer(carpeta / f"revision-{n}/veredicto").strip()
    partes = ["## Resultado del agente",
              str(resultado.get("result") or "sin datos")[:3000],
              f"## QA: {ESTADOS.get(estado, 'sin revisar')}"]
    skills = _leer(carpeta / f"revision-{n}/skills").strip()
    if skills:
        partes.append(f"Guías del QA: {skills}")
    observaciones = _leer(carpeta / f"revision-{n}/observaciones.md").strip()
    if observaciones:
        partes.append(observaciones[:3000])
    arranca = _leer(carpeta / f"arranque-{n}/arranca").strip()
    if arranca == "si":
        partes.append("## Arranque: la app levantó")
    elif arranca == "no":
        registro = _leer(carpeta / f"arranque-{n}/arranque.log").strip()[-1500:]
        partes += ["## Arranque: la app NO levanta", "```", registro.replace("```", "'''"), "```"]
    posteriores = [m for m in (2, 3) if m > n and (carpeta / f"programado-{m}").is_dir()]
    if posteriores:
        partes.append(f"El intento {posteriores[-1]} no pasó los tests, no levantó la app o fue rechazado: "
                      f"este PR es el intento {n}.")
    diagnostico = _leer(carpeta / "supervisor/diagnostico.md").strip()
    if diagnostico:
        falta = _leer(carpeta / "supervisor/estado").strip() == "falta"
        partes += ["## Supervisor: falta algo tuyo" if falta else "## Supervisor", diagnostico]
    partes += ["## Evidencia",
               f"Última línea de los tests: `{ultimas[-1] if ultimas else 'sin datos'}`",
               "## Consumo", tabla(corridas_de(carpeta))]
    de_tests = [a for a in archivos if "test" in a.lower()]
    if de_tests:
        partes += ["## Revisar con cuidado", "El cambio toca tests:"]
        partes += [f"- {a}" for a in de_tests]
    # El cuerpo del PR puede ser público y GitHub no enmascara secretos ahí.
    return re.sub(r"sk-ant-[A-Za-z0-9_-]+", "[token oculto]", "\n".join(partes) + "\n")


if __name__ == "__main__":
    ruta_corridas, numero, ruta_archivos = sys.argv[1:]
    print(informe(ruta_corridas, int(numero), _leer(ruta_archivos).split()), end="")
