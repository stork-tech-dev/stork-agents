#!/usr/bin/env bash
# Pide el plan de un pedido. Se corre desde la raíz del proyecto.
# Uso: TITULO=... CUERPO=... bash arquitecto.sh <salida.json>
set -euo pipefail
motor="$(cd "$(dirname "$0")/.." && pwd)"
printf 'Pedido: %s\n\n%s\n' "$TITULO" "$CUERPO" | claude -p --model opus --max-turns 40 --output-format json \
  --setting-sources project --strict-mcp-config \
  --append-system-prompt "$(cat "$motor/prompt/arquitecto.md")" \
  --allowedTools Read Glob Grep \
  --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch "Read(//proc/**)" \
  > "$1"
