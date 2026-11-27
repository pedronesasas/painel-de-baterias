"""Desenha o painel num PNG (sobre um fundo de teste) para conferir o visual.

uso: python render_png.py <saida.png> [escala] [travado 0|1]
"""
import ctypes
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import desenho as D  # noqa: E402
import janela  # noqa: E402

saida = sys.argv[1]
s = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
travado = (sys.argv[3] != '0') if len(sys.argv) > 3 else True
agora = __import__('time').time()
estado = {'limite_baixa': 20, 'agora': agora, 'aparelhos': [
    dict(id='headset', nome='Headset V9 Pro', tipo='headset', conectado=True, nivel=90, carregando=False,
         situacao='na bateria', lido_em=agora, erro=''),
    dict(id='teclado', nome='Teclado AK992', tipo='teclado', conectado=True, nivel=46, carregando=False,
         situacao='na bateria', lido_em=agora, erro=''),
    dict(id='mouse', nome='Mouse Attack Shark', tipo='mouse', conectado=True, nivel=15, carregando=False,
         situacao='na bateria', lido_em=agora, erro=''),
    dict(id='controle', nome='Controle Nova 2 Lite', tipo='controle', conectado=True, nivel=88, carregando=True,
         situacao='carregando', lido_em=agora, erro=''),
]}
t, botao = janela.desenhar(estado, s, True, travado)
# compõe sobre um fundo escuro com "papel de parede" de teste, como no desktop dele
fundo = D.Tela(t.larg + 80, t.alt + 80)
fundo.retangulo(0, 0, fundo.larg, fundo.alt, 0, gradiente=(D.cor('#3A3D44'), D.cor('#0E0F12')))
fundo.circulo(fundo.larg * 0.7, fundo.alt * 0.3, fundo.larg * 0.35, D.cor('#C9CCD3', 0.55))
gfx = D.gp
gfx.GdipDrawImageI.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
gfx.GdipDrawImageI(fundo.g, t.bmp, 40, 40)
clsid = (ctypes.c_byte * 16)()
ctypes.windll.ole32.CLSIDFromString('{557CF406-1A04-11D3-9A73-0000F81EF32E}', clsid)
gfx.GdipSaveImageToFile.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_void_p]
print('salvo' if gfx.GdipSaveImageToFile(fundo.bmp, saida, clsid, None) == 0 else 'erro', t.larg, t.alt, botao)
