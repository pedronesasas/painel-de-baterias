"""Mostra os PIDs GameSir presentes (1098 = controle ligado, 2106 = só o receptor)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

print('PIDs GameSir agora:', sorted({'%04X' % d['pid'] for d in winhid.devices(0x3537)}))
