"""Prototipo de imagen analogico-digital sobre OFDM para HF (tipo SSTV). Solo numpy.

Los coeficientes DCT de la imagen viajan como amplitudes analogicas en las portadoras;
una cabecera digital repetida lleva indicativo, nivel medio y tabla de escalas.
"""
import numpy as np, zlib

FS = 12000
NU, CP = 240, 48                 # 20 ms utiles + 4 ms de guarda
NS = NU + CP
K0, NK = 6, 49                   # 300..2700 Hz, cada 50 Hz
W, H = 640, 480
PB = np.sqrt(2)                  # refuerzo de pilotos
EY = [0, 3, 8, 18, 40, 80, 150, 280, 640]
EC = [0, 3, 8, 20, 50, 120, 320]
ALF = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-.?"
NCALL = 10
NSNR = 5.0                       # SNR por celda (dB) para la que se reparte la potencia


# ---------- transformada ----------
def _dct(n):
    k = np.arange(n)[:, None]; x = np.arange(n)[None]
    m = np.sqrt(2 / n) * np.cos(np.pi * (2 * x + 1) * k / (2 * n)); m[0] /= np.sqrt(2)
    return m
_D = {n: _dct(n) for n in (640, 480, 320, 240)}
def dct2(a): return _D[a.shape[0]] @ a @ _D[a.shape[1]].T
def idct2(a): return _D[a.shape[0]].T @ a @ _D[a.shape[1]]

def _grupos():
    g, base = [], 0
    for (h, w, e) in ((480, 640, EY), (240, 320, EC), (240, 320, EC)):
        s = 640 / 480
        gu = np.searchsorted(e, np.arange(w), side="right") - 1
        gv = np.searchsorted(e, np.arange(h) * s, side="right") - 1
        n = len(e) - 1
        g.append((base + np.minimum(gv, n - 1)[:, None] * n + np.minimum(gu, n - 1)[None]).ravel())
        base += n * n
    return np.concatenate(g), base
GRP, NG = _grupos()
POS_DC = np.array([0, W * H, W * H + W * H // 4])

def img2coef(rgb):
    r, g, b = [rgb[..., i].astype(float) for i in range(3)]
    y = .299 * r + .587 * g + .114 * b
    cb, cr = (b - y) * .564, (r - y) * .713
    sub = lambda c: (c[::2, ::2] + c[1::2, ::2] + c[::2, 1::2] + c[1::2, 1::2]) / 4
    med = np.array([y.mean(), cb.mean(), cr.mean()])
    c = np.concatenate([dct2(p - m).ravel() for p, m in zip((y, sub(cb), sub(cr)), med)])
    return c, med

def coef2img(c, med):
    n = W * H
    y = idct2(c[:n].reshape(H, W)) + med[0]
    ch = []
    for i in (0, 1):
        a = np.zeros((H, W)); a[:240, :320] = 2 * c[n + i * n // 4: n + (i + 1) * n // 4].reshape(240, 320)
        ch.append(idct2(a) + med[1 + i])        # sobremuestreo en el dominio DCT
    cb, cr = ch
    r = y + cr / .713; b = y + cb / .564
    g = (y - .299 * r - .114 * b) / .587
    return np.clip(np.round(np.stack([r, g, b], -1)), 0, 255).astype(np.uint8)


# ---------- cabecera digital: convolucional K=15 r=1/4 + CRC16 ----------
KC = 15; NE = 1 << (KC - 1)
_G = (0o46321, 0o51271, 0o63667, 0o70535)
PC = np.sqrt(2)                  # refuerzo de la cabecera (+3 dB)
def _paridad(x):
    for d in (8, 4, 2, 1): x = x ^ (x >> d)
    return x & 1
NBITS = 8 + NCALL * 6 + 24 + NG * 4 + 16    # 3 bits de formato, 5 de tamano de ficha
FORMATOS = (0, 1)                # 640x480. 0: el reparto va por grupos enteros (la 0.1.0); 1: coeficiente a coeficiente. El resto, reservado
NCOD = (NBITS + KC - 1) * len(_G)
def conv(b):
    s, o = 0, []
    for x in np.r_[b, np.zeros(KC - 1, int)]:
        r = (int(x) << (KC - 1)) | s; o += [int(_paridad(r & g)) for g in _G]; s = r >> 1
    return np.array(o)
_ns = np.arange(NE)
_pr = np.stack([(_ns & (NE // 2 - 1)) << 1, ((_ns & (NE // 2 - 1)) << 1) | 1])
_r = ((_ns >> (KC - 2)) << (KC - 1)) | _pr
_pal = sum(_paridad(_r & g) << i for i, g in enumerate(_G))       # palabra de 4 bits por rama
_sg = np.array([[1 - 2 * ((w >> i) & 1) for i in range(len(_G))] for w in range(16)])
def viterbi(l):
    l = l.reshape(-1, len(_G)); m = np.full(NE, -1e9); m[0] = 0
    tb = np.zeros((len(l), NE), bool); bm = l @ _sg.T
    for t in range(len(l)):
        c = m[_pr] + bm[t][_pal]; tb[t] = c[1] > c[0]; m = np.where(tb[t], c[1], c[0])
    s, o = 0, []
    for t in range(len(l) - 1, -1, -1):
        o.append(s >> (KC - 2)); s = ((s & (NE // 2 - 1)) << 1) | int(tb[t, s])
    return np.array(o[::-1][:-(KC - 1)])
def bits(v, n): return [(int(v) >> i) & 1 for i in range(n - 1, -1, -1)]
def ent(b): return int("".join(map(str, b)), 2)
def crc(b): return zlib.crc32(bytes(int(x) for x in b)) & 0xffff

def cab(call, med, q, nf=0, fmt=1):
    b = bits(fmt, 3) + bits(nf, 5)
    for c in call.upper().ljust(NCALL)[:NCALL]: b += bits(ALF.index(c), 6)
    b += bits(round(med[0]), 8) + bits(round(med[1]) + 128, 8) + bits(round(med[2]) + 128, 8)
    for x in q: b += bits(x, 4)
    return np.array(b + bits(crc(b), 16))
def leecab(b):
    fmt = ent(b[:3])
    if ent(b[-16:]) != crc(b[:-16]) or fmt not in FORMATOS: return None
    nf = ent(b[3:8]); b = b[8:]
    call = "".join(ALF[min(ent(b[i * 6:i * 6 + 6]), len(ALF) - 1)] for i in range(NCALL)).strip()
    b = b[NCALL * 6:]
    med = np.array([ent(b[:8]), ent(b[8:16]) - 128, ent(b[16:24]) - 128], float)
    return call, med, np.array([ent(b[24 + i * 4:28 + i * 4]) for i in range(NG)]), nf, fmt
def q2sig(q): return np.where(q == 0, 0, 2.0 ** (q - 1))


# ---------- mapa de celdas ----------
class Mapa:
    def __init__(s, seg, nf=0):
        """nf: tamano de la ficha en bloques de 16 bits (0 = sin ficha)."""
        s.n = int(round(seg * FS / NS)); rng = np.random.default_rng(7300)
        n, k = np.mgrid[:s.n, :NK]
        s.pil = (k - 4 * n) % 12 == 0
        s.p = np.where(s.pil, PB * np.exp(.5j * np.pi * rng.integers(0, 4, (s.n, NK))), 0)
        libre = ~s.pil
        s.ncop = max(2, int(round(seg / 10)))
        s.cab = []
        for i in range(s.ncop):
            a, b = i * s.n // s.ncop * NK, (i + 1) * s.n // s.ncop * NK
            c = rng.permutation(np.flatnonzero(libre.ravel()[a:b]) + a)[:NCOD // 2]
            s.cab.append(c); libre.ravel()[c] = False
        s.ficha = []; m = (nf * 16 + KC - 1) * len(_G) // 2
        for i in range(s.ncop if nf else 0):       # misma proteccion que la cabecera
            a, b = i * s.n // s.ncop * NK, (i + 1) * s.n // s.ncop * NK
            c = rng.permutation(np.flatnonzero(libre.ravel()[a:b]) + a)[:m]
            s.ficha.append(c); libre.ravel()[c] = False
        d = np.flatnonzero(libre.ravel())
        s.slots = rng.permutation(np.r_[2 * d, 2 * d + 1])     # componente real/imag

def reparto(q, S):
    """Formato 0. Que grupos se envian, con cuanta potencia y cuantas veces (determinista desde q)."""
    sg = q2sig(q); nc = np.bincount(GRP, minlength=NG); N = 10 ** (-NSNR / 10)
    def plan(mu):
        p = np.maximum(0, N * (sg * mu - 1)); cp = np.clip(np.ceil(p / 2), 1, 40) * (p > 0)
        return p, cp.astype(int)
    a, b = 1e-6, 1e6
    for _ in range(80):
        m = np.sqrt(a * b); p, cp = plan(m)
        if (p * nc).sum() > S or (cp * nc).sum() > S: b = m
        else: a = m
    p, cp = plan(a)
    return p * S / (p * nc).sum(), cp

# Formato 1: decide cada coeficiente, no el grupo entero, para que no queden celdas vacias. Los dos extremos tienen que
# llegar al mismo resultado hasta la ultima unidad (un coeficiente de mas correria todos los siguientes): por eso las
# escalas son enteros, en 1/16 de octava, y el nivel se busca en pasos de 1/64.
def _pesos():
    """Para cada frecuencia de cada plano y eje: grupo de abajo y peso (0..256) del de arriba, segun el logaritmo."""
    r = []
    for (h, w, e) in ((480, 640, EY), (240, 320, EC), (240, 320, EC)):
        c = np.log1p([(a + min(b, w) - 1) / 2 for a, b in zip(e, e[1:])]); ejes = []
        for x in (np.log1p(np.arange(h) * 640 / 480), np.log1p(np.arange(w))):
            i = np.clip(np.searchsorted(c, x, side="right") - 1, 0, len(c) - 2)
            ejes.append((i, np.clip(np.rint(256 * (x - c[i]) / (c[i + 1] - c[i])), 0, 256).astype(np.int64)))
        r.append((len(c), *ejes))
    return r
_PESOS = _pesos(); NADA = -9999
def niveles(q):
    """Escala de cada coeficiente en 1/16 de octava: la de su grupo, suavizada hacia los vecinos y con la misma energia por grupo."""
    q = np.asarray(q).astype(np.int64); r, base = [], 0
    for n, (iv, pv), (iu, pu) in _PESOS:
        L = 16 * (q[base:base + n * n].reshape(n, n) - 1); base += n * n
        A = L[:, iu] * (256 - pu) + L[:, iu + 1] * pu
        r.append(((A[iv] * (256 - pv)[:, None] + A[iv + 1] * pv[:, None] + (1 << 15)) >> 16).ravel())
    v = np.concatenate(r); d = 16 * 16; t = 2. ** (np.arange(d) / 8 - 2)                         # v va de -16 a 224
    e = np.bincount(GRP * d + v + 16, minlength=NG * d).reshape(NG, d) @ t / np.bincount(GRP, minlength=NG)
    v = v + np.rint(8 * np.log2(4. ** (q - 1) / e)).astype(np.int64)[GRP]
    return np.where(q[GRP] == 0, NADA, v)
def reparto1(v, S):
    """Formato 1. Potencia y numero de copias de cada coeficiente, desde sus niveles."""
    u, i, nc = np.unique(v, return_inverse=True, return_counts=True); N = 10 ** (-NSNR / 10)
    def plan(m):
        x = np.where(u == NADA, 0, 4 * u + m); p = N * np.maximum(0, 2. ** (np.maximum(x, 0) / 64) - 1)
        return p, (np.clip(np.ceil(p / 2), 1, 40) * (x > 0)).astype(int)
    a, b = -2000, 2000                              # nivel del agua: el mayor con el que caben la potencia y las celdas
    while b - a > 1:
        m = (a + b) // 2; p, cp = plan(m)
        if (p * nc).sum() > S or (cp * nc).sum() > S: b = m
        else: a = m
    p, cp = plan(a)
    return (p * S / max((p * nc).sum(), 1e-30))[i], cp[i]

def escalas(q, fmt):
    """Por cuanto se divide cada coeficiente antes de enviarlo."""
    if fmt == 0: return q2sig(q)[GRP]
    v = niveles(q); return np.where(v == NADA, 0, 2. ** (v / 16))

def asigna(q, mp, fmt=1):
    if fmt == 0:
        p, cp = reparto(q, len(mp.slots)); p, cp = p[GRP], cp[GRP]
    else: p, cp = reparto1(niveles(q), len(mp.slots))
    idx = np.flatnonzero(cp > 0); rep = np.repeat(idx, cp[idx])
    return rep, np.sqrt(p[rep] / cp[rep] / 2), mp.slots[:len(rep)]


# ---------- emisor ----------
def _largo(n):
    """Tamano de FFT rapido, con margen para que el filtro no de la vuelta."""
    n += 1024
    return min(m << max(0, int(np.ceil(np.log2(n / m)))) for m in (1, 3, 5, 9, 15))
def filtro(x, f1=250, f2=2750, t=60):
    n = _largo(len(x)); X = np.fft.fft(x, n); f = np.fft.fftfreq(n, 1 / FS)
    return np.fft.ifft(X * np.clip((f - f1 + t) / t, 0, 1) * np.clip((f2 + t - f) / t, 0, 1))[:len(x)]

def _onda(G):
    F = np.zeros((len(G), NU), complex); F[:, K0:K0 + NK] = G
    t = np.fft.ifft(F, axis=1) * NU / np.sqrt(NK)
    return np.concatenate([t[:, -CP:], t], 1).ravel()
def _recorta(s, papr):
    a = np.sqrt(np.mean(abs(s) ** 2) * 10 ** (papr / 10))
    return s * np.minimum(1, a / np.maximum(abs(s), 1e-9))

GUARDA = 4.                         # dano en la imagen (relativo a la media) desde el que el recorte respeta un numero
def emite(rgb, call, seg=60, papr=6.0, ficha=None, fmt=1):
    """Devuelve la senal analitica (la parte real es el audio), potencia media 1.

    Recortar los picos ensucia todas las portadoras por igual, y unas pocas llevan casi toda la imagen (las formas
    grandes): su error se corrige en cada vuelta y el recorte se queda en las que menos se notan y en las vacias.
    """
    from .ficha import codifica
    fb = codifica(ficha) if ficha else None; nf = 0 if fb is None else len(fb) // 16
    mp = Mapa(seg, nf); c, med = img2coef(rgb)
    v = np.sqrt(np.bincount(GRP, c ** 2, NG) / np.bincount(GRP, minlength=NG))
    q = np.clip(np.round(np.log2(np.maximum(v, 1e-3)) + 1), 0, 15).astype(int)
    G = mp.p.astype(complex).ravel(); rep, amp, sl = asigna(q, mp, fmt); sg = escalas(q, fmt)[rep]
    d = np.zeros(2 * G.size); d[sl] = sg / amp / np.sqrt(np.bincount(rep, minlength=len(c))[rep])     # dano de un error en cada numero
    d = (d / max(np.sqrt(np.mean(d[sl] ** 2)), 1e-12) if len(sl) else d).reshape(-1, 2); d[mp.pil.ravel()] = 1
    for lugar, b in ((mp.cab, cab(call, med, q, nf, fmt)), (mp.ficha, fb)):
        if b is None: continue
        cod = 1 - 2 * conv(b)
        for cc in lugar: G[cc] = (cod[::2] + 1j * cod[1::2]) / np.sqrt(2) * PC; d[cc] = .5
    x = np.zeros(2 * G.size); x[sl] = np.clip(c[rep] / sg, -4, 4) * amp
    G = (G + x[::2] + 1j * x[1::2]).reshape(-1, NK); d = 1 / (1 + (d.reshape(-1, NK, 2) / GUARDA) ** 2); X = G
    for _ in range(12):
        Y = np.fft.fft(_recorta(_onda(X), papr).reshape(-1, NS)[:, CP:], axis=1)[:, K0:K0 + NK] * np.sqrt(NK) / NU
        e = Y * (abs(G) ** 2).sum() / (np.conj(G) * Y).real.sum() - G; X = G + e.real * d[..., 0] + 1j * e.imag * d[..., 1]
    s = _onda(X)
    for _ in range(2): s = filtro(_recorta(s, papr))
    return s / np.sqrt(np.mean(abs(s) ** 2))


# ---------- receptor ----------
def _dem(r, t0, n0, n1, cfo, ppm):
    """FFT de los simbolos n0..n1-1; t0 = inicio (muestras) de la ventana del simbolo 0."""
    n = np.arange(n0, n1); t = t0 + n * NS * (1 + ppm * 1e-6)      # t0 puede ser una lista: uno por simbolo
    ti = np.floor(t).astype(int); fr = t - ti
    ok = (ti >= 0) & (ti + NU - 1 < len(r)); Y = np.zeros((len(n), NU), complex); v = np.flatnonzero(ok)
    if len(v):                                                         # solo los simbolos que han llegado
        m = np.arange(NU); w = -2j * np.pi * cfo / FS
        x = r[ti[v][:, None] + m] * np.exp(w * m); k = np.where(m > 120, m - 240, m)
        Y[v] = np.fft.fft(x, axis=1) * (np.exp(w * ti[v]) * np.sqrt(NK) / NU)[:, None] * np.exp(2j * np.pi / NU * k[None] * fr[v][:, None])
    return Y, ok

def sincroniza(r, mp, verb=False):
    # intervalo de guarda: inicio de simbolo, desfase fraccionario y error de reloj
    c = r[:-NU] * np.conj(r[NU:]); c /= np.mean(abs(c)) + 1e-12; ac = np.r_[0, np.cumsum(c)]
    B = 50; m = len(c) // (NS * B); bl = c[:m * B * NS].reshape(m, B, NS).sum(1)
    mejor = (0,)
    for pp in range(-200, 201, 10):
        dr = np.round((np.arange(m) + .5) * B * NS * pp * 1e-6).astype(int)
        f = bl[np.arange(m)[:, None], (np.arange(NS)[None] + dr[:, None]) % NS].sum(0)
        g = np.cumsum(np.r_[f, f[:CP]]); g = g[CP - 1:CP - 1 + NS] - np.r_[0, g[:NS - 1]]
        j = int(abs(g).argmax())
        if abs(g[j]) > mejor[0]: mejor = (abs(g[j]), j, g[j], pp)
    _, t, gg, ppm0 = mejor; cfo = -np.angle(gg) / (2 * np.pi * NU / FS)
    def guarda(t0, ppm):
        """Correlacion del intervalo de guarda si la ventana empieza en t0."""
        i = np.round(t0 + np.arange(mp.n) * NS * (1 + ppm * 1e-6)).astype(int) - CP // 2
        i = i[(i >= 0) & (i + CP < len(ac))]; return abs((ac[i + CP] - ac[i]).sum())
    Y, ok = _dem(r, t + CP // 2, 0, len(r) // NS, cfo, ppm0)
    L = len(Y) + mp.n; nf = 1 << int(np.ceil(np.log2(L)))
    dp = mp.p[:-3] * np.conj(mp.p[3:]); FP = np.conj(np.fft.fft(dp, nf, axis=0))
    best = (0,)
    for d in range(-5, 6):
        Z = Y[:, K0 + d:K0 + d + NK]; dz = Z[:-3] * np.conj(Z[3:])
        s = abs(np.fft.ifft(np.fft.fft(dz, nf, axis=0) * FP, axis=0).sum(1)); j = int(s.argmax())
        if s[j] > best[0]: best = (s[j], d, j if j < nf // 2 else j - nf, s[j] / np.median(s))
    _, d, j, q = best
    cfo += d * FS / NU; t0 = t + CP // 2 + j * NS * (1 + ppm0 * 1e-6); ppm = float(ppm0)
    kk = np.arange(NK)
    for it in range(5):
        Y, ok = _dem(r, t0, 0, mp.n, cfo, ppm); Z = Y[:, K0:K0 + NK] * np.conj(mp.p)
        a = Z[:-3] * np.conj(Z[3:]); cfo += -np.angle(a.sum()) / (2 * np.pi * 3 * NS / FS)
        # retardo medio por tramos: fase entre pilotos separados 4 portadoras (simbolos contiguos)
        e = Z[:-1, :-4] * np.conj(Z[1:, 4:])
        B = 125; m = (len(e) // B) * B
        s = e[:m].reshape(-1, B, NK - 4).sum((1, 2)); 
        dl = np.angle(s) / (2 * np.pi * 4 / NU)              # muestras, +: llega tarde
        w = abs(s); n = (np.arange(len(s)) + .5) * B
        g = w > .2 * w.max()
        if g.sum() > 5 and it > 0:
            A = np.c_[np.ones(g.sum()), n[g] / 1000]; w2 = w[g] / w.max()
            sol = np.linalg.solve(A.T * w2 @ A + np.diag([0, .3]), A.T * w2 @ dl[g])
            t0 += sol[0]; ppm += sol[1] / 1000 / NS * 1e6
        else: t0 += np.angle(s.sum()) / (2 * np.pi * 4 / NU)
        # los pilotos no distinguen saltos de NU/4 muestras; la guarda si
        t0 = max((t0 - 60, t0, t0 + 60), key=lambda v: guarda(v, ppm))
    if verb: print(f"sinc: calidad {q:.1f} desfase {cfo:.2f} Hz reloj {ppm:.1f} ppm inicio {t0/FS:.3f} s")
    return t0, cfo, ppm, q

def sigue_tiempo(r, mp, t0, cfo, ppm, B=25, paso=3, S=3, salto=1.5):
    """Sigue el tiempo tramo a tramo: relojes que derivan y saltos por muestras perdidas o repetidas (audio por internet).

    Para cada tramo de B simbolos puntua cada retraso posible con la guarda y con los pilotos, y busca el camino
    mas verosimil (Viterbi) en el que saltar cuesta: un salto dura; el fading entre dos caminos va y viene. Devuelve el retraso de cada simbolo y su trozo (-1: no vale).
    """
    n = np.arange(mp.n); base = t0 + n * NS * (1 + ppm * 1e-6); nb = max(1, mp.n // B); blo = np.minimum(n // B, nb - 1)
    tau = np.arange(-S * NS, S * NS + 1, paso); M = len(tau)
    c = r[:-NU] * np.conj(r[NU:]) * np.exp(2j * np.pi * cfo * NU / FS); ac = np.r_[0, np.cumsum(c)]; ae = np.r_[0, np.cumsum(abs(c) ** 2)]
    def guarda(t):
        i = np.round(t).astype(int) - CP; v = (i >= 0) & (i + CP < len(ac)); i = np.where(v, i, 0)
        return np.where(v, (ac[i + CP] - ac[i]).real, 0), np.where(v, ae[i + CP] - ae[i], 0)
    suma = lambda x: np.add.reduceat(x, np.arange(nb) * B, axis=0)
    g, e = guarda(base[:, None] + tau); g, e = suma(g), suma(e)
    pts = np.maximum(g, 0) ** 2 / (e / 2 + 1e-9 * (e.max() + 1e-30))
    # pilotos: ventanas cada 24 muestras; las de otro simbolo son las mismas, corridas
    kk = np.exp(-2j * np.pi * 4 / NU * np.arange(-12, 12, paso)); pil = np.zeros((nb, M))
    for o in range(-12, NS - 12, 24):
        Y, v = _dem(r, t0 + o, -S - 1, mp.n + S + 2, cfo, ppm); Y = Y[:, K0:K0 + NK]
        for s in range(-S, S + 1):
            Z = Y[S + 1 + s:S + 1 + s + mp.n] * np.conj(mp.p); x = Z[:-1, :-4] * np.conj(Z[1:, 4:])
            x = np.r_[x, np.zeros((1, NK - 4))]; q = suma(x.sum(1)); w = suma((abs(x) ** 2).sum(1))
            p = np.maximum((q[:, None] * kk).real, 0) ** 2 / (w / 2 + 1e-9 * (w.max() + 1e-30))[:, None]
            j = (o + s * NS + S * NS + np.arange(-12, 12, paso)) // paso; u = (j >= 0) & (j < M)
            pil[:, j[u]] = p[:, u]
    pts = pts + pil; m = pts.max(1); salto = max(25, salto * np.median(m[m > .1 * m.max()]))   # solo cuentan los tramos que han llegado
    while True:
        F = pts[0] - .02 * abs(tau); atras = np.zeros((nb, M), int)
        for b in range(1, nb):
            op = np.stack([np.r_[-1e9, F[:-1]] - 1, F, np.r_[F[1:], -1e9] - 1]); k = op.argmax(0); m = op[k, np.arange(M)]
            j = int(F.argmax()); sa = F[j] - salto > m
            atras[b] = np.where(sa, j, np.clip(np.arange(M) + k - 1, 0, M - 1)); F = np.where(sa, F[j] - salto, m) + pts[b]
        cam = np.zeros(nb, int); cam[-1] = F.argmax()
        for b in range(nb - 1, 0, -1): cam[b - 1] = atras[b, cam[b]]
        d = tau[cam].astype(float); peso = pts[np.arange(nb), cam]; cortes = np.flatnonzero(abs(np.diff(d)) > 2 * paso) + 1
        if len(cortes) <= 5: break
        salto *= 2                                  # tantos no son saltos: es que no hay senal clara
    # el simbolo exacto de cada salto: donde la guarda cambia de preferir un retraso a preferir el otro
    lim = [0]
    for b in cortes:
        a, z = max(lim[-1], (b - 1) * B), min(mp.n, (b + 1) * B); i = np.arange(a, z)
        dif = np.cumsum(guarda(base[i] + d[b - 1])[0] - guarda(base[i] + d[b])[0]); lim.append(a + int(dif.argmax()) + 1)
    lim.append(mp.n); ini = np.r_[0, cortes, nb]; ret = np.zeros(mp.n); tro = np.zeros(mp.n, int); xb = (np.arange(nb) + .5) * B
    for u in range(len(ini) - 1):
        bs = np.arange(ini[u], ini[u + 1]); m = len(bs); w = np.minimum(peso[bs] / 30, 1) + 1e-3
        D = np.diff(np.eye(m), 2, axis=0) if m > 2 else np.zeros((1, m)); D1 = np.diff(np.eye(m), axis=0) if m > 1 else np.zeros((1, m))
        y = np.linalg.solve(np.diag(w) + 60 * D.T @ D + .02 * D1.T @ D1, w * d[bs]); i = np.arange(lim[u], lim[u + 1])
        ret[i] = np.interp(i, xb[bs], y); tro[i] = u
        if m > 1:                                                           # en los extremos, seguir la pendiente
            for q, w0, p in ((i < xb[bs[0]], xb[bs[0]], y[1] - y[0]), (i > xb[bs[-1]], xb[bs[-1]], y[-1] - y[-2])): ret[i[q]] += (i[q] - w0) * p / B
    # afinar por trozos con la fase entre pilotos
    for _ in range(2):
        Y, v = _dem(r, t0 + ret, 0, mp.n, cfo, ppm); Z = Y[:, K0:K0 + NK] * np.conj(mp.p); x = (Z[:-1, :-4] * np.conj(Z[1:, 4:])).sum(1); x = np.where(np.diff(tro), 0, x)
        for u in range(len(ini) - 1): ret[tro == u] += np.angle(x[tro[:-1] == u].sum()) / (2 * np.pi * 4 / NU)
    a = (Z[:-3] * np.conj(Z[3:])).sum(1); cfo += -np.angle(a[tro[:-3] == tro[3:]].sum()) / (2 * np.pi * 3 * NS / FS)
    for l in lim[1:-1]: tro[max(0, l - 1):l + 1] = -1
    return ret, tro, cfo

def _corr(dn, dk, dop, tau):
    """Parecido del canal entre dos celdas separadas dn simbolos y dk portadoras; dop: 2 sigma en Hz, tau: ancho en s."""
    return np.exp(-2 * (np.pi * dop / 2 * dn * NS / FS) ** 2) * np.sinc(dk * 50 * tau)

ADAPTA = True
def aprende_canal(Z, ok, mp, tro, L=24, rt=None):
    """Elige la variacion, los ecos y el ruido que mejor explican los pilotos (maxima verosimilitud).

    Devuelve dop, tau, ruido/senal por celda de datos y potencia de senal.
    """
    v = [a for a in range(0, mp.n - L + 1, L) if ok[a:a + L].all() and tro[a] == tro[a + L - 1] >= 0]
    if rt is not None: v = [a for a in v if rt[a:a + L].max() < 2]      # sin los golpes de ruido
    if len(v) < 4: return None
    pn, pk = np.nonzero(mp.pil[:L]); y = np.array([Z[a:a + L][pn, pk] for a in v]); mejor = (-1e99,)      # L es multiplo de 3: mismo dibujo
    q = np.mean(abs(y) ** 2, 1); q /= q.mean(); y = y / np.sqrt(np.maximum(q, .1))[:, None]; m = len(pn)
    for dop in (.6, 1.2, 2.2, 3.5, 5.):
        for tau in (2e-3, 4e-3, 5e-3):
            l, U = np.linalg.eigh(_corr(pn[:, None] - pn, pk[:, None] - pk, dop, tau)); l = np.maximum(l, 0); e = np.mean(abs(y @ U) ** 2, 0)
            for r in 10 ** (np.arange(-30, 21, 2) / 10):                    # ruido/senal en los pilotos
                g = l + r; p = np.mean(e / g); f = -m * np.log(p) - np.log(g).sum()
                if f > mejor[0]: mejor = (f, dop, tau, r, p)
    return mejor[1:]

def canal_est(Z, ok, mp, N, dop=1.2, tau=4.0e-3, V=12, tro=None, duda=False, rt=None):
    """Interpolador LMMSE 2D a partir de los pilotos. rt: ruido de cada simbolo, relativo a N (None: todos igual)."""
    out = np.zeros((mp.n, NK), complex); cache = {}; dudas = np.zeros(mp.n)
    T = NS / FS
    R = lambda dn, dk: _corr(dn, dk, dop, tau)
    k = np.arange(NK)
    ini, fin = np.zeros(mp.n, int), np.full(mp.n, mp.n)
    if tro is not None:                             # no mezclar pilotos de los dos lados de un salto
        for u in range(tro.max() + 1):
            i = np.flatnonzero(tro == u)
            if len(i): ini[i], fin[i] = i[0], i[-1] + 1
    for n in range(mp.n):
        if tro is not None and tro[n] < 0: continue
        a, b = max(ini[n], n - V), min(fin[n], n + V + 1); key = (n % 3, n - a, b - n)
        if key not in cache:
            pn, pk = np.nonzero(mp.pil[a:b])
            C = R(pn[:, None] - pn[None], pk[:, None] - pk[None])
            K = R(pn[:, None] - (n - a), pk[:, None] - k[None]); w = None
            if rt is None: w = np.linalg.solve(C + np.eye(len(pn)) * N / PB ** 2, K)
            cache[key] = (pn, pk, C, K, w)
        pn, pk, C, K, w = cache[key]
        if rt is not None: w = np.linalg.solve(C + np.diag(rt[a:b][pn] * N / PB ** 2), K)
        dudas[n] = 1 - (K * w).sum(0).mean()
        out[n] = (Z[a:b][pn, pk]) @ w
    if not duda: return out
    return out, np.median(dudas) if rt is None else dudas     # varianza que queda en h, relativa a su potencia (con rt, la de cada simbolo)

TV = 2.                             # simbolos: suavizado del ruido en el tiempo
IGUALA = (.05, .3)                  # desigualdad (eficaz, relativa) desde la que se corrige: por portadora, en el tiempo
def ruido_desigual(Y, ok, mp, tro):
    """Como se reparte el ruido, medido en los pilotos: (ganancia por portadora que lo iguala, ruido relativo de cada simbolo).

    Cada parte es None si no es claramente desigual: con ruido parejo lo medido es azar, y corregirlo estropea la imagen.
    El ruido de cada simbolo no se aplica como ganancia (el canal dejaria de ser suave): se usa como peso.
    """
    Z = Y * np.conj(mp.p) / PB ** 2; P = np.mean(abs(Y[ok]) ** 2); h = canal_est(Z, ok, mp, .3, tro=tro)
    u = mp.pil & ok[:, None]; k = np.arange(NK); e2 = np.where(u, abs(Y - h * mp.p) ** 2, 0); m = u.sum(0)
    v = np.exp(-.5 * ((k[:, None] - k) / 3) ** 2); N = (v @ e2.sum(0)) / (v @ m + 1e-9) + 1e-3 * P
    g = None
    if np.std(N) > IGUALA[0] * np.mean(N): g = 1 / np.sqrt(N / np.exp(np.mean(np.log(N))))   # ecualizadores, ruido con color, silbidos
    e = (e2 / N).sum(1); m = u.sum(1).astype(float); m0 = e.sum() / m.sum()
    f = np.exp(-.5 * (np.arange(-int(4 * TV), int(4 * TV) + 1) / TV) ** 2); c = lambda x: np.convolve(x, f, "same")
    T = (c(e) / m0 + 6) / (c(m) + 6)                # el 6 evita fiarse de pocos pilotos
    if np.std(T[ok]) <= IGUALA[1]: return g, None
    return g, np.maximum(T / np.median(T[ok]), .1)  # golpes de ruido, CAG del receptor

# ---------- sumar repeticiones ----------
# Una "toma" guarda lo que dijo una recepcion de cada coeficiente: A = suma ponderada y B = certeza (1/varianza),
# en unidades de la escala que manda la cabecera. Dos tomas de la misma imagen se suman sin mas, duren lo que duren.
def misma(t, u):
    """(parecido, novedad) de la toma t respecto a u. parecido ~1: misma imagen, ~0: otra. novedad ~0: es el mismo audio."""
    x = u["A"] / (u["B"] + 1); e = (t["B"] * x ** 2).sum(); p = (t["A"] * x).sum()
    v = (t["B"] > .05) & (u["B"] > .05)
    if e < 1e-9 or v.sum() < 500: return 0., 1.
    b = t["B"] > 1e-6; s2 = max(1, ((t["A"][b] ** 2 / t["B"][b]).sum() - p * p / e) / b.sum())   # lo que de verdad no cuadra, por si el ruido esta mal medido
    if p / np.sqrt(e * s2) < 12 or p > 3 * e: return 0., 1.                 # lo que daria el ruido solo, o numeros disparados
    d = t["A"][v] / t["B"][v] - u["A"][v] / u["B"][v]
    return p / e, float(np.median(d ** 2 / (1 / t["B"][v] + 1 / u["B"][v])) / .455)

def suma_tomas(t, previas):
    """Las tomas de previas que son la misma imagen y no el mismo audio."""
    v = []
    for u in previas:
        if u["call"] != t["call"] or u.get("fmt", 0) != t["fmt"] or not (np.array_equal(u["med"], t["med"]) and np.array_equal(u["qq"], t["qq"])): continue
        if misma(t, u)[0] > .35 and all(misma(o, u)[1] > .3 for o in [t] + v): v.append(u)
    return v

def recibe(r, seg=60, verb=False, limpia=True, previas=()):
    """r: audio real o senal analitica a 12 kHz. Devuelve (imagen, info)."""
    mp = Mapa(seg)
    if not np.iscomplexobj(r):
        r = 2 * r                      # el filtro solo deja pasar frecuencias positivas
    r = filtro(r, 150, 2850); r = np.r_[r, np.zeros(NS * 4)]
    t0, cfo, ppm, q = sincroniza(r, mp, verb)
    ret, tro, cfo = sigue_tiempo(r, mp, t0, cfo, ppm)
    Y, ok = _dem(r, t0 + ret, 0, mp.n, cfo, ppm); Y = Y[:, K0:K0 + NK]; ok &= tro >= 0; t0 += ret[0]
    g, rt = ruido_desigual(Y, ok, mp, tro)
    if g is not None: Y = Y * g
    Z = Y * np.conj(mp.p) / PB ** 2
    P = np.mean(abs(Y[ok]) ** 2); N = .3 * P; pt = 1.        # pt: ruido de cada simbolo respecto a N
    c = aprende_canal(Z, ok, mp, tro, rt=rt) if ADAPTA else None
    if c and c[2] * PB ** 2 > .4:                   # con mucha senal, lo aprendido no mejora al ajuste fijo
        dop, tau, r0, p = c; r0 *= PB ** 2
        h, u = canal_est(Z, ok, mp, r0, dop, tau, tro=tro, duda=True, rt=rt); um = u if rt is None else np.median(u[ok])
        N = (r0 + um) * p                           # ruido mas lo que no se sabe del canal
        if rt is not None: pt = (r0 * rt + u) / (r0 + um)
    else:
        if rt is not None: pt = rt
        for _ in range(3):
            h = canal_est(Z, ok, mp, N / P, tro=tro, rt=rt)
            res = np.mean((abs(Y - h * mp.p) ** 2 / np.reshape(pt, (-1, 1)))[mp.pil & ok[:, None]])
            N = np.clip(res * 1.25, 1e-3 * P, P)
    snr = 10 * np.log10(max(np.mean(abs(h[ok]) ** 2) / N, 1e-3))
    h[~ok] = 0; pt = np.reshape(pt, (-1, 1)); z = (np.conj(h) * Y / pt).ravel(); h2 = (abs(h) ** 2 / pt).ravel()
    def bloque(copias, lee):
        """Suma copias, de la mejor a la peor, hasta que el CRC cuadra."""
        l = np.zeros(2 * len(copias[0]))
        for u, cc in enumerate(sorted(copias, key=lambda c: -h2[c].mean()), 1):
            l[::2] += z[cc].real; l[1::2] += z[cc].imag
            r = lee(viterbi(l))
            if r is not None: return r, u
        return None, u
    info, usadas = bloque(mp.cab, leecab)
    d = dict(t0=t0, snr=snr, cfo=cfo, ppm=ppm, saltos=int(tro.max()), canal=c and c[:2], calidad=q, copias=usadas, recibido=ok.mean(), ok=bool(info), h=h)
    def mide(qq, mp, fmt):
        rep, amp, sl = asigna(qq, mp, fmt); n = len(GRP); hh = h2[sl // 2]
        y = np.where(sl % 2, z[sl // 2].imag, z[sl // 2].real)
        d["enviados"] = len(np.unique(rep)) / n
        return dict(A=np.bincount(rep, amp * y, n) / (N / 2), B=np.bincount(rep, amp ** 2 * hh, n) / (N / 2))
    toma, vistas = None, []
    for u in () if info else previas:          # cabecera perdida: sera una repeticion de algo ya recibido?
        uf = u.get("fmt", 0); k = (u["call"], tuple(np.ravel(u["med"])), tuple(u["qq"]), u["nf"], uf)
        if k in vistas or len(vistas) == 4: continue
        vistas.append(k); t = mide(u["qq"], Mapa(seg, u["nf"]), uf)
        if misma(t, u)[0] > .35: info, toma = (u["call"], u["med"], u["qq"], u["nf"], uf), t; d["ok"] = d["por_repeticion"] = True; break
    if not info: return None, d
    call, med, qq, nf, fmt = info; d["fmt"] = fmt; d["call"] = call; d["ficha_enviada"] = nf > 0; d["ficha"] = None
    if nf:
        from .ficha import decodifica
        mp = Mapa(seg, nf); d["ficha"], d["copias_ficha"] = bloque(mp.ficha, decodifica)
    sg = escalas(qq, fmt); toma = toma or mide(qq, mp, fmt); toma |= dict(call=call, med=med, qq=qq, nf=nf, fmt=fmt)
    otras = suma_tomas(toma, previas); d["toma"], d["suma"] = toma, 1 + len(otras)
    A, B = (sum(t[k] for t in [toma] + otras) for k in "AB")
    d["w"] = B / (B + 1)                            # fiabilidad de cada coeficiente, 0..1
    d["coef"] = A / (B + 1) * sg; d["med"] = med
    d["var"] = d["w"] / (B + 1) * sg ** 2           # varianza de ruido que queda en coef
    d["cruda"] = coef2img(d["coef"], med)
    if not limpia: return d["cruda"], d
    from .limpieza import limpiar
    return coef2img(limpiar(d["coef"], d["var"], d["w"]), med), d
