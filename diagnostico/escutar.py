"""Escuta os pacotes que uma interface HID manda sozinha (só leitura).

uso: python escutar.py <vid> <pid> <usage_page> [segundos]
"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

vid, pid, up = (int(x, 16) for x in sys.argv[1:4])
secs = float(sys.argv[4]) if len(sys.argv) > 4 else 3
alvo = [d for d in winhid.devices(vid, pid) if d['usage_page'] == up]
if not alvo:
    sys.exit('interface não encontrada')
vistos = {}
with winhid.Device(alvo[0]['path']) as dev:
    fim = time.time() + secs
    while time.time() < fim:
        p = dev.read(200)
        if p:
            vistos[p] = vistos.get(p, 0) + 1
for p, n in vistos.items():
    print(f'{n:4}x', p.hex(' '))
print('pacotes distintos:', len(vistos))
