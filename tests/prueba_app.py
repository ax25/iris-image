"""Pruebas de la aplicacion, con un Thetis falso y sin sonar ni emitir nada.
python -m tests.prueba_app            todas        python -m tests.prueba_app Recepcion   un grupo
python -m tests.prueba_app ventana    la ventana en el navegador (puerto 47831), con lo mismo falso"""
import base64, importlib.machinery, importlib.util, io, json, os, sys, tempfile, threading, time, unittest, wave
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from iris import motor, equipo, aviso
from simulation import canal
def app():
    l = importlib.machinery.SourceFileLoader("app_hf", os.path.join(AQUI, "app.pyw")); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("app_hf", l)); l.exec_module(m); return m
from tests.fotos_prueba import imagen
def foto(): return imagen("montana")
def url(a=None):
    b = io.BytesIO(); Image.fromarray(foto() if a is None else a).save(b, "PNG"); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

class ThetisFalso:
    def __init__(s, obedece=True, khz=14230, modo="usb"):
        from websockets.sync.server import serve
        s.dicho, s.obedece, s.con, s.khz, s.modo, s.tx = [], obedece, None, khz, modo, False
        s.srv = serve(s.atiende, "127.0.0.1", 0); s.url = f"ws://127.0.0.1:{s.srv.socket.getsockname()[1]}"; threading.Thread(target=s.srv.serve_forever, daemon=True).start()
    def atiende(s, c):
        s.con = c; c.send(f"vfo:0,0,{s.khz * 1000};modulation:0,{s.modo};trx:0,{str(s.tx).lower()};ready;")
        try:
            for m in c:
                for o in m.split(";"):
                    if o.startswith("trx:"):
                        s.dicho.append(o)
                        if s.obedece or "false" in o: s.tx = "true" in o; c.send(f"trx:0,{str(s.tx).lower()};")
        except Exception: pass

class RedFalsa:
    """CAT de Kenwood o rigctld de mentira, por red. calla: la radio no sabe decir si transmite (solo Hamlib)."""
    def __init__(s, tipo, obedece=True, khz=14230, modo="usb", calla=False):
        import socket
        s.tipo, s.obedece, s.khz, s.modo, s.calla, s.tx, s.dicho, s.cs = tipo, obedece, khz, modo, calla, False, [], []
        s.srv = socket.create_server(("127.0.0.1", 0)); s.sitio = "127.0.0.1:%d" % s.srv.getsockname()[1]; threading.Thread(target=s.acepta, daemon=True).start()
    def acepta(s):
        while True: c = s.srv.accept()[0]; s.cs.append(c); threading.Thread(target=s.atiende, args=(c,), daemon=True).start()
    def pon(s, v):
        s.dicho.append(v)
        if s.obedece or not v: s.tx = v
    def atiende(s, c):
        b = b""; fin = b";" if s.tipo == "cat" else b"\n"
        if s.tipo == "cat": c.sendall(b"#Thetis TCP/IP Cat#;")
        try:
            while d := c.recv(200):
                b += d
                while fin in b:
                    o, b = b.split(fin, 1); o = o.decode()
                    if s.tipo == "cat":
                        if o == "IF": c.sendall(f"IF{s.khz * 1000:011d}     +000000000{int(s.tx)}{dict(lsb=1, usb=2, cwu=3)[s.modo]}0000000;".encode())
                        else: s.pon(o == "TX")
                    else:
                        r = f"{s.khz * 1000}" if o == "f" else f"{s.modo.upper()}\n2400" if o == "m" else ("RPRT -11" if s.calla else str(int(s.tx))) if o == "t" else "RPRT 0"
                        if o[0] == "T": s.pon(o == "T 1")
                        c.sendall(r.encode() + b"\n")
        except OSError: pass
    def corta(s): [c.close() if not c.shutdown(2) else 0 for c in s.cs]; s.cs.clear()

class Base(unittest.TestCase):
    def nueva(s, t=None, **aj):
        d = tempfile.mkdtemp(prefix="hf_"); s.toca = []
        with open(os.path.join(d, "ajustes.json"), "w") as f: json.dump(dict(indicativo="N0CALL", locator="JN11", salida="falsa", **({"tci": "ws://127.0.0.1:9"} if t is None else {"tci": t.url} if isinstance(t, ThetisFalso) else {"control": t.tipo, t.tipo: t.sitio}), **aj), f)
        a = app().Api(d)
        def rep(x, nombre, para, avance=lambda v: None):
            s.toca.append((nombre, len(x), t.tx if t else None, float(abs(x).max())))
            for i in range(s.pasos):
                avance(i * .05)
                if para.wait(.05): return False
            return True
        s.pasos = 10; antes = motor.reproduce; motor.reproduce = rep; a._arranca(); s.addCleanup(lambda: (a._cierra(), setattr(motor, "reproduce", antes)))
        if t: s.espera(lambda: a._radio.khz() and a._radio.modo())
        return a
    def espera(s, f, t=15):
        i = time.time()
        while not f():
            if time.time() - i > t: s.fail("no llega")
            time.sleep(.02)

class Emision(Base):
    def fin(s, a): s.espera(lambda: a._tx is None and a._aviso); return a._aviso
    def test_normal(s):
        t = ThetisFalso(); a = s.nueva(t, nivel=50); s.assertEqual(a.emite(url(), {"destino": "CQ", "num": 1, "hora": "ahora"}, 30), {})
        s.assertIn("error", a.emite(url(), {}, 30)); s.assertEqual(s.fin(a), {"ok": "Picture sent"})
        n, l, tx, pico = s.toca[0]; s.assertEqual((n, tx), ("falsa", True)); s.assertAlmostEqual(pico, .45, 2); s.assertEqual(t.dicho[0], "trx:0,true"); s.assertEqual(t.dicho[-1], "trx:0,false"); s.assertFalse(t.tx)
        s.assertEqual([(d["tipo"], d["ficha"]["num"]) for d in a._gal.lista()], [("tx", 1)]); s.assertNotIn("va", a._gal.lista()[0]); s.assertEqual(a._aj["num"], 2)
    def test_parar(s):
        t = ThetisFalso(); a = s.nueva(t); s.pasos = 400; a.emite(url(), {}, 30); s.espera(lambda: s.toca); s.assertEqual([d["va"] for d in a._gal.lista()], ["tx"]); s.assertIsNone(a._gal.enviada(None))
        s.assertEqual(motor.Galeria(a._gal.ruta).lista()[0]["va"], "cancelled")                                        # si el programa muere a medias
        a.para(); s.espera(lambda: a._tx is None); s.assertFalse(t.tx); s.assertEqual([d["va"] for d in a._gal.lista()], ["cancelled"]); s.assertIsNone(a._gal.enviada(None)); s.assertEqual(a._aj["num"], 1); i = a._gal.lista()[0]["id"]
        s.pasos = 3; s.assertEqual(a.emite("g:" + i, {"num": 1}, 30), {}); s.assertEqual(s.fin(a), {"ok": "Picture sent"}); s.assertEqual(a._aj["num"], 2); s.assertEqual(sorted(d.get("va", "") for d in a._gal.lista()), ["", "cancelled"])
    def test_cerrar_suelta(s):
        t = ThetisFalso(); a = s.nueva(t); s.pasos = 400; a.emite(url(), {}, 30); s.espera(lambda: s.toca); a._cierra(); s.assertFalse(t.tx)
    def test_thetis_no_obedece(s):
        t = ThetisFalso(obedece=False); a = s.nueva(t); a.emite(url(), {}, 30); s.assertEqual(s.fin(a), {"error": "The radio did not switch to transmit"}); s.assertEqual(s.toca, []); s.assertEqual(t.dicho[-1], "trx:0,false")
    def test_thetis_corta(s):
        t = ThetisFalso(); a = s.nueva(t); s.pasos = 400; a.emite(url(), {}, 30); s.espera(lambda: s.toca); t.tx = False; t.con.send("trx:0,false;"); s.assertIn("was cut", s.fin(a)["error"]); s.assertEqual([d["va"] for d in a._gal.lista()], ["failed"])
    def test_se_cae_la_conexion(s):
        t = ThetisFalso(); a = s.nueva(t); s.pasos = 400; a.emite(url(), {}, 30); s.espera(lambda: s.toca); t.con.close(); s.assertIn("error", s.fin(a)); s.espera(lambda: not t.tx); s.assertFalse(t.tx)
    def test_previa(s):
        """Se ve lo mejor que puede llegar en cada modo, sin sonar ni tocar la radio ni el registro."""
        t = ThetisFalso(); a = s.nueva(t); a._aj["indicativo"] = ""; o = foto(); rng = np.random.default_rng(1); o = np.uint8(np.clip(o + np.kron(rng.normal(size=(120, 160, 1)), np.ones((4, 4, 1))) * 25, 0, 255)); e = []
        for g in (30, 60):
            r = a.previa(url(o), {"num": "mal"}, g); im = np.asarray(Image.open(io.BytesIO(base64.b64decode(r["png"].split(",")[1])))); s.assertEqual(im.shape, (480, 640, 3)); e.append(np.mean((im - o.astype(float)) ** 2))
        s.assertLess(e[1], e[0]); s.assertLess(e[0], 500); s.assertIn("error", a.previa(url(o), {}, 45)); s.assertEqual((s.toca, t.dicho, a._gal.lista(), a._tx), ([], [], [], None))
    def test_mensaje(s):
        t = ThetisFalso(); a = s.nueva(t); i = a._gal.mete(motor._png(foto()), dict(tipo="rx", t=1, call="F4XYZ", seg=60, snr=3, cfo=0, ficha={"num": 11}, sin_ficha=False, suma=1)); M = dict(a="f4xyz", pide="REPORT", num="11", snr="3", rsv="485")
        for k, v in (("pide", "OTRA"), ("pide", ""), ("rsv", "9x"), ("a", ""), ("a", "CQ"), ("num", "300"), ("snr", "muy")): s.assertTrue(a.mensaje({**M, k: v}, i).get("error"), (k, v))
        s.assertEqual(a.escucha_mensaje(M), {}); s.espera(lambda: a._tx is None); s.assertEqual((s.toca[0][2], len(a._gal.v), t.dicho), (False, 1, [])); s.toca.clear()
        s.assertEqual(a.mensaje(M, i), {}); s.assertEqual(s.fin(a), {"ok": "Message sent"}); s.assertLess(s.toca[0][1], 9 * 12000); s.assertTrue(s.toca[0][2]); s.assertFalse(t.tx); v = a._gal.lista()[0]
        s.assertEqual((v["tipo"], v["msj"], v["img"]), ("tx", dict(a="F4XYZ", pide="REPORT", num=11, snr=3, rsv="485"), i)); s.assertEqual(a._aj["num"], 1); s.assertIsNone(a._imagen("g", v["id"])); s.assertEqual(len(motor.Galeria(a._gal.ruta).v), 2); json.dumps(a.estado(0, 0))
        t.khz = 10130; t.con.send("vfo:0,0,10130000;"); s.espera(lambda: a._radio.khz() == 10130); s.assertIn("outside", a.mensaje({**M, "num": ""}, i)["error"])
    def test_repite(s):
        """Repetir una imagen mia: los mismos pixeles, el mismo numero y sin gastar otro."""
        t = ThetisFalso(); a = s.nueva(t); a.emite(url(), {"destino": "CQ", "num": 1}, 30); s.fin(a); i = a._gal.lista()[0]["id"]; a._aviso = None
        s.assertEqual(a.emite("g:" + i, {"destino": "F4XYZ", "num": 1}, 60), {}); s.fin(a); v, w = a._gal.lista()[0], a._gal.lista()[1]
        s.assertEqual((v["otra"], v["ficha"]["num"], v["ficha"]["destino"], a._aj["num"]), (True, 1, "F4XYZ", 2)); s.assertNotIn("otra", w)
        s.assertTrue((a._rgb("g:" + v["id"]) == a._rgb("g:" + w["id"])).all()); s.assertTrue((a._rgb("g:" + i) == foto()).all())
        r = a._gal.mete(motor._png(foto()), dict(tipo="rx", t=1, call="F4XYZ", seg=60, snr=3, cfo=0, ficha={}, sin_ficha=False, suma=1)); s.assertIn("error", a.emite("g:" + r, {}, 60)); s.assertIn("error", a.emite("g:nada", {}, 60))
    def test_estado(s):
        """Al arrancar vuelve el ultimo diseno, su foto original y los disenos guardados."""
        a = s.nueva(); s.assertEqual((a.inicio()["estado"], a.inicio()["foto"], a.inicio()["disenos"]), (None, False, [])); b = os.urandom(5000); e = {"capas": [{"t": "\u00d1 \u26a1"}]}
        for i in range(0, 5000, 2000): a.guarda_foto(base64.b64encode(b[i:i + 2000]).decode(), i == 0, i + 2000 >= 5000)
        a.guarda_estado({"e": e}); s.assertIn("error", a.guarda_diseno(" ", e, url(), True)); i = a.guarda_diseno("Mi CQ", e, url(), True)["disenos"][0]["id"]; a.guarda_diseno("Otro", e, url(), False)
        a2 = app().Api(a._datos); x = a2.inicio(); s.assertEqual((x["estado"], x["foto"], [(d["nombre"], d["foto"], d["e"]) for d in x["disenos"]]), ({"e": e}, True, [("Mi CQ", True, e), ("Otro", False, e)]))
        for q in ("actual", i): s.assertEqual(open(a2._ruta_foto(q), "rb").read(), b)
        s.assertTrue(a2._imagen("d", i)); s.assertEqual(len(a2.quita_diseno(i)["disenos"]), 1); s.assertTrue(os.path.exists(os.path.join(a._datos, "disenos", "deleted", i + ".json"))); a2.quita_diseno("../x")
        a.guarda_foto("", True, True); s.assertFalse(a.inicio()["foto"])
        open(os.path.join(a._datos, "estado.json"), "w").write("{roto"); s.assertIsNone(app().Api(a._datos).inicio()["estado"])
    def test_no_debe(s):
        for kw, q in ((dict(khz=10130), "outside"), (dict(khz=14349), "outside"), (dict(khz=14102, modo="lsb"), "outside"), (dict(modo="cwu"), "CWU")):
            t = ThetisFalso(**kw); s.assertIn(q, s.nueva(t).emite(url(), {}, 60)["error"]); s.assertEqual(t.dicho, [])
        t = ThetisFalso(); a = s.nueva(t); t.con.send("trx:0,true;"); s.espera(a._radio.transmite); s.assertIn("already", a.emite(url(), {}, 60)["error"]); s.assertEqual(t.dicho, [])
        s.assertIn("does not answer", s.nueva().emite(url(), {}, 60)["error"]); s.assertEqual(s.toca, [])
    def test_campos(s):
        a = s.nueva()
        for k, v in (("destino", "DEMASIADOLARGO"), ("locator", "ZZ99"), ("rsv", "5"), ("watts", "nan"), ("watts", "mucho"), ("num", 300), ("ref", "ñ"), ("nombre", "1" * 13)): s.assertTrue(a.escucha(url(), {k: v}, 60).get("error"), (k, v))
        for i in ("", "ABC", "123", "EA3 GNU", "EA3GNU/P/QRP"): s.assertTrue(a.ajusta({"indicativo": i}).get("error") or not i, i)
        s.assertIn("error", a.escucha(url(np.zeros((10, 10, 3), np.uint8)), {}, 60)); s.assertIn("error", a.ajusta({"tci": "http://x"})); s.assertEqual(s.toca, [])
        a.ajusta({"indicativo": "ea8/n0call"}); s.assertEqual(json.load(open(os.path.join(a._datos, "ajustes.json"), encoding="utf8"))["indicativo"], "EA8/N0CALL")

class Equipos(Base):
    fin = Emision.fin
    def test_normal(s):
        for t in (RedFalsa("cat"), RedFalsa("hamlib"), RedFalsa("hamlib", calla=True)):
            a = s.nueva(t); s.assertEqual((a._radio.khz(), a._radio.modo()), (14230, "usb")); s.assertEqual(a.emite(url(), {}, 30), {}); s.assertEqual(s.fin(a), {"ok": "Picture sent"}); s.assertTrue(s.toca[0][2]); s.assertEqual((t.dicho[0], t.dicho[-1], t.tx), (True, False, False))
    def test_no_debe(s):
        for q in ("cat", "hamlib"):
            for kw, m in ((dict(khz=10130), "outside"), (dict(modo="cwu"), "CWU" if q == "hamlib" else "CW")):
                t = RedFalsa(q, **kw); a = s.nueva(t); s.assertIn(m, a.emite(url(), {}, 60)["error"]); s.assertEqual(t.dicho, [])
                if "khz" in kw: a.ajusta({"plan": "no"}); s.pasos = 2; s.assertEqual(a.emite(url(), {}, 30), {}); s.fin(a)
            t = RedFalsa(q); a = s.nueva(t); t.tx = True; s.espera(a._radio.transmite); s.assertIn("already", a.emite(url(), {}, 60)["error"])
    def test_no_obedece(s):
        for q in ("cat", "hamlib"):
            t = RedFalsa(q, obedece=False); a = s.nueva(t); a.emite(url(), {}, 30); s.assertIn("did not switch", s.fin(a)["error"]); s.assertEqual(s.toca, []); s.assertFalse(t.dicho[-1])
    def test_se_corta(s):
        for q in ("cat", "hamlib"):
            t = RedFalsa(q); a = s.nueva(t); s.pasos = 400; a.emite(url(), {}, 30); s.espera(lambda: s.toca); t.tx = False; s.assertIn("was cut", s.fin(a)["error"])
            s.toca.clear(); s.assertEqual(a.emite(url(), {}, 30), {}); s.espera(lambda: s.toca); t.corta(); s.assertIn("was cut", s.fin(a)["error"]); s.espera(lambda: not t.tx)
    def test_linea_y_vox(s):
        import serial; hechos = []
        class Falso:
            in_waiting = 0
            def __setattr__(p, k, v): object.__setattr__(p, k, v); hechos.append((k, v)) if k in ("rts", "dtr") else None
            def open(p): hechos.append("abre")
            def close(p): hechos.append("cierra")
        antes, serial.Serial = serial.Serial, Falso; s.addCleanup(setattr, serial, "Serial", antes)
        a = s.nueva(); s.assertIn("error", a.ajusta({"control": "serial"})); s.assertEqual(a.ajusta({"control": "serial", "puerto": "COM99", "linea": "DTR"})["ajustes"]["linea"], "DTR"); s.espera(lambda: a._radio.conectado)
        s.assertEqual(hechos[:3], [("rts", False), ("dtr", False), "abre"]); a.emite(url(), {}, 30); s.assertEqual(s.fin(a), {"ok": "Picture sent"}); s.assertEqual(hechos[3:], [("dtr", True), ("dtr", False)])
        a.ajusta({"control": "vox"}); s.toca.clear(); a.emite(url(), {}, 30); s.assertEqual(s.fin(a), {"ok": "Picture sent"}); s.assertEqual(len(s.toca), 1); json.dumps(a.estado(0, 0))
        for d in ({"control": "x"}, {"cat": "a b"}, {"hamlib": "http://x"}, {"plan": "r9"}): s.assertIn("error", a.ajusta(d))

class Recepcion(Base):
    def graba(s, x, fs=48000):
        r = tempfile.mktemp(suffix=".wav"); y = motor.a_48(x) if fs == 48000 else x; y = y / abs(y).max() * .7
        with wave.open(r, "wb") as w: w.setparams((2 if fs == 48000 else 1, 2, fs, 0, "NONE", "")); w.writeframes(np.int16(np.repeat(y, 2) * 32767 if fs == 48000 else y * 32767).tobytes())
        return r
    def oye(s, x, fs=12000):
        a = s.nueva(); a._abre_wav(s.graba(x, fs)); s.espera(lambda: a._fichero is None, 100); return a, a._gal.lista()
    def test_dos_seguidas(s):
        e = [aviso.emision(foto(), c, g, ficha=f) for c, g, f in (("EA3GNU", 60, {"destino": "CQ", "num": 9}), ("N0CALL", 30, {"destino": "EA3GNU", "locator": "IO91", "pide": "PSE HD", "snr": 7}))]
        x = canal.pasa(np.r_[np.zeros(60000), e[0], np.zeros(30000), e[1]], "moderado", 5, 3, cfo=-60, ppm=30).real; a, v = s.oye(x, 48000)
        s.assertEqual([(d["call"], d["seg"]) for d in v][::-1] if v[0]["call"] == "N0CALL" else [(d["call"], d["seg"]) for d in v], [("EA3GNU", 60), ("N0CALL", 30)])
        f = {d["call"]: d for d in v}; s.assertEqual(f["EA3GNU"]["ficha"], {"destino": "CQ", "num": 9}); s.assertEqual(f["N0CALL"]["ficha"], {"destino": "EA3GNU", "locator": "IO91", "pide": "PSE HD", "snr": 7})
        for d in v: s.assertAlmostEqual(d["cfo"], -60, delta=1); s.assertAlmostEqual(d["snr"], 5, delta=2.5)
        r = tempfile.mktemp(suffix=".png"); a._gal.exporta(v[0]["id"], r, "JN11"); s.assertEqual(Image.open(r).size, (640, 556)); a.quita(v[0]["id"]); s.assertEqual(len(a._gal.lista()), 1); s.assertEqual(len(motor.Galeria(a._gal.ruta).v), 1)
    def test_debil(s):
        a, v = s.oye(canal.pasa(aviso.emision(foto(), "EA3GNU", 60), "perturbado", 0, 5, antes=20, cfo=100).real); s.assertEqual([d["call"] for d in v], ["EA3GNU"])
    def test_repetida(s):
        """La misma imagen dos veces se suma; el mismo audio otra vez, no; y otra imagen, tampoco."""
        def x(im, k): return canal.pasa(aviso.emision(im, "EA3GNU", 30, ficha={"num": k}), "moderado", 3, k).real
        otra = foto()[::-1].copy(); r = [s.graba(x(foto(), 1), 12000), s.graba(x(foto(), 2), 12000)]; a = s.nueva(); sumas = []
        for f in (r[0], r[1], r[1], s.graba(x(otra, 3), 12000)):
            antes = {d["id"] for d in a._gal.lista()}; a._abre_wav(f); s.espera(lambda: a._fichero is None, 60); n = [d for d in a._gal.lista() if d["id"] not in antes]; s.assertEqual(len(n), 1); sumas.append(n[0]["suma"])
        s.assertEqual(sumas, [1, 2, 2, 1]); a.quita(n[0]["id"]); s.assertEqual(len(a._gal.tomas()), 3); json.dumps(a.estado(0, 0))
    def test_mensajes(s):
        """Un informe, una imagen y una peticion pegada detras: entra todo, una vez, y la peticion encuentra la imagen que pide."""
        from iris import peticion as p
        x = np.r_[p.emision("F4XYZ", "N0CALL", "REPORT", 11, 18, "595"), np.zeros(36000), aviso.emision(foto(), "EA3GNU", 30, ficha={"num": 4}), np.zeros(9000), p.emision("F4XYZ", "N0CALL", "PSE AGN", 7, 2), np.zeros(24000), p.emision("G0ABC", "F4XYZ", "PSE HD")]
        a = s.nueva(); ids = [a._gal.mete(b"x", dict(tipo="tx", t=n, call="N0CALL", seg=60, ficha={"num": n})) for n in (7, 11)]; r = s.graba(canal.pasa(x, "moderado", 5, 3, cfo=60, antes=3).real, 12000); a._abre_wav(r); s.espera(lambda: a._fichero is None, 100)
        v = [d for d in a._gal.lista() if d["tipo"] == "rx"]; s.assertEqual(sorted((d["call"], d["msj"]["pide"], d["msj"]["num"], d["msj"]["snr"], d["msj"]["rsv"], d["img"]) for d in v if "msj" in d), sorted([("F4XYZ", "PSE AGN", 7, 2, None, ids[0]), ("F4XYZ", "REPORT", 11, 18, "595", ids[1]), ("G0ABC", "PSE HD", None, None, None, None)]))
        s.assertEqual([d["call"] for d in v if "msj" not in d], ["EA3GNU"]); s.assertEqual(a._aviso, {"ok": "1 picture and 3 messages found"})
    def test_comprimida(s):
        """El camino del MP3: la ventana recibe una llave, lee el fichero y devuelve el sonido a trozos."""
        import base64
        a = s.nueva(); r = tempfile.mktemp(suffix=".mp3"); open(r, "wb").write(b"mp3"); k = a._abre_audio(r)["lee"]; s.assertEqual(a._comprimida(k), r); s.assertIsNone(a._comprimida("0" * 32))
        s.assertIn("error", a.audio_leido("0" * 32, "", True)); x = canal.pasa(aviso.emision(foto(), "EA3GNU", 30), "moderado", 10, 5).real; b = np.int16(x / abs(x).max() * 30000).tobytes()
        s.assertEqual(a.audio_leido(k, base64.b64encode(b[:300000]).decode(), False), {}); s.assertEqual(a.audio_leido(k, base64.b64encode(b[300000:]).decode(), True), {}); s.espera(lambda: a._fichero is None, 60)
        s.assertEqual([d["call"] for d in a._gal.lista()], ["EA3GNU"]); s.assertIn("error", a.audio_leido(k, "", True)); w = s.graba(x, 12000); s.assertIsNone(a._abre_audio(w)); s.assertIn("lee", s.nueva()._abre_audio(r))
    def test_tarde(s):
        x = canal.pasa(aviso.emision(foto(), "EA3GNU", 60), "moderado", 10, 5).real; a, v = s.oye(x[30 * 12000:]); s.assertEqual([d["call"] for d in v], ["EA3GNU"])
    def test_a_medias(s):
        x = canal.pasa(aviso.emision(foto(), "EA3GNU", 60), "moderado", 10, 5).real; a, v = s.oye(x[:35 * 12000]); s.assertEqual([d["call"] for d in v], ["EA3GNU"])
    def test_nada(s):
        r = np.random.default_rng(1); a, v = s.oye(motor.filtro(r.normal(size=100 * 12000), 200, 3000).real); s.assertEqual(v, []); s.assertIn("error", a._aviso)
    def test_a_la_vez(s):
        """Abrir una grabacion mientras entra otra imagen por la radio: se reciben las dos."""
        a = s.nueva(); f = lambda c, k: canal.pasa(aviso.emision(foto(), c, 30, ficha={"num": k}), "moderado", 12, k, antes=3).real
        x = f("F4XYZ", 5); x = np.r_[x, np.zeros(24000)] / abs(x).max(); r = s.graba(f("EA3GNU", 6), 12000); durante = 0
        for i in range(0, len(x), 1200):
            if i == 12 * 12000: a._abre_wav(r)
            a._entra(x[i:i + 1200]); time.sleep(.1 / 2.5); durante += a._fichero is not None
        s.espera(lambda: a._fichero is None and len(a._gal.lista()) > 1, 40); s.assertEqual(sorted((d["call"], d["ficha"]["num"]) for d in a._gal.lista()), [("EA3GNU", 6), ("F4XYZ", 5)]); s.assertGreater(durante, 30); s.assertEqual(a._aviso, {"ok": "1 picture found"})
    def test_emitir_corta(s):
        """Si se transmite mientras entra una imagen, se guarda lo que habia llegado."""
        a = s.nueva(ThetisFalso()); a._aj["salida"] = "x"; s.espera(lambda: a._radio.conectado); x = canal.pasa(aviso.emision(foto(), "F4XYZ", 60), "moderado", 12, 2, antes=2).real; x /= abs(x).max()
        for i in range(0, 45 * 12000, 1200): a._entra(x[i:i + 1200]); time.sleep(.1 / 3)
        s.espera(lambda: a._rx.estado()); s.assertEqual(a.emite(url(), {}, 30), {}); s.espera(lambda: a._gal.lista() and a._tx is None); s.assertEqual(sorted((d["tipo"], d["call"]) for d in a._gal.lista()), [("rx", "F4XYZ"), ("tx", "N0CALL")])
    def test_en_vivo(s):
        """A trozos de 0,1 s y con descodificador falso no: el de verdad, al ritmo que pueda."""
        a = s.nueva(); x = canal.pasa(aviso.emision(foto(), "EA3GNU", 30, ficha={"locator": "IO91"}), "moderado", 10, 7, antes=6).real; vistos, antes = [], []
        x = np.r_[x, np.zeros(24000)] / abs(x).max()
        for i in range(0, len(x), 1200):
            a._entra(x[i:i + 1200]); time.sleep(.1 if i < 10 * 12000 else .1 / 3)      # la melodia, a su ritmo: solo se mira una vez por segundo
            if i % 12000 == 0:
                e = a.estado(0, 0); json.dumps(e)
                if e["vivo"]: vistos.append(e["vivo"])
                elif e["senal"] is not None and not vistos: antes.append((i / 12000, e["senal"]))
        s.espera(lambda: a._gal.lista()); s.assertEqual(len(a._gal.lista()), 1); s.assertGreater(len(vistos), 8); s.assertEqual(vistos[-1]["km"], 1153); s.assertLess(antes[0][0], 11); s.assertGreater(antes[0][0], 6); print("senal detectada", round(antes[0][0] - 6, 1), "s despues de empezar;", end=" "); print("primera imagen en vivo a los", vistos[0]["s"], "s")

class Formatos(unittest.TestCase):
    """El reparto de los dos formatos y las repeticiones falsas."""
    def lee(s, x, seg=30, **k): return motor.modem.recibe(np.r_[np.zeros(6000), x.real, np.zeros(6000)], seg, **k)
    def test_los_dos_se_leen(s):
        m = motor.modem; e = {}
        for f in (0, 1):
            o, d = s.lee(m.emite(foto(), "N0CALL", 30, fmt=f)); s.assertEqual((d["ok"], d["fmt"], d["toma"]["fmt"]), (True, f, f)); e[f] = float(np.mean((o.astype(float) - foto()) ** 2))
            r = tempfile.mktemp(suffix=".npz"); open(r, "wb").write(motor.empaca(d["toma"])); s.assertEqual(motor.toma(r)["fmt"], f)
        s.assertLess(e[1], e[0])
    def test_reparto_fijo(s):
        """El reparto del formato 1 no puede cambiar nunca, o no se entenderian dos versiones."""
        import hashlib
        m = motor.modem; q = np.array([max(0, 11 - i // 8 - i % 8) if i < 64 else max(0, 8 - (i - 64) % 36 // 6 - (i - 64) % 6) for i in range(m.NG)])
        for g in (30, 60):
            mp = m.Mapa(g, 8); rep, amp, sl = m.asigna(q, mp); s.assertGreater(len(rep), {30: .9, 60: .7}[g] * len(mp.slots)); s.assertLessEqual(len(rep), len(mp.slots)); s.assertAlmostEqual(2 * (amp ** 2).sum() / len(mp.slots), 1, 6)
            s.assertEqual(hashlib.sha256(rep.astype("<i4").tobytes()).hexdigest()[:16], {30: "e3883dd660eafa51", 60: "2c8fc1100db39e64"}[g])
    def test_repeticion_falsa(s):
        """Con el ruido mal medido salen numeros enormes: no son una repeticion, por mucho que algo coincida."""
        m = motor.modem; t = s.lee(m.emite(foto(), "N0CALL", 30))[1]["toma"]; rng = np.random.default_rng(1); s.assertGreater(m.misma(t, dict(t, A=t["A"] + np.sqrt(t["B"]) * rng.normal(size=len(t["B"])))) [0], .9)
        malo = 2000 * t["B"] * rng.normal(size=len(t["B"])); s.assertEqual(m.misma(dict(t, A=malo + t["A"]), t)[0], 0); s.assertEqual(m.misma(dict(t, A=t["A"] * 120), t)[0], 0)

class Sonido(unittest.TestCase):
    def test_wav(s):
        for f in (8000, 11025, 44100, 48000):
            r = tempfile.mktemp(suffix=".wav"); t = np.arange(f * 2) / f
            with wave.open(r, "wb") as w: w.setparams((1, 2, f, 0, "NONE", "")); w.writeframes(np.int16(np.sin(2 * np.pi * 1000 * t) * 20000).tobytes())
            x = motor.lee_wav(r); s.assertEqual(len(x), 24000); s.assertEqual(abs(np.fft.rfft(x)).argmax(), 2000)
    def test_filtro_48(s):
        t = np.arange(12000) / 12000
        for f in (300, 1500, 2700):
            y = motor.a_48(np.sin(2 * np.pi * f * t)); z = np.convolve(y, motor._FIR, "same")[::4][500:-500]; s.assertAlmostEqual(abs(z).max(), 1, 2)
    def test_tarjeta(s):
        """Silencio por la salida predeterminada y un segundo de escucha del cable virtual. No emite."""
        t = time.time(); s.assertTrue(motor.reproduce(np.zeros(6000), motor.PREDETERMINADO, threading.Event())); s.assertLess(time.time() - t, 2)
        n = [x for x in motor.dispositivos("In") if x.startswith("CABLE Output")]
        if n:
            v = []; c = motor.Captura(n[0], v.append); c.start(); time.sleep(1.5); c.fin.set(); c.join(5); print("captura:", c.error or "bien", sum(map(len, v)), "muestras en 1,5 s"); s.assertFalse(c.error); s.assertGreater(sum(map(len, v)), 12000)
        with s.assertRaises(OSError): motor.reproduce(np.zeros(10), "no existe", threading.Event())

class Registro(Base):
    def test_vacia(s):
        """Vaciar el registro no borra nada, sobrevive al reinicio, y lo nuevo se ve. Recuperar lo trae todo."""
        a = s.nueva(); m = lambda t: a._gal.mete(motor._png(foto()), dict(tipo="rx", t=t, call="F4XYZ", seg=30, snr=3, cfo=0, ficha={}, sin_ficha=False, suma=1), b"x")
        i, j = m(time.time() - 50), m(time.time() - 40); n = len(os.listdir(a._gal.ruta)); ve = lambda g: [d["id"] for d in g.lista() if not d.get("viejo")]
        v = a._gal.version; s.assertEqual(a.vacia(True), {}); s.assertEqual(ve(a._gal), []); s.assertGreater(a._gal.version, v); s.assertEqual(len(os.listdir(a._gal.ruta)), n + 1); s.assertEqual(len(a._gal.tomas()), 2)
        k = m(time.time() - 90); s.assertEqual(ve(a._gal), [k]); s.assertEqual(ve(motor.Galeria(a._gal.ruta)), [k])     # aunque su hora sea anterior
        a.quita(i); s.assertEqual(ve(motor.Galeria(a._gal.ruta)), [k]); s.assertEqual(a.vacia(False), {}); s.assertEqual(set(ve(motor.Galeria(a._gal.ruta))), {j, k})

class Actualizar(Base):
    """Con un GitHub de mentira en este PC. No instala nada: apunta la orden que daria."""
    def setUp(s):
        import hashlib, http.server
        from iris import actualiza as A
        s.A, s.exe, s.ordenes = A, os.urandom(300000), []; s.d = tempfile.mkdtemp(prefix="hf_"); s.cambio = {}; s.pedido = []
        class G(http.server.BaseHTTPRequestHandler):
            def do_GET(h):
                s.pedido.append((h.path, dict(h.headers))); b = s.exe
                if h.path == "/api":
                    n = "IRIS-IMAGE-Setup-1.4.0.exe"; b = json.dumps({"tag_name": "v1.4.0", "assets": [{"name": n, "size": len(s.exe), "digest": "sha256:" + hashlib.sha256(s.exe).hexdigest(), "browser_download_url": s.url + "/b/" + n, **s.cambio.get("asset", {})}], **s.cambio.get("api", {})}).encode()
                h.send_response(s.cambio.get("codigo", 200)); h.send_header("Content-Length", str(len(b))); h.end_headers(); h.wfile.write(b)
            def log_message(h, *a): pass
        v = http.server.ThreadingHTTPServer(("127.0.0.1", 0), G); threading.Thread(target=v.serve_forever, daemon=True).start(); s.addCleanup(v.shutdown); s.url = "http://127.0.0.1:%d" % v.server_port
        for k, x in (("API", s.url + "/api"), ("DESCARGAS", s.url + "/b/"), ("lanza", s.ordenes.append)): s.addCleanup(setattr, A, k, getattr(A, k)); setattr(A, k, x)
    def mira(s, version="1.3.9"): a = s.A.Actualizador(s.d, version=version); a.mira(); return a
    def test_descarga(s):
        a = s.mira(); s.assertEqual((a.estado, a.nueva, a.parte), ("lista", "1.4.0", 100)); s.assertEqual(open(a.ruta, "rb").read(), s.exe); s.assertNotIn("N0CALL", str(s.pedido))
        n = len(s.pedido); s.assertEqual(s.mira().estado, "lista"); s.assertEqual(len(s.pedido), n + 1)                # ya bajada: no se baja otra vez
        s.assertTrue(a.instala(True)); s.assertIn("/REABRE=1", s.ordenes[0]); s.assertIn("/SILENT", s.ordenes[0]); s.assertTrue(a.instala(False)); s.assertNotIn("/REABRE=1", s.ordenes[1])
        s.assertEqual(s.mira().estado, "mano")                                                                         # dos intentos y sigue la vieja: que lo haga la persona
        a = s.A.Actualizador(s.d, version="1.4.0"); a._limpia(); s.assertFalse([x for x in os.listdir(s.d) if x.endswith(".exe")])
    def test_no_hay(s):
        for v in ("1.4.0", "1.10.0", "2.0.0"): a = s.mira(v); s.assertEqual((a.estado, a.vista), ("", True))
        s.assertEqual(len(s.pedido), 3)
    def test_mal(s):
        """Nada que no sea exactamente lo publicado llega a instalarse."""
        s.cambio = {"asset": {"digest": "sha256:" + "0" * 64}}; a = s.mira(); s.assertEqual(a.estado, "error"); s.assertFalse(a.instala(True)); s.assertEqual([x for x in os.listdir(s.d)], [])
        for q in ({"digest": None}, {"browser_download_url": "http://otro.sitio/x.exe"}, {"name": "otro.exe"}, {"size": 10 ** 10}): s.cambio = {"asset": q}; s.assertEqual(s.mira().estado, "mano", q)
        s.cambio = {"asset": {"size": 1000}}; s.assertEqual(s.mira().estado, "error"); s.cambio = {"codigo": 403}; s.assertEqual(s.mira().estado, "error"); s.cambio = {"api": {"tag_name": "nada"}}; s.assertEqual(s.mira().estado, "")
        s.cambio = {}; a = s.mira(); open(a.ruta, "ab").write(b"x"); s.assertFalse(a.instala(True)); s.assertEqual(s.ordenes, [])
    def test_app(s):
        """La version sale en la ventana; reiniciar cierra y luego instala; apagadas, al cerrar no instala."""
        a = s.nueva(); from iris.version import VERSION; s.assertEqual(a.inicio()["version"], VERSION); s.assertIn("error", a.reinicia()); a._act = s.mira(); cerrada = []; a._ventana = type("V", (), {"destroy": lambda q: cerrada.append(1), "native": None})()
        s.assertEqual(a.estado(0, 0)["act"]["nueva"], "1.4.0"); a._tx = {}; a._tx = {"que": "tx"}; s.assertIn("error", a.reinicia()); a._tx = None; s.assertEqual(a.reinicia(), {}); s.assertEqual(cerrada, [1]); a._instala(); s.assertIn("/REABRE=1", s.ordenes.pop())
        a._reabre = False; a.ajusta({"actualiza": False}); a._instala(); s.assertEqual(s.ordenes, []); a.ajusta({"actualiza": True}); a._instala(); s.assertEqual(len(s.ordenes), 1)

def ventana(d=None, puerto=47831):
    m = app(); t = ThetisFalso(); aj = os.path.join(d or "", "ajustes.json"); v = json.load(open(aj, encoding="utf8")) if d else dict(indicativo="EA3GNU", locator="JN11", nombre="Test", watts="5W", salida="falsa"); d = d or tempfile.mkdtemp(prefix="hf_"); json.dump({**v, "tci": t.url}, open(os.path.join(d, "ajustes.json"), "w", encoding="utf8"))
    a = m.Api(d); Rv = {}
    def rep(x, nombre, para, avance=lambda v: None):
        i = time.time()
        while time.time() - i < len(x) / 12000:
            avance(time.time() - i)
            if para.wait(.05): return False
        return True
    motor.reproduce = rep
    class Puente(m.Web):
        def do_GET(s):
            if s.path == "/index.html":
                b = open(os.path.join(AQUI, "web", "index.html"), encoding="utf8").read().replace('<script src="editor.js">', '<script>window.puente=(n,a)=>fetch("/api/"+n,{method:"POST",body:JSON.stringify(a)}).then(r=>r.json())</script><script src="editor.js">').encode()
                s.send_response(200); s.send_header("Content-Type", "text/html"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
            elif s.path == "/foto": 
                b = motor._png(imagen("duna")); s.send_response(200); s.send_header("Content-Type", "image/png"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
            else: super().do_GET()
        def do_POST(s):
            n = s.path.split("/")[-1]; ar = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); r = getattr(a, n)(*ar) if not n.startswith("_") else None
            b = json.dumps(r).encode(); s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    x = np.concatenate([canal.pasa(aviso.emision(imagen(n), "N0CALL", g, ficha=f), "moderado", q, 4, antes=4).real / 12 for n, g, q, f in (("bosque", 30, 6, {"destino": "CQ", "locator": "IO91"}), ("lago", 60, 12, {"destino": "EA3GNU", "locator": "IO91", "rsv": 595, "snr": 12, "num": 4, "pide": "PSE HD", "hora": "ahora", "watts": 50}))])
    def sigue():
        """Sonido inventado, a 4 veces su velocidad hasta la segunda imagen y luego a la normal."""
        i = 0
        while True:
            while not os.path.exists(os.path.join(d, "ya")): time.sleep(.2)
            if i < len(x): a._entra(x[i:i + 1200] / 3); i += 1200; time.sleep(.025 if i < 46 * 12000 else .1)
            else: a._entra(np.random.normal(size=1200) * .01); time.sleep(.1)
    a.abre_grabacion = m._dice(lambda s: s._abre_audio(open(os.path.join(d, "abre"), encoding="utf8").read().strip())).__get__(a)
    a._arranca(); a._cap = type("C", (), {"viva": True, "error": "", "fin": threading.Event()})(); threading.Thread(target=sigue, daemon=True).start()
    m.sirve(a, Puente, puerto); print("http://127.0.0.1:%d/index.html" % puerto, d, flush=True); threading.Event().wait()

if __name__ == "__main__":
    if sys.argv[1:2] == ["ventana"]: ventana(*sys.argv[2:])
    else: unittest.main()
