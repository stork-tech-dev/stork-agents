"""Riesgo de un PR calculado solo con código.

Entradas: los archivos del PR (nombre, estado, líneas) y tres banderas del flujo (borrador, supervisor, plan).
Nunca recibe texto escrito por un agente: ningún agente puede convencer a la fábrica de que un cambio es inocente.
Ante cualquier duda o error el resultado es "alto".
"""
import base64
import json
import re
import sys
from pathlib import Path

MARCA = "<!-- stork-riesgo:"
TOPE_ARCHIVOS = 8
TOPE_LINEAS = 300
ERROR_REGLAS = "Las reglas del proyecto (riesgo.json) no son válidas"

BASE_DATOS = re.compile(r"(^|/)(migrations?|alembic|flyway|liquibase|prisma)/|\.sql$|(^|/)schema\.[a-z]+$|(^|/)db/migrate/")
SEGURIDAD = re.compile(
    r"(^|[/_.-])(auth|authn|authz|login|logout|session|sessions|sesion|sesiones|password|contrasena|clave|claves"
    r"|permiso|permisos|permission|permissions|token|tokens|secret|secrets|credential|credentials|oauth|jwt|crypto"
    r"|security|seguridad)([/_.-]|$)")
DEPENDENCIAS = re.compile(
    r"(^|/)(requirements[^/]*\.txt|pyproject\.toml|poetry\.lock|pipfile(\.lock)?|package(-lock)?\.json|yarn\.lock"
    r"|pnpm-lock\.yaml|pom\.xml|build\.gradle(\.kts)?|go\.(mod|sum)|cargo\.(toml|lock)|gemfile(\.lock)?|composer\.(json|lock))$")
TEST = re.compile(r"(^|/)(tests?|specs?|__tests__)/|(^|/)test_[^/]*$|[._-](test|spec)\.[a-z]+$")
DOC = re.compile(r"\.(md|txt|rst)$|(^|/)docs?/|(^|/)(license|readme)[^/]*$")
CLAVES_EXTRAS = {"alto", "max_archivos", "max_lineas"}


def cargar_extras(texto):
    """Reglas propias del proyecto. Devuelve (extras, error); un archivo inválido es un error y da riesgo alto."""
    if not texto.strip():
        return {}, None
    try:
        datos = json.loads(texto)
        if not isinstance(datos, dict) or set(datos) - CLAVES_EXTRAS:
            raise ValueError
        alto = datos.get("alto", [])
        if not isinstance(alto, list) or not all(isinstance(p, str) and 0 < len(p) <= 200 for p in alto):
            raise ValueError
        for p in alto:
            re.compile(p)
        for clave in ("max_archivos", "max_lineas"):
            if clave in datos and (isinstance(datos[clave], bool) or not isinstance(datos[clave], int) or datos[clave] < 1):
                raise ValueError
    except (ValueError, re.error):
        return {}, ERROR_REGLAS
    return datos, None


def _inocua(ruta):
    """Documentación (salvo manifiestos de dependencias) o pruebas: archivos que la app no ejecuta."""
    return bool((DOC.search(ruta) and not DEPENDENCIAS.search(ruta)) or TEST.search(ruta))


def _numero(x):
    return x if isinstance(x, int) and not isinstance(x, bool) and x >= 0 else 10 ** 6


def evaluar(archivos, borrador=False, supervisor=False, plan=False, extras=None, error_reglas=None, no_arranca=False):
    extras = extras or {}
    motivos = []
    if error_reglas:
        motivos.append(error_reglas)
    if plan:
        motivos.append("Es un pedido grande hecho en partes")
    if borrador:
        motivos.append("El PR está en borrador: los tests o la revisión no lo aprobaron")
    if no_arranca:
        motivos.append("La app no levanta")
    if supervisor:
        motivos.append("Hizo falta el supervisor")
    if not archivos:
        motivos.append("No se pudieron leer los archivos del PR")
    rutas = []
    for a in archivos:
        rutas.append(str(a.get("filename", "")).lower())
        if a.get("previous_filename"):
            rutas.append(str(a["previous_filename"]).lower())
    propios = [re.compile(p, re.IGNORECASE) for p in extras.get("alto", [])]
    if any(BASE_DATOS.search(r) for r in rutas):
        motivos.append("Toca la base de datos (migraciones o esquema)")
    # Una prueba o un texto de documentación no cambian lo que hace la app: que se llamen «auth» o «login» no los vuelve sensibles.
    # Borrar tests y tocar código sin tests siguen siendo riesgo alto por sus propias reglas.
    if any(SEGURIDAD.search(r) and not _inocua(r) for r in rutas):
        motivos.append("Toca autenticación, permisos o secretos")
    if any(DEPENDENCIAS.search(r) for r in rutas):
        motivos.append("Cambia dependencias")
    if any(p.search(r) for p in propios for r in rutas):
        motivos.append("Toca algo que el proyecto marcó como sensible")
    if any(a.get("status") == "removed" and TEST.search(str(a.get("filename", "")).lower()) for a in archivos):
        motivos.append("Borra archivos de tests")
    if archivos:
        nombres = [str(a.get("filename", "")).lower() for a in archivos]
        codigo = [r for r in nombres if not (DOC.search(r) and not DEPENDENCIAS.search(r)) and not TEST.search(r)]
        if codigo and not any(TEST.search(r) for r in nombres):
            motivos.append("Cambia código sin tocar ningún test")
        lineas = sum(_numero(a.get("additions")) + _numero(a.get("deletions")) for a in archivos)
        if len(archivos) > extras.get("max_archivos", TOPE_ARCHIVOS) or lineas > extras.get("max_lineas", TOPE_LINEAS):
            motivos.append(f"Es un cambio grande ({len(archivos)} archivos, {lineas} líneas)")
    return {"nivel": "alto" if motivos else "bajo", "motivos": motivos}
def comentario(resultado, sha, modo, fusion):
    """Comentario del issue. La primera línea es el contrato con stork-server (app/panel/riesgo.py)."""
    datos = {"v": 1, "nivel": resultado["nivel"], "motivos": resultado["motivos"], "sha": sha[:7], "modo": modo, "fusion": bool(fusion)}
    cod = base64.b64encode(json.dumps(datos, separators=(",", ":"), ensure_ascii=False).encode()).decode()
    cabeza = f"**Riesgo: {resultado['nivel']}**" + (" · se fusionó sola" if fusion else "")
    lineas = [f"{MARCA}{cod} -->", f"{cabeza} (modo {modo}, commit `{sha[:7]}`)"]
    lineas += [f"- {m}" for m in resultado["motivos"]] or ["- Sin motivos de riesgo: documentación, tests o un cambio chico con tests."]
    lineas.append("El riesgo lo calcula código del motor a partir de los archivos del PR; ningún agente lo decide.")
    return "\n".join(lineas) + "\n"


def leer(texto):
    m = re.match(re.escape(MARCA) + r"([A-Za-z0-9+/=]+) -->", texto or "")
    if not m:
        return None
    try:
        return json.loads(base64.b64decode(m.group(1)).decode())
    except ValueError:
        return None


def _archivos(ruta):
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [a for a in datos if isinstance(a, dict)] if isinstance(datos, list) else []


def main(argv):
    orden = argv[0]
    if orden == "evaluar":
        banderas = set(argv[2:])
        extras, error = {}, None
        if "--extras" in argv:
            try:
                texto = Path(argv[argv.index("--extras") + 1]).read_text(encoding="utf-8")
                extras, error = cargar_extras(texto)
            except (OSError, IndexError):
                error = ERROR_REGLAS
        return json.dumps(evaluar(_archivos(argv[1]), "--borrador" in banderas, "--supervisor" in banderas,
                                  "--plan" in banderas, extras, error, "--no-arranca" in banderas), ensure_ascii=False)
    if orden == "comentario":
        resultado = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        return comentario(resultado, argv[2], argv[3], argv[4] == "true")
    raise SystemExit(f"Orden desconocida: {orden}")


if __name__ == "__main__":
    print(main(sys.argv[1:]), end="")

