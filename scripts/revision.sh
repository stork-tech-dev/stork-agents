#!/usr/bin/env bash
# Corre un revisor (o el aprobador) de solo lectura sobre el repo actual.
# Uso: bash revision.sh <prompt.md> <modelo> <pedido.md> <salida.json>
set -euo pipefail
# El pedido va por la entrada estándar: un argumento en Linux no admite más de 128 KB.
claude -p --model "$2" --max-turns 25 --output-format json \
  --setting-sources project --strict-mcp-config \
  --append-system-prompt "$(cat "$1")" \
  --allowedTools Read Glob Grep \
  --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch "Read(//proc/**)" \
  < "$3" > "$4"
