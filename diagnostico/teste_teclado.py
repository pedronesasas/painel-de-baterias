"""Pergunta a bateria ao teclado AK992 (chip Evision) com o comando de leitura 0x1A.

Fonte: HaloBattery providers/atk_keyboard.py (ATK HUB, mesmo chip Evision, canal FF1C:0092).
Pedido: 04 <seq lo> <seq hi> 1A + zeros. Resposta: 04 <seq> 1A .. .. .. .. <nível> <estado>.
"""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

SEQ = 0x0001
alvo = [d for d in winhid.devices(0x320F, 0x50C3) if d['usage_page'] == 0xFF1C and d['usage'] == 0x92]
if not alvo:
    sys.exit('canal FF1C:0092 não encontrado')
with winhid.Device(alvo[0]['path']) as dev:
    ok = dev.write(bytes([0x04, SEQ & 0xFF, SEQ >> 8, 0x1A]), 500)
    print('envio', 'ok' if ok else 'recusado', flush=True)
    fim = time.time() + 1.5
    while ok and time.time() < fim:
        r = dev.read(200)
        if r:
            print('recebido:', r[:16].hex(' '), flush=True)
            if r[0] == 0x04 and r[3] == 0x1A:
                print(f'bateria {r[8]}%  estado={r[9]} (1 ou 2 = carregando)')
                break
