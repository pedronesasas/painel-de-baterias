"""Desenha a mesma linha do painel com motores de texto diferentes, em tamanho real e ampliado 3x."""
import ctypes
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import desenho as D  # noqa: E402

saida = sys.argv[1]
D.gp.GdipDrawImageRectI.argtypes = [ctypes.c_void_p, ctypes.c_void_p] + [ctypes.c_int] * 4
D.gp.GdipSaveImageToFile.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p]

MODOS = [('antes: GDI+', 'gdiplus', 5), ('GDI tons de cinza', 'gdi', 4), ('GDI ClearType -> cinza', 'gdi', 5),
         ('GDI ClearType natural -> cinza', 'gdi', 6)]
W, H = 300, 82
ZOOM = 3
grande = D.Tela(W + W * ZOOM + 10, H * len(MODOS) * ZOOM)
grande.retangulo(0, 0, grande.larg, grande.alt, 0, preenche=D.cor('#000000'))
for i, (nome, motor, q) in enumerate(MODOS):
    D.MOTOR_TEXTO, D.QUALIDADE_TEXTO = motor, q
    D._FONTES_GDI.clear()
    t = D.Tela(W, H)
    t.retangulo(0, 0, W, H, 0, gradiente=(D.cor('#2B3A5C'), D.cor('#161A24')))
    t.texto(nome, 4, 0, W, 16, 11, D.cor('#FFE066'))
    t.retangulo(0, 18, W, 62, 12, gradiente=(D.cor('#FFFFFF', 0.085), D.cor('#FFFFFF', 0.04)))
    t.retangulo(12, 30, 38, 38, 11, gradiente=(D.cor('#34D399', 0.34), D.cor('#34D399', 0.14)))
    t.icone('', 31, 49, 16, D.cor('#34D399'))
    t.texto('Headset V9 Pro', 62, 28, 170, 20, 13.5, D.cor('#FFFFFF', 0.95), fam=D.FAM_TEXTO_SEMI)
    t.circulo(65, 55.5, 3, D.cor('#34D399'))
    t.texto('Ligado · na bateria', 72, 47, 170, 17, 11, D.cor('#FFFFFF', 0.55))
    t.texto('90', 236, 23, 34, 30, 21, D.cor('#34D399'), valinha=2, fam=D.FAM_TITULO, justo=True)
    t.texto('%', 270, 27, 16, 24, 12, D.cor('#34D399', 0.75), valinha=2, fam=D.FAM_TEXTO_SEMI, justo=True)
    D.gp.GdipDrawImageRectI(grande.g, t.bmp, 0, i * H * ZOOM, W, H)                        # tamanho real
    D.gp.GdipDrawImageRectI(grande.g, t.bmp, W + 10, i * H * ZOOM, W * ZOOM, H * ZOOM)     # ampliado
    t.fechar()
clsid = (ctypes.c_byte * 16)()
ctypes.windll.ole32.CLSIDFromString('{557CF406-1A04-11D3-9A73-0000F81EF32E}', clsid)
print(D.gp.GdipSaveImageToFile(grande.bmp, saida, clsid, None))
