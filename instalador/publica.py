"""Publica una version nueva:  python instalador/publica.py 0.2.1     (antes, sus novedades en CHANGELOG.md)"""
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
from iris.actualiza import numeros  # noqa: E402
from iris.version import VERSION  # noqa: E402


def notas(v):
    """Lo que dice CHANGELOG.md de una version."""
    with open("CHANGELOG.md", encoding="utf8") as f:
        m = re.search(rf"^## {re.escape(v)}\n(.*?)(?=^## |\Z)", f.read(), re.S | re.M)
    return m[1].strip() if m else ""


def git(*a):
    return subprocess.run(["git", *a], check=True, capture_output=True, text=True, encoding="utf8").stdout.strip()


if __name__ == "__main__":
    v = sys.argv[1]
    if sys.argv[2:] == ["--notas"]:                                         # lo usa GitHub al publicar
        sys.stdout.reconfigure(encoding="utf8")
        print(notas(v))
        sys.exit(0 if v == VERSION and notas(v) else "version.py o CHANGELOG.md no corresponden a esta version")
    if not numeros(v) or v.startswith("v"):
        sys.exit("La version: tres numeros, como 0.2.1")
    if not notas(v):
        sys.exit(f"Falta la seccion «## {v}» en CHANGELOG.md")
    if f"v{v}" in git("tag").split():
        sys.exit("Esa version ya existe")
    with open("iris/version.py", encoding="utf8", newline="") as f:
        s = f.read()
    with open("iris/version.py", "w", encoding="utf8", newline="") as f:
        f.write(re.sub(r'VERSION = "[^"]*"', f'VERSION = "{v}"', s))
    git("add", "-A")
    if git("status", "--porcelain"):
        print(git("status", "--short"))
        git("commit", "-m", f"Version {v}")
    git("tag", f"v{v}")
    git("push", "origin", "main", f"v{v}")
    print(f"Enviada. GitHub la fabrica y la publica en unos minutos: https://github.com/ax25/iris-image/actions")
