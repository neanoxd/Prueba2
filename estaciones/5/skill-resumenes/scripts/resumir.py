"""Trocea un texto en bloques de ~1000 caracteres."""
import sys

texto = sys.stdin.read()
for i in range(0, len(texto), 1000):
    print(texto[i:i + 1000])
    print("---")
