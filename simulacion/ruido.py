import numpy as np
from iris import modem
from multiprocessing import Pool
def f(k): return modem.recibe(np.random.default_rng(k).normal(size=62*12000),60)[1]["ok"]
if __name__=="__main__":
    with Pool(4) as p: print("solo ruido: imagenes falsas",sum(p.map(f,range(40))),"/ 40")
