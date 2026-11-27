"""Acesso HID no Windows usando só ctypes (hid.dll, setupapi, kernel32).

Não precisa instalar nada: tudo vem do próprio Windows.
"""
import ctypes
import ctypes.wintypes as W

setupapi = ctypes.WinDLL('setupapi', use_last_error=True)
hid = ctypes.WinDLL('hid', use_last_error=True)
k32 = ctypes.WinDLL('kernel32', use_last_error=True)


class GUID(ctypes.Structure):
    _fields_ = [('d1', W.DWORD), ('d2', W.WORD), ('d3', W.WORD), ('d4', ctypes.c_ubyte * 8)]


class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
    _fields_ = [('cbSize', W.DWORD), ('guid', GUID), ('flags', W.DWORD), ('rsv', ctypes.c_void_p)]


class HIDD_ATTRIBUTES(ctypes.Structure):
    _fields_ = [('Size', W.ULONG), ('VendorID', W.USHORT), ('ProductID', W.USHORT), ('Version', W.USHORT)]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [('Usage', W.USHORT), ('UsagePage', W.USHORT), ('InputReportByteLength', W.USHORT),
                ('OutputReportByteLength', W.USHORT), ('FeatureReportByteLength', W.USHORT),
                ('Reserved', W.USHORT * 17), ('NumberLinkCollectionNodes', W.USHORT),
                ('NumberInputButtonCaps', W.USHORT), ('NumberInputValueCaps', W.USHORT),
                ('NumberInputDataIndices', W.USHORT), ('NumberOutputButtonCaps', W.USHORT),
                ('NumberOutputValueCaps', W.USHORT), ('NumberOutputDataIndices', W.USHORT),
                ('NumberFeatureButtonCaps', W.USHORT), ('NumberFeatureValueCaps', W.USHORT),
                ('NumberFeatureDataIndices', W.USHORT)]


class OVERLAPPED(ctypes.Structure):
    _fields_ = [('Internal', ctypes.c_void_p), ('InternalHigh', ctypes.c_void_p),
                ('Offset', W.DWORD), ('OffsetHigh', W.DWORD), ('hEvent', W.HANDLE)]


setupapi.SetupDiGetClassDevsW.restype = W.HANDLE
setupapi.SetupDiGetClassDevsW.argtypes = [ctypes.POINTER(GUID), W.LPCWSTR, W.HWND, W.DWORD]
setupapi.SetupDiEnumDeviceInterfaces.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.POINTER(GUID), W.DWORD,
                                                 ctypes.POINTER(SP_DEVICE_INTERFACE_DATA)]
setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [W.HANDLE, ctypes.POINTER(SP_DEVICE_INTERFACE_DATA),
                                                      ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD),
                                                      ctypes.c_void_p]
setupapi.SetupDiDestroyDeviceInfoList.argtypes = [W.HANDLE]
k32.CreateFileW.restype = W.HANDLE
k32.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
k32.CloseHandle.argtypes = [W.HANDLE]
k32.ReadFile.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.POINTER(OVERLAPPED)]
k32.WriteFile.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD), ctypes.POINTER(OVERLAPPED)]
k32.GetOverlappedResult.argtypes = [W.HANDLE, ctypes.POINTER(OVERLAPPED), ctypes.POINTER(W.DWORD), W.BOOL]
k32.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
k32.CancelIo.argtypes = [W.HANDLE]
k32.ResetEvent.argtypes = [W.HANDLE]
k32.CreateEventW.restype = W.HANDLE
k32.CreateEventW.argtypes = [ctypes.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
hid.HidD_GetHidGuid.argtypes = [ctypes.POINTER(GUID)]
hid.HidD_GetAttributes.argtypes = [W.HANDLE, ctypes.POINTER(HIDD_ATTRIBUTES)]
hid.HidD_GetPreparsedData.argtypes = [W.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(HIDP_CAPS)]
for _n in ('HidD_GetProductString', 'HidD_GetManufacturerString', 'HidD_GetFeature', 'HidD_SetFeature',
           'HidD_GetInputReport', 'HidD_SetOutputReport'):
    getattr(hid, _n).argtypes = [W.HANDLE, ctypes.c_void_p, W.ULONG]

INVALID = W.HANDLE(-1).value
GENERIC_READ, GENERIC_WRITE = 0x80000000, 0x40000000
SHARE_RW = 3
OPEN_EXISTING = 3
FILE_FLAG_OVERLAPPED = 0x40000000


def _hid_guid():
    g = GUID()
    hid.HidD_GetHidGuid(ctypes.byref(g))
    return g


def enumerate_paths():
    g = _hid_guid()
    h = setupapi.SetupDiGetClassDevsW(ctypes.byref(g), None, None, 0x12)  # PRESENT | DEVICEINTERFACE
    out, i = [], 0
    while True:
        d = SP_DEVICE_INTERFACE_DATA()
        d.cbSize = ctypes.sizeof(d)
        if not setupapi.SetupDiEnumDeviceInterfaces(h, None, ctypes.byref(g), i, ctypes.byref(d)):
            break
        i += 1
        need = W.DWORD()
        setupapi.SetupDiGetDeviceInterfaceDetailW(h, ctypes.byref(d), None, 0, ctypes.byref(need), None)
        buf = ctypes.create_string_buffer(need.value)
        ctypes.cast(buf, ctypes.POINTER(W.DWORD))[0] = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
        if setupapi.SetupDiGetDeviceInterfaceDetailW(h, ctypes.byref(d), buf, need, None, None):
            out.append(ctypes.wstring_at(ctypes.addressof(buf) + 4))
    setupapi.SetupDiDestroyDeviceInfoList(h)
    return out


def _open(path, access, flags=0):
    return k32.CreateFileW(path, access, SHARE_RW, None, OPEN_EXISTING, flags, None)


def info(path):
    h = _open(path, 0)
    if h == INVALID:
        return None
    try:
        a = HIDD_ATTRIBUTES()
        a.Size = ctypes.sizeof(a)
        hid.HidD_GetAttributes(h, ctypes.byref(a))
        pp, caps = ctypes.c_void_p(), HIDP_CAPS()
        if hid.HidD_GetPreparsedData(h, ctypes.byref(pp)):
            hid.HidP_GetCaps(pp, ctypes.byref(caps))
            hid.HidD_FreePreparsedData(pp)
        s = ctypes.create_unicode_buffer(128)
        prod = s.value if hid.HidD_GetProductString(h, s, 256) else ''
        return dict(path=path, vid=a.VendorID, pid=a.ProductID, ver=a.Version, product=prod,
                    usage_page=caps.UsagePage, usage=caps.Usage, in_len=caps.InputReportByteLength,
                    out_len=caps.OutputReportByteLength, feat_len=caps.FeatureReportByteLength)
    finally:
        k32.CloseHandle(h)


def devices(vid=None, pid=None):
    res = []
    for p in enumerate_paths():
        low = p.lower()
        if vid is not None and f'vid_{vid:04x}' not in low:
            continue
        if pid is not None and f'pid_{pid:04x}' not in low:
            continue
        d = info(p)
        if d:
            res.append(d)
    return res


class Device:
    """Uma interface HID aberta para leitura e escrita."""

    def __init__(self, path):
        self.path = path
        self.h = _open(path, GENERIC_READ | GENERIC_WRITE, FILE_FLAG_OVERLAPPED)
        if self.h == INVALID:
            raise OSError(ctypes.get_last_error(), 'não abriu ' + path)
        self.ev = k32.CreateEventW(None, True, False, None)
        self._presos = []
        d = info(path)
        self.in_len, self.out_len, self.feat_len = d['in_len'], d['out_len'], d['feat_len']

    def close(self):
        k32.CancelIo(self.h)
        k32.CloseHandle(self.h)
        k32.CloseHandle(self.ev)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def _wait(self, ov, timeout_ms, buf):
        n = W.DWORD()
        if k32.WaitForSingleObject(self.ev, timeout_ms) != 0:
            k32.CancelIo(self.h)
            if k32.WaitForSingleObject(self.ev, 300) != 0:
                # o driver não soltou a operação: guarda buffer e OVERLAPPED vivos
                self._presos.append((ov, buf))
            return None
        if not k32.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(n), False):
            return None
        return n.value

    def write(self, data, timeout_ms=1000):
        if not self.out_len:
            return False
        buf = ctypes.create_string_buffer(bytes(data).ljust(self.out_len, b'\0')[:self.out_len], self.out_len)
        k32.ResetEvent(self.ev)
        ov = OVERLAPPED()
        ov.hEvent = self.ev
        k32.WriteFile(self.h, buf, self.out_len, None, ctypes.byref(ov))
        return self._wait(ov, timeout_ms, buf) is not None

    def set_output(self, data):
        """Envia um output report pelo canal de controle (HidD_SetOutputReport)."""
        L = self.out_len
        buf = ctypes.create_string_buffer(bytes(data).ljust(L, b'\0')[:L], L)
        return bool(hid.HidD_SetOutputReport(self.h, buf, L))

    def read(self, timeout_ms=500):
        buf = ctypes.create_string_buffer(self.in_len)
        k32.ResetEvent(self.ev)
        ov = OVERLAPPED()
        ov.hEvent = self.ev
        if not k32.ReadFile(self.h, buf, self.in_len, None, ctypes.byref(ov)):
            err = ctypes.get_last_error()
            if err != 997:  # ERROR_IO_PENDING é o normal; outro erro = aparelho sumiu
                raise OSError(err, 'leitura falhou')
        n = self._wait(ov, timeout_ms, buf)
        return None if n is None else buf.raw[:n]

    def get_feature(self, report_id, length=None):
        L = length or self.feat_len
        buf = ctypes.create_string_buffer(L)
        buf[0] = report_id
        return buf.raw if hid.HidD_GetFeature(self.h, buf, L) else None

    def set_feature(self, data, length=None):
        L = length or self.feat_len
        buf = ctypes.create_string_buffer(bytes(data).ljust(L, b'\0')[:L], L)
        return bool(hid.HidD_SetFeature(self.h, buf, L))

    def get_input(self, report_id, length=None):
        L = length or self.in_len
        buf = ctypes.create_string_buffer(L)
        buf[0] = report_id
        return buf.raw if hid.HidD_GetInputReport(self.h, buf, L) else None
