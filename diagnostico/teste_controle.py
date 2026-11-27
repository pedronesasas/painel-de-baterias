"""Controle GameSir T4 Nova 2 (3537:1098): só leituras no canal FF7A.

1) pede o input report 0xF4 (o "estado do controle" que o GameSir Connect lê);
2) escuta por alguns segundos (aperte botões do controle enquanto roda).
Nada é escrito no controle.
"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

alvo = [d for d in winhid.devices(0x3537) if d['usage_page'] == 0xFF7A]
if not alvo:
    sys.exit('canal FF7A não encontrado (controle desligado?)')
with winhid.Device(alvo[0]['path']) as dev:
    for rid in (0xF4, 0x00):
        r = dev.get_input(rid)
        print(f'get_input {rid:02X}:', r.hex(' ') if r else 'recusado', flush=True)
    segs = float(sys.argv[1]) if len(sys.argv) > 1 else 6
    vistos = {}
    fim = time.time() + segs
    while time.time() < fim:
        r = dev.read(200)
        if r:
            vistos[r] = vistos.get(r, 0) + 1
    for p, n in list(vistos.items())[:12]:
        print(f'{n:4}x', p.hex(' '))
    print('pacotes distintos:', len(vistos))
