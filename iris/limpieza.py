"""Limpieza de grano tras la recepcion: DCT local solapada con ruido de espectro conocido.

El receptor sabe la varianza de ruido de cada coeficiente global. Con ella se calcula cuanto
ruido cae en cada frecuencia de los bloques locales, y se atenua solo lo que no lo supera.
"""
import numpy as np
from .modem import W, H

def _dl(n):
    k = np.arange(n)[:, None]; m = np.sqrt(2 / n) * np.cos(np.pi * (2 * np.arange(n)[None] + 1) * k / (2 * n)); m[0] /= np.sqrt(2)
    return m
_C = {}
def _m(n):
    if n not in _C: _C[n] = _dl(n)
    return _C[n]
def dct2(a): return _m(a.shape[0]) @ a @ _m(a.shape[1]).T
def idct2(a): return _m(a.shape[0]).T @ a @ _m(a.shape[1])
def _bl(a, n, D):
    h, w = a.shape; return D @ a.reshape(h // n, n, w // n, n).transpose(0, 2, 1, 3) @ D.T
def _un(b, n, D):
    p, q = b.shape[:2]; return (D.T @ b @ D).transpose(0, 2, 1, 3).reshape(p * n, q * n)

def _ruido_local(var, n, D):
    """Varianza del ruido en cada frecuencia del bloque local (dos campos de prueba)."""
    rng = np.random.default_rng(5); s = 0
    for _ in range(2):
        r = idct2(rng.normal(size=var.shape) * np.sqrt(var)); b = _bl(r[:r.shape[0] // n * n, :r.shape[1] // n * n], n, D); s = s + np.mean(b ** 2, (0, 1)) / 2
    return s + 1e-6

def _pasada(im, v, n, paso, D, guia=None, k=2.7, mu=1.0):
    h0, w0 = im.shape; h, w = -(-h0 // n) * n, -(-w0 // n) * n; mar = ((n, n + h - h0), (n, n + w - w0))
    P = np.pad(im, mar, mode="symmetric"); G = None if guia is None else np.pad(guia, mar, mode="symmetric")
    num = np.zeros_like(P); den = np.zeros_like(P)
    for i in range(0, n, paso):
        for j in range(0, n, paso):
            sl = np.s_[i:i + h + n, j:j + w + n]; b = _bl(P[sl], n, D)
            if G is None: g = (b ** 2 > k * k * v).astype(float)
            else: q = _bl(G[sl], n, D) ** 2; g = q / (q + mu * v)
            g[..., 0, 0] = 1
            p = 1 / (np.sum(g ** 2 * v, (2, 3), keepdims=True) + 1e-3 * v.sum())
            num[sl] += _un(b * g * p, n, D); den[sl] += np.repeat(np.repeat(p[..., 0, 0], n, 0), n, 1)
    return (num / np.maximum(den, 1e-30))[n:n + h0, n:n + w0]

def limpia_plano(c, var, w, n=16, k=3.2, mu=1.0, beta=.5, esc=(), nb=16, kb=3.2):
    """c, var, w: coeficientes globales, su ruido y su fiabilidad. Devuelve coeficientes limpios.
    esc: reducciones (4, ...) en las que se limpian aparte las manchas grandes."""
    g = np.maximum(w, .05) ** -beta          # deshace parte de la atenuacion: aqui se filtra mejor
    c = c * g; var = var * g ** 2
    def filtra(c, var, n, k):
        im = idct2(c); D = _m(n); v = _ruido_local(var, n, D)
        return dct2(_pasada(im, v, n, n // 4, D, _pasada(im, v, n, n // 4, D, k=k), mu=mu))
    o = filtra(c, var, n, k)
    for e in esc:
        h, l = c.shape[0] // e, c.shape[1] // e; b = filtra(c[:h, :l], var[:h, :l], nb, kb)
        o[:h // 2, :l // 2] = b[:h // 2, :l // 2]      # la mitad baja de la banda reducida
    return o

PY = dict(beta=.8, esc=(4,), nb=8)
PC = dict(beta=.7, esc=(4, 8), nb=8)
def limpiar(coef, var, w):
    n = W * H; q = n // 4; o = []
    for a, b, f, p in ((0, n, (H, W), PY), (n, n + q, (H // 2, W // 2), PC), (n + q, n + 2 * q, (H // 2, W // 2), PC)):
        o.append(limpia_plano(coef[a:b].reshape(f), var[a:b].reshape(f), w[a:b].reshape(f), **p).ravel())
    return np.concatenate(o)
