"""Control del equipo: pasar a transmitir y, si la radio lo cuenta, leer frecuencia y modo.

Todas las clases ofrecen lo mismo: conectado, khz(), modo(), transmite(), pasa_a_tx(), sigue(), suelta(), start() y fin.
sabe: si la radio informa de su frecuencia. Los textos que ve el usuario van en ingles.
"""
import queue
import re
import socket
import threading
import time


class Tci(threading.Thread):
    """TCI (Thetis, ExpertSDR): frecuencia, modo y, solo durante una emision nuestra, el paso a transmitir."""

    nombre, sabe = "TCI", True

    def __init__(self, url):
        super().__init__(daemon=True)
        self.url, self.fin, self.ordenes, self.v, self.conectado = url, threading.Event(), queue.Queue(), {}, False
        self.debe_soltar = False                                            # pasamos a transmitir y Thetis aun no ha confirmado que ha vuelto

    def run(self):
        import websocket
        fallos = (OSError, websocket.WebSocketException)
        while not self.fin.is_set():
            try:
                ws = websocket.create_connection(self.url, timeout=3)
            except (*fallos, ValueError):
                self.fin.wait(3)
                continue
            try:
                self.v = {}
                while not self.ordenes.empty():
                    self.ordenes.get_nowait()
                if self.debe_soltar:
                    ws.send("trx:0,false;")
                self.conectado = True
                ws.settimeout(.1)
                while not self.fin.is_set():
                    try:
                        m = ws.recv()
                        if not m:
                            break
                        if isinstance(m, str):
                            for o in m.split(";"):
                                self._lee(o.strip())
                    except websocket.WebSocketTimeoutException:
                        pass
                    while not self.ordenes.empty():
                        ws.send(self.ordenes.get_nowait())
            except fallos:
                pass
            finally:
                self.conectado = False
                try:
                    ws.close()
                except fallos:
                    pass
            self.fin.wait(1)

    def _lee(self, o):
        n, _, a = o.partition(":")
        a = a.split(",")
        if n in ("trx", "tune", "modulation") and len(a) >= 2:
            self.v[n + a[0]] = a[1].lower()
        elif n == "vfo" and len(a) >= 3:
            self.v[f"vfo{a[0]},{a[1]}"] = a[2]

    def transmite(self):
        return self.conectado and any(v == "true" for k, v in list(self.v.items()) if k[:3] in ("trx", "tun"))

    def khz(self):
        try:
            return int(self.v["vfo0,0"]) / 1000 if self.conectado else None
        except (KeyError, ValueError):
            return None

    def modo(self):
        return self.v.get("modulation0") if self.conectado else None

    def _espera(self, que, s):
        t = time.monotonic()
        while time.monotonic() - t < s:
            if self.conectado and self.v.get("trx0") == que:
                return True
            time.sleep(.02)
        return False

    def sigue(self):
        return self.conectado and self.v.get("trx0") == "true"

    def pasa_a_tx(self):
        self.debe_soltar = True
        self.ordenes.put("trx:0,true;")
        if self._espera("true", 2):
            return
        self.suelta()
        raise OSError("The radio did not switch to transmit")

    def suelta(self):
        """Vuelve a recibir; insiste hasta que Thetis lo confirma (o se queda pendiente para la reconexion)."""
        for _ in range(5):
            self.ordenes.put("trx:0,false;")
            t = time.monotonic()
            while not self.ordenes.empty() and time.monotonic() - t < 1:
                time.sleep(.02)
            time.sleep(.3)                                                  # lo que Thetis dijo antes de esta orden no cuenta
            if self.ordenes.empty() and self._espera("false", .7):
                self.debe_soltar = False
                return True
        return False


# ---------------------------------------------------------------- el resto de equipos
class Sondeo(threading.Thread):
    """Equipos a los que se pregunta cada medio segundo. Cada clase hija pone _abre, _cierra, _lee y _pon."""
    nombre, sabe, CADA = "Radio", True, .5

    def __init__(self):
        super().__init__(daemon=True)
        self.fin, self.cerrojo, self.conectado, self.debe_soltar = threading.Event(), threading.RLock(), False, False
        self._khz = self._modo = self._tx = None

    def run(self):
        while not self.fin.is_set():
            try:
                with self.cerrojo:
                    self._abre()
                    if self.debe_soltar:                                    # se corto la conexion transmitiendo: lo primero, soltar
                        self._pon(False)
                    self._khz, self._modo, self._tx = self._lee()
                    if self._tx is not True:
                        self.debe_soltar = False
                    self.conectado = True
                while not self.fin.wait(self.CADA):
                    with self.cerrojo:
                        self._khz, self._modo, self._tx = self._lee()
            except (OSError, ValueError):                                   # SerialException es OSError
                pass
            finally:
                self.conectado = False
                with self.cerrojo:
                    try:
                        self._cierra()
                    except OSError:
                        pass
            self.fin.wait(1)

    def khz(self):
        return self._khz if self.conectado else None

    def modo(self):
        return self._modo if self.conectado else None

    def transmite(self):
        return self.conectado and bool(self._tx)

    def sigue(self):
        return self.conectado and self._tx is not False

    def _comprueba(self, que):
        """La radio confirma el estado; si no sabe decirlo, vale con que haya aceptado la orden."""
        t = time.monotonic()
        while time.monotonic() - t < 1.5:
            self._khz, self._modo, self._tx = self._lee()
            if self._tx in (que, None):
                return True
            time.sleep(.05)
        return False

    def pasa_a_tx(self):
        self.debe_soltar = True
        try:
            with self.cerrojo:
                if not self.conectado:
                    raise OSError("The radio is not connected")
                self._pon(True)
                if self._comprueba(True):
                    return
        except (OSError, ValueError):
            pass
        self.suelta()
        raise OSError("The radio did not switch to transmit")

    def suelta(self):
        for _ in range(5):
            try:
                with self.cerrojo:
                    if self.conectado:
                        self._pon(False)
                        if self._comprueba(False):
                            self.debe_soltar = False
                            return True
            except (OSError, ValueError):
                pass
            time.sleep(.6)
            if not self.debe_soltar:
                return True
        return False


def _direccion(d, puerto):
    m = re.fullmatch(r"([\w.-]+?)(?::(\d{1,5}))?", d.strip())
    if not m:
        raise ValueError(f"Address not valid: {d}")
    return m[1], int(m[2] or puerto)


class Cat(Sondeo):
    """Ordenes CAT de Kenwood (TS-2000 y posteriores, Elecraft, Thetis), por puerto serie o por red."""
    nombre = "CAT"
    MODOS = {"1": "lsb", "2": "usb", "3": "cw", "4": "fm", "5": "am", "6": "digl", "7": "cwr", "9": "digu"}

    def __init__(self, sitio, baudios=38400):
        super().__init__()
        self.sitio, self.baudios, self.c = sitio, baudios, None

    def _abre(self):
        if re.fullmatch(r"(COM|CNC)\w+", self.sitio, re.I):
            import serial
            p = serial.Serial()
            p.port, p.baudrate, p.timeout, p.write_timeout, p.rts, p.dtr = self.sitio, self.baudios, 1, 1, False, False
            p.open()
            self.c, self._manda, self._recibe = p, p.write, lambda: p.read(max(1, p.in_waiting))
        else:
            s = socket.create_connection(_direccion(self.sitio, 13013), 2)
            s.settimeout(1)
            self.c, self._manda, self._recibe = s, s.sendall, lambda: s.recv(512)

    def _cierra(self):
        if self.c:
            self.c.close()
        self.c = None

    def _lee(self):
        self._manda(b"IF;")
        b, t = b"", time.monotonic()
        while time.monotonic() - t < 1.5:
            d = self._recibe()
            if not d:
                raise OSError("sin respuesta")
            b += d
            for r in re.findall(rb"IF[^;]{33,};", b)[-1:]:
                return int(r[2:13]) / 1000, self.MODOS.get(chr(r[29]), "?"), r[28:29] == b"1"
        raise OSError("sin respuesta")

    def _pon(self, tx):
        self._manda(b"TX;" if tx else b"RX;")


class Hamlib(Sondeo):
    """rigctld de Hamlib: Icom, Yaesu, Kenwood, FlexRadio y varios cientos mas."""
    nombre = "Hamlib"

    def __init__(self, sitio):
        super().__init__()
        self.sitio, self.c = sitio, None

    def _abre(self):
        self.c = socket.create_connection(_direccion(self.sitio, 4532), 2)
        self.c.settimeout(2)
        self.f = self.c.makefile("rb")

    def _cierra(self):
        if self.c:
            self.f.close()
            self.c.close()
        self.c = None

    def _pide(self, orden, n):
        """n lineas de respuesta, o None si la radio no sabe hacerlo."""
        self.c.sendall(orden.encode() + b"\n")
        o = []
        while len(o) < n:
            x = self.f.readline().decode("ascii", "replace")
            if not x:
                raise OSError("rigctld cerro")
            if x.startswith("RPRT") and x.split()[-1] != "0":
                return None
            o.append(x.strip())
        return o

    def _lee(self):
        f, m, t = self._pide("f", 1), self._pide("m", 2), self._pide("t", 1)
        return float(f[0]) / 1000 if f else None, m[0].lower() if m else None, t[0] != "0" if t else None

    def _pon(self, tx):
        if self._pide(f"T {int(tx)}", 1) is None:
            raise OSError("orden rechazada")


class Linea(Sondeo):
    """PTT por la linea RTS o DTR de un puerto serie. La radio no cuenta nada."""
    nombre, sabe = "Serial PTT", False

    def __init__(self, puerto, linea="RTS"):
        super().__init__()
        self.puerto, self.linea, self.c = puerto, linea.lower(), None

    def _abre(self):
        import serial
        p = serial.Serial()
        p.port, p.rts, p.dtr = self.puerto, False, False                    # antes de abrir, para que no de un golpe de PTT
        p.open()
        self.c = p

    def _cierra(self):
        if self.c:
            self.c.close()                                                  # al cerrar, Windows baja las dos lineas
        self.c = None

    def _lee(self):
        self.c.in_waiting                                                   # falla si han desenchufado el cable
        return None, None, None

    def _pon(self, tx):
        setattr(self.c, self.linea, tx)


class Nada:
    """VOX o PTT a mano: el programa solo pone el sonido."""
    nombre, sabe, conectado = "VOX", False, True

    def __init__(self):
        self.fin = threading.Event()

    def start(self): pass
    def khz(self): return None
    modo = khz
    def transmite(self): return False
    def sigue(self): return True
    def pasa_a_tx(self): pass
    def suelta(self): return True


def crea(aj):
    c = aj["control"]
    if c == "tci":
        return Tci(aj["tci"])
    if c == "cat":
        return Cat(aj["cat"], int(aj["baudios"]))
    if c == "hamlib":
        return Hamlib(aj["hamlib"])
    if c == "serial":
        return Linea(aj["puerto"], aj["linea"])
    return Nada()


def puertos():
    """Todos los de Windows, tambien los virtuales."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as k:
            v = [winreg.EnumValue(k, i)[1] for i in range(winreg.QueryInfoKey(k)[1])]
    except OSError:
        return []
    return sorted(set(v), key=lambda n: (len(n), n))
