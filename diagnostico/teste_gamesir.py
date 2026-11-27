"""Roda o ajudante de 32 bits e pede a bateria do controle 3 vezes."""
import glob
import os
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import winhid

PASTA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(PASTA, 'controle_gamesir', 'LeitorGameSir.exe')
dlls = sorted(glob.glob(os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'GameSir Connect', 'resources', 'dfu',
                                     'sapjoyuniapis_t4n2_x86_v*.dll')))
print('controle presente:', sorted(f"{d['pid']:04X}" for d in winhid.devices(0x3537)))
print('dll:', os.path.basename(dlls[-1]))
p = subprocess.Popen([EXE, dlls[-1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1,
                     creationflags=0x08000000)


def mostrar():
    for linha in p.stdout:
        print(f'{time.strftime("%H:%M:%S")} <- {linha.strip()}', flush=True)


threading.Thread(target=mostrar, daemon=True).start()
time.sleep(3)
for _ in range(3):
    p.stdin.write('ler\n')
    p.stdin.flush()
    time.sleep(2)
p.stdin.close()
try:
    p.wait(5)
except subprocess.TimeoutExpired:
    p.kill()
print('saiu com', p.returncode)
