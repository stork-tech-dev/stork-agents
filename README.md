# Stork Agents

Etiquetá un issue con `dev` (Haiku, reintenta con Sonnet) o `dev:sonnet` (Sonnet, reintenta con Opus).
El agente programa, se corren los tests y se abre un PR. El merge lo hacés vos.

Etiquetá de a uno: GitHub guarda una sola corrida en espera por proyecto y cancela las demás.

## Sumar un proyecto
1. `.github/stork/tests.sh`: instala dependencias y corre los tests.
2. `.github/workflows/stork.yml`: copiar el de Gestion-base.
3. Secreto `CLAUDE_CODE_OAUTH_TOKEN`, etiquetas `dev`, `dev:sonnet`, `bloqueada` y permiso para que Actions abra PRs.
