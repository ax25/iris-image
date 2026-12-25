import numpy as np
from multiprocessing import Pool
from iris import modem
from simulacion import canal
from simulacion.compara import tx,psnr
C=[("base",{},0),("desfase +80 Hz",dict(cfo=80),0),("desfase -130 Hz",dict(cfo=-130),0),("reloj +50 ppm",dict(ppm=50),0),("reloj -100 ppm",dict(ppm=-100),0),
("3,3 s de ruido antes + 35 Hz + 30 ppm",dict(cfo=35,ppm=30,antes=3.3),0),("entra tarde: pierde 15 s",{},15),("entra tarde: pierde 30 s",{},30),("entra tarde: pierde 45 s",{},45)]
def f(a):
    j,ch,k=a; _,kw,cut=C[j]; im,x=tx(1,60); r=canal.pasa(x,ch,5,k,**kw).real[int(cut*12000):]
    o,d=modem.recibe(r,60); return a,(None if o is None else psnr(o,im)),d["cfo"],d["ppm"]
if __name__=="__main__":
    with Pool(8) as p: R=p.map(f,[(j,c,k) for j in range(len(C)) for c in ("moderado","perturbado") for k in range(6)])
    for j,c in enumerate(C):
        for ch in ("moderado","perturbado"):
            v=[r for r in R if r[0][0]==j and r[0][1]==ch]; b=[r[1] for r in v if r[1] is not None]
            print(f"{c[0]:40}{ch:11} {len(b)}/{len(v)} PSNR {np.mean(b) if b else 0:.1f} min {min(b) if b else 0:.1f} cfo {np.median([r[2] for r in v]):.1f} ppm {np.median([r[3] for r in v]):.0f}")
