import sys,numpy as np
from multiprocessing import Pool
from simulation.demo import carta
from simulation.compara import psnr
from iris import aviso,modem,ficha
from simulation import canal
F=dict(destino="CQ",locator="JN11bk",rsv=595,hora="2026-12-24 09:58",watts=100,ref="EA3/BC-001",snr=12,pide="PSE HD",num=17,nombre="Íñigo")   # datos inventados
ESP=dict(destino="CQ",locator="JN11bk",rsv="595",hora="2026-12-24 09:58",watts=100.0,ref="EA3/BC-001",snr=12,pide="PSE HD",num=17,nombre="Íñigo")
C=((60,-3,0),(60,5,0),(60,5,30),(60,5,45),(30,0,0)); TX={}; NK=8
def f(a):
    (g,s,cut),ch,con,k=a; im=carta()
    if (g,con) not in TX: TX[g,con]=aviso.emision(im,"N0CALL",g,ficha=F if con else None)
    r=canal.pasa(TX[g,con],ch,s,k+50).real[int((cut+(6.2 if cut else 0))*12000):]
    o,d=modem.recibe(r,g); return a,(psnr(o,im) if o is not None else None),d.get("ficha")
if __name__=="__main__":
    print("ida y vuelta:",ficha.decodifica(ficha.codifica(F))==ESP,"bits con CRC",len(ficha.codifica(F)))
    for x in ({"locator":"IO91"},{"rsv":111},{"destino":"EA8/N0CALL"},{"watts":5},{"snr":-4,"pide":"PSE AGN"},dict(F,destino="EA8/N0CALL",locator="IO91wm",ref="EA3/BC-0001A",nombre="Montserratxx")): print("  ",x,"->",ficha.decodifica(ficha.codifica(x)))
    for x in ({"locator":"ZZ99"},{"rsv":"5X5"},{"destino":"ÑANDU"},{"otro":1},{"pide":"PSE QSL"},{"hora":"2026-02-30 10:00"},{"num":300},{"nombre":"Anna_"}):
        try: ficha.codifica(x); print("   MAL: acepta",x)
        except ValueError as e: print("   rechaza",x)
    with Pool(14) as p: R=p.map(f,[(c,h,v,k) for c in C for h in ("moderado","perturbado") for v in (False,True) for k in range(NK)],chunksize=2)
    for c in C:
        q=[[r for r in R if r[0][0]==c and r[0][2]==v] for v in (False,True)]; m=lambda x:np.mean([r[1] for r in x if r[1] is not None] or [0])
        print(f"{c[0]} s, SNR {c[1]:3}, pierde {c[2]:2} s: imagen sin ficha {sum(r[1] is not None for r in q[0])}/{len(q[0])} {m(q[0]):.2f} dB | con ficha {sum(r[1] is not None for r in q[1])}/{len(q[1])} {m(q[1]):.2f} dB, ficha correcta {sum(r[2]==ESP for r in q[1])}, erronea {sum(r[2] not in (None,ESP) for r in q[1])}")
