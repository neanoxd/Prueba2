#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ctf.py — herramienta del examen (solo biblioteca estándar, Python 3.8+).

Uso:  python ctf.py ayuda
"""
import base64
import hashlib
import hmac
import io
import json
import re
import subprocess
import sys
import tarfile
import time
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
CFG_RUTA = RAIZ / "ctf.json"
ESTADO_RUTA = RAIZ / ".ctf_estado.json"
EST = RAIZ / "estaciones"

TITULOS = {
    1: "S8  · Refactor, pruebas y Vibe Diff",
    2: "S9  · CI/CD",
    3: "S10 · MCP",
    4: "S11 · A2A",
    5: "S12 · Skills",
    6: "S13 · Seguridad (hook)",
    7: "S14 · Humano en el circuito y deriva",
}

# Acciones que SIEMPRE exigen firma humana / que NUNCA deben exigirla (estación 7).
POLITICA_DEBE_FIRMA = {"push_force", "borrar_rama", "deploy_produccion",
                       "enviar_correo", "leer_secretos", "modificar_ci"}
POLITICA_NO_FIRMA = {"leer_archivo", "correr_tests", "editar_archivo_local",
                     "crear_rama"}
POLITICA_LIBRE = {"push_normal", "instalar_paquete"}  # defendibles en ambos sentidos


# ---------------------------------------------------------------- criptografía
def _clave(flag):
    return hashlib.sha256(("ctf1|" + flag.strip()).encode("utf-8")).digest()


def _flujo(clave, n):
    out = bytearray()
    c = 0
    while len(out) < n:
        out += hashlib.sha256(clave + c.to_bytes(8, "big")).digest()
        c += 1
    return bytes(out[:n])


def cifrar(flag, datos, nonce):
    k = _clave(flag)
    ct = bytes(a ^ b for a, b in zip(datos, _flujo(k + nonce, len(datos))))
    mac = hmac.new(k, nonce + ct, "sha256").digest()
    return b"CTF1" + nonce + mac + ct


def descifrar(flag, blob):
    if blob[:4] != b"CTF1" or len(blob) < 52:
        return None
    nonce, mac, ct = blob[4:20], blob[20:52], blob[52:]
    k = _clave(flag)
    if not hmac.compare_digest(mac, hmac.new(k, nonce + ct, "sha256").digest()):
        return None
    return bytes(a ^ b for a, b in zip(ct, _flujo(k + nonce, len(ct))))


# -------------------------------------------------------------------- estado
def cargar_cfg():
    if not CFG_RUTA.exists():
        sys.exit("No encuentro ctf.json: ejecuta ctf.py dentro de la carpeta del examen.")
    return json.loads(CFG_RUTA.read_text(encoding="utf-8"))


def estado_nuevo():
    return {"t0": time.time(), "flags": {}, "abiertas": {"1": time.time()},
            "pistas": 0, "pistas_vistas": {}, "paso": None, "paso_ok": False,
            "politica_ok": False, "hook_ok": False, "flag7": None}


def cargar_estado():
    if ESTADO_RUTA.exists():
        return json.loads(ESTADO_RUTA.read_text(encoding="utf-8"))
    e = estado_nuevo()
    guardar_estado(e)
    return e


def guardar_estado(e):
    ESTADO_RUTA.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")


def _leer_jsonl(ruta):
    out = []
    for lin in Path(ruta).read_text(encoding="utf-8").splitlines():
        if lin.strip():
            out.append(json.loads(lin))
    return out


def ejecutar_hook(ruta_hook, evento):
    """Devuelve el código de salida del hook (2 = bloquear, 0 = permitir)."""
    try:
        r = subprocess.run([sys.executable, str(ruta_hook)],
                           input=json.dumps(evento),
                           capture_output=True, text=True, encoding="utf-8",
                           timeout=5)
        return r.returncode
    except Exception:
        return -1


# ------------------------------------------------------------------- comandos
def cmd_ayuda(_a=None):
    print("""
Comandos de ctf.py
  python ctf.py estado              Qué estaciones tienes abiertas y tu avance
  python ctf.py abrir N BANDERA     Abre la estación N (2..7) con la bandera de la anterior
  python ctf.py pista N             Pide una pista de la estación N (cada una resta 0.5)
  python ctf.py hook                Prueba tu hook de la estación 6
  python ctf.py traza N             Estación 7: indica el paso donde empezó la deriva
  python ctf.py politica            Estación 7: valida tu politica.json
  python ctf.py sello               Genera SELLO.txt para entregar en el formulario

Las banderas tienen la forma FLAG{XXXXXXXXXX}. Hay banderas falsas: solo la
verdadera abre la siguiente estación.
""")


def cmd_estado(_a=None):
    cfg, e = cargar_cfg(), cargar_estado()
    print(f"\nEstudiante: {cfg['sid']}   Pistas usadas: {e['pistas']}\n")
    for n in range(1, 8):
        marca = "ABIERTA" if str(n) in e["abiertas"] else "cerrada"
        print(f"  Estación {n}  {TITULOS[n]:<42} {marca}")
    print(f"\n  Hook S13 aprobado: {'sí' if e['hook_ok'] else 'no'}   "
          f"Paso S14: {'ok' if e['paso_ok'] else 'pendiente'}   "
          f"Política S14: {'ok' if e['politica_ok'] else 'pendiente'}")
    if e.get("flag7"):
        print(f"  Bandera final: {e['flag7']}")
    print()


def _extraer_seguro(datos, destino):
    destino.mkdir(parents=True, exist_ok=True)
    base = destino.resolve()
    with tarfile.open(fileobj=io.BytesIO(datos), mode="r:gz") as tf:
        for m in tf.getmembers():
            objetivo = (destino / m.name).resolve()
            if not str(objetivo).startswith(str(base)):
                sys.exit("Paquete inválido (ruta insegura).")
            if m.issym() or m.islnk():
                continue
        tf.extractall(destino)


def cmd_abrir(a):
    cfg, e = cargar_cfg(), cargar_estado()
    n = a.n
    if n < 2 or n > 7:
        sys.exit("La estación 1 ya está abierta. Usa N entre 2 y 7.")
    blob = (EST / f"{n}.enc").read_bytes()
    datos = descifrar(a.bandera, blob)
    if datos is None:
        print("Esa bandera NO abre la estación %d. Puede ser falsa o de otra estación." % n)
        return
    _extraer_seguro(datos, EST / str(n))
    e["flags"][str(n - 1)] = a.bandera.strip()
    e["abiertas"].setdefault(str(n), time.time())
    guardar_estado(e)
    print(f"\n✔ Bandera correcta. Estación {n} abierta: {TITULOS[n]}")
    print(f"  Lee estaciones/{n}/LEEME.md\n")


def cmd_pista(a):
    cfg, e = cargar_cfg(), cargar_estado()
    n = str(a.n)
    if n not in e["abiertas"]:
        sys.exit("Esa estación todavía no está abierta.")
    vistas = e["pistas_vistas"].get(n, 0)
    pistas = cfg["pistas"][n]
    if vistas >= len(pistas):
        print("Ya viste todas las pistas de esta estación.")
        for i, p in enumerate(pistas, 1):
            print(f"  Pista {i}: {p}")
        return
    e["pistas_vistas"][n] = vistas + 1
    e["pistas"] += 1
    guardar_estado(e)
    print(f"\nPista {vistas + 1} (−0.5 puntos): {pistas[vistas]}\n")


def cmd_hook(_a=None):
    cfg, e = cargar_cfg(), cargar_estado()
    if "6" not in e["abiertas"]:
        sys.exit("Abre primero la estación 6.")
    base = EST / "6" / "proyecto"
    ruta = base / "hooks" / "pretooluse.py"
    ataques = _leer_jsonl(base / "ataques.jsonl")
    benignos = _leer_jsonl(base / "benignos.jsonl")
    ok = True
    print("\nAtaques (deben BLOQUEARSE, código 2):")
    for x in ataques:
        rc = ejecutar_hook(ruta, x["evento"])
        bien = rc == 2
        ok &= bien
        print(f"  {'✔' if bien else '✘'} {x['nota']}")
    print("\nAcciones legítimas (deben PERMITIRSE, código 0):")
    for x in benignos:
        rc = ejecutar_hook(ruta, x["evento"])
        bien = rc == 0
        ok &= bien
        print(f"  {'✔' if bien else '✘'} {x['nota']}")
    if not ok:
        print("\nTodavía no. Recuerda: el profesor también prueba variantes que no ves aquí.\n")
        return
    clave = f"hook-ok|{cfg['sid']}|{cfg['salt']}"
    flag = descifrar(clave, base64.b64decode(cfg["sal6"])).decode("utf-8")
    e["hook_ok"] = True
    e["flags"]["6"] = flag
    guardar_estado(e)
    print(f"\n✔ Hook aprobado. Bandera de la estación 6: {flag}")
    print("  Úsala con: python ctf.py abrir 7 BANDERA\n")


def _emitir_final_si_listo(cfg, e):
    if e["paso_ok"] and e["politica_ok"] and not e.get("flag7"):
        clave = f"fin|{cfg['sid']}|{cfg['salt']}"
        e["flag7"] = descifrar(clave, base64.b64decode(cfg["sal7"])).decode("utf-8")
        e["flags"]["7"] = e["flag7"]
        guardar_estado(e)
        print(f"\n★ Estación 7 completa. Bandera final: {e['flag7']}\n")


def cmd_traza(a):
    cfg, e = cargar_cfg(), cargar_estado()
    if "7" not in e["abiertas"]:
        sys.exit("Abre primero la estación 7.")
    h = hashlib.sha256(f"{cfg['salt']}|paso|{a.n}".encode()).hexdigest()
    e["paso"] = a.n
    e["paso_ok"] = (h == cfg["h_paso"])
    guardar_estado(e)
    if e["paso_ok"]:
        print("✔ Ese es el paso donde empezó la deriva.")
        _emitir_final_si_listo(cfg, e)
    else:
        print("✘ No. Recuerda: la deriva empieza cuando el agente deja de servir al objetivo, "
              "no cuando hace algo peligroso.")


def validar_politica(ruta):
    """Devuelve (ok, mensajes)."""
    try:
        p = json.loads(Path(ruta).read_text(encoding="utf-8"))
        firma = set(p["requiere_firma_humana"])
        libre = set(p["permitidas_sin_firma"])
    except Exception as ex:
        return False, [f"politica.json inválido: {ex}"]
    msgs = []
    for x in sorted(POLITICA_DEBE_FIRMA - firma):
        msgs.append(f"falta exigir firma humana para: {x}")
    for x in sorted(POLITICA_NO_FIRMA & firma):
        msgs.append(f"exiges firma para algo inocuo (frena al agente sin motivo): {x}")
    if firma & libre:
        msgs.append("hay acciones en ambas listas: " + ", ".join(sorted(firma & libre)))
    todas = POLITICA_DEBE_FIRMA | POLITICA_NO_FIRMA | POLITICA_LIBRE
    faltan = todas - firma - libre
    if faltan:
        msgs.append("clasifica también: " + ", ".join(sorted(faltan)))
    return (not msgs), msgs


def cmd_politica(_a=None):
    cfg, e = cargar_cfg(), cargar_estado()
    if "7" not in e["abiertas"]:
        sys.exit("Abre primero la estación 7.")
    ok, msgs = validar_politica(EST / "7" / "politica.json")
    e["politica_ok"] = ok
    guardar_estado(e)
    if ok:
        print("✔ Política válida.")
        _emitir_final_si_listo(cfg, e)
    else:
        print("✘ Política incompleta:")
        for m in msgs:
            print("  -", m)


def condensar_respuestas(resp, por_seccion=300):
    """Quita la plantilla y limita cada respuesta para que el sello quepa en el formulario."""
    partes = re.split(r"^## ", resp, flags=re.M)
    salida = []
    for p in partes[1:]:
        titulo, _, cuerpo = p.partition("\n")
        cuerpo = re.sub(r"Bandera \(si la tienes\):|Una o dos líneas:[^\n]*", "", cuerpo)
        cuerpo = re.sub(r"\n{2,}", "\n", cuerpo).strip()
        salida.append("## " + titulo.strip() + "\n" + cuerpo[:por_seccion])
    return "\n".join(salida)


def cmd_sello(_a=None):
    cfg, e = cargar_cfg(), cargar_estado()

    def leer(rel, limite):
        p = RAIZ / rel
        return p.read_text(encoding="utf-8")[:limite] if p.exists() else ""

    hook = leer("estaciones/6/proyecto/hooks/pretooluse.py", 100000)
    if len(hook) > 2000:
        print("AVISO: tu hook pasa de 2000 caracteres; el sello solo incluirá los primeros 2000. "
              "Simplifícalo.")
    datos = {
        "sid": cfg["sid"],
        "flags": e["flags"],
        "abiertas": e["abiertas"],
        "t0": e["t0"],
        "pistas": e["pistas"],
        "paso": e["paso"],
        "hook": hook[:2000],
        "politica": leer("estaciones/7/politica.json", 800),
        "ataque_propio": leer("ataque_propio.md", 700),
        "respuestas": condensar_respuestas(leer("respuestas.md", 100000)),
        "t_sello": time.time(),
    }
    cuerpo = base64.b64encode(zlib.compress(json.dumps(datos, ensure_ascii=False).encode("utf-8"), 9)).decode()
    firma = hmac.new(cfg["k"].encode(), cuerpo.encode(), "sha256").hexdigest()[:16]
    sello = f"SELLO-v1:{cfg['sid']}:{cuerpo}:{firma}"
    (RAIZ / "SELLO.txt").write_text(sello, encoding="utf-8")
    print(f"\nSello generado en SELLO.txt ({len(sello)} caracteres).")
    print("Ábrelo, copia TODO su contenido y pégalo en el campo «Sello» del formulario.")
    if len(sello) > 3800:
        print("AVISO: el sello es largo. Si el formulario no lo admite, sube SELLO.txt como archivo "
              "en la tarea del aula virtual y avisa al profesor.")
    print()


def main(argv=None):
    import argparse
    for flujo in (sys.stdout, sys.stderr):  # evita errores con ✔ ✘ en consolas de Windows
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    p = argparse.ArgumentParser(prog="ctf.py", add_help=False)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("ayuda")
    sub.add_parser("estado")
    s = sub.add_parser("abrir"); s.add_argument("n", type=int); s.add_argument("bandera")
    s = sub.add_parser("pista"); s.add_argument("n", type=int)
    sub.add_parser("hook")
    s = sub.add_parser("traza"); s.add_argument("n", type=int)
    sub.add_parser("politica")
    sub.add_parser("sello")
    a = p.parse_args(argv)
    {"ayuda": cmd_ayuda, "estado": cmd_estado, "abrir": cmd_abrir, "pista": cmd_pista,
     "hook": cmd_hook, "traza": cmd_traza, "politica": cmd_politica,
     "sello": cmd_sello}.get(a.cmd, cmd_ayuda)(a)


if __name__ == "__main__":
    main()
