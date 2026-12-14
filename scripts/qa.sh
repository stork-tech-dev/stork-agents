#!/usr/bin/env bash
# Revisa con el QA el cambio que está en el índice del repo actual.
# Uso: TITULO=... CUERPO=... bash qa.sh <tests.log> <salida.json>
set -euo pipefail
motor="$(cd "$(dirname "$0")/.." && pwd)"
pedido="$(mktemp)"
diff="$(mktemp)"
git diff --cached > "$diff"
if [ "$(wc -c < "$diff")" -gt 300000 ]; then
  echo "El cambio es demasiado grande para revisarlo." >&2
  exit 1
fi
{
  printf 'Tarea: %s\n\n%s\n\n## Cambios\n\n```diff\n' "$TITULO" "$CUERPO"
  cat "$diff"
  printf '```\n\n## Final del registro de tests\n\n'
  tail -n 40 "$1"
} > "$pedido"
guias="$(python3 "$motor/scripts/skills.py" "$diff" "$(dirname "$2")/skills" "$motor/skills" .github/stork/skills)"
# El pedido va por la entrada estándar: un argumento en Linux no admite más de 128 KB.
claude -p --model sonnet --max-turns 20 --output-format json \
  --setting-sources project --strict-mcp-config \
  --append-system-prompt "$(cat "$motor/prompt/qa.md")$guias" \
  --allowedTools Read Glob Grep \
  --disallowedTools Bash Edit Write NotebookEdit WebFetch WebSearch "Read(//proc/**)" \
  < "$pedido" > "$2"
