"""Paisajes dibujados por codigo, para probar y ensenar el programa sin usar fotos de nadie.  python -m pruebas.fotos_prueba carpeta"""
import functools
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# cielo arriba, cielo abajo, sol, montes (de lejos a cerca), agua
TEMAS = {
    "montana": ((38, 72, 130), (250, 190, 140), (255, 236, 200), ((128, 128, 165), (84, 92, 130), (44, 58, 84), (20, 30, 44)), False, 3),
    "bosque": ((120, 170, 200), (225, 235, 225), (255, 255, 245), ((130, 165, 160), (80, 125, 105), (44, 88, 62), (18, 46, 30)), False, 8),
    "lago": ((60, 40, 110), (255, 150, 90), (255, 225, 150), ((120, 80, 130), (80, 52, 100), (45, 32, 66)), True, 5),
    "duna": ((70, 140, 200), (250, 225, 180), (255, 250, 225), ((226, 176, 116), (205, 145, 84), (170, 105, 56), (120, 66, 34)), False, 12),
}


def _ruido(n, rng, octavas=7):
    y = np.zeros(n)
    for o in range(octavas):
        k = 2 ** (o + 1) + 1
        y += np.interp(np.linspace(0, k - 1, n), np.arange(k), rng.normal(size=k)) / 1.9 ** o
    return y


@functools.lru_cache
def imagen(tema):
    ar, ab, sol, montes, agua, semilla = TEMAS[tema]
    rng = np.random.default_rng(semilla)
    W, H = 640, 480
    t = np.linspace(0, 1, H)[:, None, None] ** .8
    im = Image.fromarray(np.uint8(np.array(ar) * (1 - t) + np.array(ab) * t + np.zeros((H, W, 1))))
    d = ImageDraw.Draw(im)
    sx, sy = int(rng.integers(150, 480)), int(rng.integers(110, 170))
    halo = Image.new("L", (W, H))
    ImageDraw.Draw(halo).ellipse((sx - 70, sy - 70, sx + 70, sy + 70), fill=190)
    im.paste(Image.new("RGB", (W, H), sol), (0, 0), halo.filter(ImageFilter.GaussianBlur(32)))
    d.ellipse((sx - 24, sy - 24, sx + 24, sy + 24), fill=sol)
    for i, c in enumerate(montes):
        base = 215 + i * (150 if agua else 215) / len(montes)
        y = base + _ruido(W, rng) * (34 - 4 * i)
        d.polygon([(0, H), *zip(range(W), y.tolist()), (W, H)], fill=c)
        if i == len(montes) - 1 and tema in ("bosque", "montana"):           # abetos en primer plano
            for x in np.sort(rng.integers(0, W, 46)):
                h = int(rng.integers(24, 74))
                z = y[x] + 14
                for k in range(4):
                    a = z - h + k * h / 4.6
                    d.polygon([(x, a), (x - h * (.07 + .055 * k), a + h / 2.7), (x + h * (.07 + .055 * k), a + h / 2.7)], fill=tuple(int(v * rng.uniform(.8, 1.25)) for v in c))
    a = np.asarray(im).astype(float)
    if agua:
        h = 330
        r = a[h - 1:h - 1 - (H - h):-1]
        o = (np.sin(np.arange(H - h) ** 1.35 / 3) * np.linspace(1, 9, H - h)).astype(int)
        a[h:] = np.stack([np.roll(f, k, 0) for f, k in zip(r, o)]) * .78 + np.array([6, 10, 26])
    a += rng.normal(size=(H, W, 1)) * 3                                        # algo de textura, como una foto
    return np.uint8(np.clip(a, 0, 255))


if __name__ == "__main__":
    for n in TEMAS:
        Image.fromarray(imagen(n)).save(os.path.join(sys.argv[1], n + ".png"))
