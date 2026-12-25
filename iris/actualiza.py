"""Actualizaciones: mira si hay una version nueva en GitHub, la descarga, la comprueba y la instala al reiniciar o al cerrar.

Solo pregunta a GitHub por la ultima version publicada; no envia indicativo ni ningun otro dato de la estacion.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import urllib.request

from .version import REPO, VERSION

API = f"https://api.github.com/repos/{REPO}/releases/latest"
DESCARGAS = f"https://github.com/{REPO}/releases/download/"
CADA = 6 * 3600                    # segundos entre consultas
MAXIMO = 300e6
INTENTOS = 2                       # si tras tantas instalaciones se sigue en la version vieja, se deja de insistir


def numeros(v):
    """'v1.2.3' -> (1, 2, 3), o None si no es una version."""
    m = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", v or "")
    return tuple(map(int, m.groups())) if m else None


def _huella(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


class Actualizador(threading.Thread):
    """estado: '' sin novedad, 'baja' descargando, 'lista' para instalar, 'mano' hay que instalarla a mano, 'error' no se pudo consultar."""

    def __init__(self, carpeta, activo=lambda: True, version=VERSION):
        super().__init__(daemon=True)
        self.carpeta, self.activo, self.version = carpeta, activo, version
        self.estado, self.nueva, self.parte, self.ruta, self.vista = "", None, 0, None, False
        self.fin, self._ya, self._cerrojo = threading.Event(), threading.Event(), threading.Lock()

    def datos(self):
        return {"estado": self.estado, "nueva": self.nueva, "parte": self.parte, "vista": self.vista}

    def run(self):
        self._limpia()
        self.fin.wait(5)                                                    # primero, que arranque la radio
        while not self.fin.is_set():
            if self.activo() or self._ya.is_set():
                self._ya.clear()
                self.mira()
            self._ya.wait(900 if self.estado == "error" else CADA)

    def ya(self):
        """Mirar ahora mismo, aunque esten apagadas."""
        self._ya.set()

    def para(self):
        self.fin.set()
        self._ya.set()

    def _pide(self, url):
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "IRIS-IMAGE", "Accept": "application/vnd.github+json" if url == API else "*/*"}), timeout=20)

    def mira(self):
        with self._cerrojo:
            if self.estado == "lista":
                return
            try:
                with self._pide(API) as r:
                    d = json.loads(r.read(4 << 20))
                self.vista, v = True, numeros(d.get("tag_name"))
                if not v or v <= numeros(self.version) or d.get("draft") or d.get("prerelease"):
                    self.estado, self.nueva = "", None
                    return
                self.nueva = "%d.%d.%d" % v
                nombre = f"IRIS-IMAGE-Setup-{self.nueva}.exe"
                a = next((a for a in d.get("assets", []) if a.get("name") == nombre), None)
                h = re.fullmatch(r"sha256:([0-9a-f]{64})", (a or {}).get("digest") or "")
                if not a or not h or not a["browser_download_url"].startswith(DESCARGAS) or not 0 < a["size"] < MAXIMO or self._veces() >= INTENTOS:
                    self.estado = "mano"
                    return
                self._baja(a["browser_download_url"], os.path.join(self.carpeta, nombre), a["size"], h[1])
                self.estado = "lista"
            except Exception as e:                                          # sin Internet, o a medias: se vuelve a probar luego
                print("actualizar:", repr(e), flush=True)
                self.estado = "error"

    def _baja(self, url, ruta, bytes_, huella):
        os.makedirs(self.carpeta, exist_ok=True)
        if not (os.path.exists(ruta) and _huella(ruta) == huella):
            self.parte, self.estado, n = 0, "baja", 0
            with self._pide(url) as r, open(ruta + ".parte", "wb") as f:
                while b := r.read(1 << 16):
                    n += len(b)
                    if n > bytes_ or self.fin.is_set():
                        raise OSError("descarga cortada")
                    f.write(b)
                    self.parte = round(100 * n / bytes_)
            if _huella(ruta + ".parte") != huella:
                os.remove(ruta + ".parte")
                raise OSError("la descarga no coincide con la publicada")
            os.replace(ruta + ".parte", ruta)
        self.ruta, self._sha = ruta, huella

    # ---------- instalar
    def _apunte(self):
        return os.path.join(self.carpeta, "intentos.json")

    def _veces(self):
        try:
            with open(self._apunte(), encoding="utf8") as f:
                d = json.load(f)
            return d["veces"] if d["version"] == self.nueva else 0
        except (OSError, ValueError, KeyError):
            return 0

    def _limpia(self):
        """Fuera los instaladores que ya no hacen falta."""
        try:
            for n in os.listdir(self.carpeta):
                m = re.fullmatch(r"IRIS-IMAGE-Setup-([\d.]+)\.exe(\.parte)?", n)
                if m and (m[2] or (numeros(m[1]) or (0,)) <= numeros(self.version)):
                    os.remove(os.path.join(self.carpeta, n))
        except OSError:
            pass

    def instala(self, reabre):
        """Lanza el instalador, que espera a que este programa se cierre. Hay que cerrarlo justo despues."""
        if self.estado != "lista" or _huella(self.ruta) != self._sha:
            return False
        n = self._veces() + 1
        with open(self._apunte(), "w", encoding="utf8") as f:
            json.dump({"version": self.nueva, "veces": n}, f)
        lanza([self.ruta, "/SP-", "/SILENT" if reabre else "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"] + ["/REABRE=1"] * reabre
              + [f"/DIR={os.path.dirname(sys.executable)}"] * getattr(sys, "frozen", False))      # donde esta este, no donde se instalo el ultimo
        return True


def lanza(orden):
    """Un programa aparte, sin nada heredado de este (PyInstaller deja su carpeta y sus variables a los hijos)."""
    import ctypes
    ctypes.windll.kernel32.SetDllDirectoryW(None)
    subprocess.Popen(orden, env={k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))}, close_fds=True, creationflags=0x8 | 0x200)
