"""Widget fixo na área de trabalho + ícone na bandeja (Win32 puro via ctypes)."""
import ctypes
import ctypes.wintypes as W
import json
import os
import shutil
import sys
import time

import desenho as D

user32 = ctypes.WinDLL('user32', use_last_error=True)
shell32 = ctypes.WinDLL('shell32')
dwm = ctypes.WinDLL('dwmapi')
k32 = ctypes.WinDLL('kernel32')
P = ctypes.c_void_p
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
WINEVENTPROC = ctypes.WINFUNCTYPE(None, P, W.DWORD, W.HWND, W.LONG, W.LONG, W.DWORD, W.DWORD)

PASTA = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(PASTA, 'config.json')
INICIAR = os.path.join(os.environ.get('APPDATA', ''), r'Microsoft\Windows\Start Menu\Programs\Startup',
                       'Painel de Baterias.vbs')

WM_APP = 0x8000
MSG_BANDEJA, MSG_REDESENHAR, MSG_AVISO = WM_APP + 1, WM_APP + 2, WM_APP + 3
HWND_TOPMOST, HWND_NOTOPMOST, HWND_BOTTOM = -1, -2, 1
SWP_QUIETO = 0x0001 | 0x0002 | 0x0010            # NOSIZE | NOMOVE | NOACTIVATE

# janelas do próprio Windows que não devem tirar o painel da frente (menu iniciar, barra, etc.)
CLASSES_DESKTOP = {'WorkerW', 'Progman'}
CLASSES_SHELL = {'Shell_TrayWnd', 'Shell_SecondaryTrayWnd', 'Windows.UI.Core.CoreWindow', 'NotifyIconOverflowWindow',
                 'TopLevelWindowForOverflowXamlIsland', 'XamlExplorerHostIslandWindow', '#32768',
                 'ForegroundStaging', 'MultitaskingViewFrame', 'TaskListThumbnailWnd', 'Xaml_WindowedPopupClass',
                 'tooltips_class32'}


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [('cbSize', W.UINT), ('style', W.UINT), ('lpfnWndProc', WNDPROC), ('cbClsExtra', ctypes.c_int),
                ('cbWndExtra', ctypes.c_int), ('hInstance', P), ('hIcon', P), ('hCursor', P),
                ('hbrBackground', P), ('lpszMenuName', W.LPCWSTR), ('lpszClassName', W.LPCWSTR), ('hIconSm', P)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [('cbSize', W.DWORD), ('hWnd', W.HWND), ('uID', W.UINT), ('uFlags', W.UINT),
                ('uCallbackMessage', W.UINT), ('hIcon', P), ('szTip', W.WCHAR * 128), ('dwState', W.DWORD),
                ('dwStateMask', W.DWORD), ('szInfo', W.WCHAR * 256), ('uVersion', W.UINT),
                ('szInfoTitle', W.WCHAR * 64), ('dwInfoFlags', W.DWORD), ('guidItem', ctypes.c_byte * 16),
                ('hBalloonIcon', P)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [('BlendOp', ctypes.c_ubyte), ('BlendFlags', ctypes.c_ubyte),
                ('SourceConstantAlpha', ctypes.c_ubyte), ('AlphaFormat', ctypes.c_ubyte)]


class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [('AccentState', ctypes.c_int), ('AccentFlags', ctypes.c_int),
                ('GradientColor', W.DWORD), ('AnimationId', ctypes.c_int)]


class WCADATA(ctypes.Structure):
    _fields_ = [('Attrib', ctypes.c_int), ('pvData', P), ('cbData', ctypes.c_size_t)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [('cbSize', W.DWORD), ('rcMonitor', W.RECT), ('rcWork', W.RECT), ('dwFlags', W.DWORD)]


user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.CreateWindowExW.restype = W.HWND
user32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, W.HWND, P, P, P]
user32.UpdateLayeredWindow.argtypes = [W.HWND, P, ctypes.POINTER(W.POINT), ctypes.POINTER(W.SIZE), P,
                                       ctypes.POINTER(W.POINT), W.DWORD, ctypes.POINTER(BLENDFUNCTION), W.DWORD]
user32.SetWindowPos.argtypes = [W.HWND, P, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
user32.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
user32.GetMessageW.argtypes = [ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(W.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(W.MSG)]
user32.CreatePopupMenu.restype = P
user32.AppendMenuW.argtypes = [P, W.UINT, ctypes.c_size_t, W.LPCWSTR]
user32.TrackPopupMenu.argtypes = [P, W.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HWND, P]
user32.DestroyMenu.argtypes = [P]
user32.DestroyIcon.argtypes = [P]
user32.LoadCursorW.restype = P
user32.LoadCursorW.argtypes = [P, P]
user32.SetCursor.argtypes = [P]
user32.GetDpiForWindow.argtypes = [W.HWND]
user32.SetTimer.argtypes = [W.HWND, ctypes.c_size_t, W.UINT, P]
user32.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
user32.SetForegroundWindow.argtypes = [W.HWND]
user32.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
user32.IsWindowVisible.argtypes = [W.HWND]
user32.DestroyWindow.argtypes = [W.HWND]
user32.SetWindowCompositionAttribute.argtypes = [W.HWND, ctypes.POINTER(WCADATA)]
user32.MonitorFromPoint.restype = P
user32.MonitorFromPoint.argtypes = [W.POINT, W.DWORD]
user32.GetMonitorInfoW.argtypes = [P, ctypes.POINTER(MONITORINFO)]
user32.RegisterWindowMessageW.argtypes = [W.LPCWSTR]
user32.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
user32.SetWinEventHook.restype = P
user32.SetWinEventHook.argtypes = [W.DWORD, W.DWORD, P, WINEVENTPROC, W.DWORD, W.DWORD, W.DWORD]
user32.UnhookWinEvent.argtypes = [P]
shell32.Shell_NotifyIconW.argtypes = [W.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
dwm.DwmSetWindowAttribute.argtypes = [W.HWND, W.DWORD, P, W.DWORD]
k32.GetModuleHandleW.restype = P
k32.GetModuleHandleW.argtypes = [W.LPCWSTR]

# ----------------------------------------------------------------- aparência
VERDE, AMARELO, VERMELHO, AZUL, CINZA, AMBAR = '#34D399', '#FBBF24', '#F87171', '#60A5FA', '#9CA3AF', '#FCD34D'
GLIFO = {'headset': '', 'teclado': '', 'mouse': '', 'controle': ''}
RAIO_BOLT, ALERTA, CADEADO, ABERTO = '', '', '', ''
NOME_CURTO = {'headset': 'Headset', 'teclado': 'Teclado', 'mouse': 'Mouse', 'controle': 'Controle'}
OK = ('na bateria', 'no cabo', 'carregando', 'carga completa')
BRANCO = '#FFFFFF'

LARG, PAD, CAB, LINHA, VAO, FAIXA, BOTAO = 320, 14, 50, 62, 8, 52, 28


def _cor_nivel(n, carregando):
    if carregando:
        return AZUL
    if n is None:
        return CINZA
    if n <= 20:
        return VERMELHO
    if n <= 50:
        return AMARELO
    return VERDE


def _ha(t):
    if not t:
        return ''
    s = time.time() - t
    if s < 90:
        return 'agora'
    if s < 3600:
        return f'há {int(s // 60)} min'
    return f'há {int(s // 3600)} h'


def visual(a, limite):
    """Decide cor, porcentagem e frase de um aparelho."""
    n, c = a['nivel'], a['carregando']
    vivo = a['conectado'] and a['situacao'] in OK
    base = dict(cor=CINZA, num=None, frase=a['situacao'].capitalize(), barra=None, baixa=False, apagado=True,
                ponto=CINZA)
    if not a['conectado']:
        return base
    if n is None:
        if c:
            return dict(base, cor=AZUL, frase='Ligado · carregando', apagado=False, ponto=AZUL)
        return dict(base, apagado=False, ponto=VERDE)
    cor = _cor_nivel(n, c)
    if not vivo:
        return dict(base, cor=cor, num=n, barra=n,
                    frase=f"{a['situacao'].capitalize()} · visto {_ha(a['lido_em'])}")
    baixa = not c and n <= limite
    if c:
        frase = {'carga completa': 'Carga completa', 'no cabo': 'Ligado · no cabo'}.get(a['situacao'],
                                                                                       'Ligado · carregando')
    elif baixa:
        frase = 'Bateria baixa · coloque para carregar'
    else:
        frase = 'Ligado · na bateria'
    return dict(cor=cor, num=n, frase=frase, barra=n, baixa=baixa, apagado=False, ponto=cor)


def desenhar(estado, s, vidro, travado):
    """Devolve (tela, retângulo do cadeado em pixels da janela)."""
    aps = estado['aparelhos']
    vis = [visual(a, estado['limite_baixa']) for a in aps]
    baixos = [(NOME_CURTO[a['tipo']], a['nivel']) for a, v in zip(aps, vis) if v['baixa']]
    sombra = 0 if vidro else 14
    alt_log = PAD + CAB + len(aps) * LINHA + (len(aps) - 1) * VAO + ((VAO + FAIXA) if baixos else 0) + PAD
    t = D.Tela(int((LARG + 2 * sombra) * s), int((alt_log + 2 * sombra) * s))
    o, L, H = sombra * s, LARG * s, alt_log * s

    def px(v):
        return v * s

    # sombra suave (só quando não há desfoque do Windows)
    for i in range(sombra, 0, -2):
        t.retangulo(o - px(i * 0.6), o - px(i * 0.3), L + px(i * 1.2), H + px(i * 1.2), px(18 + i),
                    preenche=D.cor('#000000', 0.035))
    # base
    fundo = (D.cor('#1E2129', 0.30), D.cor('#101217', 0.42)) if vidro else \
            (D.cor('#1E2129', 0.76), D.cor('#101217', 0.84))
    t.retangulo(o, o, L, H, px(18), gradiente=fundo,
                borda_gradiente=(D.cor(BRANCO, 0.22), D.cor(BRANCO, 0.05)), espessura=px(1))

    # cabeçalho
    x0, larg_util = o + px(PAD), L - px(2 * PAD)
    t.texto('Baterias', x0, o + px(PAD - 1), px(200), px(24), px(17), D.cor(BRANCO, 0.96), fam=D.FAM_TITULO)
    lidos = [a['lido_em'] for a in aps if a['lido_em']]
    if not travado:
        sub, cor_sub = 'Destravado · arraste para mover', D.cor(AMBAR, 0.85)
    else:
        ligados = sum(1 for a in aps if a['conectado'])
        sub = f'{ligados} de {len(aps)} ligados · atualizado {_ha(max(lidos))}' if lidos else 'procurando aparelhos…'
        cor_sub = D.cor(BRANCO, 0.48)
    t.texto(sub, x0, o + px(PAD + 22), larg_util - px(BOTAO + 8), px(16), px(11), cor_sub)
    bx, by = o + L - px(PAD + BOTAO), o + px(PAD + 4)
    if travado:
        t.retangulo(bx, by, px(BOTAO), px(BOTAO), px(9), preenche=D.cor(BRANCO, 0.07),
                    borda=D.cor(BRANCO, 0.08), espessura=px(1))
        t.icone(CADEADO, bx + px(BOTAO / 2), by + px(BOTAO / 2), px(12), D.cor(BRANCO, 0.70))
    else:
        t.retangulo(bx, by, px(BOTAO), px(BOTAO), px(9), preenche=D.cor(AMBAR, 0.20),
                    borda=D.cor(AMBAR, 0.45), espessura=px(1))
        t.icone(ABERTO, bx + px(BOTAO / 2), by + px(BOTAO / 2), px(12), D.cor(AMBAR, 1.0))
    botao = (int(bx), int(by), int(px(BOTAO)), int(px(BOTAO)))

    # linhas
    y = o + px(PAD + CAB)
    for a, v in zip(aps, vis):
        lh = px(LINHA)
        if v['baixa']:
            t.retangulo(x0, y, larg_util, lh, px(14), gradiente=(D.cor(VERMELHO, 0.14), D.cor(VERMELHO, 0.07)),
                        borda=D.cor(VERMELHO, 0.50), espessura=px(1))
        else:
            t.retangulo(x0, y, larg_util, lh, px(14), gradiente=(D.cor(BRANCO, 0.085), D.cor(BRANCO, 0.04)),
                        borda_gradiente=(D.cor(BRANCO, 0.13), D.cor(BRANCO, 0.04)), espessura=px(1))
        # ícone
        ix, iy, ilado = x0 + px(12), y + (lh - px(38)) / 2, px(38)
        if v['apagado']:
            t.retangulo(ix, iy, ilado, ilado, px(11), gradiente=(D.cor(BRANCO, 0.09), D.cor(BRANCO, 0.05)))
            cor_glifo = D.cor(BRANCO, 0.45)
        else:
            t.retangulo(ix, iy, ilado, ilado, px(11), gradiente=(D.cor(v['cor'], 0.34), D.cor(v['cor'], 0.14)),
                        borda=D.cor(v['cor'], 0.25), espessura=px(1))
            cor_glifo = D.cor(v['cor'], 1.0)
        t.icone(GLIFO[a['tipo']], ix + ilado / 2, iy + ilado / 2, px(16), cor_glifo)
        # porcentagem
        xr = x0 + larg_util - px(14)
        if v['num'] is not None:
            num = str(v['num'])
            cor_num = D.cor(v['cor'], 1.0 if not v['apagado'] else 0.5)
            wp = t.largura('%', px(12), fam=D.FAM_TEXTO_SEMI)
            wn = t.largura(num, px(21), fam=D.FAM_TITULO)
            gap = px(1.5)
            t.texto('%', xr - wp, y + px(9), wp + px(2), px(24), px(12),
                    D.cor(v['cor'], 0.75 if not v['apagado'] else 0.4), valinha=2, fam=D.FAM_TEXTO_SEMI, justo=True)
            t.texto(num, xr - wp - gap - wn, y + px(5), wn + px(2), px(30), px(21), cor_num, valinha=2,
                    fam=D.FAM_TITULO, justo=True)
            esq_pct = xr - wp - gap - wn
            if a['carregando']:
                t.icone(RAIO_BOLT, esq_pct - px(9), y + px(23), px(10), D.cor(AZUL, 1.0))
                esq_pct -= px(18)
        else:
            t.texto('—', xr - px(30), y + px(6), px(30), px(28), px(18), D.cor(BRANCO, 0.30), alinha=2)
            esq_pct = xr - px(30)
        # nome e situação
        tx = x0 + px(62)
        t.texto(a['nome'], tx, y + px(10), esq_pct - tx - px(6), px(20), px(13.5),
                D.cor(BRANCO, 0.95 if not v['apagado'] else 0.62), fam=D.FAM_TEXTO_SEMI)
        t.circulo(tx + px(3), y + px(37.5), px(3), D.cor(v['ponto'], 1.0 if not v['apagado'] else 0.6))
        cor_frase = D.cor('#FCA5A5', 1.0) if v['baixa'] else D.cor(BRANCO, 0.55 if not v['apagado'] else 0.42)
        t.texto(v['frase'], tx + px(10), y + px(29), xr - tx - px(10), px(17), px(11), cor_frase)
        # barra
        bx2, by2, bw2, bh2 = tx, y + px(48), xr - tx, px(5)
        t.retangulo(bx2, by2, bw2, bh2, bh2 / 2, preenche=D.cor(BRANCO, 0.08))
        if v['barra']:
            fw = max(bh2, bw2 * v['barra'] / 100)
            if v['apagado']:
                t.retangulo(bx2, by2, fw, bh2, bh2 / 2, preenche=D.cor(v['cor'], 0.40))
            else:
                t.retangulo(bx2, by2, fw, bh2, bh2 / 2, horizontal=True,
                            gradiente=(D.cor(v['cor'], 0.60), D.cor(v['cor'], 1.0)))
        y += px(LINHA + VAO)

    # faixa de aviso
    if baixos:
        fh = px(FAIXA)
        t.retangulo(x0, y, larg_util, fh, px(14), gradiente=(D.cor(VERMELHO, 0.30), D.cor(VERMELHO, 0.16)),
                    borda=D.cor(VERMELHO, 0.55), espessura=px(1))
        t.circulo(x0 + px(26), y + fh / 2, px(14), D.cor(VERMELHO, 0.25))
        t.icone(ALERTA, x0 + px(26), y + fh / 2 - px(1), px(12), D.cor('#FECACA', 1.0))
        if len(baixos) == 1:
            msg = f'{baixos[0][0]} com {baixos[0][1]}% de bateria'
        else:
            nomes = [b[0] for b in baixos]
            msg = ', '.join(nomes[:-1]) + ' e ' + nomes[-1] + ' com bateria baixa'
        tx, tw = x0 + px(50), larg_util - px(60)
        t.texto(msg, tx, y + px(8), tw, px(19), px(13), D.cor(BRANCO, 0.97), fam=D.FAM_TEXTO_SEMI)
        t.texto('Coloque para carregar!', tx, y + px(27), tw, px(17), px(11.5), D.cor('#FCA5A5', 1.0))
    return t, botao


def icone_bandeja(estado):
    """Bateria pequena com a cor do aparelho mais descarregado."""
    t = D.Tela(32, 32)
    niveis = [a['nivel'] for a in estado['aparelhos']
              if a['nivel'] is not None and a['conectado'] and a['situacao'] in OK]
    menor = min(niveis) if niveis else None
    t.retangulo(2, 8, 25, 16, 3.5, borda=D.cor(BRANCO, 1.0), espessura=2.2)
    t.retangulo(27.5, 13, 3, 6, 1.2, preenche=D.cor(BRANCO, 1.0))
    if menor is not None:
        t.retangulo(5, 11, max(2.5, 19 * menor / 100), 10, 1.5, preenche=D.cor(_cor_nivel(menor, False), 1.0))
    h = t.hicon()
    t.fechar()
    return h


# ----------------------------------------------------------------- configuração
def ler_config():
    try:
        with open(CONFIG, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def salvar_config(c):
    try:
        with open(CONFIG, 'w', encoding='utf-8') as f:
            json.dump(c, f, indent=2)
    except OSError:
        pass


def inicia_com_windows():
    return os.path.exists(INICIAR)


def definir_inicio(ligar, script):
    if ligar:
        os.makedirs(os.path.dirname(INICIAR), exist_ok=True)
        pythonw = 'pythonw.exe'
        if not shutil.which('pythonw'):                  # Python fora do PATH: usa o caminho completo
            perto = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
            if os.path.exists(perto):
                pythonw = perto
        with open(INICIAR, 'w', encoding='utf-16') as f:
            f.write('CreateObject("WScript.Shell").Run """%s"" ""%s""", 0, False\r\n' % (pythonw, script))
    elif os.path.exists(INICIAR):
        os.remove(INICIAR)


def _xy(lp):
    x, y = lp & 0xFFFF, (lp >> 16) & 0xFFFF
    return (x - 0x10000 if x & 0x8000 else x), (y - 0x10000 if y & 0x8000 else y)


def _classe(hwnd):
    b = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, b, 128)
    return b.value


# ----------------------------------------------------------------- janela
class Widget:
    CLASSE = 'PainelBateriasWidget'

    def __init__(self, monitor, script):
        self.monitor, self.script = monitor, script
        self.cfg = ler_config()
        self.vidro = self.cfg.get('vidro', True)
        self.travado = self.cfg.get('travado', True)
        self.hicon = None
        self.aviso = None
        self.hwnd = None
        self.botao = (0, 0, 0, 0)
        self.na_frente = False
        self.msg_taskbar = user32.RegisterWindowMessageW('TaskbarCreated')
        self._proc = WNDPROC(self._wndproc)
        self._evento = WINEVENTPROC(self._primeiro_plano)
        hinst = k32.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(wc)
        wc.lpfnWndProc = self._proc
        wc.hInstance = hinst
        wc.hCursor = user32.LoadCursorW(None, P(32512))
        wc.lpszClassName = self.CLASSE
        user32.RegisterClassExW(ctypes.byref(wc))
        ex = 0x00080000 | 0x00000080 | 0x08000000      # LAYERED | TOOLWINDOW | NOACTIVATE
        if self.cfg.get('por_cima'):
            ex |= 0x00000008                             # TOPMOST
        self.hwnd = user32.CreateWindowExW(ex, self.CLASSE, 'Painel de Baterias', 0x80000000,  # WS_POPUP
                                           0, 0, 10, 10, None, None, hinst, None)
        if not self.hwnd:
            raise OSError(ctypes.get_last_error(), 'CreateWindowExW falhou')
        self.escala = user32.GetDpiForWindow(self.hwnd) / 96
        if self.vidro:
            self._aplicar_vidro()
        self.redesenhar(posicionar=True)
        if not self.cfg.get('escondido'):
            user32.ShowWindow(self.hwnd, 4)              # SW_SHOWNOACTIVATE
        if not self.cfg.get('por_cima'):
            self._para_tras()
        # avisa quando outra janela vem para frente (mostrar área de trabalho, abrir programa)
        self.gancho = user32.SetWinEventHook(3, 3, None, self._evento, 0, 0, 0)   # EVENT_SYSTEM_FOREGROUND
        self._bandeja(0)                                  # NIM_ADD
        user32.SetTimer(self.hwnd, 1, 60000, None)       # só para atualizar o "há X min"

    # --- camada: fixo na área de trabalho
    def _para_frente(self):
        user32.SetWindowPos(self.hwnd, P(HWND_TOPMOST), 0, 0, 0, 0, SWP_QUIETO)
        self.na_frente = True

    def _para_tras(self):
        user32.SetWindowPos(self.hwnd, P(HWND_NOTOPMOST), 0, 0, 0, 0, SWP_QUIETO)
        user32.SetWindowPos(self.hwnd, P(HWND_BOTTOM), 0, 0, 0, 0, SWP_QUIETO)
        self.na_frente = False

    def _primeiro_plano(self, gancho, evento, hwnd, obj, filho, thread, tempo):
        try:
            if self.cfg.get('por_cima') or not hwnd or hwnd == self.hwnd:
                return
            cls = _classe(hwnd)
            if cls in CLASSES_DESKTOP:
                self._para_frente()                       # área de trabalho à mostra: painel junto
            elif cls not in CLASSES_SHELL and self.na_frente:
                self._para_tras()                         # abriu um programa: painel volta para trás
        except Exception:
            self._log()

    # --- efeitos
    def _aplicar_vidro(self):
        canto = ctypes.c_int(2)                          # DWMWCP_ROUND
        dwm.DwmSetWindowAttribute(self.hwnd, 33, ctypes.byref(canto), 4)
        ap = ACCENT_POLICY(4, 0, 0x08100C0A, 0)          # acrílico com leve tom escuro (ABGR)
        d = WCADATA(19, ctypes.cast(ctypes.byref(ap), P), ctypes.sizeof(ap))
        user32.SetWindowCompositionAttribute(self.hwnd, ctypes.byref(d))

    # --- desenho
    def redesenhar(self, posicionar=False):
        t, self.botao = desenhar(self.monitor.estado(), self.escala, self.vidro, self.travado)
        tam = W.SIZE(t.larg, t.alt)
        origem = W.POINT(0, 0)
        bf = BLENDFUNCTION(0, 0, 255, 1)
        destino = None
        if posicionar:
            x, y = self.cfg.get('x'), self.cfg.get('y')
            if x is None or not self._na_tela(x, y):
                area = self._area_trabalho()
                x, y = area.right - t.larg - int(24 * self.escala), area.top + int(24 * self.escala)
            destino = ctypes.byref(W.POINT(x, y))
        ok = user32.UpdateLayeredWindow(self.hwnd, None, destino, ctypes.byref(tam), t.dc, ctypes.byref(origem),
                                        0, ctypes.byref(bf), 2)
        t.fechar()
        if not ok:
            raise OSError(ctypes.get_last_error(), 'UpdateLayeredWindow falhou')

    def _area_trabalho(self, x=0, y=0):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(mi)
        user32.GetMonitorInfoW(user32.MonitorFromPoint(W.POINT(x, y), 1), ctypes.byref(mi))
        return mi.rcWork

    def _na_tela(self, x, y):
        return bool(user32.MonitorFromPoint(W.POINT(x + 40, y + 20), 0))

    def _no_botao(self, x, y):
        bx, by, bw, bh = self.botao
        return bx <= x < bx + bw and by <= y < by + bh

    def _relativo(self, lp):
        x, y = _xy(lp)
        r = W.RECT()
        user32.GetWindowRect(self.hwnd, ctypes.byref(r))
        return x - r.left, y - r.top

    # --- bandeja
    def _resumo(self):
        partes = []
        for a in self.monitor.estado()['aparelhos']:
            nome = NOME_CURTO[a['tipo']]
            if a['nivel'] is not None and a['conectado'] and a['situacao'] in OK:
                partes.append(f"{nome} {a['nivel']}%" + (' ⚡' if a['carregando'] else ''))
            else:
                partes.append(f'{nome} —')
        return ' · '.join(partes)[:127]

    def _bandeja(self, acao, titulo=None, texto=None):
        novo = icone_bandeja(self.monitor.estado())
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(nid)
        nid.hWnd, nid.uID = self.hwnd, 1
        nid.uFlags = 0x1 | 0x2 | 0x4                     # MESSAGE | ICON | TIP
        nid.uCallbackMessage = MSG_BANDEJA
        nid.hIcon = novo
        nid.szTip = self._resumo()
        if titulo:
            nid.uFlags |= 0x10                           # INFO (notificação)
            nid.szInfoTitle, nid.szInfo, nid.dwInfoFlags = titulo[:63], texto[:255], 0x2
        shell32.Shell_NotifyIconW(acao, ctypes.byref(nid))
        if self.hicon:
            user32.DestroyIcon(self.hicon)
        self.hicon = novo

    def _remover_bandeja(self):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(nid)
        nid.hWnd, nid.uID = self.hwnd, 1
        shell32.Shell_NotifyIconW(2, ctypes.byref(nid))

    # --- menu
    def _menu(self):
        visivel = user32.IsWindowVisible(self.hwnd)
        m = user32.CreatePopupMenu()
        user32.AppendMenuW(m, 0, 1, 'Atualizar agora')
        user32.AppendMenuW(m, 0, 4, 'Esconder painel' if visivel else 'Mostrar painel')
        user32.AppendMenuW(m, 0x800, 0, None)
        user32.AppendMenuW(m, 0x8 if self.travado else 0, 6, 'Travar posição')
        user32.AppendMenuW(m, 0x8 if self.cfg.get('por_cima') else 0, 2, 'Sempre por cima das janelas')
        user32.AppendMenuW(m, 0x8 if self.vidro else 0, 5, 'Efeito vidro (desfoque)')
        user32.AppendMenuW(m, 0x8 if inicia_com_windows() else 0, 3, 'Abrir junto com o Windows')
        user32.AppendMenuW(m, 0x800, 0, None)
        user32.AppendMenuW(m, 0, 9, 'Fechar o Painel de Baterias')
        pt = W.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(self.hwnd)
        cmd = user32.TrackPopupMenu(m, 0x100 | 0x2, pt.x, pt.y, 0, self.hwnd, None)
        user32.DestroyMenu(m)
        user32.PostMessageW(self.hwnd, 0, 0, 0)
        if cmd == 1:
            self.monitor.atualizar_agora()
        elif cmd == 2:
            self.cfg['por_cima'] = not self.cfg.get('por_cima')
            salvar_config(self.cfg)
            if self.cfg['por_cima']:
                self._para_frente()
            else:
                self._para_tras()
        elif cmd == 3:
            definir_inicio(not inicia_com_windows(), self.script)
        elif cmd == 4:
            self._alternar()
        elif cmd == 5:
            self.cfg['vidro'] = not self.vidro
            salvar_config(self.cfg)
            self._reiniciar_janela()
        elif cmd == 6:
            self._alternar_trava()
        elif cmd == 9:
            user32.DestroyWindow(self.hwnd)

    def _alternar_trava(self):
        self.travado = not self.travado
        self.cfg['travado'] = self.travado
        salvar_config(self.cfg)
        self.redesenhar()

    def _reiniciar_janela(self):
        """O desfoque do Windows só se liga/desliga direito recriando a janela: reabre o programa."""
        import subprocess
        import sys
        subprocess.Popen([sys.executable, self.script, '--depois-de-fechar'], close_fds=True)
        user32.DestroyWindow(self.hwnd)

    def _alternar(self):
        if user32.IsWindowVisible(self.hwnd):
            user32.ShowWindow(self.hwnd, 0)
            self.cfg['escondido'] = True
        else:
            user32.ShowWindow(self.hwnd, 4)
            self.cfg['escondido'] = False
            if not self.cfg.get('por_cima'):
                self._para_frente()                       # aparece na hora; volta para trás no próximo programa
        salvar_config(self.cfg)

    def _salvar_posicao(self):
        r = W.RECT()
        user32.GetWindowRect(self.hwnd, ctypes.byref(r))
        self.cfg['x'], self.cfg['y'] = r.left, r.top
        salvar_config(self.cfg)

    # --- mensagens vindas do monitor (outra thread)
    def mudou(self):
        user32.PostMessageW(self.hwnd, MSG_REDESENHAR, 0, 0)

    def baixou(self, ap):
        self.aviso = ap
        user32.PostMessageW(self.hwnd, MSG_AVISO, 0, 0)

    def _log(self):
        import traceback
        with open(os.path.join(PASTA, 'erros.log'), 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + traceback.format_exc() + '\n')

    def _wndproc(self, hwnd, msg, wp, lp):
        try:
            if msg == 0x0084:                            # NCHITTEST
                x, y = self._relativo(lp)
                if self._no_botao(x, y) or self.travado:
                    return 1                             # HTCLIENT: clique normal
                return 2                                 # HTCAPTION: arrastar
            if msg == 0x0021:                            # MOUSEACTIVATE: não roubar o foco
                return 3
            if msg == 0x0020 and (lp & 0xFFFF) == 1:     # SETCURSOR sobre a área do cliente
                pt = W.POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                x, y = self._relativo((pt.x & 0xFFFF) | ((pt.y & 0xFFFF) << 16))
                if self._no_botao(x, y):
                    user32.SetCursor(user32.LoadCursorW(None, P(32649)))   # mãozinha
                    return 1
            if msg == 0x0202:                            # clique esquerdo
                x, y = _xy(lp)
                if self._no_botao(x, y):
                    self._alternar_trava()
                return 0
            if msg in (0x00A5, 0x0205):                  # botão direito (arrastável ou não)
                self._menu()
                return 0
            if msg == 0x0232:                            # terminou de arrastar
                self._salvar_posicao()
                return 0
            if msg == MSG_BANDEJA:
                ev = lp & 0xFFFF
                if ev == 0x0202:                         # clique esquerdo no ícone: mostra/esconde
                    self._alternar()
                elif ev == 0x0205:
                    self._menu()
                return 0
            if msg in (MSG_REDESENHAR, 0x0113):          # mudança ou timer
                self.redesenhar()
                self._bandeja(1)
                return 0
            if msg == MSG_AVISO and self.aviso:
                a = self.aviso
                self.redesenhar()
                self._bandeja(1, f"{a.nome}: bateria em {a.nivel}%", 'Coloque para carregar.')
                return 0
            if msg == 0x02E0:                            # mudou de monitor/escala
                self.escala = (wp & 0xFFFF) / 96
                self.redesenhar()
                return 0
            if msg == self.msg_taskbar:                  # Explorer reiniciou: põe o ícone de novo
                self._bandeja(0)
                return 0
            if msg == 0x0002:                            # DESTROY
                user32.UnhookWinEvent(self.gancho)
                self._remover_bandeja()
                user32.PostQuitMessage(0)
                return 0
        except Exception:                                # nunca derrubar o programa por causa de um desenho
            self._log()
        return user32.DefWindowProcW(hwnd, msg, wp, lp)

    def rodar(self):
        m = W.MSG()
        while user32.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(m))
            user32.DispatchMessageW(ctypes.byref(m))
