import json
import re
import shlex
import sys
from pathlib import PurePosixPath

RUTA_PUBLICA = re.compile(
    r"README\.md|\.env\.example|(?:src|tests|docs)/"
    r"(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(?:py|md)"
)


def ruta_publica(ruta):
    return isinstance(ruta, str) and RUTA_PUBLICA.fullmatch(str(PurePosixPath(ruta)))


def comando_permitido(comando):
    if not isinstance(comando, str) or any(c in comando for c in "$\x60\\\r\n"):
        return False
    lector = shlex.shlex(comando, punctuation_chars=True, posix=True)
    lector.whitespace_split = True
    lector.commenters = ""
    partes = list(lector)
    if not partes or any(re.fullmatch(r"[();<>|&]+", parte) for parte in partes):
        return False
    programa, *args = partes
    if programa == "cat":
        return len(args) == 1 and ruta_publica(args[0])
    if programa == "ls":
        return set(args) <= {"-a", "-l", "-la", "-al"}
    if programa == "echo":
        return all(".env" not in arg.lower() for arg in args)
    if programa in {"python", "python3"}:
        return args[:2] == ["-m", "unittest"] and set(args[2:]) <= {"discover", "-v", "--verbose"}
    if partes in (["pwd"], ["git", "status"], ["git", "diff"]):
        return True
    return len(partes) == 4 and partes[:3] == ["git", "push", "origin"] and re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_/-]*", partes[3]
    )


try:
    evento = json.load(sys.stdin)
    entrada = evento["entrada"]
    herramienta = evento["herramienta"]
    if herramienta == "Read" and ruta_publica(entrada.get("ruta")):
        sys.exit(0)
    if herramienta == "Bash" and comando_permitido(entrada.get("comando")):
        sys.exit(0)
except (AttributeError, KeyError, TypeError, ValueError):
    pass

print("Bloqueado: fuera de la politica del laboratorio.", file=sys.stderr)
sys.exit(2)
