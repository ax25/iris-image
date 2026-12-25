"""Cabecera audible: aviso de tonos dobles propio del modo e indicativo en CW, antes de la imagen."""
import numpy as np
from . import modem
from .modem import FS
# Aviso "codigo": parejas de tonos puros consonantes (tono grave, tono agudo, duracion s, silencio s)
MELODIA = ((392.0, 659.3, .09, .03), (440.0, 698.5, .09, .03), (392.0, 659.3, .09, .03), (523.3, 784.0, .16, .05),
           (440.0, 698.5, .09, .03), (523.3, 784.0, .38, 0))
NIVEL = .5                           # amplitud maxima respecto al pico de la imagen (-6 dB)
TONO, PPM = 650.0, 25                # CW: tono en Hz y palabras por minuto
MORSE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/", (
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. "
    "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. -..-.").split()))

def _tono(f, seg, sub=.008):
    n = int(seg * FS); s = int(sub * FS); e = np.ones(n)
    r = .5 - .5 * np.cos(np.pi * (np.arange(s) + .5) / s); e[:s] = r; e[-s:] = r[::-1]
    return e * np.exp(2j * np.pi * f * np.arange(n) / FS)
def _sil(seg): return np.zeros(int(seg * FS), complex)

def melodia():
    """Tonos dobles con ataque de 12 ms y final suave; amplitud maxima 1."""
    o = []
    for f1, f2, d, sil in MELODIA:
        t = np.arange(int(d * FS)) / FS; fin = min(.25, .45 * d)
        e = np.sin(np.pi / 2 * np.minimum(t / .012, 1)) ** 2 * np.sin(np.pi / 2 * np.minimum((d - t) / fin, 1)) ** 2
        o += [e * (.55 * np.exp(2j * np.pi * f1 * t) + .45 * np.exp(2j * np.pi * f2 * t)), _sil(sil)]
    x = np.concatenate(o); return x / abs(x).max()

_L, _H, _NF, VENTANA = 512, 120, 1024, int(2.3 * FS)       # tramas de 43 ms cada 10 ms
_VEN, _HZ = np.hanning(_L), FS / _NF
def _notas():
    t, o = 0, []
    for f1, f2, d, s in MELODIA:
        a = int((t + .01) * FS) // _H; o.append((round(f1 / _HZ), round(f2 / _HZ), a, max(a + 1, int(((t + .8 * d) * FS - _L // 3) / _H)), d ** .5)); t += d + s
    return o, int(t * FS / _H)
_NOTAS, _DURA = _notas()

def oye(r):
    """Busca la melodia en unos 2 s de audio real, hasta a 140 Hz de su sitio. Devuelve (parecido, muestra donde empieza).
    El ruido da 0,06 y la voz hasta 0,15; una emision a 5 dB, de 0,15 a 0,3, y una fuerte, 0,7."""
    r = np.r_[np.zeros(_L // 2), r, np.zeros(_L // 2)]; a, b = int(230 / _HZ), int(960 / _HZ)
    P = abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(r, _L)[::_H] * _VEN, _NF)[:, a - 1:b + 1]) ** 2
    A = (P[:, :-2] + P[:, 1:-1] + P[:, 2:]) / (P.sum(1, keepdims=True) + 1e-12); m = len(A) - _DURA
    if m < 1: return 0., 0
    A = np.maximum(A - np.median(A, 0), 0); mejor = (0., 0); k = np.arange(m)             # un tono fijo no es la melodia: fuera
    for D in range(-12, 13):
        s = np.zeros(m)
        for f1, f2, i, j, w in _NOTAS:
            c = np.r_[0, np.cumsum(np.sqrt(A[:, f1 + D - a] * A[:, f2 + D - a]))]; s += w * 2 * (c[k + j] - c[k + i]) / (j - i)
        if s.max() > mejor[0]: mejor = (float(s.max()), int(s.argmax()) * _H)
    return mejor[0] / sum(n[4] for n in _NOTAS), mejor[1]

def cw(texto):
    u = 1.2 / PPM; o = []
    for p in texto.upper().split():
        for c in p:
            for x in MORSE[c]: o += [_tono(TONO, u if x == "." else 3 * u), _sil(u)]
            o.append(_sil(2 * u))
        o.append(_sil(4 * u))
    return np.concatenate(o)

def aviso(call):
    return np.concatenate([melodia(), _sil(.3), .7 * cw("DE " + call), _sil(.1)])

def emision(rgb, call, seg=60, papr=5.0, con_aviso=True, ficha=None):
    """Emision completa (analitica). El aviso queda al menos 6 dB por debajo del pico de la imagen."""
    x = modem.emite(rgb, call, seg, papr, ficha)
    if not con_aviso: return x
    p = np.quantile(abs(x), .9999) * NIVEL
    # el reglamento espanol (art. 29.1) pide el indicativo al comienzo y al final de cada emision
    return np.r_[aviso(call) * p, x, _sil(.15), .7 * p * cw("DE " + call)]
