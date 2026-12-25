import wave,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
from iris import modem
from simulacion import canal,martin
from simulacion.compara import psnr
fo=lambda n:ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",n)
def carta(call="N0CALL"):
    o=Image.open("C:/Windows/Web/Wallpaper/ThemeC/img29.jpg").convert("RGB").resize((640,480),Image.LANCZOS); d=ImageDraw.Draw(o)
    d.text((20,15),"CQ CQ  "+call,font=fo(52),fill="yellow",stroke_width=3,stroke_fill="black")
    d.text((20,440),"Texto pequeño: 14.230 MHz  RSV 595  73!",font=fo(18),fill="white",stroke_width=1,stroke_fill="black")
    return np.asarray(o)
CA=[("moderado",10),("perturbado",5),("perturbado",0),("perturbado",-3)]
def f(a):
    m,j=a; im=carta(); ch,s=CA[j]
    x=martin.emite(im) if m=="martin" else modem.emite(im,"N0CALL",60,5)
    r=canal.pasa(x,ch,s,11)
    if j==0:
        y=r.real; y=np.int16(y/abs(y).max()*28000)
        with wave.open(f"audio_{m}_{ch}_{s}dB.wav","wb") as w: w.setparams((1,2,12000,0,"NONE","")); w.writeframes(y.tobytes())
        y=y/28000
        if m!="martin": r=y                 # se decodifica lo mismo que va al WAV
    o=martin.recibe(r,canal.CANALES[ch][0]/2000) if m=="martin" else modem.recibe(r if np.isrealobj(r) else r.real,60)[0]
    return o,psnr(o,im) if o is not None else None
if __name__=="__main__":
    T=[(m,j) for m in ("martin","nuevo") for j in range(len(CA))]
    with Pool(4) as p: R=p.map(f,T)
    L=Image.new("RGB",(20+500*5,60+2*415),"white"); d=ImageDraw.Draw(L)
    for q,(t,y) in enumerate((("Martin M1 · 114 s",0),("Prototipo · 60 s",1))):
        L.paste(Image.fromarray(carta()).resize((490,368)),(10,60+y*415)); d.text((10,60+y*415+370),t+"  (original)",font=fo(24),fill="black")
        for j,(ch,s) in enumerate(CA):
            o,v=R[y*len(CA)+j]; X=10+500*(j+1)
            if o is not None: L.paste(Image.fromarray(o).resize((490,368)),(X,60+y*415))
            d.text((X,60+y*415+370),f"PSNR {v:.1f} dB" if v else "sin decodificar",font=fo(24),fill="black")
            if y==0: d.text((X,15),f"Canal {ch}, SNR de pico {s} dB",font=fo(26),fill="black")
    L.save("comparativa.png"); print([r[1] for r in R])
