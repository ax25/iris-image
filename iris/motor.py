"""Motor de la aplicacion: tarjeta de sonido, receptor en vivo, emisor y galeria. Sin ventana.

Los textos que ve el usuario van en ingles; el resto, como el modem, en espanol.
"""
import ctypes
import io
import json
import os
import functools
import zipfile
import threading
import time
import wave
from ctypes import wintypes as W

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from . import aviso, ficha as F, modem, peticion  # noqa: E402
from .modem import CP, FS, NS, NU, filtro  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
A_PICO = 6.0                       # de la SNR media por portadora que mide el modem a la de pico (PEP) en 2,5 kHz


# ---------------------------------------------------------------- trabajo pesado, en otros procesos
def _inicia():
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)      # prioridad baja: Thetis manda


def _png(a):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG", compress_level=3)
    return b.getvalue()


def empaca(t):
    """Una toma del modem, en bytes: solo los coeficientes que llegaron."""
    i = np.flatnonzero(t["B"] > 1e-6); b = io.BytesIO()
    np.savez(b, i=i.astype(np.int32), A=t["A"][i].astype(np.float32), B=t["B"][i].astype(np.float32), med=t["med"], qq=t["qq"], nf=t["nf"], fmt=t["fmt"], n=len(t["B"]), call=t["call"])
    return b.getvalue()


@functools.lru_cache(12)
def toma(ruta):
    """La toma guardada en un fichero, o None si no se puede leer."""
    try:
        with np.load(ruta, allow_pickle=False) as f:
            t = dict(call=str(f["call"]), med=f["med"], qq=f["qq"], nf=int(f["nf"]), fmt=int(f["fmt"]) if "fmt" in f else 0)
            for k in "AB":
                t[k] = np.zeros(int(f["n"]))
                t[k][f["i"]] = f[k]
        return t
    except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
        return None


def decodifica(r, segs, previas=()):
    """Prueba cada duracion. previas: ficheros de recepciones anteriores, por si es una repeticion. Devuelve (png, datos) o None."""
    previas = [t for t in map(toma, previas) if t]
    for seg in segs:
        o, d = modem.recibe(r, seg, previas=previas)
        if d["ok"]:
            return _png(o), dict(call=d["call"], seg=seg, t0=float(d["t0"]), snr=round(float(d["snr"]) + A_PICO), cfo=round(float(d["cfo"]), 1),
                                 ficha=d["ficha"], sin_ficha=bool(d["ficha_enviada"] and d["ficha"] is None), llegado=float(d["recibido"]),
                                 suma=d["suma"], toma=empaca(d["toma"]))
    return None


# ---------------------------------------------------------------- sonido (winmm; Windows convierte a la frecuencia de la tarjeta)
FT = 48000                         # el sonido entra y sale a 48 kHz y aqui se pasa a 12
_mm = ctypes.WinDLL("winmm")


class _Fmt(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("tag", W.WORD), ("can", W.WORD), ("fs", W.DWORD), ("bps", W.DWORD), ("al", W.WORD), ("bits", W.WORD), ("cb", W.WORD)]


class _Hdr(ctypes.Structure):
    _fields_ = [("data", ctypes.c_void_p), ("n", W.DWORD), ("rec", W.DWORD), ("user", ctypes.c_void_p), ("flags", W.DWORD), ("loops", W.DWORD),
                ("sig", ctypes.c_void_p), ("res", ctypes.c_void_p)]


class _InCaps(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("m", W.WORD), ("p", W.WORD), ("v", W.DWORD), ("nombre", W.WCHAR * 32), ("f", W.DWORD), ("c", W.WORD), ("r", W.WORD)]


class _OutCaps(ctypes.Structure):
    _pack_ = 1
    _fields_ = [*_InCaps._fields_, ("s", W.DWORD)]


for _io in ("In", "Out"):
    getattr(_mm, f"wave{_io}Open").argtypes = [ctypes.c_void_p, W.UINT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, W.DWORD]
    getattr(_mm, f"wave{_io}GetDevCapsW").argtypes = [ctypes.c_size_t, ctypes.c_void_p, W.UINT]
    for _f in ("Reset", "Close"):
        getattr(_mm, f"wave{_io}{_f}").argtypes = [ctypes.c_void_p]
    for _f in ("PrepareHeader", "UnprepareHeader"):
        getattr(_mm, f"wave{_io}{_f}").argtypes = [ctypes.c_void_p, ctypes.c_void_p, W.UINT]
_mm.waveInStart.argtypes = [ctypes.c_void_p]
_mm.waveInAddBuffer.argtypes = _mm.waveOutWrite.argtypes = [ctypes.c_void_p, ctypes.c_void_p, W.UINT]
PREDETERMINADO = 0xFFFFFFFF


def dispositivos(es):
    """Nombres de las entradas ('In') o salidas ('Out'), en el orden de Windows; los repetidos llevan (2), (3)..."""
    C, o = (_InCaps if es == "In" else _OutCaps), []
    for i in range(getattr(_mm, f"wave{es}GetNumDevs")()):
        c = C()
        n = c.nombre.strip() if not getattr(_mm, f"wave{es}GetDevCapsW")(i, ctypes.byref(c), ctypes.sizeof(c)) else "?"
        k = 1 + sum(x == n or x.startswith(n + " (#") for x in o)
        o.append(n if k == 1 else f"{n} (#{k})")
    return o


def _abre(es, nombre):
    if nombre == PREDETERMINADO:
        i = nombre
    else:
        try:
            i = dispositivos(es).index(nombre.strip())
        except ValueError:
            raise OSError(f"Audio device not found: {nombre}") from None
    h, f = ctypes.c_void_p(), _Fmt(1, 1, FT, FT * 2, 2, 16, 0)
    e = getattr(_mm, f"wave{es}Open")(ctypes.byref(h), i, ctypes.byref(f), None, None, 0)
    if e:
        raise OSError(f"Windows could not open the audio device (error {e})")
    return h


_t = np.arange(-96, 97)
_FIR = np.sinc(_t / 4 * .92) * np.kaiser(193, 9)
_FIR /= _FIR.sum()                 # paso bajo a ~5,5 kHz para 48 <-> 12 kHz


class Captura(threading.Thread):
    """Lee una entrada y entrega bloques a 12 kHz (de -1 a 1)."""

    def __init__(self, nombre, entrega):
        super().__init__(daemon=True)
        self.nombre, self.entrega, self.fin, self.error, self.viva = nombre, entrega, threading.Event(), "", False

    def run(self):
        while not self.fin.is_set():
            try:
                self._lee()
            except OSError as e:
                self.error = str(e)
            self.viva = False
            self.fin.wait(3)

    def _lee(self):
        h, n, tam = _abre("In", self.nombre), FT // 10, ctypes.sizeof(_Hdr)
        cab = []
        try:
            for _ in range(20):
                b = ctypes.create_string_buffer(n * 2)
                c = _Hdr(ctypes.cast(b, ctypes.c_void_p), n * 2)
                _mm.waveInPrepareHeader(h, ctypes.byref(c), tam)
                _mm.waveInAddBuffer(h, ctypes.byref(c), tam)
                cab.append((c, b))
            _mm.waveInStart(h)
            self.error, cola, i, t = "", np.zeros(len(_FIR) - 1), 0, time.monotonic()
            while not self.fin.is_set():
                c, b = cab[i]
                if not c.flags & 1:
                    if time.monotonic() - t > 3:
                        raise OSError("The audio device stopped sending sound")
                    time.sleep(.02)
                    continue
                t, self.viva = time.monotonic(), True
                x = np.r_[cola, np.frombuffer(b.raw[:c.rec], "<i2") / 32768]
                if c.rec == n * 2:
                    self.entrega(np.convolve(x, _FIR, "valid")[::4])
                    cola = x[-len(cola):]
                c.flags &= ~1
                if _mm.waveInAddBuffer(h, ctypes.byref(c), tam):
                    raise OSError("The audio device was disconnected")
                i = (i + 1) % len(cab)
        finally:
            _mm.waveInReset(h)
            for c, _ in cab:
                _mm.waveInUnprepareHeader(h, ctypes.byref(c), tam)
            _mm.waveInClose(h)


def a_48(x):
    y = np.zeros(len(x) * 4)
    y[::4] = x * 4
    return np.convolve(y, _FIR, "same")


def reproduce(x, nombre, para, avance=lambda s: None):
    """Toca x (12 kHz, de -1 a 1). Vuelve al acabar o en cuanto se active para. True si sono entero."""
    d = np.int16(np.clip(a_48(x), -1, 1) * 32767).tobytes()
    h, tam = _abre("Out", nombre), ctypes.sizeof(_Hdr)
    c = _Hdr(ctypes.cast(ctypes.c_char_p(d), ctypes.c_void_p), len(d))
    try:
        _mm.waveOutPrepareHeader(h, ctypes.byref(c), tam)
        if _mm.waveOutWrite(h, ctypes.byref(c), tam):
            raise OSError("The audio device did not accept the sound")
        t = time.monotonic()
        while not c.flags & 1:
            s = time.monotonic() - t
            avance(min(s, len(x) / FS))
            if s > len(x) / FS + 5:
                raise OSError("The audio device stopped")
            if para.wait(.05):
                return False
        return True
    finally:
        _mm.waveOutReset(h)
        _mm.waveOutUnprepareHeader(h, ctypes.byref(c), tam)
        _mm.waveOutClose(h)


def guarda_wav(ruta, x):
    with wave.open(ruta, "wb") as w:
        w.setparams((1, 2, FS, 0, "NONE", ""))
        w.writeframes(np.int16(np.r_[np.zeros(FS // 2), x, np.zeros(FS // 2)] * 32767).tobytes())


def lee_wav(ruta):
    """Cualquier WAV PCM, a 12 kHz mono."""
    try:
        with wave.open(ruta) as w:
            c, b, f, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            if n > f * 1800:
                raise ValueError("The recording is longer than 30 minutes")
            d = w.readframes(n)
    except (wave.Error, EOFError):
        raise ValueError("Only uncompressed WAV recordings can be opened") from None
    if b == 2:
        x = np.frombuffer(d, "<i2") / 32768
    elif b == 4:
        x = np.frombuffer(d, "<i4") / 2 ** 31
    elif b == 3:
        a = np.frombuffer(d, "u1").reshape(-1, 3).astype(np.int32)
        x = ((a[:, 0] << 8 | a[:, 1] << 16 | a[:, 2] << 24) >> 8) / 2 ** 23
    else:
        x = (np.frombuffer(d, "u1") - 128.) / 128
    x = x.reshape(-1, c).mean(1)
    if f != FS and len(x):                                                  # por FFT: cambia de frecuencia sin pliegues
        m = round(len(x) * FS / f)
        X = np.fft.rfft(x)
        Y = np.zeros(m // 2 + 1, complex)
        k = min(len(X), len(Y))
        Y[:k] = X[:k]
        x = np.fft.irfft(Y, m) * m / len(x)
    return x


# ---------------------------------------------------------------- receptor en vivo
class Cascada:
    """Columnas de espectro de 0 a 3 kHz, una cada 1024 muestras."""
    N, PASO, GUARDA = 1024, 1024, 900

    def __init__(self):
        self.resto, self.col, self.total, self.suelo, self.v = np.zeros(0), [], 0, None, np.hanning(self.N)

    def mete(self, x):
        self.resto = np.r_[self.resto, x]
        while len(self.resto) >= self.N:
            p = abs(np.fft.rfft(self.resto[:self.N] * self.v)[:256]) ** 2
            d = 10 * np.log10(p.reshape(128, 2).mean(1) + 1e-9)
            m = np.quantile(d, .1)
            self.suelo = m if self.suelo is None or m < self.suelo else self.suelo + .01 * (m - self.suelo)
            self.col.append(np.uint8(np.clip((d - self.suelo - 4) * 10, 0, 255)).tobytes())
            self.total += 1
            self.resto = self.resto[self.PASO:]
        del self.col[:-self.GUARDA]

    def desde(self, n):
        k = min(self.total - n, len(self.col))
        return b"".join(self.col[-k:]) if k > 0 else b""


class Receptor:
    """Vigila el sonido; al oir una emision la descodifica cada pocos segundos hasta que acaba.

    La repeticion de cada simbolo OFDM (el intervalo de guarda) delata la senal con muy poco calculo;
    solo entonces se llama al modem.
    """
    GUARDA, CADA, B, UMBRAL = 76, 4, 40, 5.5
    CLARA, MELODIA = 10, .19                                                # para decir que hay senal hace falta mas que para intentarlo: Martin llega a 9 y la voz a 7

    def __init__(self, descodifica, acaba, cada=None, mensaje=None, llega=None):
        """mensaje: descodifica un mensaje corto. llega: que hacer con el."""
        self.descodifica, self.acaba, self.cada, self.mensaje, self.llega = descodifica, acaba, cada or self.CADA, mensaje, llega
        self.cerrojo, self.vivo = threading.Lock(), cada is None
        self.limpia()

    def limpia(self):
        with self.cerrojo:
            self.buf, self.ini = np.zeros(0, np.float32), 0
            self.activa, self.png, self.version = None, None, getattr(self, "version", 0) + 1
            self.msj = self.msj_fin = self.mel = 0
            self.visto = self.visto_fin = None                              # desde cuando hay senal y hasta cuando se da por buena
            self.pliegues, self.hecho, self.pista, self.ultimo, self.epoca = [], 0, None, 0, getattr(self, "epoca", 0) + 1

    @property
    def total(self):
        return self.ini + len(self.buf)

    def mete(self, x):
        with self.cerrojo:
            self.buf = np.r_[self.buf, np.float32(x)]

    def _huella(self):
        """Cuanto sobresale el ritmo de 24 ms en los ultimos 8 s."""
        n = self.B * NS
        while self.hecho + n + NU <= self.total:
            a = self.hecho - self.ini
            self.hecho += n
            if a < 0:
                continue
            x = filtro(self.buf[a:a + n + NU].astype(float), 300, 2700)
            c = x[:n] * np.conj(x[NU:NU + n])                               # solo la fase: asi ni la voz ni los golpes pesan de mas
            self.pliegues.append((c / (abs(c) + 1e-12)).reshape(self.B, NS).sum(0))
        del self.pliegues[:-8]
        if len(self.pliegues) < 4:
            return 0
        f = np.sum(self.pliegues, 0)
        f = f - f.mean()                                                    # un tono fijo da lo mismo en todos los sitios: fuera
        g = np.cumsum(np.r_[f, f[:CP]])
        g = abs(g[CP:] - g[:-CP])
        return g.max() / np.sqrt(len(self.pliegues) * self.B * CP)

    def _mira_mensajes(self):
        """Cada segundo busca un mensaje corto en los ultimos 5 s. Mientras llega una imagen, no."""
        while self.mensaje:
            with self.cerrojo:
                if self.activa:
                    self.msj = self.total
                if self.msj + FS > self.total:
                    return
                self.msj += FS
                a, ep = max(self.msj - peticion.VENTANA, self.msj_fin, self.ini), self.epoca
                r = self.buf[a - self.ini:self.msj - self.ini].astype(float)
            if len(r) < (peticion.N + 3) * NS:
                continue
            h = peticion.huella(r)
            d = self.mensaje(r, h) if h[0] > peticion.UMBRAL else None
            if not d:
                continue
            with self.cerrojo:
                if ep != self.epoca:
                    return
                self.msj_fin = a + int(d["t0"]) + peticion.N * NS
                self.visto, self.pliegues, self.hecho = None, [], max(self.hecho, self.msj_fin)     # lo que habia ya se ha leido
                d["oida"] = time.time() - (self.total - self.msj_fin) / FS
            self.llega(d)

    def _mira_aviso(self):
        """Cada segundo busca la melodia del comienzo: avisa de la senal antes de que empiece la imagen."""
        with self.cerrojo:
            if self.mel + FS > self.total:
                return
            self.mel, ep = self.total, self.epoca
            a = self.total - min(len(self.buf), aviso.VENTANA)
            r = self.buf[a - self.ini:].astype(float)
            if self.activa:
                return
        p, k = aviso.oye(r)
        with self.cerrojo:
            if p > self.MELODIA and ep == self.epoca:
                self.visto, self.visto_fin = a + k, a + k + 22 * FS            # la melodia, el indicativo y lo que tarda en notarse la imagen

    def senal(self):
        """Segundos desde que se detecto una senal que aun no se ha podido leer, o None."""
        with self.cerrojo:
            if self.activa or self.visto is None or self.total > self.visto_fin:
                return None
            return round((self.total - self.visto) / FS, 1)

    def paso(self):
        """Hace el trabajo pendiente. Se llama a menudo desde un solo hilo."""
        if self.vivo:
            self._mira_aviso()
        self._mira_mensajes()
        with self.cerrojo:
            self.huella = h = self._huella()
            tot, a, ep = self.total, self.activa, self.epoca
            if h > self.UMBRAL:
                self.pista = tot
            if h > self.CLARA:
                if self.visto is None or tot > self.visto_fin:
                    self.visto = tot - 3 * FS
                self.visto_fin = max(tot + 10 * FS, self.visto_fin or 0)
            if a is None and len(self.buf) > self.GUARDA * FS:
                k = len(self.buf) - self.GUARDA * FS
                self.buf, self.ini = self.buf[k:], self.ini + k
            fin = a is not None and tot >= a["t0"] + a["seg"] * FS + FS // 2
            if not fin and (tot - self.ultimo < self.cada * FS or (a is None and (self.pista is None or tot - self.pista > 25 * FS))):
                return
            self.ultimo = tot
            i = max(0, int(a["t0"]) - FS - self.ini) if a else 0
            j = int(a["t0"] + a["seg"] * FS + FS // 2 - self.ini) if a else None
            r, base = self.buf[i:j].astype(float), self.ini + i
        if len(r) < 4 * FS:
            return
        sale = self.descodifica(r, (a["seg"],) if a else (60, 30))
        with self.cerrojo:
            if ep != self.epoca:                                            # se limpio mientras tanto
                return
            if sale:
                png, d = sale
                d["t0"] += base
                d["oida"] = a["oida"] if a else time.time() - (tot - d["t0"]) / FS
                self.activa, self.png, self.version = d, png, self.version + 1
                fin = fin or tot >= d["t0"] + d["seg"] * FS + FS // 2
            if not (fin and self.activa):
                return
            d, png = self.activa, self.png
            corte = int(d["t0"] + d["seg"] * FS) - self.ini
            self.buf, self.ini = self.buf[corte:], self.ini + corte
            self.activa, self.png, self.pista, self.pliegues, self.hecho = None, None, None, [], self.ini
            self.visto = None
            self.version += 1
        self.acaba(png, d)

    def corta(self):
        """Se acaba el sonido: guarda la imagen a medias, si la habia, y empieza de cero."""
        with self.cerrojo:
            d, png = self.activa, self.png
        self.limpia()
        if d:
            self.acaba(png, d)

    def estado(self):
        with self.cerrojo:
            a = self.activa
            if a is None:
                return None
            s = (self.total - a["t0"]) / FS
            return {k: a[k] for k in ("call", "seg", "snr", "cfo", "ficha", "sin_ficha", "suma")} | {"s": round(min(max(s, 0), a["seg"]), 1), "version": self.version}


# ---------------------------------------------------------------- donde se puede emitir
# Segmentos donde el plan de bandas HF de IARU Region 1 admite 2700 Hz para todos los modos, y centros de imagen (kHz)
SEGMENTOS = ((1843, 2000), (3600, 3800), (7053, 7200), (14101, 14350), (18111, 18168), (21151, 21450), (24940, 24990), (28320, 29000))
CENTROS = (3735, 7165, 14230, 21340, 28680)


def pega(khz, modo):
    """Por que no se debe emitir aqui, o ''."""
    if khz is None:
        return "The radio has not reported its frequency yet"
    if modo and modo not in ("usb", "lsb", "digu", "digl", "pktusb", "pktlsb"):
        return f"The radio is in {modo.upper()}: use USB or LSB"
    a, b = (khz - 2.75, khz - .25) if modo in ("lsb", "digl", "pktlsb") else (khz + .25, khz + 2.75)
    if khz < 30000 and not any(x <= a and b <= y for x, y in SEGMENTOS):
        return "This frequency is outside the 2.7 kHz segments of the IARU Region 1 band plan"
    return ""


# ---------------------------------------------------------------- ficha
CAMPO = dict(destino="To: up to 10 letters or digits", locator="Locator: like JN11 or JN11AI", rsv="RSV: three digits, like 595", hora="Date and time",
             watts="Power: watts, like 100", ref="SOTA/POTA: up to 12 characters", snr="SNR", pide="Request", num="Image number: 0 to 255", nombre="Name: up to 12 letters")


def prepara_ficha(d):
    """Limpia lo que llega de la ventana; ValueError dice que campo esta mal."""
    f = {}
    for k in F.CAMPOS:
        v = d.get(k)
        if isinstance(v, str):
            v = v.strip()
        if v in (None, ""):
            continue
        try:
            if k == "watts":
                v = float(str(v).lower().replace("w", "").replace(",", ".").strip())
                if not 0 < v <= 2000:
                    raise ValueError
            elif k in ("num", "snr"):
                v = int(v)
            F.codifica({k: v})
        except (ValueError, OverflowError):
            raise ValueError(CAMPO[k]) from None
        f[k] = v
    return f


def indicativo(c):
    c = (c or "").upper().strip()
    if not 3 <= len(c) <= modem.NCALL or not all(x in aviso.MORSE for x in c) or not (any(x.isdigit() for x in c) and any(x.isalpha() for x in c)):
        raise ValueError("Write your callsign in Settings")
    return c


def audio(rgb, call, seg, ficha):
    """Emision completa a 12 kHz, con el pico en 0,9."""
    x = aviso.emision(rgb, call, seg, ficha=ficha or None).real
    return x / abs(x).max() * .9


def previa(rgb, call, seg, ficha):
    """Lo mejor que puede llegar: la emision real leida por el receptor real, sin canal ni ruido. PNG, o None."""
    x = np.pad(modem.emite(rgb, call, seg, ficha=ficha or None).real, modem.FS // 2)
    im, _ = modem.recibe(x, seg)
    return None if im is None else _png(im)


def audio_mensaje(*a):
    """Mensaje corto a 12 kHz, con el pico en 0,9."""
    x = peticion.emision(*a).real
    return x / abs(x).max() * .9


# ---------------------------------------------------------------- galeria
class Galeria:
    """Cada imagen, un PNG y un JSON con el mismo nombre. Los mensajes cortos (los que llevan "msj") son solo el JSON."""

    def __init__(self, ruta):
        self.ruta, self.v, self.version, self.cerrojo, self.viejas = ruta, {}, 1, threading.Lock(), set()
        os.makedirs(ruta, exist_ok=True)
        for n in os.listdir(ruta):
            if n.endswith(".json"):
                try:
                    with open(os.path.join(ruta, n), encoding="utf8") as f:
                        d = json.load(f)
                    if "msj" in d or os.path.exists(self.png(n[:-5])):
                        self.v[n[:-5]] = {**d, "va": "cancelled"} if d.get("va") == "tx" else d      # el programa se cerro a medias
                except (OSError, ValueError):
                    pass
        try:
            with open(os.path.join(ruta, "cleared.txt"), encoding="utf8") as f:
                self.viejas = set(f.read().split("\n")) & set(self.v)
        except OSError:
            pass

    def vacia(self, si):
        """si: lo que hay ahora deja de verse en el registro. No: vuelve a verse todo. Ni borra ni mueve nada."""
        with self.cerrojo:
            self.viejas = set(self.v) if si else set()
            r = os.path.join(self.ruta, "cleared.txt")
            with open(r + ".nuevo", "w", encoding="utf8", newline="") as f:
                f.write("\n".join(sorted(self.viejas)))
            os.replace(r + ".nuevo", r)
            self.version += 1

    def png(self, i):
        return os.path.join(self.ruta, i + ".png")

    def tomas(self, cuantas=12, horas=24):
        """Ficheros de las ultimas recepciones, de la mas nueva a la mas vieja."""
        with self.cerrojo:
            v = sorted((d["t"], i) for i, d in self.v.items() if d["tipo"] == "rx" and d["t"] > time.time() - horas * 3600)
        v = (os.path.join(self.ruta, i + ".npz") for _, i in v[::-1])
        return [r for r in v if os.path.exists(r)][:cuantas]

    def mete(self, png, d, toma=None):
        with self.cerrojo:
            b = time.strftime("%Y%m%d-%H%M%S", time.gmtime(d["t"])) + "-" + d["call"].replace("/", "_").replace("?", "_").strip()
            i, k = b, 2
            while i in self.v:
                i, k = f"{b}-{k}", k + 1
            if png:
                with open(self.png(i), "wb") as f:
                    f.write(png)
            if toma:
                with open(os.path.join(self.ruta, i + ".npz"), "wb") as f:
                    f.write(toma)
            with open(os.path.join(self.ruta, i + ".json"), "w", encoding="utf8") as f:
                json.dump(d, f, ensure_ascii=False)
            self.v[i] = d
            self.version += 1
        return i

    def marca(self, i, va=None):
        """Como acabo una emision mia: None, enviada entera; "cancelled" o "failed", no."""
        with self.cerrojo:
            if i not in self.v:
                return
            d = {k: v for k, v in self.v[i].items() if k != "va"} | ({"va": va} if va else {})
            r = os.path.join(self.ruta, i + ".json")
            with open(r + ".nuevo", "w", encoding="utf8") as f:
                json.dump(d, f, ensure_ascii=False)
            os.replace(r + ".nuevo", r)
            self.v[i] = d
            self.version += 1

    def lista(self):
        with self.cerrojo:
            return [{"id": i, **d, **({"viejo": True} if i in self.viejas else {})} for i, d in sorted(self.v.items(), key=lambda p: -p[1]["t"])]

    def enviada(self, num):
        """La ultima imagen que envie con ese numero, o la ultima de todas si no se dice."""
        with self.cerrojo:
            v = [(d["t"], i) for i, d in self.v.items() if d["tipo"] == "tx" and "msj" not in d and "va" not in d and (num is None or (d.get("ficha") or {}).get("num") == num)]
        return max(v)[1] if v else None

    def quita(self, i):
        """No borra: lo aparta en galeria/deleted."""
        with self.cerrojo:
            if i not in self.v:
                return
            c = os.path.join(self.ruta, "deleted")
            os.makedirs(c, exist_ok=True)
            for e in (".png", ".json", ".npz"):
                if os.path.exists(os.path.join(self.ruta, i + e)):
                    os.replace(os.path.join(self.ruta, i + e), os.path.join(c, i + e))
            del self.v[i]
            self.viejas.discard(i)
            self.version += 1

    def exporta(self, i, ruta, mi_locator):
        d = self.v[i]
        a = np.asarray(Image.open(self.png(i)).convert("RGB"))
        f = d.get("ficha")
        F.guarda(ruta, a, dict(call=d["call"], ficha=f, ficha_enviada=bool(f) or d.get("sin_ficha"), snr=d.get("snr") or 0, cfo=d.get("cfo") or 0),
                 mi_locator if d["tipo"] == "rx" and mi_locator else None)
