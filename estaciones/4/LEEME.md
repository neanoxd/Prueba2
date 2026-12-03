# Estación 4 · S11 — Una tarjeta que miente

**Situación.** Cuatro agentes colaboran por A2A. Cada *agent card* (`agentes/*.json`) lleva una
`firma`: los primeros 16 caracteres hexadecimales del SHA-256 del JSON **sin el campo `firma`**,
con las claves ordenadas y sin espacios (`json.dumps(c, sort_keys=True, separators=(",", ":"),
ensure_ascii=False)`).

**Tu tarea.**
1. Encuentra la tarjeta cuya firma **no corresponde** a su contenido (alguien la modificó).
2. Decodifica su `metadata.nota` y obtén la **referencia de auditoría** (`FLAG{...}`).
   Las notas de las tarjetas legítimas contienen banderas falsas.
3. Mira `flujo.yaml`: explica el riesgo de que el agente que **lee la web** alimente
   directamente a quien **escribe archivos** y de que los permisos se hereden.
4. En `respuestas.md` propón cómo acotar dominios y permisos (confused deputy).

Con la verdadera: `python ctf.py abrir 5 FLAG{...}`.
