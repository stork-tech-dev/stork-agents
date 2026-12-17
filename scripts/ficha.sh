#!/usr/bin/env bash
# Pide la ficha de un encargo. Se corre desde la raíz del proyecto.
# Uso: TITULO=... CUERPO=... [RESPUESTAS=archivo] bash ficha.sh <salida.json>
set -euo pipefail
motor="$(cd "$(dirname "$0")/.." && pwd)"
{
  printf 'Pedido: %s\n\n%s\n' "$TITULO" "$CUERPO"
  if [ -n "${RESPUESTAS:-}" ] && [ -s "$RESPUESTAS" ]; then
    printf '\nRespuestas del dueño a las dudas anteriores:\n'
    cat "$RESPUESTAS"
  fi
} | claude -p --model sonnet --max-turns 30 --output-format json \
  --setting-sources project --strict-mcp-config \
  --append-system-prompt "$(cat "$motor/prompt/ficha.md")" \
  --allowedTools Read Glob Grep \
  --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch "Read(//proc/**)" \
  > "$1"
