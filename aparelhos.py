"""Leitores de bateria de cada aparelho e o monitor que junta tudo.

Só comandos de leitura, todos com fonte conferida (ver memória do projeto e
diagnostico/). Nada de configuração ou firmware é enviado.
"""
import ctypes
import ctypes.wintypes as W
import glob
import json
import os
import queue
import subprocess
import threading
import time

import winhid

BAIXA = 20          # % que dispara o aviso
VOLTA = 25          # % que rearma o aviso depois de carregar


def agora():
    return time.time()


def _ocioso_seg():
    """Segundos desde a última tecla/mouse no Windows (GetLastInputInfo)."""
    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [('cbSize', W.UINT), ('dwTime', W.DWORD)]
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000


class Aparelho:
    """Estado de um aparelho, como aparece no painel."""

    def __init__(self, ident, nome, tipo):
        self.ident, self.nome, self.tipo = ident, nome, tipo
        self.conectado = False      # receptor/canal encontrado
        self.nivel = None           # 0..100 ou None
        self.carregando = False
        self.situacao = 'procurando'
        self.lido_em = None         # última leitura boa
        self.erro = ''
        self.lock = threading.Lock()

    def registrar(self, nivel, carregando, situacao):
        with self.lock:
            self.conectado = True
            self.nivel, self.carregando, self.situacao = nivel, carregando, situacao
            self.lido_em = agora()
            self.erro = ''

    def sem_leitura(self, situacao, conectado=True):
        with self.lock:
            self.conectado = conectado
            self.situacao = situacao

    def json(self):
        with self.lock:
            return dict(id=self.ident, nome=self.nome, tipo=self.tipo, conectado=self.conectado,
                        nivel=self.nivel, carregando=self.carregando, situacao=self.situacao,
                        lido_em=self.lido_em, erro=self.erro)


# ---------------------------------------------------------------- headset

class Headset(Aparelho):
    """MCHOSE V9 Pro 291D:385D: 55 65 01 na coleção FF90 -> 55 65 <nível> <status>."""
    VID, PID, PAGE = 0x291D, 0x385D, 0xFF90
    INTERVALO = 60

    def __init__(self):
        super().__init__('headset', 'Headset V9 Pro', 'headset')

    def ler(self):
        alvo = [d for d in winhid.devices(self.VID, self.PID) if d['usage_page'] == self.PAGE]
        if not alvo:
            return self.sem_leitura('receptor desconectado', conectado=False)
        try:
            with winhid.Device(alvo[0]['path']) as dev:
                if not dev.write(bytes([0x55, 0x65, 0x01]), 500):
                    return self.sem_leitura('sem resposta')
                fim = agora() + 1.0
                while agora() < fim:
                    r = dev.read(300)
                    if r and len(r) > 3 and r[0] == 0x55 and r[1] == 0x65 and 0 <= r[2] <= 100:
                        no_cabo = r[3] == 0x00
                        return self.registrar(r[2], no_cabo, 'no cabo' if no_cabo else 'na bateria')
        except OSError as e:
            self.erro = str(e)
        self.sem_leitura('desligado ou fora de alcance')


# ---------------------------------------------------------------- teclado

class Teclado(Aparelho):
    """Ajazz AK992 320F:50C3 (Evision): 04 seq 1A em FF1C:0092 -> byte 8 nível, 9 estado."""
    VID, PID = 0x320F, 0x50C3
    INTERVALO = 300     # bateria muda devagar
    RETENTAR = 30
    ATIVO = 10          # só pergunta se houve uso do PC nos últimos 10 s (teclado acordado)

    def __init__(self):
        super().__init__('teclado', 'Teclado AK992', 'teclado')
        self.seq = 0

    def ler(self):
        alvo = [d for d in winhid.devices(self.VID, self.PID)
                if d['usage_page'] == 0xFF1C and d['usage'] == 0x92]
        if not alvo:
            return self.sem_leitura('receptor desconectado', conectado=False)
        self.seq = self.seq % 0xFFFF + 1
        s = self.seq
        try:
            with winhid.Device(alvo[0]['path']) as dev:
                if dev.write(bytes([0x04, s & 0xFF, s >> 8, 0x1A]), 500):
                    fim = agora() + 1.5
                    while agora() < fim:
                        r = dev.read(200)
                        if (r and len(r) > 9 and r[0] == 0x04 and r[1] == (s & 0xFF)
                                and r[2] == (s >> 8) and r[3] == 0x1A and 0 <= r[8] <= 100):
                            carregando = r[9] in (1, 2)
                            return self.registrar(r[8], carregando,
                                                  'carregando' if carregando else 'na bateria')
        except OSError as e:
            self.erro = str(e)
        self.sem_leitura('dormindo ou desligado')


# ---------------------------------------------------------------- mouse

class Mouse(Aparelho):
    """Attack Shark 1D57:FA60: o próprio mouse manda 03 55 40 <sub> <nível> na coleção 000A."""
    VID, PID, PAGE = 0x1D57, 0xFA60, 0x000A
    SILENCIO = 60       # sem pacote por 60 s = dormindo/desligado

    def __init__(self):
        super().__init__('mouse', 'Mouse Attack Shark', 'mouse')
        self.ultimo_pacote = None

    def escutar(self, parar):
        """Roda numa thread própria, ouvindo o receptor o tempo todo."""
        while not parar.is_set():
            alvo = [d for d in winhid.devices(self.VID, self.PID) if d['usage_page'] == self.PAGE]
            if not alvo:
                self.sem_leitura('receptor desconectado', conectado=False)
                parar.wait(10)
                continue
            try:
                with winhid.Device(alvo[0]['path']) as dev:
                    with self.lock:
                        self.conectado = True
                    while not parar.is_set():
                        r = dev.read(5000)      # fica parado esperando; não gasta CPU
                        if r and len(r) >= 5 and r[0] == 0x03 and r[2] == 0x40:
                            self.ultimo_pacote = agora()
                            sub, nivel = r[3], r[4]
                            if sub == 0x02:
                                self.registrar(100, True, 'carga completa')
                            elif sub == 0x03:
                                self.registrar(self.nivel, True, 'carregando')
                            elif 1 <= nivel <= 100:
                                self.registrar(nivel, False, 'na bateria')
                        elif self.ultimo_pacote is None or agora() - self.ultimo_pacote > self.SILENCIO:
                            if self.lido_em is None:
                                self.sem_leitura('esperando o mouse (mexa nele)')
                            else:
                                self.sem_leitura('dormindo ou desligado')
            except OSError as e:
                self.erro = str(e)
                parar.wait(5)


# ---------------------------------------------------------------- controle

class Controle(Aparelho):
    """GameSir Nova 2 Lite (T4N2): 3537:1098 = controle ligado, 3537:2106 = só o receptor.

    A bateria vem do ajudante de 32 bits controle_gamesir/LeitorGameSir.exe, que usa a DLL do
    próprio GameSir Connect (SAPJoyUniDevice_GetDeviceInfo, só leitura). Bateria 255 = carregando.
    """
    VID = 0x3537
    INTERVALO = 15          # checa se está ligado
    BATERIA = 60            # pergunta a bateria
    ESPERA_LIGAR = 8        # segundos depois de ligar antes da 1ª pergunta
    EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'controle_gamesir', 'LeitorGameSir.exe')

    def __init__(self):
        super().__init__('controle', 'Controle Nova 2 Lite', 'controle')
        self.proc = None
        self.fila = queue.Queue()
        self.ultima_bateria = 0
        self.falhou_em = 0
        self.ligado_antes = False
        self.zeros = 0
        self.pronto = threading.Event()

    @staticmethod
    def _dll():
        base = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'GameSir Connect', 'resources', 'dfu')
        achadas = sorted(glob.glob(os.path.join(base, 'sapjoyuniapis_t4n2_x86_v*.dll')))
        return achadas[-1] if achadas else None

    def _ajudante(self):
        if self.proc and self.proc.poll() is None:
            return True
        if agora() - self.falhou_em < 300:       # não fica reabrindo se algo deu errado
            return False
        dll = self._dll()
        if not dll or not os.path.exists(self.EXE):
            self.falhou_em = agora()
            return False
        try:
            self.proc = subprocess.Popen([self.EXE, dll], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, text=True, bufsize=1,
                                         creationflags=0x08000000)     # sem janela
        except OSError:
            self.falhou_em = agora()
            return False
        self.pronto.clear()
        threading.Thread(target=self._ouvir, args=(self.proc,), daemon=True).start()
        return True

    def _ouvir(self, proc):
        for linha in proc.stdout:
            try:
                msg = json.loads(linha)
            except ValueError:
                continue
            if 'ok' in msg:
                self.fila.put(msg)
            elif msg.get('evento') == 'conectou':
                self.pronto.set()
            elif msg.get('evento') == 'desconectou':
                self.pronto.clear()

    def _pedir_bateria(self):
        if not self._ajudante():
            return None
        if not self.pronto.wait(6):              # a DLL leva ~2 s para achar o controle
            return None
        while not self.fila.empty():
            self.fila.get_nowait()
        try:
            self.proc.stdin.write('ler\n')
            self.proc.stdin.flush()
            msg = self.fila.get(timeout=3)
        except (OSError, ValueError, queue.Empty):
            return None
        return msg if msg.get('ok') else None

    def parar(self):
        """Fecha o ajudante (ele libera a DLL e sai); o próximo pedido abre um novo."""
        p, self.proc = self.proc, None
        if p and p.poll() is None:
            try:
                p.stdin.close()
                p.wait(3)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                p.kill()

    def ler(self):
        pids = {d['pid'] for d in winhid.devices(self.VID)}
        ligado = 0x1098 in pids
        if not ligado:
            if self.ligado_antes:
                self.parar()                      # a DLL fica num estado velho depois que o controle some
            self.ligado_antes = False
            return self.sem_leitura('controle desligado' if pids else 'receptor desconectado', conectado=False)
        if not self.ligado_antes:
            # acabou de ligar: o controle leva alguns segundos para mandar a bateria ao receptor
            self.ligado_antes = True
            self.zeros = 0
            self.ultima_bateria = agora() - self.BATERIA + self.ESPERA_LIGAR
            with self.lock:
                self.conectado, self.nivel, self.carregando = True, None, False
                self.situacao, self.lido_em = 'ligado · lendo a bateria…', None
            return
        if agora() - self.ultima_bateria < self.BATERIA:
            return
        self.ultima_bateria = agora()
        msg = self._pedir_bateria()
        if msg is None:
            if self.lido_em is None:
                self.sem_leitura('ligado · lendo a bateria…')
            self.ultima_bateria = agora() - self.BATERIA + self.ESPERA_LIGAR   # tenta de novo logo
            return
        if msg.get('carregando'):
            self.zeros = 0
            return self.registrar(self.nivel, True, 'carregando')
        nivel = int(msg['bateria'])
        if nivel <= 0:
            # 0% com o controle ligado não existe: é a DLL sem o dado ainda. Tenta de novo logo.
            self.zeros += 1
            if self.zeros >= 2:
                self.parar()                      # reabre a DLL do zero na próxima tentativa
                self.zeros = 0
            self.ultima_bateria = agora() - self.BATERIA + self.ESPERA_LIGAR
            return
        self.zeros = 0
        self.registrar(nivel, False, 'na bateria')


# ---------------------------------------------------------------- monitor

class Monitor:
    def __init__(self, ao_mudar=None, ao_baixar=None):
        self.headset, self.teclado = Headset(), Teclado()
        self.mouse, self.controle = Mouse(), Controle()
        self.todos = [self.headset, self.teclado, self.mouse, self.controle]
        self.ao_mudar = ao_mudar or (lambda: None)
        self.ao_baixar = ao_baixar or (lambda ap: None)
        self.parar = threading.Event()
        self.forcar = threading.Event()
        self._avisado = set()

    def estado(self):
        return dict(aparelhos=[a.json() for a in self.todos], agora=agora(), limite_baixa=BAIXA)

    def atualizar_agora(self):
        self.forcar.set()

    def iniciar(self):
        threading.Thread(target=self.mouse.escutar, args=(self.parar,), daemon=True).start()
        threading.Thread(target=self._laco, daemon=True).start()

    def _checar_avisos(self):
        for a in self.todos:
            if a.nivel is None or a.carregando:
                continue
            if a.nivel <= BAIXA and a.ident not in self._avisado:
                self._avisado.add(a.ident)
                self.ao_baixar(a)
            elif a.nivel >= VOLTA:
                self._avisado.discard(a.ident)

    def _laco(self):
        proximo = {a.ident: 0 for a in (self.headset, self.teclado, self.controle)}
        antes = None
        while not self.parar.is_set():
            forcado = self.forcar.is_set()
            self.forcar.clear()
            t = agora()
            for a in (self.headset, self.controle):
                if forcado or t >= proximo[a.ident]:
                    a.ler()
                    proximo[a.ident] = t + a.INTERVALO
            tk = self.teclado
            if (forcado or t >= proximo['teclado']) and (forcado or _ocioso_seg() <= tk.ATIVO):
                tk.ler()
                proximo['teclado'] = t + (tk.INTERVALO if tk.lido_em and t - tk.lido_em < 5
                                          else tk.RETENTAR)
            elif tk.lido_em is None and tk.situacao == 'procurando':
                tk.sem_leitura('esperando você usar o teclado')
            self._checar_avisos()
            foto = [(a.nivel, a.carregando, a.situacao, a.conectado) for a in self.todos]
            if foto != antes:
                antes = foto
                self.ao_mudar()
            self.forcar.wait(2)
