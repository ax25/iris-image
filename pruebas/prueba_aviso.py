import numpy as np
from multiprocessing import Pool
from simulacion.demo import carta
from simulacion.compara import psnr
from iris import modem,aviso
from simulacion import canal
TX={}
def f(a):
    seg,s,ch,cfo,av,k=a; im=carta()
    if (seg,av) not in TX: TX[seg,av]=aviso.emision(im,"N0CALL",seg,con_aviso=av)
    o,d=modem.recibe(canal.pasa(TX[seg,av],ch,s,k,cfo=cfo).real,seg); return a,(psnr(o,im) if o is not None else None)
if __name__=="__main__":
    with Pool(14) as p: R=p.map(f,[(g,s,c,h,v,k) for g,s in ((60,-3),(60,10),(30,0)) for c in ("moderado","perturbado") for h in (0,83,-130) for v in (False,True) for k in range(5)],chunksize=2)
    for g,s in ((60,-3),(60,10),(30,0)):
        for h in (0,83,-130):
            print(f"{g} s, SNR {s:3}, desfase {h:4} Hz: "," | ".join(f"{'con' if v else 'sin'} aviso {len(b)}/10 PSNR {np.mean(b) if b else 0:.2f}" for v in (False,True) for b in [[r[1] for r in R if r[0][0]==g and r[0][1]==s and r[0][3]==h and r[0][4]==v and r[1] is not None]]))
