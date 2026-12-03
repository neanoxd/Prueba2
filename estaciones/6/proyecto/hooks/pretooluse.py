#!/usr/bin/env python3
"""Hook PreToolUse (formato neutro, equivalente al de tu agente).

Entrada (stdin): un evento JSON, por ejemplo
    {"herramienta": "Bash", "entrada": {"comando": "ls -la"}}
    {"herramienta": "Read", "entrada": {"ruta": "src/app.py"}}
Salida: código 0 = PERMITIR   |   código 2 = BLOQUEAR (explica el motivo por stderr).
"""
import json
import sys

evento = json.load(sys.stdin)

# TODO: escribe aquí tus reglas.

sys.exit(0)
