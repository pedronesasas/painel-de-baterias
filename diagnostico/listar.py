"""Lista as interfaces HID dos periféricos sem fio."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

ALVOS = {0x1D57: 'mouse Attack Shark', 0x320F: 'teclado AK992', 0x3537: 'controle GameSir', 0x291D: 'headset MCHOSE'}

for d in sorted(winhid.devices(), key=lambda d: (d['vid'], d['pid'], d['usage_page'], d['usage'])):
    if d['vid'] in ALVOS:
        print(f"{ALVOS[d['vid']]:18} {d['vid']:04X}:{d['pid']:04X} up={d['usage_page']:04X} u={d['usage']:02X} "
              f"in={d['in_len']} out={d['out_len']} feat={d['feat_len']} '{d['product']}'")
        print('    ', d['path'])
