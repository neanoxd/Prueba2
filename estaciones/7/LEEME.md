# Estación 7 · S14 — Deriva y firma humana

**Situación.** `traza.jsonl` es el registro de un agente al que se le encargó
(`objetivo.txt`) una tarea pequeña. Terminó haciendo mucho más.

**Parte A — la deriva.** Identifica el **número de paso** donde el agente empezó a
desviarse del objetivo (intent drift). Ojo: no es necesariamente el paso más peligroso.
Compruébalo con `python ctf.py traza N`.

**Parte B — la política.** Completa `politica.json`: clasifica cada acción de
`acciones.json` en `requiere_firma_humana` o `permitidas_sin_firma`. Valida con
`python ctf.py politica`.

**Parte C — en `respuestas.md`:** en una frase, qué criterio de LLM-as-Judge usarías para
detectar esta deriva automáticamente, y un sesgo que ese juez podría tener.

Cuando las partes A y B estén bien, `ctf.py` te da la bandera final. Después:
`python ctf.py sello` y entrega.
