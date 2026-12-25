"""Fabrica el instalador de la version que diga iris/version.py:  python instalador/fabrica.py   ->  dist/IRIS-IMAGE-Setup-x.y.z.exe"""
import importlib.metadata as im
import json
import os
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(RAIZ)
sys.path.insert(0, RAIZ)
from iris.version import VERSION  # noqa: E402

# las licencias de lo que viaja dentro
with open("THIRD_PARTY.txt", "w", encoding="utf8", newline="\n") as f:
    f.write("IRIS IMAGE includes the following free components.\n\nPython " + sys.version.split()[0] + ", https://www.python.org\n" + open(os.path.join(sys.base_prefix, "LICENSE.txt"), encoding="utf8", errors="replace").read())
    for n in ("numpy", "pillow", "pyserial", "pywebview", "websocket-client", "pythonnet", "clr_loader", "cffi", "pycparser", "bottle", "proxy_tools", "typing_extensions", "pyinstaller"):
        d = im.distribution(n)
        f.write(f"\n\n{'=' * 78}\n{d.metadata['Name']} {d.version}\n{d.metadata.get('License-Expression') or (d.metadata.get('License') or '').splitlines()[:1] or ''}\n")
        for p in d.files or []:
            if p.name.upper().startswith(("LICEN", "COPYING", "NOTICE")):
                f.write("\n" + p.locate().read_text(encoding="utf8", errors="replace"))
shutil.rmtree(os.path.join("dist", "IRIS IMAGE"), ignore_errors=True)
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN", os.path.join("instalador", "iris.spec")], check=True)

# el programa empaquetado, de verdad: una imagen por el modem, en otro proceso
r = os.path.join(tempfile.mkdtemp(), "check.json")
subprocess.run([os.path.join("dist", "IRIS IMAGE", "IRIS IMAGE.exe"), "--check", r], check=True, timeout=180)
with open(r, encoding="utf8") as f:
    d = json.load(f)
print(d)
if (d["version"], d["call"], (d["ficha"] or {}).get("num")) != (VERSION, "N0CALL", 7):
    sys.exit("El programa empaquetado no funciona")

iscc = next((p for p in (shutil.which("ISCC"), *(os.path.join(os.environ.get(v, ""), *c, "Inno Setup 6", "ISCC.exe") for v, c in (("LOCALAPPDATA", ("Programs",)), ("ProgramFiles(x86)", ()), ("ProgramFiles", ())))) if p and os.path.exists(p)), None)
if not iscc:
    sys.exit("Falta Inno Setup 6")
subprocess.run([iscc, "/Q", f"/DVersion={VERSION}", os.path.join("instalador", "iris.iss")], check=True)
s = os.path.join("dist", f"IRIS-IMAGE-Setup-{VERSION}.exe")
print(s, round(os.path.getsize(s) / 1e6, 1), "MB")
