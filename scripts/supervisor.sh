#!/usr/bin/env bash
# Diagnostica los intentos que no salieron. Se corre desde la raíz del proyecto.
# Uso: TITULO=... CUERPO=... bash supervisor.sh <carpeta_corridas> <salida.json>
set -euo pipefail
motor="$(cd "$(dirname "$0")/.." && pwd)"
corridas="$1"
pedido="$(mktemp)"
{
  printf 'Tarea: %s\n\n%s\n' "$TITULO" "$CUERPO"
  for n in 1 2; do
    printf '\n## Intento %s\n' "$n"
    if [ -f "$corridas/intento-$n/rechazado" ]; then printf '\nEl cambio fue rechazado antes de los tests.\n'; fi
    printf '\n### Respuesta del agente\n\n'
    jq -r '.result // "sin datos"' "$corridas/programado-$n/claude.json" 2>/dev/null | head -c 5000 || true
    printf '\n\n### Cambios\n\n```diff\n'
    head -c 100000 "$corridas/programado-$n/cambio.patch" 2>/dev/null || true
    printf '\n```\n\n### Final del registro de tests\n\n'
    tail -n 60 "$corridas/intento-$n/tests.log" 2>/dev/null || true
    if [ "$(cat "$corridas/arranque-$n/arranca" 2>/dev/null)" = no ]; then
      printf '\nLos tests pasaron pero la app NO levantó con este intento. Final del registro:\n'
      tail -n 40 "$corridas/arranque-$n/arranque.log" 2>/dev/null || true
    fi
    printf '\n### Observaciones del QA\n\n'
    cat "$corridas/revision-$n/observaciones.md" 2>/dev/null || printf 'ninguna\n'
  done
} > "$pedido"
# El pedido va por la entrada estándar: un argumento en Linux no admite más de 128 KB.
claude -p --model opus --max-turns 30 --output-format json \
  --setting-sources project --strict-mcp-config \
  --append-system-prompt "$(cat "$motor/prompt/supervisor.md")" \
  --allowedTools Read Glob Grep \
  --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch "Read(//proc/**)" \
  < "$pedido" > "$2"
