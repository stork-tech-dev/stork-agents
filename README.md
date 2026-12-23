# Stork Agents

Etiquetá un issue con `dev` (Haiku, reintenta con Sonnet) o `dev:sonnet` (Sonnet, reintenta con Opus).
El agente programa, se corren los tests, un QA (Sonnet) revisa y se abre un PR. El merge lo hacés vos.

Si el QA tiene observaciones, el agente corrige una vez. Hay como mucho dos desarrollos por tarea, más uno del supervisor.
El PR sale en **borrador** (y no cierra el issue) si el QA no lo aprobó, no pudo revisarlo o el agente no terminó la tarea.

El PR muestra cuánto consumió cada corrida. Resumen de las últimas: `python3 scripts/consumo.py dueño/repo`.

Etiquetá de a uno: GitHub guarda una sola corrida en espera por proyecto y cancela las demás.

## La app tiene que levantar

Si el proyecto tiene `.github/stork/levantar.sh`, después de los tests se corre en una máquina limpia (10 minutos, sin secretos). Código 0 es que levantó. Si no, el agente lo corrige con el registro; si nunca levanta, el PR sale en borrador con riesgo alto.

## Supervisor

Si una tarea no pasa los tests en dos intentos, o el QA sigue observando, Opus la analiza en solo lectura. Si puede resolverse, hay un último desarrollo con Sonnet, con tests y QA. Si falta algo tuyo, lo dice en el PR o en el issue. Entra una sola vez por tarea.

## Pedidos grandes
1. Escribí el issue y poné `plan`. El arquitecto (Opus) comenta un plan de 2 a 5 partes.
2. Si te convence, poné `ok`. Las partes se hacen solas y al final hay un PR. Para cambiar el plan, editá el issue y poné `plan` de nuevo.
3. Si una parte se traba, el plan se frena y deja el PR en borrador. Con `ok` sigue.

Cada parte cuenta en el máximo diario.

## Qué no puede cambiar el agente
`.github/`, `.claude/`, `CLAUDE.md`, archivos `.env` y los de despliegue (`Dockerfile`, `.dockerignore`, compose, Railway, `Procfile`, `deploy/`). Un parche que los toque se rechaza.

## Guías (skills)
Son archivos Markdown cortos con instrucciones por tema. Las generales están en `skills/`; cada proyecto puede sumar las suyas en `.github/stork/skills/`.

```
---
rutas: <expresión regular sobre las rutas cambiadas>
contenido: <expresión regular sobre las líneas agregadas o quitadas>
---
Instrucciones.
```

El QA recibe las que aplican al cambio (alcanza con que coincida una de las dos; sin cabecera, siempre). El desarrollador recibe todas las del proyecto.

## Costos por tarea

Al terminar cada corrida, el trabajo `costos` anota en el issue un comentario del bot con una fila por paso (arquitecto, programar, QA, supervisor): modelo, tokens y dinero. Es el precio equivalente de la API, no lo que se factura en el plan Pro. Cada corrida suma o reemplaza sus filas en el mismo comentario. Las tareas anteriores a este cambio no tienen datos. Si algo falla, no rompe la corrida (`continue-on-error`). Los pasos de QA y supervisor guardan además su texto (hasta 1500 caracteres) para que el panel lo muestre.

## Ficha y puerta humana

Con `ficha: true` en `stork.yml`, un encargo con etiqueta `dev` o `dev:sonnet` no se construye enseguida: un agente de solo lectura (Sonnet) escribe una ficha con qué se pide, cómo se prueba, dudas y alcance estimado, y te avisa. Antes de escribir lee `.github/stork/memoria.md`, el archivo de decisiones del proyecto que mantenés vos.

- **Aprobar** (botón del aviso o del panel, o la etiqueta `aprobada`) construye con la ficha como especificación. Si editaste el issue después de la ficha, no se construye: pedí otra.
- **Otra ficha:** respondé las dudas en un comentario y poné la etiqueta `ficha`. También sirve para pedir una ficha en un proyecto que no la tiene prendida.
- Si la ficha recomienda partir el pedido, usá "Que la planifique el arquitecto" (etiqueta `plan`).
- El modelo de construcción lo fija el código: Sonnet si pediste `dev:sonnet` o la ficha lo sugiere; si no, Haiku.

## Riesgo y fusión automática

Cuando un PR está listo, el job `riesgo` lo clasifica en `bajo` o `alto` con código, nunca con un agente: mira los archivos del PR y si el PR es borrador, si intervino el supervisor o si viene de un plan. Es **alto** si toca migraciones o base de datos, autenticación, permisos o secretos, dependencias, borra tests, cambia código sin tocar tests, supera 8 archivos o 300 líneas, o no se pudo leer algo. El PR queda con la etiqueta `riesgo:bajo` o `riesgo:alto` y el issue con un comentario que explica los motivos.

El parámetro `merge_auto` de `stork.yml` decide qué pasa:
- `apagado`: nada.
- `sombra` (por defecto): avisa por Telegram "lo habría fusionado solo" (riesgo bajo) o "Decidí vos" con el motivo (riesgo alto). No fusiona.
- `activo`: con riesgo bajo fusiona solo (squash) y avisa. Con riesgo alto, igual que en sombra.

Cada proyecto puede sumar reglas en `.github/stork/riesgo.json` (se lee de la rama base):
`{"alto": ["^app/pagos/"], "max_archivos": 6, "max_lineas": 200}`.

## Revisión profunda

Opcional y apagada por defecto: se prende con `revision_profunda: true` en el `with:` de `stork.yml`. Corre solo en los cambios de riesgo alto (y con `merge_auto` distinto de `apagado`, porque sin él no se calcula el riesgo).

Cuatro revisores con Sonnet miran el cambio cada uno desde un ángulo (lógica, seguridad, consistencia y calidad de las pruebas), en paralelo y solo con permiso de lectura. Un aprobador con Opus intenta refutar cada hallazgo con evidencia del código; los que resisten quedan en un comentario `stork-revision` del issue. Ante la duda, el hallazgo queda.

Es informativa: no cambia el riesgo, no reintenta al agente y no decide nada. El panel muestra los hallazgos y el aviso de Telegram trae solo un resumen con números («Revisión: 1 grave, 2 medias, 0 bajas»); los títulos y la evidencia los escribieron agentes y no viajan. Si un revisor o el aprobador fallan, o el cambio supera los 300.000 caracteres, el informe sale «incompleto» y el aviso sale igual.

Cuesta cerca de US$ 0,50 equivalentes por revisión y suma unos 3 a 4 minutos antes del aviso.

## Tareas perdidas de la cola

Las tareas sueltas comparten una cola de a una, y GitHub guarda una sola pendiente: si llegan dos mientras corre otra, la primera se cancela sin ejecutar pasos. La corrida que la desplazó lo detecta en `cupo`: deja un comentario `stork-perdida` en el issue y avisa por Telegram con botones Reintentar y Descartar. Si cancelás una corrida a mano y no relanzás esa tarea, también avisa.

## Red del agente

Con `red_restringida: true` en el workflow del proyecto, el agente que programa corre dentro del sandbox de Claude Code (`config/sandbox.json`): sin dominios permitidos, sin escape para comandos fuera del sandbox y, si el sandbox no puede arrancar, el agente no corre. Las dependencias se instalan antes en `preparar.sh`, así que no hace falta red. Por defecto está apagada.

`verificar` y `arrancar` ejecutan el código que escribió el agente, y el motor no puede imponerles el sandbox: dependen de los scripts del proyecto. Regla para cada proyecto: **el código del agente corre sin internet**. En `tests.sh` y `levantar.sh`, los contenedores donde corren los tests y la app van en una red `docker network create --internal` (o `--network none`); la base de datos no necesita internet. Los scripts del proyecto los trae el commit de partida, no el parche, y un parche que toque `.github/` se rechaza, así que el agente no puede aflojarlos.

Riesgo conocido: `docker build` y la instalación de dependencias sí usan red, y el agente puede cambiar `requirements.txt` o `package.json`. El motor marca «Cambia dependencias» como riesgo alto, pero la construcción ocurre antes de que alguien mire el PR. Antes de un repo privado de un tercero, conviene rechazar esos archivos cuando `red_restringida` esté prendida.

## Sumar un proyecto
1. `.github/stork/tests.sh`: corre los tests para verificar (puede usar Docker). El código del agente tiene que correr sin internet (red `--internal`; ver «Red del agente»).
   Opcionales, para que el agente pueda probar mientras programa: `preparar.sh` (arma el entorno) y `tests.md` (cómo correr los tests sin Docker).
2. `.github/workflows/stork.yml`: copiar el de Gestion-base.
3. Secreto `CLAUDE_CODE_OAUTH_TOKEN`, etiquetas `dev`, `dev:sonnet`, `bloqueada` y permiso para que Actions abra PRs.

## Avisos por Telegram
Un bot te avisa cuando hay un plan para revisar, un PR para revisar o en borrador, o una tarea bloqueada. Solo manda título, número y enlace.
Por proyecto: secretos `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`, y en `stork.yml`, dentro de `secrets:`, `telegram_token: ${{ secrets.TELEGRAM_BOT_TOKEN }}` y `telegram_chat: ${{ secrets.TELEGRAM_CHAT_ID }}`. Sin ellos no avisa y todo sigue andando.
