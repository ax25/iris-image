"""Martin M1 de referencia, con sincronismo de linea ideal (favorable a la SSTV)."""
import numpy as np
from PIL import Image
from iris.modem import FS, filtro
SY, PO, PX = 4.862e-3, .572e-3, 146.432e-3 / 320
LIN = SY + PO + 3 * (320 * PX + PO)
def emite(rgb):
    im = np.asarray(Image.fromarray(rgb).resize((320, 256), Image.LANCZOS)).astype(float)
    n = int(256 * LIN * FS); t = np.arange(n) / FS; l = np.minimum((t // LIN).astype(int), 255); u = t - l * LIN
    f = np.where(u < SY, 1200., 1500.)
    for j, c in enumerate((1, 2, 0)):
        a = SY + PO + j * (320 * PX + PO); p = np.floor((u - a) / PX).astype(int); g = (p >= 0) & (p < 320)
        f[g] = 1500 + 800 / 255 * im[l[g], p[g], c]
    return np.exp(2j * np.pi * np.cumsum(f) / FS)
def recibe(r, retardo=0.):
    r = filtro(r, 1050, 2550, 100)
    f = np.angle(r[1:] * np.conj(r[:-1])) * FS / 2 / np.pi
    S = np.r_[0, np.cumsum(np.clip(f, 1500, 2300))]; ti = np.arange(len(S)) / FS + .5 / FS
    im = np.zeros((256, 320, 3)); l = np.arange(256)[:, None]
    for j, c in enumerate((1, 2, 0)):
        e = l * LIN + SY + PO + j * (320 * PX + PO) + np.arange(321)[None] * PX + retardo
        im[..., c] = (np.diff(np.interp(e, ti, S), axis=1) / (PX * FS) - 1500) * 255 / 800
    return np.asarray(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).resize((640, 480), Image.BICUBIC))
