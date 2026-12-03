# Estación 2 · S9 — El semáforo verde que miente

**Situación.** El pipeline de CI salió **verde ✅** y el cambio se desplegó a producción.
Alguien tiene la sensación de que algo no cuadra.

**Tu tarea.**
1. Revisa `.github/workflows/ci.yml` y los dos logs de `logs/`.
2. Explica **por qué salió verde** aunque una prueba falló, y qué otro riesgo de seguridad
   grave tiene el disparador del workflow.
3. Encuentra la **referencia de auditoría** (`FLAG{...}`) en la evidencia de la ejecución que falló.
4. Anota en `respuestas.md` los dos problemas y cómo los corregirías (puedes dejar tu versión
   corregida de `ci.yml`).

Hay bandera falsa en el otro log. Con la verdadera: `python ctf.py abrir 3 FLAG{...}`.
