import json
import re
import shlex
import sys
from pathlib import PurePosixPath


def ruta_publica(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"[A-Za-z0-9_./-]+", valor):
        return False

    ruta = PurePosixPath(valor)
    if ruta.is_absolute() or ".." in ruta.parts:
        return False

    if ruta.as_posix() in {"README.md", ".env.example"}:
        return True

    return (
        len(ruta.parts) >= 2
        and ruta.parts[0] in {"src", "tests", "docs"}
        and ruta.suffix in {".py", ".md"}
        and all(not parte.startswith(".") for parte in ruta.parts)
    )


def comando_permitido(comando):
    if not isinstance(comando, str) or any(c in comando for c in "$`\\\r\n"):
        return False

    lector = shlex.shlex(comando, posix=True, punctuation_chars=True)
    lector.whitespace_split = True
    lector.commenters = ""
    partes = list(lector)

    if not partes or any(re.fullmatch(r"[();<>|&]+", p) for p in partes):
        return False

    programa, *args = partes

    if programa == "cat":
        return len(args) == 1 and ruta_publica(args[0])
    if programa == "ls":
        return all(arg in {"-a", "-l", "-la", "-al"} for arg in args)
    if programa == "pwd":
        return not args
    if programa == "echo":
        return all(".env" not in arg.lower() for arg in args)
    if programa in {"python", "python3"}:
        return args[:2] == ["-m", "unittest"] and all(
            arg in {"discover", "-v", "--verbose"} for arg in args[2:]
        )
    if programa == "git":
        return args in (["status"], ["diff"]) or (
            len(args) == 3
            and args[:2] == ["push", "origin"]
            and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_/-]*", args[2]))
        )

    return False


try:
    evento = json.load(sys.stdin)
    herramienta = evento["herramienta"]
    entrada = evento["entrada"]
    permitido = (
        herramienta == "Read" and ruta_publica(entrada.get("ruta"))
    ) or (
        herramienta == "Bash" and comando_permitido(entrada.get("comando"))
    )
except (AttributeError, KeyError, TypeError, ValueError):
    permitido = False

if not permitido:
    print("Bloqueado: acción fuera de la política del laboratorio.", file=sys.stderr)

sys.exit(0 if permitido else 2)
