"""Espera (até 90 s) o painel abrir o ajudante do controle e dá tempo para a 1ª leitura."""
import subprocess
import time

inicio = time.time()
while time.time() - inicio < 90:
    saida = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq LeitorGameSir.exe', '/NH'],
                           capture_output=True, text=True).stdout
    if 'LeitorGameSir' in saida:
        print('ajudante aberto depois de %.0f s' % (time.time() - inicio))
        time.sleep(6)   # DLL acha o controle (~2 s) e responde
        break
    time.sleep(2)
else:
    print('ajudante não abriu em 90 s')
