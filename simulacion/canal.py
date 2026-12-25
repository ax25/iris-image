"""Canal HF de Watterson (dos caminos iguales, dispersion Doppler gaussiana) + ruido."""
import numpy as np
from iris.modem import FS, filtro
CANALES = {"sin fading": (0, 0), "tranquilo": (.5, .1), "moderado": (1, .5), "perturbado": (2, 1)}
def _gan(n, dop, rng):
    fs = 50; m = int(n / FS * fs) + 400; f = np.fft.fftfreq(m, 1 / fs); s = dop / 2
    g = np.fft.ifft(np.fft.fft(rng.normal(size=m) + 1j * rng.normal(size=m)) * np.exp(-f ** 2 / (4 * s * s)))
    g /= np.sqrt(np.sum(np.exp(-f ** 2 / (2 * s * s))) / m * 2)
    t = np.arange(n) / FS * fs + 100
    return np.interp(t, np.arange(m), g.real) + 1j * np.interp(t, np.arange(m), g.imag)
def pasa(x, canal, snr_pep, semilla=0, cfo=0., ppm=0., antes=0.):
    """x: analitica. snr_pep: potencia de pico (PEP) / ruido en 2,5 kHz, dB."""
    rng = np.random.default_rng(semilla); ms, dop = CANALES[canal]
    pep = np.quantile(abs(x) ** 2, .9999)
    x = np.r_[np.zeros(int(antes * FS), complex), x, np.zeros(FS // 2, complex)]
    if ppm:
        t = np.arange(int(len(x) * (1 + ppm * 1e-6))) / (1 + ppm * 1e-6)
        X = np.fft.fft(x); X = np.r_[X[:len(x) // 2], np.zeros(7 * len(x)), X[len(x) // 2:]]
        x8 = np.fft.ifft(X) * 8; x = np.interp(t, np.arange(len(x8)) / 8, x8.real) + 1j * np.interp(t, np.arange(len(x8)) / 8, x8.imag)
    if dop:
        d = int(ms * FS / 1000)
        x = (_gan(len(x), dop, rng) * x + _gan(len(x), dop, rng) * np.r_[np.zeros(d), x[:-d]]) / np.sqrt(2)
    x = x * np.exp(2j * np.pi * cfo * np.arange(len(x)) / FS)
    N = pep * 10 ** (-snr_pep / 10) * FS / 2500
    n = np.sqrt(N / 2) * (rng.normal(size=len(x)) + 1j * rng.normal(size=len(x)))
    return x + filtro(n, 60, 5900)     # solo frecuencias positivas: al tomar la parte real no se pliega ruido
