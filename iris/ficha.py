"""Ficha basica: datos digitales protegidos que acompanan a la imagen y se muestran debajo."""
import json, math, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo
from .modem import ALF, bits, ent, crc

CAMPOS = ("destino", "locator", "rsv", "hora", "watts", "ref", "snr", "pide", "num", "nombre")
LETRAS = " ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÓÚÜÑÇÀÈÒÏ-'.0123456789"      # para el nombre, 6 bits
PIDE = ("", "PSE HD", "PSE AGN")       # peticiones al corresponsal; hasta 8
def _lista(t, n, que):
    t = t.upper().strip()
    if len(t) > n or any(c not in ALF for c in t): raise ValueError(f"{que}: maximo {n} caracteres de «{ALF.strip()}»: {t!r}")
    b = bits(len(t), 4)
    for c in t: b += bits(ALF.index(c), 6)
    return b
def _loc(l):
    l = l.upper().strip()
    if len(l) not in (4, 6) or not ("A" <= l[0] <= "R" and "A" <= l[1] <= "R" and l[2:4].isdigit() and all("A" <= c <= "X" for c in l[4:])):
        raise ValueError(f"locator no valido: {l!r}")
    o = lambda c: ord(c) - 65
    b = [int(len(l) == 6)] + bits(((o(l[0]) * 18 + o(l[1])) * 10 + int(l[2])) * 10 + int(l[3]), 15)
    return b + (bits(o(l[4]) * 24 + o(l[5]), 10) if len(l) == 6 else [])

def codifica(f):
    """f: dict con cualquiera de CAMPOS. hora: 'ahora' o 'AAAA-MM-DD HH:MM' UTC. num: 0-255. Lo ausente no ocupa."""
    mal = set(f) - set(CAMPOS)
    if mal: raise ValueError(f"campos desconocidos: {mal}")
    f = {k: v for k, v in f.items() if v not in (None, "")}
    if not f: return None
    b = [int(c in f) for c in CAMPOS]
    if "destino" in f: b += _lista(f["destino"], 10, "destino")
    if "locator" in f: b += _loc(f["locator"])
    if "rsv" in f:
        if not (str(f["rsv"]).isdigit() and len(str(f["rsv"])) == 3): raise ValueError("rsv: tres cifras, p. ej. 595")
        b += bits(int(f["rsv"]), 10)
    if "hora" in f:
        g = time.gmtime() if f["hora"] == "ahora" else time.strptime(f["hora"], "%Y-%m-%d %H:%M")   # ValueError si no es valida
        if not 2024 <= g.tm_year < 2056: raise ValueError("hora: fecha fuera de 2024-2055")
        b += bits(g.tm_year - 2024, 5) + bits(g.tm_mon, 4) + bits(g.tm_mday, 5) + bits(g.tm_hour * 60 + g.tm_min, 11)
    if "watts" in f: b += bits(min(63, max(0, round(10 * math.log10(f["watts"] * 1000)))), 6)
    if "ref" in f: b += _lista(f["ref"], 12, "ref")
    if "snr" in f: b += bits(min(63, max(0, round(f["snr"]) + 10)), 6)      # -10..53 dB, la que mido yo
    if "pide" in f:
        if f["pide"] not in PIDE[1:]: raise ValueError(f"pide: una de {PIDE[1:]}")
        b += bits(PIDE.index(f["pide"]), 3)
    if "num" in f:
        if not 0 <= int(f["num"]) <= 255: raise ValueError("num: de 0 a 255")
        b += bits(int(f["num"]), 8)
    if "nombre" in f:
        t = f["nombre"].upper().strip()
        if len(t) > 12 or any(c not in LETRAS for c in t): raise ValueError(f"nombre: maximo 12 letras: {t!r}")
        b += bits(len(t), 4)
        for c in t: b += bits(LETRAS.index(c), 6)
    b += [0] * (-len(b) % 16)
    return np.array(b + bits(crc(b), 16))

def decodifica(b):
    """Devuelve el dict, o None si el CRC no cuadra."""
    if ent(b[-16:]) != crc(b[:-16]): return None
    p = 0
    def r(n):
        nonlocal p; v = ent(b[p:p + n]); p += n; return v
    lis = lambda: "".join(ALF[min(r(6), len(ALF) - 1)] for _ in range(r(4)))
    hay = [r(1) for _ in CAMPOS]; f = {}
    if hay[0]: f["destino"] = lis()
    if hay[1]:
        l6 = r(1); v = r(15); f["locator"] = chr(65 + v // 1800) + chr(65 + v // 100 % 18) + f"{v % 100:02d}"
        if l6: v = r(10); f["locator"] += chr(65 + v // 24).lower() + chr(65 + v % 24).lower()
    if hay[2]: f["rsv"] = f"{r(10):03d}"
    if hay[3]: a, k, d, m = r(5), r(4), r(5), r(11); f["hora"] = f"{a + 2024}-{k:02d}-{d:02d} {m // 60:02d}:{m % 60:02d}"
    if hay[4]: w = 10 ** (r(6) / 10 - 3); f["watts"] = float(f"{w:.1g}") if w < 1 else float(f"{w:.2g}")
    if hay[5]: f["ref"] = lis()
    if hay[6]: f["snr"] = r(6) - 10
    if hay[7]: v = r(3); f["pide"] = PIDE[v] if v < len(PIDE) else f"request {v}"
    if hay[8]: f["num"] = r(8)
    if hay[9]: f["nombre"] = "".join(LETRAS[min(r(6), len(LETRAS) - 1)] for _ in range(r(4))).title()
    return f

def _latlon(l):
    l = l.upper(); o = lambda c: ord(c) - 65
    lon, lat = o(l[0]) * 20 - 180 + int(l[2]) * 2, o(l[1]) * 10 - 90 + int(l[3])
    return (lat + o(l[5]) / 24 + 1 / 48, lon + o(l[4]) / 12 + 1 / 24) if len(l) == 6 else (lat + .5, lon + 1)
def distancia_rumbo(desde, hasta):
    """km y rumbo en grados desde un locator hacia otro."""
    (a, x), (b, y) = [[math.radians(v) for v in _latlon(l)] for l in (desde, hasta)]; d = y - x
    c = math.sin(a) * math.sin(b) + math.cos(a) * math.cos(b) * math.cos(d)
    r = math.atan2(math.sin(d) * math.cos(b), math.cos(a) * math.sin(b) - math.sin(a) * math.cos(b) * math.cos(d))
    return 6371 * math.acos(max(-1, min(1, c))), math.degrees(r) % 360

def _fo(n, neg=True):
    for p in (("arialbd.ttf" if neg else "arial.ttf"), "DejaVuSans.ttf"):
        try: return ImageFont.truetype(p, n)
        except OSError: pass
    return ImageFont.load_default()
def franja(img, info, mi_locator=None):
    """Imagen recibida con la ficha debajo. info: el segundo valor que devuelve modem.recibe."""
    f = info.get("ficha") or {}; h, w = img.shape[:2]; o = Image.new("RGB", (w, h + 76), (18, 24, 32)); o.paste(Image.fromarray(img), (0, 0)); d = ImageDraw.Draw(o)
    d.text((12, h + 8), info["call"] + (f"  >  {f['destino']}" if "destino" in f else ""), font=_fo(26), fill=(255, 214, 64))
    if "hora" in f: d.text((w - 12, h + 13), f["hora"] + " UTC", font=_fo(18, 0), fill=(225, 230, 235), anchor="ra")
    t = []
    if "nombre" in f: t.append(f["nombre"])
    if "num" in f: t.append(f"Image {f['num']}")
    if "rsv" in f: t.append("RSV " + f["rsv"])
    if "locator" in f:
        t.append(f["locator"])
        if mi_locator: km, r = distancia_rumbo(mi_locator, f["locator"]); t.append(f"{km:.0f} km, bearing {r:.0f}°")
    if "watts" in f: t.append(f"{f['watts']:g} W")
    if "ref" in f: t.append(f["ref"])
    if "snr" in f: t.append(f"receiving you at {f['snr']} dB")
    if "pide" in f: t.append(f["pide"])
    if info.get("ficha_enviada") and info.get("ficha") is None: t = ["Details not received"]
    d.text((12, h + 46), "   ·   ".join(t), font=_fo(18, 0), fill=(225, 230, 235))
    return o
def guarda(ruta, img, info, mi_locator=None):
    """PNG con la franja y los datos dentro del archivo."""
    m = PngInfo(); m.add_itxt("sstv", json.dumps(dict(indicativo=info["call"], ficha=info.get("ficha"), snr_media_dB=round(float(info["snr"]), 1), desfase_Hz=round(float(info["cfo"]), 1)), ensure_ascii=False))
    franja(img, info, mi_locator).save(ruta, pnginfo=m)
