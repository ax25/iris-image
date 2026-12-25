"""IRIS IMAGE: disenar, emitir y recibir imagenes por radio. La ventana es web/ y esto le da los datos. Ver docs/USER_GUIDE.md."""
import base64
import ctypes
import functools
import http.server
import io
import json
import os
import re
import sys
import threading
import time
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, "lib")]
TITULO = "IRIS IMAGE"
from iris.version import REPO, VERSION  # noqa: E402

INSTALADO = getattr(sys, "frozen", False)
APARTE = os.environ.get("IRIS_IMAGE_DATA")                                  # otra carpeta de datos, para probar o para llevarla en otro disco
DATOS = APARTE or (os.path.join(os.environ["LOCALAPPDATA"], "IRIS IMAGE") if INSTALADO else os.path.join(AQUI, "datos"))
ENLACES = {"web": f"https://github.com/{REPO}", "guia": f"https://github.com/{REPO}/blob/main/docs/USER_GUIDE.md", "version": f"https://github.com/{REPO}/releases/latest",
           "avisos": f"https://github.com/{REPO}/issues", "webview2": "https://go.microsoft.com/fwlink/p/?LinkId=2124703"}
DEL_EQUIPO = ("control", "tci", "cat", "baudios", "hamlib", "puerto", "linea")
DE_SERIE = dict(indicativo="", locator="", nombre="", watts="", entrada="", salida="", nivel=100, control="tci", tci="ws://127.0.0.1:50001", cat="127.0.0.1:13013", baudios=38400,
                hamlib="127.0.0.1:4532", puerto="", linea="RTS", plan="r1", num=1, seg=60, actualiza=True)


class _Sitio(ctypes.Structure):                                             # WINDOWPLACEMENT
    _fields_ = [("n", ctypes.c_uint), ("marcas", ctypes.c_uint), ("como", ctypes.c_uint), ("mini", ctypes.c_long * 2), ("maxi", ctypes.c_long * 2), ("r", ctypes.c_long * 4)]


class _Parpadeo(ctypes.Structure):                                          # FLASHWINFO
    _fields_ = [("n", ctypes.c_uint), ("h", ctypes.c_void_p), ("marcas", ctypes.c_uint), ("veces", ctypes.c_uint), ("ms", ctypes.c_uint)]


class Web(http.server.SimpleHTTPRequestHandler):
    """Sirve los archivos de la ventana y las imagenes, y solo a este PC. Las ordenes no pasan por aqui."""
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}
    api = None

    def do_GET(self):
        m = re.fullmatch(r"/grabacion/([0-9a-f]{32})", self.path)
        if m:
            try:
                with open(self.api._comprimida(m[1]), "rb") as f:
                    return self._manda(f.read(), "application/octet-stream")
            except (OSError, TypeError):
                return self.send_error(404)
        m = re.fullmatch(r"/foto/([\w-]+)", self.path.split("?")[0])
        if m:
            try:
                with open(self.api._ruta_foto(m[1]), "rb") as f:
                    return self._manda(f.read(), "application/octet-stream")
            except OSError:
                return self.send_error(404)
        m = re.fullmatch(r"/(g|vivo|d)/([\w-]+)\.png", self.path.split("?")[0])
        if not m:
            return super().do_GET()
        d = self.api._imagen(*m.groups())
        if d is None:
            return self.send_error(404)
        self._manda(d, "image/png")

    def _manda(self, d, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def list_directory(self, _):
        self.send_error(404)

    def log_message(self, *_):
        pass


def sirve(api, clase=Web, puerto=0):
    h = functools.partial(type("WebApi", (clase,), {"api": api}), directory=os.path.join(AQUI, "web"))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", puerto), h)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def _dice(f):
    """Los fallos esperables vuelven a la ventana como {'error': texto}."""
    @functools.wraps(f)
    def g(self, *a):
        try:
            return f(self, *a) or {}
        except (ValueError, OSError) as e:
            return {"error": str(e)}
    return g


class Api:
    """Lo que la ventana puede pedir. Lo que empieza por _ no se ve desde ella."""

    def __init__(self, datos=DATOS):
        from iris import equipo, motor
        self._m, self._e, self._datos = motor, equipo, datos
        os.makedirs(datos, exist_ok=True)
        self._aj = dict(DE_SERIE)
        try:
            with open(os.path.join(datos, "ajustes.json"), encoding="utf8") as f:
                self._aj.update({k: v for k, v in json.load(f).items() if k in DE_SERIE})
        except (OSError, ValueError):
            pass
        self._gal = motor.Galeria(os.path.join(datos, "galeria"))
        self._casc, self._rx = motor.Cascada(), motor.Receptor(self._descodifica, self._recibida, None, self._mensaje, self._llega)
        self._radio, self._cap, self._ventana = equipo.crea(self._aj), None, None
        self._cerrojo, self._cerrojo_rx, self._pool = threading.Lock(), threading.Lock(), None
        self._tx, self._para, self._fin, self._nivel = None, threading.Event(), threading.Event(), -90.0
        self._aviso = self._fichero = self._nueva = self._comp = None
        self._cerrojo_estado, self._trozos = threading.Lock(), []
        os.makedirs(os.path.join(datos, "disenos"), exist_ok=True)
        from iris import actualiza
        self._act, self._reabre = actualiza.Actualizador(os.path.join(datos, "update"), lambda: self._aj["actualiza"]), False

    def _arranca(self):
        self._radio.start()
        self._escucha_entrada()
        threading.Thread(target=self._vigila, daemon=True).start()
        if INSTALADO:                                                       # desde el codigo fuente no hay nada que instalar
            self._act.start()

    def _cierra(self):
        self._para.set()
        t = time.monotonic()
        while self._tx and time.monotonic() - t < 7:                         # nunca salir dejando la radio transmitiendo
            time.sleep(.05)
        self._fin.set()
        self._act.para()
        if self._cap:
            self._cap.fin.set()
        self._radio.fin.set()
        if self._pool:
            self._pool.shutdown(wait=False, cancel_futures=True)

    # ---------- por dentro
    def _obrero(self, f, *a):
        with self._cerrojo:
            if self._pool is None:
                from concurrent.futures import ProcessPoolExecutor
                self._pool = ProcessPoolExecutor(5, initializer=self._m._inicia)
            return self._pool.submit(f, *a)

    def _descodifica(self, r, segs):
        return self._pide(self._m.decodifica, r, segs, self._gal.tomas())

    def _mensaje(self, r, h):
        return self._pide(self._m.peticion.recibe, r, h)

    def _pide(self, f, *a):
        try:
            return self._obrero(f, *a).result(60)
        except Exception as e:                                              # un obrero caido no debe parar la recepcion
            print("descodificar:", repr(e), flush=True)
            with self._cerrojo:
                if self._pool and getattr(self._pool, "_broken", False):
                    self._pool = None
            return None

    def _recibida(self, png, d):
        self._nueva = self._gal.mete(png, dict(tipo="rx", t=round(d["oida"]), **{k: d[k] for k in ("call", "seg", "snr", "cfo", "ficha", "sin_ficha", "suma")}), d["toma"])

    def _llega(self, d):
        """Un mensaje corto. Si es para mi, se guarda junto a la imagen mia de la que habla."""
        m = {k: d[k] for k in ("a", "pide", "num", "snr", "rsv")}
        img = self._gal.enviada(d["num"]) if d["a"] == self._aj["indicativo"].upper() else None
        self._nueva = self._gal.mete(None, dict(tipo="rx", t=round(d["oida"]), call=d["call"], seg=3, snr=d["snr_mia"], cfo=d["cfo"], ficha=None, msj=m, img=img))

    def _entra(self, x):
        self._nivel = max(self._nivel - 1.5, 20 * float(self._m.np.log10(abs(x).max() + 1e-5)))
        if self._tx:                                                        # no escucharse a si mismo. Es la unica pausa
            return
        self._casc.mete(x)
        self._rx.mete(x)

    def _escucha_entrada(self):
        if self._cap:
            self._cap.fin.set()
            self._cap = None
        self._nivel = -90.0
        if self._aj["entrada"]:
            self._cap = self._m.Captura(self._aj["entrada"], self._entra)
            self._cap.start()

    def _vigila(self):
        habia = False
        while not self._fin.wait(.25):
            try:
                self._rx.paso()
                hay = self._rx.senal() is not None or self._rx.estado() is not None
                if hay and not habia:
                    self._parpadea()
                habia = hay
            except Exception as e:
                print("recepcion:", repr(e), flush=True)

    def _parpadea(self):
        """Entra una senal y la ventana esta detras o minimizada: parpadea en la barra de tareas hasta que se mire."""
        u = ctypes.windll.user32
        if self._ventana and self._ventana.native:
            h = int(self._ventana.native.Handle.ToInt64())
            u.GetForegroundWindow.restype = ctypes.c_void_p
            if u.GetForegroundWindow() != h:
                p = _Parpadeo(marcas=2 | 12, veces=0, ms=0, h=h)            # FLASHW_TRAY | FLASHW_TIMERNOFG
                p.n = ctypes.sizeof(p)
                u.FlashWindowEx(ctypes.byref(p))

    def _guarda(self):
        self._escribe("ajustes.json", json.dumps(self._aj, ensure_ascii=False, indent=1).encode())

    def _escribe(self, nombre, b):
        """Nunca deja un fichero a medias."""
        r = os.path.join(self._datos, nombre)
        with open(r + ".nuevo", "wb") as f:
            f.write(b)
        os.replace(r + ".nuevo", r)

    def _lee(self, nombre):
        try:
            with open(os.path.join(self._datos, nombre), encoding="utf8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def _ruta_foto(self, cual):
        """La foto original del diseno en curso, o la de un diseno guardado."""
        return os.path.join(self._datos, "estado.foto" if cual == "actual" else os.path.join("disenos", cual + ".foto"))

    def _imagen(self, que, n):
        if que == "vivo":
            return self._rx.png
        if que == "d":
            try:
                with open(os.path.join(self._datos, "disenos", n + ".png"), "rb") as f:
                    return f.read()
            except OSError:
                return None
        for c in (self._gal.ruta, os.path.join(self._gal.ruta, "deleted")):     # la que se quito del registro puede seguir en un diseno
            if os.path.exists(os.path.join(c, n + ".png")):
                with open(os.path.join(c, n + ".png"), "rb") as f:
                    return f.read()

    def _rgb(self, url):
        """url: la imagen en base64, o g:clave para repetir tal cual una que ya emiti."""
        from PIL import Image
        if url.startswith("g:"):
            d = self._gal.v.get(url[2:])
            if not d or d["tipo"] != "tx" or "msj" in d:
                raise ValueError("That picture is no longer in your log")
            b = self._imagen("g", url[2:])
        else:
            b = base64.b64decode(url.split(",", 1)[1])
        im = Image.open(io.BytesIO(b)).convert("RGB")
        if im.size != (640, 480):
            raise ValueError("The picture must be 640 x 480")
        return self._m.np.asarray(im)

    def _prepara(self, url, ficha, seg):
        call, f = self._m.indicativo(self._aj["indicativo"]), self._m.prepara_ficha(ficha)
        if seg not in (30, 60):
            raise ValueError("Duration must be 30 or 60 s")
        return call, f, self._rgb(url)

    def _recuerda(self, h):
        """Sitio y tamano de la ventana, para abrirla igual."""
        p = _Sitio()
        p.n = ctypes.sizeof(p)
        if ctypes.windll.user32.GetWindowPlacement(ctypes.c_void_p(h), ctypes.byref(p)):
            self._escribe("ventana.json", json.dumps([3 if p.como == 3 or p.como == 2 and p.marcas & 2 else 1, *p.r]).encode())

    def _coloca(self, h):
        v = self._lee("ventana.json")
        if v:                                                               # si ya no existe esa pantalla, Windows la trae a una que si
            p = _Sitio(como=v[0], r=(ctypes.c_long * 4)(*v[1:]))
            p.n = ctypes.sizeof(p)
            ctypes.windll.user32.SetWindowPlacement(ctypes.c_void_p(h), ctypes.byref(p))

    # ---------- lo que pide la ventana
    def inicio(self):
        return {"version": VERSION, "instalado": INSTALADO, "ajustes": self._aj, "estado": self._lee("estado.json"), "foto": os.path.exists(self._ruta_foto("actual")), "disenos": self._disenos()}

    # el diseno en curso y como estaba la ventana: se guardan segun cambian, asi que tampoco se pierden si algo falla
    @_dice
    def guarda_estado(self, d):
        with self._cerrojo_estado:
            self._escribe("estado.json", json.dumps(d, ensure_ascii=False).encode())

    @_dice
    def guarda_foto(self, trozo, primero, ultimo):
        """El fichero original de la foto, en base64 y a trozos. Vacia: ya no hay foto."""
        with self._cerrojo_estado:
            if primero:
                self._trozos = []
            self._trozos.append(base64.b64decode(trozo))
            if sum(map(len, self._trozos)) > 100e6:
                self._trozos = []
                raise ValueError("The photo file is larger than 100 MB")
            if ultimo:
                b, self._trozos = b"".join(self._trozos), []
                if b:
                    self._escribe("estado.foto", b)
                elif os.path.exists(self._ruta_foto("actual")):
                    os.remove(self._ruta_foto("actual"))

    def _disenos(self):
        c, v = os.path.join(self._datos, "disenos"), []
        for n in sorted(os.listdir(c), key=lambda n: os.path.splitext(n)[0]):
            d = self._lee(os.path.join("disenos", n)) if n.endswith(".json") else None
            if d:
                v.append({"id": n[:-5], "nombre": d["nombre"], "e": d["e"], "foto": os.path.exists(os.path.join(c, n[:-5] + ".foto"))})
        return v

    @_dice
    def guarda_diseno(self, nombre, e, mini, foto):
        """Copia el diseno en curso, con su foto si foto, para usarlo mas veces."""
        nombre = (nombre or "").strip()[:30]
        if not nombre:
            raise ValueError("Write a name for the design")
        with self._cerrojo_estado:
            i = time.strftime("%Y%m%d-%H%M%S")
            k = 2
            while os.path.exists(os.path.join(self._datos, "disenos", i + ".json")):
                i, k = f"{i[:15]}-{k}", k + 1
            if foto and os.path.exists(self._ruta_foto("actual")):
                with open(self._ruta_foto("actual"), "rb") as f:
                    self._escribe(os.path.join("disenos", i + ".foto"), f.read())
            self._escribe(os.path.join("disenos", i + ".png"), base64.b64decode(mini.split(",", 1)[1]))
            self._escribe(os.path.join("disenos", i + ".json"), json.dumps({"nombre": nombre, "e": e}, ensure_ascii=False).encode())
        return {"disenos": self._disenos()}

    @_dice
    def quita_diseno(self, i):
        """No borra: lo aparta en disenos/deleted."""
        c = os.path.join(self._datos, "disenos")
        if re.fullmatch(r"[\w-]+", i):
            os.makedirs(os.path.join(c, "deleted"), exist_ok=True)
            for e in (".json", ".png", ".foto"):
                if os.path.exists(os.path.join(c, i + e)):
                    os.replace(os.path.join(c, i + e), os.path.join(c, "deleted", i + e))
        return {"disenos": self._disenos()}

    def dispositivos(self):
        return {"entradas": self._m.dispositivos("In"), "salidas": self._m.dispositivos("Out"), "puertos": self._e.puertos()}

    def estado(self, col, vgal):
        t, c, g = self._radio, self._cap, self._gal
        khz, modo = t.khz(), t.modo()
        o = {"radio": t.conectado, "control": t.nombre, "khz": khz, "modo": modo, "pega": self._pega(t) if t.conectado else "",
             "audio": "off" if not c else "ok" if c.viva else c.error or "Starting", "nivel": round(self._nivel), "tx": self._tx, "vivo": self._rx.estado(), "senal": self._rx.senal(),
             "fichero": self._fichero, "aviso": self._aviso, "nueva": self._nueva,
             "act": self._act.datos(), "col": self._casc.total, "cascada": base64.b64encode(self._casc.desde(col)).decode()}
        self._aviso = self._nueva = None
        if vgal != g.version:
            o["vgal"], lis = g.version, g.lista()
            mio = self._aj["locator"]
            for d in lis:
                lo = (d.get("ficha") or {}).get("locator")
                if lo and mio and d["tipo"] == "rx":
                    d["km"], d["rumbo"] = [round(v) for v in self._m.F.distancia_rumbo(mio, lo)]
            o["galeria"] = lis
        v = o["vivo"]
        lo = ((v or {}).get("ficha") or {}).get("locator")
        if lo and self._aj["locator"]:
            v["km"], v["rumbo"] = [round(x) for x in self._m.F.distancia_rumbo(self._aj["locator"], lo)]
        return o

    def _pega(self, t):
        """El plan de bandas solo se puede mirar si la radio dice donde esta."""
        return self._m.pega(t.khz(), t.modo()) if t.sabe and self._aj["plan"] == "r1" else ""

    @_dice
    def ajusta(self, d):
        d = {k: v for k, v in d.items() if k in DE_SERIE}
        if d.get("indicativo"):
            d["indicativo"] = self._m.indicativo(d["indicativo"])
        self._m.prepara_ficha({k: d[k] for k in ("locator", "nombre", "watts") if k in d})
        if "tci" in d and not re.fullmatch(r"wss?://[\w.-]+(:\d+)?/?", d["tci"]):
            raise ValueError("TCI address: like ws://127.0.0.1:50001")
        if d.get("control", "tci") not in ("tci", "cat", "hamlib", "serial", "vox") or d.get("linea", "RTS") not in ("RTS", "DTR") or d.get("plan", "r1") not in ("r1", "no"):
            raise ValueError("Setting not valid")
        for k, q in (("cat", "CAT port: like COM3 or 127.0.0.1:13013"), ("hamlib", "Hamlib address: like 127.0.0.1:4532")):
            if k in d and not re.fullmatch(r"[\w.-]+(:\d{1,5})?", d[k]):
                raise ValueError(q)
        if "baudios" in d:
            d["baudios"] = int(d["baudios"])
        if d.get("control") == "serial" and not d.get("puerto", self._aj["puerto"]):
            raise ValueError("Choose the serial port for the PTT line")
        if self._tx and any(k in d and d[k] != self._aj[k] for k in DEL_EQUIPO):
            raise ValueError("Wait until the transmission ends")
        if "actualiza" in d:
            d["actualiza"] = bool(d["actualiza"])
        if "nivel" in d:
            d["nivel"] = min(100, max(1, int(d["nivel"])))
        antes = dict(self._aj)
        self._aj.update(d)
        self._guarda()
        if self._aj["entrada"] != antes["entrada"]:
            self._escucha_entrada()
        if any(self._aj[k] != antes[k] for k in DEL_EQUIPO):
            self._radio.fin.set()
            self._radio = self._e.crea(self._aj)
            self._radio.start()
        return {"ajustes": self._aj}

    @_dice
    def emite(self, url, ficha, seg):
        call, f, rgb = self._prepara(url, ficha, seg)
        self._puede()
        self._empieza("tx", call, f, rgb, seg, url[2:] if url.startswith("g:") else None)

    @_dice
    def previa(self, url, ficha, seg):
        """Como llegaria con una senal perfecta. No suena ni emite; sin indicativo o con un dato a medias tambien vale."""
        if seg not in (30, 60):
            raise ValueError("Duration must be 30 or 60 s")
        try:
            call = self._m.indicativo(self._aj["indicativo"])
        except ValueError:
            call = "N0CALL"
        try:
            f = self._m.prepara_ficha(ficha)
        except ValueError:
            f = {}
        png = self._pide(self._m.previa, self._rgb(url), call, seg, f)
        if not png:
            raise ValueError("The preview could not be made")
        return {"png": "data:image/png;base64," + base64.b64encode(png).decode()}

    def _corto(self, d):
        """Mensaje corto: PSE HD, PSE AGN o REPORT, para quien y sobre que imagen."""
        call = self._m.indicativo(self._aj["indicativo"])
        try:
            a = self._m.indicativo(d.get("a"))
        except ValueError:
            raise ValueError("To: write the callsign of the other station") from None
        if d.get("pide") not in self._m.peticion.TIPOS[1:]:
            raise ValueError("Request not valid")
        f = self._m.prepara_ficha({k: d.get(k) for k in ("num", "snr", "rsv")})
        if f.get("rsv") and not re.fullmatch(r"[1-5][1-9][1-9]", f["rsv"]):
            raise ValueError(self._m.CAMPO["rsv"])
        return call, dict(a=a, pide=d["pide"], **{k: f.get(k) for k in ("num", "snr", "rsv")})

    @_dice
    def mensaje(self, d, img=None):
        """img: la imagen del registro de la que habla."""
        call, m = self._corto(d)
        self._puede()
        self._empieza("tx", call, m, None, 0, img if img in self._gal.v else None)

    @_dice
    def escucha_mensaje(self, d):
        call, m = self._corto(d)
        self._empieza("oye", call, m, None, 0)

    def _puede(self):
        """ValueError si no se debe emitir ahora."""
        if not self._aj["salida"]:
            raise ValueError("Choose the transmit audio device in Settings")
        t = self._radio
        if not t.conectado:
            raise ValueError(f"The radio does not answer by {t.nombre}. Check it in Settings")
        if t.transmite():
            raise ValueError("The radio is already transmitting")
        p = self._pega(t)
        if p:
            raise ValueError(p)

    @_dice
    def escucha(self, url, ficha, seg):
        self._empieza("oye", *self._prepara(url, ficha, seg), seg)

    def _empieza(self, que, call, f, rgb, seg, img=None):
        """Sin rgb, f es un mensaje corto sobre la imagen img. Con rgb, img es la que se repite."""
        with self._cerrojo:
            if self._tx:
                raise ValueError("Already playing")
            self._tx = {"que": que, "s": 0, "total": seg + 9}
            self._para.clear()
        i = None
        if que == "tx":                                                     # en el registro desde el primer momento; al acabar se dice como fue
            d = dict(tipo="tx", t=round(time.time()), call=call, va="tx")
            try:
                i = self._gal.mete(None, dict(d, seg=3, ficha=None, msj=f, img=img)) if rgb is None else self._gal.mete(self._m._png(rgb), dict(d, seg=seg, ficha=f, **({"otra": True} if img else {})))
            except OSError:
                self._tx = None
                raise
        threading.Thread(target=self._toca, args=(que, call, f, rgb, seg, img, i)).start()

    def _toca(self, que, call, f, rgb, seg, img, i):
        t, con, nota, va = self._radio, que == "tx", None, "failed"
        try:
            x = self._m.audio(rgb, call, seg, f) if rgb is not None else self._m.audio_mensaje(call, *f.values())
            self._tx = {"que": que, "s": 0, "total": len(x) / self._m.FS}
            if con:
                self._rx.corta()                                            # si estaba entrando una imagen, se queda lo que haya llegado
                t.pasa_a_tx()
                time.sleep(.25)

            def avance(s):
                self._tx = {"que": que, "s": round(s, 1), "total": len(x) / self._m.FS}
                if con and not t.sigue() and not self._para.is_set():
                    raise OSError("The radio stopped transmitting; the transmission was cut")
            if que == "tx":
                ok = self._m.reproduce(x * self._aj["nivel"] / 100, self._aj["salida"], self._para, avance)
            else:
                ok = self._m.reproduce(x * .5, self._m.PREDETERMINADO, self._para, avance)
            va = None if ok else "cancelled"
            if ok and rgb is None and con:
                nota = {"ok": "Message sent"}
            elif ok and que == "tx":
                time.sleep(.2)
                if not img or f.get("num") == self._aj["num"]:                                                 # al repetir, el numero es el de la primera vez
                    self._aj["num"] = self._aj["num"] % 255 + 1
                    self._guarda()
                nota = {"ok": "Picture sent"}
        except Exception as e:
            nota = {"error": str(e)}
            va = "cancelled" if self._para.is_set() else "failed"
        finally:
            if con and not t.suelta():
                nota = {"error": "The radio did not confirm that it stopped transmitting. Check it now!"}
            self._rx.limpia()
            if i:
                try:
                    self._gal.marca(i, va)
                except OSError as e:
                    nota = nota if nota and "error" in nota else {"error": str(e)}
            self._tx = None
            self._aviso = nota or self._aviso

    def para(self):
        self._para.set()

    @_dice
    def wav(self, url, ficha, seg):
        call, f, rgb = self._prepara(url, ficha, seg)
        r = self._pide_ruta(f"{call.replace('/', '_')}_{ficha.get('num') or ''}.wav", ("WAV audio (*.wav)",))
        if r:
            self._m.guarda_wav(r, self._m.audio(rgb, call, seg, f))
            return {"ok": "Audio saved"}

    def _pide_ruta(self, nombre, tipos):
        import webview
        r = self._ventana.create_file_dialog(webview.FileDialog.SAVE, save_filename=nombre, file_types=tipos)
        return r if not r or isinstance(r, str) else r[0]

    @_dice
    def abre_grabacion(self):
        import webview
        r = self._ventana.create_file_dialog(webview.FileDialog.OPEN, file_types=("Audio (*.wav;*.mp3;*.m4a;*.ogg;*.flac)",))
        return self._abre_audio(r[0]) if r else None

    def _abre_audio(self, ruta):
        """Los WAV normales se leen aqui; lo comprimido lo abre la ventana, que ya sabe, y devuelve el sonido con audio_leido."""
        if self._fichero or self._tx:
            raise ValueError("Wait until the current picture ends")
        if ruta.lower().endswith(".wav"):
            try:
                self._m.lee_wav(ruta)
                return self._abre_wav(ruta)
            except ValueError as e:
                if "30 minutes" in str(e):
                    raise
        if os.path.getsize(ruta) > 150e6:
            raise ValueError("The recording is longer than 30 minutes")
        self._comp = [os.urandom(16).hex(), ruta, []]
        return {"lee": self._comp[0]}

    def _comprimida(self, llave):
        return self._comp[1] if self._comp and self._comp[0] == llave else None

    @_dice
    def audio_leido(self, llave, trozo, fin):
        """Sonido a 12 kHz mono de 16 bits, en base64 y a trozos."""
        if not self._comprimida(llave):
            raise ValueError("That recording is no longer open")
        v = self._comp[2]
        v.append(base64.b64decode(trozo))
        if sum(map(len, v)) > 1800 * 2 * self._m.FS:
            self._comp = None
            raise ValueError("The recording is longer than 30 minutes")
        if fin:
            self._comp = None
            self._abre_wav(self._m.np.frombuffer(b"".join(v), "<i2") / 32768)

    def _abre_wav(self, ruta):
        """ruta: un WAV, o el sonido ya leido."""
        with self._cerrojo:
            if self._fichero or self._tx:
                raise ValueError("Wait until the current picture ends")
            self._fichero = {"s": 0, "total": 0}
        threading.Thread(target=self._lee_fichero, args=(ruta,), daemon=True).start()

    def _lee_fichero(self, ruta):
        """Pasa la grabacion por un receptor aparte, tan deprisa como se pueda. El de la radio sigue escuchando."""
        k = [0, 0]

        def cuenta(q, f):
            def g(*a):
                k[q] += 1
                f(*a)
            return g
        try:
            x = self._m.lee_wav(ruta) if isinstance(ruta, str) else ruta
            x = self._m.np.r_[x / (abs(x).max() + 1e-9), self._m.np.zeros(self._m.FS * 2)]
            rx = self._m.Receptor(self._descodifica, cuenta(0, self._recibida), 8, self._mensaje, cuenta(1, self._llega))
            for i in range(0, len(x), self._m.FS):
                if self._fin.is_set():
                    return
                rx.mete(x[i:i + self._m.FS])
                rx.paso()
                self._fichero = {"s": i // self._m.FS, "total": len(x) // self._m.FS}
            rx.corta()                                                      # la grabacion acaba a media imagen: vale lo que haya
            v = [f"{n} {q}{'s' * (n > 1)}" for n, q in zip(k, ("picture", "message")) if n]
            self._aviso = {"ok": " and ".join(v) + " found"} if v else {"error": "No picture found in this recording"}
        except Exception as e:
            self._aviso = {"error": str(e)}
        finally:
            self._fichero = None

    @_dice
    def exporta(self, i):
        d = self._gal.v.get(i)
        if not d:
            raise ValueError("That picture is no longer there")
        r = self._pide_ruta(i + ".png", ("PNG picture (*.png)",))
        if r:
            self._gal.exporta(i, r, self._aj["locator"])
            return {"ok": "Picture saved"}

    @_dice
    def quita(self, i):
        self._gal.quita(i)

    @_dice
    def vacia(self, si):
        """Vacia el registro que se ve, o lo recupera entero."""
        self._gal.vacia(bool(si))

    # ---------- acerca de y actualizaciones
    def abre_enlace(self, cual):
        if cual in ENLACES:
            os.startfile(ENLACES[cual])

    @_dice
    def abre_datos(self):
        os.startfile(self._datos)

    def busca_version(self):
        self._act.ya()

    @_dice
    def reinicia(self):
        """Cierra, instala la version nueva y vuelve a abrir."""
        if self._tx:
            raise ValueError("Wait until the transmission ends")
        if self._act.estado != "lista":
            raise ValueError("The new version is not ready yet")
        self._reabre = True
        self._ventana.destroy()

    def _instala(self):
        """Al cerrar, con la radio ya suelta. Si Windows se esta apagando, se deja para otro dia."""
        try:
            if self._act.estado == "lista" and (self._reabre or self._aj["actualiza"]) and not ctypes.windll.user32.GetSystemMetrics(0x2000):
                self._act.instala(self._reabre)
        except Exception as e:
            print("instalar:", repr(e), flush=True)


def _hay_webview2():
    """El motor de Edge que pinta la ventana. Viene con Windows 11 y casi siempre con el 10."""
    import winreg
    c = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for raiz, r in ((winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node\\" + c), (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\" + c), (winreg.HKEY_CURRENT_USER, "Software\\" + c)):
        try:
            with winreg.OpenKey(raiz, r) as k:
                if winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0"):
                    return True
        except OSError:
            pass
    return False


def comprueba(ruta):
    """Para probar el programa ya empaquetado, sin ventana ni radio: una imagen de ida y vuelta por el modem, en otro proceso."""
    from iris import motor
    from concurrent.futures import ProcessPoolExecutor
    y, x = motor.np.mgrid[:480, :640]
    a = motor.np.stack([x * 255 // 640, y * 255 // 480, 128 + 0 * x], -1).astype("uint8")
    s = motor.audio(a, "N0CALL", 30, motor.prepara_ficha({"destino": "CQ", "num": 7}))
    with ProcessPoolExecutor(1, initializer=motor._inicia) as p:
        r = p.submit(motor.decodifica, motor.np.r_[s, motor.np.zeros(motor.FS)], (30,)).result(100)
    with open(ruta, "w", encoding="utf8") as f:
        json.dump({"version": VERSION, "call": r and r[1]["call"], "ficha": r and r[1]["ficha"], "webview2": _hay_webview2()}, f)


def abre(api):
    import webview
    srv = sirve(api)
    v = api._ventana = webview.create_window(TITULO, f"http://127.0.0.1:{srv.server_port}/index.html", js_api=api, width=1480, height=940, min_size=(1120, 720),
                                             background_color="#0a1519", text_select=False)

    def lista():
        h = int(v.native.Handle.ToInt64())
        u, ico = ctypes.windll.user32, os.path.join(AQUI, "web", "iris.ico")
        u.LoadImageW.restype, u.SendMessageW.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
        for cual, lado in ((0, 16), (1, 48)):
            u.SendMessageW(h, 0x80, cual, u.LoadImageW(None, ico, 1, lado, lado, 0x10))
        for a, c in ((20, 1), (35, 0x241F10)):                              # barra de titulo oscura, del color de los paneles
            ctypes.windll.dwmapi.DwmSetWindowAttribute(h, a, ctypes.byref(ctypes.c_int(c)), 4)
        api._coloca(h)
    v.events.shown += lista
    v.events.closing += lambda: api._recuerda(int(v.native.Handle.ToInt64()))
    api._arranca()
    webview.start(private_mode=False, storage_path=os.path.join(DATOS, "navegador"))
    api._cierra()
    api._instala()


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()                                        # los obreros del programa empaquetado son este mismo .exe
    if sys.argv[1:2] == ["--check"]:
        comprueba(sys.argv[2])
        sys.exit()
    if INSTALADO:
        os.makedirs(DATOS, exist_ok=True)
        if not _hay_webview2():
            if ctypes.windll.user32.MessageBoxW(None, "IRIS IMAGE needs Microsoft Edge WebView2, a free part of Windows that is missing here.\n\nOpen the Microsoft download page?", TITULO, 0x34) == 6:
                os.startfile(ENLACES["webview2"])
            sys.exit()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("hf.image")
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    unico = k.CreateMutexW(None, False, "hf_image_app" + (f"_{zlib.crc32(APARTE.lower().encode()):08x}" if APARTE else ""))
    if ctypes.get_last_error() == 183:
        h = ctypes.windll.user32.FindWindowW(None, TITULO)
        ctypes.windll.user32.ShowWindow(h, 9)
        ctypes.windll.user32.SetForegroundWindow(h)
    else:
        if INSTALADO:
            marca = k.CreateMutexW(None, False, "iris_image_installed")     # el instalador espera a que desaparezca
            sys.stdout = sys.stderr = open(os.path.join(DATOS, "log.txt"), "w", encoding="utf8", errors="replace")
        abre(Api())
