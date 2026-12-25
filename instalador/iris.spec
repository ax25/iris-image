# PyInstaller: el programa en una carpeta, sin consola.  pyinstaller instalador/iris.spec
import os, sys
RAIZ = os.path.dirname(SPECPATH)
sys.path.insert(0, RAIZ)
from iris.version import VERSION
from PyInstaller.utils.win32.versioninfo import FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo

n = tuple(map(int, VERSION.split("."))) + (0,)
info = VSVersionInfo(ffi=FixedFileInfo(filevers=n, prodvers=n), kids=[
    StringFileInfo([StringTable("040904B0", [StringStruct(k, v) for k, v in (("CompanyName", "EA3GNU"), ("FileDescription", "IRIS IMAGE"), ("FileVersion", VERSION), ("InternalName", "IRIS IMAGE"),
                    ("LegalCopyright", "EA3GNU. GNU GPL 3"), ("OriginalFilename", "IRIS IMAGE.exe"), ("ProductName", "IRIS IMAGE"), ("ProductVersion", VERSION))])]),
    VarFileInfo([VarStruct("Translation", [0x409, 1200])])])
a = Analysis([os.path.join(RAIZ, "app.pyw")], pathex=[RAIZ], datas=[(os.path.join(RAIZ, "web"), "web"), (os.path.join(RAIZ, "LICENSE"), "."), (os.path.join(RAIZ, "THIRD_PARTY.txt"), ".")],
             hiddenimports=["serial", "websocket"], excludes=["tkinter", "unittest", "pydoc", "PIL.ImageTk", "PIL.ImageQt", "PyQt5", "PyQt6", "PySide6", "gi", "cefpython3", "websockets", "matplotlib", "scipy"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="IRIS IMAGE", icon=os.path.join(RAIZ, "web", "iris.ico"), console=False, upx=False, version=info)
COLLECT(exe, a.binaries, a.datas, name="IRIS IMAGE", upx=False)
