"""Acompanha o leitor do controle por alguns minutos, mostrando cada mudança.

Durante o teste: desligue o controle (ou ponha na base), espere uns segundos e ligue de novo.
uso: python teste_religar_controle.py [segundos]
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import aparelhos

seg = float(sys.argv[1]) if len(sys.argv) > 1 else 180
c = aparelhos.Controle()
c.INTERVALO = 3
antes = None
fim = time.time() + seg
while time.time() < fim:
    c.ler()
    j = c.json()
    agora = (j['conectado'], j['nivel'], j['carregando'], j['situacao'])
    if agora != antes:
        print(time.strftime('%H:%M:%S'), agora, flush=True)
        antes = agora
    time.sleep(3)
c.parar()
