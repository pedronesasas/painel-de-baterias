"""Painel de Baterias: um widget na área de trabalho com a bateria do mouse, teclado,
controle e headset sem fio. Roda com pythonw (sem janela de terminal).
"""
import ctypes
import os
import sys
import time
import traceback

PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PASTA)


def registrar_erro():
    with open(os.path.join(PASTA, 'erros.log'), 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + traceback.format_exc() + '\n')


def main():
    if '--depois-de-fechar' in sys.argv:
        time.sleep(1.0)                                  # espera a cópia anterior sair
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))   # nítido em 125%/150%
    k32 = ctypes.windll.kernel32
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CreateMutexW(None, False, 'Local\\PainelDeBaterias')
    if k32.GetLastError() == 183:                        # já está aberto: só mostra a janela dele
        hwnd = ctypes.windll.user32.FindWindowW('PainelBateriasWidget', None)
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 4)
        return

    import aparelhos
    import janela

    cfg = janela.ler_config()
    if not cfg.get('instalado'):                         # 1ª vez: já liga o início automático
        janela.definir_inicio(True, os.path.abspath(__file__))
        cfg['instalado'] = True
        janela.salvar_config(cfg)

    widget = None
    monitor = aparelhos.Monitor(ao_mudar=lambda: widget and widget.mudou(),
                                ao_baixar=lambda ap: widget and widget.baixou(ap))
    widget = janela.Widget(monitor, os.path.abspath(__file__))
    monitor.iniciar()
    widget.rodar()
    monitor.parar.set()
    monitor.controle.parar()                             # fecha o ajudante do controle


if __name__ == '__main__':
    try:
        main()
    except Exception:
        registrar_erro()
        raise
