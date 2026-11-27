"""Mede onde o monitor (sem a janela) gasta CPU em 60 s."""
import cProfile
import os
import pstats
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import aparelhos

m = aparelhos.Monitor()
perfis = {}


def embrulhar(nome, alvo):
    def rodar(*a):
        p = cProfile.Profile()
        perfis[nome] = p
        p.enable()
        try:
            alvo(*a)
        finally:
            p.disable()
    return rodar


threading.Thread(target=embrulhar('mouse', m.mouse.escutar), args=(m.parar,), daemon=True).start()
threading.Thread(target=embrulhar('laco', m._laco), daemon=True).start()
t0 = time.process_time()
time.sleep(60)
m.parar.set()
m.forcar.set()
time.sleep(6)
m.controle.parar()
print('CPU do processo em 60 s: %.0f ms' % ((time.process_time() - t0) * 1000))
for nome, p in perfis.items():
    print('=====', nome)
    pstats.Stats(p).sort_stats('tottime').print_stats(8)
