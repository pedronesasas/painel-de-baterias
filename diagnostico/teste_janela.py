"""Abre uma cópia do widget em (100,100), por cima, com ou sem vidro, e tira print.

uso: python teste_janela.py <vidro 0|1> <saida.png>
"""
import ctypes
import os
import subprocess
import sys
import threading
import time

PASTA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PASTA)
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
import aparelhos  # noqa: E402
import janela     # noqa: E402

vidro = sys.argv[1] == '1'
saida = sys.argv[2]
janela.ler_config = lambda: {'x': 100, 'y': 100, 'vidro': vidro, 'por_cima': True}
janela.salvar_config = lambda c: None
janela.Widget.CLASSE = 'PainelBateriasTeste'

m = aparelhos.Monitor()
m.headset.ler()
m.controle.ler()
m.teclado.registrar(89, False, 'na bateria')
m.mouse.registrar(15, False, 'na bateria')
w = janela.Widget(m, 'teste')
u = ctypes.windll.user32
print('ULW último erro:', ctypes.get_last_error())


def fotografar():
    time.sleep(1.0)
    ps = (
        "Add-Type -AssemblyName System.Drawing;"
        "$b=New-Object System.Drawing.Bitmap 420,480;$g=[System.Drawing.Graphics]::FromImage($b);"
        "$g.CopyFromScreen(60,60,0,0,$b.Size);$b.Save('%s')" % saida)
    subprocess.run(['powershell', '-NoProfile', '-Command', ps])
    u.PostMessageW(w.hwnd, 0x0010, 0, 0)   # WM_CLOSE


threading.Thread(target=fotografar, daemon=True).start()
w.rodar()
