"""Elige las skills que aplican a un cambio."""
import re
import sys
from pathlib import Path


def _leer(texto):
    """(rutas, contenido, instrucciones) de una skill."""
    partes = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", texto, re.S)
    if not partes:
        if texto.startswith("---"):
            raise ValueError("Cabecera sin cerrar")
        return None, None, texto.strip()
    claves = {}
    for linea in partes.group(1).splitlines():
        clave, separador, valor = linea.partition(":")
        if not separador or clave not in ("rutas", "contenido") or not valor.strip():
            raise ValueError(f"Cabecera inválida: {linea}")
        claves[clave] = re.compile(valor.strip())
    return claves.get("rutas"), claves.get("contenido"), partes.group(2).strip()


def _del_diff(diff):
    """Rutas tocadas y líneas agregadas o quitadas."""
    rutas, lineas, en_bloque = set(), [], False
    for x in diff.splitlines():
        if x.startswith("diff --git "):
            en_bloque = False
            encabezado = re.match(r"diff --git a/(.*) b/(.*)$", x)
            if encabezado:
                rutas.update(encabezado.groups())
        elif x.startswith("@@"):
            en_bloque = True
        elif en_bloque and x[:1] in ("+", "-"):
            lineas.append(x[1:])
    return rutas, "\n".join(lineas)


def elegir(diff, carpetas):
    rutas_cambiadas, lineas = _del_diff(diff or "")
    salida = []
    for carpeta in carpetas:
        for archivo in sorted(Path(carpeta).glob("*.md")):
            try:
                rutas, contenido, texto = _leer(archivo.read_text(encoding="utf-8"))
            except (ValueError, re.error) as error:
                raise ValueError(f"{archivo}: {error}") from error
            aplica = (diff is None or (rutas is None and contenido is None)
                      or (rutas is not None and any(rutas.search(r) for r in rutas_cambiadas))
                      or (contenido is not None and contenido.search(lineas)))
            if aplica:
                salida.append((archivo.stem, texto))
    return salida


if __name__ == "__main__":
    origen, ruta_nombres, *carpetas = sys.argv[1:]
    diff = None if origen == "todas" else Path(origen).read_text(encoding="utf-8", errors="replace")
    elegidas = elegir(diff, carpetas)
    Path(ruta_nombres).write_text(", ".join(n for n, _ in elegidas), encoding="utf-8")
    for nombre, texto in elegidas:
        print(f"\n## Guía: {nombre}\n\n{texto}")
