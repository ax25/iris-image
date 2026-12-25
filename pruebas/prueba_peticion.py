"""Umbral de la peticion corta en canales simulados y falsas alarmas. python -m pruebas.prueba_peticion"""
import numpy as np
from iris import peticion as p
from simulacion import canal
from multiprocessing import Pool
from iris.modem import FS
X = None
def uno(a):
    global X
    c, s, k = a
    if X is None: X = p.emision("F4XYZ", "EA3GNU", "REPORT", 11, 3, "595")
    rng = np.random.default_rng(k); df = rng.uniform(-130, 130); ppm = rng.uniform(-100, 100)
    r = canal.pasa(X, c, s, k, antes=1.5 + rng.uniform(0, 1), cfo=df, ppm=ppm).real; mal = 0
    for i in range(0, len(r) - p.VENTANA + FS, FS):                          # como en la aplicacion: 5 s cada segundo
        q = r[i:i + p.VENTANA]; h = p.huella(q)
        if h[0] < p.UMBRAL: continue
        d = p.recibe(q, h)
        if d: return a, 1, (d["call"], d["a"], d["pide"], d["num"], d["snr"], d["rsv"]) == ("F4XYZ", "EA3GNU", "REPORT", 11, 3, "595"), d["snr_mia"]
    return a, 0, True, None
def ruido(k):
    r = np.random.default_rng(k).normal(size=60 * FS); H = [p.huella(r[i:i + p.VENTANA]) for i in range(0, 55 * FS, FS)]
    return [h[0] for h in H], sum(p.recibe(r[i * FS:i * FS + p.VENTANA], h) is not None for i, h in enumerate(H) if h[0] > p.UMBRAL)
if __name__ == "__main__":
    print("copias", p.MP.ncop, "dura", round(len(p.emision("EA3GNU", "F4XYZ", "PSE AGN", 11, 3)) / FS, 1), "s")
    with Pool(12) as P:
        R = P.map(uno, [(c, s, k) for c in ("sin fading", "moderado", "perturbado") for s in (-6, -3, 0, 3, 6) for k in range(24)], chunksize=2)
        for c in ("sin fading", "moderado", "perturbado"):
            for s in (-6, -3, 0, 3, 6):
                v = [r for r in R if r[0][:2] == (c, s)]; m = [r[3] for r in v if r[1]]
                print(f"{c:11} {s:3} dB: {sum(r[1] for r in v)}/24, erroneas {sum(not r[2] for r in v)}, SNR medida {np.mean(m) if m else 0:.1f}")
        U = P.map(ruido, range(12)); h = np.concatenate([u[0] for u in U])
        print("ruido: huella 99 %% %.1f, maximo %.1f, por encima del umbral %d de %d, peticiones falsas %d" % (np.quantile(h, .99), h.max(), (h > p.UMBRAL).sum(), len(h), sum(u[1] for u in U)))
