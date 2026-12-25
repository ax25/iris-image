"""Comparacion a igual potencia de pico (PEP). SNR = PEP / ruido en 2,5 kHz."""
import sys,json,numpy as np
from multiprocessing import Pool
from PIL import Image
from iris import modem
from simulation import canal,martin
IM=[f"C:/Windows/Web/Wallpaper/Theme{t}.jpg" for t in ("A/img21","B/img25","C/img30")]
SN=(-3,0,5,10,20,30); SEM=4
psnr=lambda a,b:10*np.log10(255**2/np.mean((a.astype(float)-b)**2))
MODOS=[m if m=="martin" else int(m) for m in sys.argv[1:]] or ["martin",60,30]   # p. ej.: python -m simulation.compara 60
TX={}
def tx(i,m):
    if (i,m) not in TX:
        im=np.asarray(Image.open(IM[i]).convert("RGB").resize((640,480)))
        TX[i,m]=(im,martin.emite(im) if m=="martin" else modem.emite(im,"N0CALL",m,5))
    return TX[i,m]
def f(a):
    """Un canal y todas las SNR: la senal con fading y el ruido se calculan una sola vez."""
    i,m,ch,k=a; im,x=tx(i,m); r0=canal.pasa(x,ch,300,1000*k+i); n=canal.pasa(x,ch,0,1000*k+i)-r0; R=[]
    for s in SN:
        r=r0+n*10**(-s/20)
        o=martin.recibe(r,canal.CANALES[ch][0]/2000) if m=="martin" else modem.recibe(r.real,m)[0]
        R.append(((i,m,ch,s,k),psnr(o,im) if o is not None else None))
    return R
if __name__=="__main__":
    T=[(i,m,c,k) for i in range(3) for m in MODOS for c in canal.CANALES for k in range(SEM if c!="sin fading" else 1)]
    with Pool(16) as p: R=[y for l in p.imap_unordered(f,T) for y in l]
    for c in canal.CANALES:
        print(c,"  SNR:",SN)
        for m in MODOS:
            l=[]
            for s in SN:
                v=[r for a,r in R if a[1]==m and a[2]==c and a[3]==s]; b=[x for x in v if x is not None]
                l.append(f"{np.mean(b) if b else 0:5.1f}({len(b)}/{len(v)})")
            print(f"  {m!s:7}"," ".join(l))
