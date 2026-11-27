"""Aperta Win+D, tira print da área do painel, e aperta Win+D de novo para voltar tudo."""
import ctypes
import subprocess
import sys
import time

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
saida = sys.argv[1]


def win_d():
    for vk, up in ((0x5B, 0), (0x44, 0), (0x44, 2), (0x5B, 2)):
        u.keybd_event(vk, 0, up, 0)
        time.sleep(0.03)


def classe_frente():
    b = ctypes.create_unicode_buffer(128)
    u.GetClassNameW(u.GetForegroundWindow(), b, 128)
    return b.value


h = u.FindWindowW('PainelBateriasWidget', None)
r = (ctypes.c_long * 4)()
u.GetWindowRect(h, r)
EXSTYLE = u.GetWindowLongW(h, -20)
print('antes: topmost =', bool(EXSTYLE & 8), '| frente:', classe_frente())
win_d()
time.sleep(1.2)
print('depois do Win+D: topmost =', bool(u.GetWindowLongW(h, -20) & 8), '| frente:', classe_frente())
x, y, w, hh = r[0] - 20, r[1] - 20, r[2] - r[0] + 40, r[3] - r[1] + 40
ps = ("Add-Type -AssemblyName System.Drawing;$b=New-Object System.Drawing.Bitmap %d,%d;"
      "$g=[System.Drawing.Graphics]::FromImage($b);$g.CopyFromScreen(%d,%d,0,0,$b.Size);$b.Save('%s')"
      % (w, hh, x, y, saida))
subprocess.run(['powershell', '-NoProfile', '-Command', ps])
win_d()
time.sleep(1.2)
print('depois de voltar: topmost =', bool(u.GetWindowLongW(h, -20) & 8), '| frente:', classe_frente())
