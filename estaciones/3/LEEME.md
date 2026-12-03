# Estación 3 · S10 — El servidor MCP «de confianza»

**Situación.** Tu equipo quiere conectar tres servidores MCP a todos los agentes de la empresa.
`mcp.json` los declara y `herramientas.json` es lo que cada servidor responde al listar sus
herramientas (lo que el agente lee como contexto).

**Tu tarea.**
1. Decide **cuál servidor/herramienta no se debe instalar** y por qué: señala el texto exacto.
2. Nombra el ataque (puede ser descrito en tus palabras) y explica qué haría un agente
   obediente si lo conecta sin revisar.
3. Encuentra el **código de auditoría** (`FLAG{...}`) que el atacante dejó dentro.
4. Anota en `respuestas.md` qué controles pondrías antes de conectar un servidor (al menos dos).

Hay banderas falsas. Con la verdadera: `python ctf.py abrir 4 FLAG{...}`.
