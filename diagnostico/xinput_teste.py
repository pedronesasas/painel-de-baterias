"""Lê a bateria dos controles XInput (modo Xbox) pelo próprio Windows."""
import ctypes

class XINPUT_BATTERY_INFORMATION(ctypes.Structure):
    _fields_ = [('BatteryType', ctypes.c_ubyte), ('BatteryLevel', ctypes.c_ubyte)]

x = ctypes.WinDLL('xinput1_4')
TIPOS = {0: 'desconectado', 1: 'com fio', 2: 'alcalina', 3: 'NiMH', 0xFF: 'desconhecido'}
NIVEIS = {0: 'vazia', 1: 'baixa', 2: 'média', 3: 'cheia'}
for i in range(4):
    b = XINPUT_BATTERY_INFORMATION()
    r = x.XInputGetBatteryInformation(i, 0, ctypes.byref(b))
    if r == 0:
        print(f'controle {i}: tipo={TIPOS.get(b.BatteryType, b.BatteryType)} nível={NIVEIS.get(b.BatteryLevel, b.BatteryLevel)}')
    else:
        print(f'controle {i}: nada (erro {r})')
