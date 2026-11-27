"""Traz o painel para frente, captura um pedaço e amplia 4x sem suavizar (para ver os pixels).

uso: python zoom_widget.py <saida.png> [x y largura altura relativos ao painel]
"""
import ctypes
import subprocess
import sys
import time

u = ctypes.windll.user32
u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
u.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 4 + [ctypes.c_uint]
saida = sys.argv[1]
rx, ry, rw, rh = (int(v) for v in sys.argv[2:6]) if len(sys.argv) > 5 else (0, 0, 200, 110)
h = u.FindWindowW('PainelBateriasWidget', None)
r = (ctypes.c_long * 4)()
u.GetWindowRect(h, r)
u.SetWindowPos(h, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x13)
time.sleep(0.5)
ps = ("Add-Type -AssemblyName System.Drawing;"
      "$b=New-Object System.Drawing.Bitmap %d,%d;$g=[System.Drawing.Graphics]::FromImage($b);"
      "$g.CopyFromScreen(%d,%d,0,0,$b.Size);"
      "$z=New-Object System.Drawing.Bitmap %d,%d;$g2=[System.Drawing.Graphics]::FromImage($z);"
      "$g2.InterpolationMode='NearestNeighbor';$g2.PixelOffsetMode='Half';"
      "$g2.DrawImage($b,0,0,%d,%d);$z.Save('%s')" % (rw, rh, r[0] + rx, r[1] + ry, rw * 4, rh * 4, rw * 4, rh * 4, saida))
subprocess.run(['powershell', '-NoProfile', '-Command', ps])
u.SetWindowPos(h, ctypes.c_void_p(-2), 0, 0, 0, 0, 0x13)
u.SetWindowPos(h, ctypes.c_void_p(1), 0, 0, 0, 0, 0x13)
print('painel em', r[0], r[1], 'tamanho', r[2] - r[0], r[3] - r[1])
