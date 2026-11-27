"""Pergunta a bateria ao MCHOSE V9 Pro (comando de leitura 55 65 01).

Fonte do comando: HaloBattery providers/mchose_v9.py e JoaoKSS/MCHOSE_v9_PRO_Controller.
"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

CMD = bytes([0x55, 0x65, 0x01])


def esperar(dev):
    fim = time.time() + 1.0
    while time.time() < fim:
        r = dev.read(300)
        if r and len(r) > 3 and r[0] == 0x55 and r[1] == 0x65:
            return r
    return None


for d in winhid.devices(0x291D, 0x385D):
    if d['usage_page'] < 0xFF00 or d['out_len'] != 64:
        continue
    with winhid.Device(d['path']) as dev:
        for modo in ('write', 'set_output'):
            ok = dev.write(CMD, 500) if modo == 'write' else dev.set_output(CMD)
            r = esperar(dev) if ok else None
            msg = (f'bateria {r[2]}%  status=0x{r[3]:02x}  ({r[:8].hex(" ")})' if r
                   else ('sem resposta' if ok else 'envio recusado'))
            print(f"coleção {d['usage_page']:04X} via {modo}: {msg}", flush=True)
            if r:
                break
