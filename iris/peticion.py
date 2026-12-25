"""Mensaje corto: unos 3 s sin foto. Pide una imagen (HD o repetida) o da el informe de recepcion: de quien, a quien, numero de imagen, SNR y RSV.

Usa las mismas portadoras que la imagen, con otros pilotos (no se confunden) y el mensaje repetido 15 veces.
"""
import numpy as np
from . import modem
from .modem import ALF, CP, FS, K0, KC, NCALL, NK, NS, NU, PB, bits, conv, crc, ent, filtro, viterbi
TIPOS = ("", "PSE HD", "PSE AGN", "REPORT")      # hasta 8

N = 125                                # simbolos: 3 s
NB = 3 + 2 * NCALL * 6 + 3 + 1 + 8 + 1 + 6 + 1 + 10 + 16     # version, de, a, que, hay num, num, hay snr, snr, hay rsv, rsv, CRC
NC = (NB + KC - 1) * 2                 # celdas QPSK por copia


class _Mapa:
    def __init__(s):
        rng = np.random.default_rng(7301); n, k = np.mgrid[:N, :NK]; s.n = N
        s.pil = (k - 4 * n) % 12 == 0
        s.p = np.where(s.pil, PB * np.exp(.5j * np.pi * rng.integers(0, 4, (N, NK))), 0)
        d = np.flatnonzero(~s.pil.ravel()); s.ncop = len(d) // NC            # cada copia, en su trozo de tiempo
        s.cop = [rng.permutation(d[i * NC:(i + 1) * NC]) for i in range(s.ncop)]
MP = _Mapa()


def codifica(de, a, pide, num=None, snr=None, rsv=None):
    b = bits(0, 3)
    for c in (de, a):
        c = c.upper().strip()
        if not c or len(c) > NCALL or any(x not in ALF for x in c): raise ValueError(f"indicativo no valido: {c!r}")
        for x in c.ljust(NCALL): b += bits(ALF.index(x), 6)
    b += bits(TIPOS.index(pide), 3) + [int(num is not None)] + bits(num or 0, 8)
    b += [int(snr is not None)] + bits(min(63, max(0, round(snr or 0) + 10)), 6)
    b += [int(bool(rsv))] + bits(int(rsv or 0), 10)
    return np.array(b + bits(crc(b), 16))

def decodifica(b):
    if ent(b[-16:]) != crc(b[:-16]) or ent(b[:3]): return None
    v = [ent(b[3 + i * 6:9 + i * 6]) for i in range(2 * NCALL)]; q = ent(b[123:126])
    if max(v) >= len(ALF) or not 0 < q < len(TIPOS): return None
    t = "".join(ALF[i] for i in v)
    return dict(call=t[:NCALL].strip(), a=t[NCALL:].strip(), pide=TIPOS[q], num=ent(b[127:135]) if b[126] else None, snr=ent(b[136:142]) - 10 if b[135] else None,
                rsv=f"{ent(b[143:153]):03d}" if b[142] else None)

def emite(de, a, pide, num=None, snr=None, rsv=None, papr=5.0):
    """Senal analitica, potencia media 1."""
    c = 1 - 2 * conv(codifica(de, a, pide, num, snr, rsv)); G = MP.p.astype(complex).ravel()
    for u in MP.cop: G[u] = (c[::2] + 1j * c[1::2]) / np.sqrt(2)
    F = np.zeros((N, NU), complex); F[:, K0:K0 + NK] = G.reshape(N, NK)
    t = np.fft.ifft(F, axis=1) * NU / np.sqrt(NK); s = np.concatenate([t[:, -CP:], t], 1).ravel()
    s = np.r_[np.zeros(60), s, np.zeros(60)]
    for _ in range(4):
        m = abs(s); s = filtro(s * np.minimum(1, np.sqrt(np.mean(m ** 2) * 10 ** (papr / 10)) / np.maximum(m, 1e-9)))
    return s / np.sqrt(np.mean(abs(s) ** 2))

def emision(de, a, pide, num=None, snr=None, rsv=None):
    """Con el indicativo en CW delante; al final lo lleva el propio mensaje."""
    from . import aviso
    x = emite(de, a, pide, num, snr, rsv); p = np.quantile(abs(x), .9999) * aviso.NIVEL
    return np.r_[.7 * p * aviso.cw("DE " + de), aviso._sil(.1), x]


# ---------- receptor
VENTANA, UMBRAL, PILOTOS = 5 * FS, 4., 5.1
def huella(r):
    """Busca 3 s con el ritmo de 24 ms. Devuelve cuanto sobresale, el simbolo en que empieza, el retraso y la fase."""
    x = filtro(r, 300, 2700); m = (len(x) - NU) // NS - 1
    c = x[:-NU] * np.conj(x[NU:]); c /= abs(c) + 1e-12
    g = np.r_[0, np.cumsum(c)]; i = np.arange((m + 1) * NS)[: len(g) - CP]; g = (g[i + CP] - g[i])[:m * NS].reshape(m, NS)
    a = np.r_[np.zeros((1, NS)), np.cumsum(g, 0)]; f = a[N:] - a[:-N] if m > N else a[-1:]
    f = f - f.mean(1, keepdims=True); u, t = np.unravel_index(abs(f).argmax(), f.shape)
    return abs(f[u, t]) / np.sqrt(N * CP), u, t, f[u, t]

def recibe(r, h=None):
    """r: audio a 12 kHz con la peticion entera dentro. Devuelve el dict (con t0 y snr_mia) o None."""
    if len(r) < N * NS + 2 * NS: return None
    _, u, t, g = h or huella(r); x = filtro(2 * r if not np.iscomplexobj(r) else r, 150, 2850); x = np.r_[x, np.zeros(2 * NS)]
    cfo = -np.angle(g) / (2 * np.pi * NU / FS); t = t + CP // 2 - NS; m = len(x) // NS + 1
    Y, _ = modem._dem(x, t, 0, m, cfo, 0); nf = 1 << int(np.ceil(np.log2(m + N))); mejor = (0,)
    FP = np.conj(np.fft.fft(MP.p[:-3] * np.conj(MP.p[3:]), nf, axis=0))
    for d in range(-5, 6):
        Z = Y[:, K0 + d:K0 + d + NK]; dz = Z[:-3] * np.conj(Z[3:]); dz /= np.mean(abs(dz)) + 1e-12
        s = abs(np.fft.ifft(np.fft.fft(dz, nf, axis=0) * FP, axis=0).sum(1))[:m]; j = int(s.argmax())
        if s[j] > mejor[0]: mejor = (s[j], d, j, s[j] / np.median(s))
    _, d, j, q = mejor; cfo += d * FS / NU; t0 = t + j * NS
    recibe.q = q
    if q < PILOTOS: return None
    for _ in range(3):
        Y, ok = modem._dem(x, t0, 0, N, cfo, 0); Y = Y[:, K0:K0 + NK]; Z = Y * np.conj(MP.p)
        cfo += -np.angle((Z[:-3] * np.conj(Z[3:])).sum()) / (2 * np.pi * 3 * NS / FS)
        t0 += np.angle((Z[:-1, :-4] * np.conj(Z[1:, 4:])).sum()) / (2 * np.pi * 4 / NU)
    for dt in (0, -60, 60):                                                 # los pilotos no distinguen saltos de 60 muestras
        Y, ok = modem._dem(x, t0 + dt, 0, N, cfo, 0); Y = Y[:, K0:K0 + NK]; Z = Y * np.conj(MP.p) / PB ** 2; tro = np.zeros(N, int)
        P = np.mean(abs(Y[ok]) ** 2); c = modem.aprende_canal(Z, ok, MP, tro)
        h, v = modem.canal_est(Z, ok, MP, c[2] * PB ** 2 if c else 1, *(c[:2] if c else (2.2, 4e-3)), duda=True); h[~ok] = 0
        n = (c[2] * PB ** 2 + v) * c[3] if c else .5 * P
        z = (np.conj(h) * Y).ravel(); l = np.zeros(2 * NC)
        for u in MP.cop: l[::2] += z[u].real; l[1::2] += z[u].imag
        d = decodifica(viterbi(l))
        if d: return d | dict(t0=float(t0 + dt), snr_mia=round(float(10 * np.log10(max(np.mean(abs(h[ok]) ** 2) / n, 1e-3)))) + 6, cfo=round(float(cfo), 1))
    return None
