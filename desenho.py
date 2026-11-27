"""Desenho com GDI+ (já vem no Windows) numa imagem com transparência por pixel."""
import ctypes
import ctypes.wintypes as W

gp = ctypes.WinDLL('gdiplus')
gdi32 = ctypes.WinDLL('gdi32')
F = ctypes.c_float
P = ctypes.c_void_p
PP = ctypes.POINTER(ctypes.c_void_p)


class RectF(ctypes.Structure):
    _fields_ = [('X', F), ('Y', F), ('Width', F), ('Height', F)]


class StartupInput(ctypes.Structure):
    _fields_ = [('GdiplusVersion', ctypes.c_uint32), ('DebugEventCallback', P),
                ('SuppressBackgroundThread', W.BOOL), ('SuppressExternalCodecs', W.BOOL)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', W.DWORD), ('biWidth', W.LONG), ('biHeight', W.LONG), ('biPlanes', W.WORD),
                ('biBitCount', W.WORD), ('biCompression', W.DWORD), ('biSizeImage', W.DWORD),
                ('biXPelsPerMeter', W.LONG), ('biYPelsPerMeter', W.LONG), ('biClrUsed', W.DWORD),
                ('biClrImportant', W.DWORD)]


def _sig(nome, *args):
    f = getattr(gp, nome)
    f.argtypes = list(args)
    f.restype = ctypes.c_int


U32 = ctypes.c_uint32
_sig('GdiplusStartup', ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(StartupInput), P)
_sig('GdipCreateBitmapFromScan0', ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, P, PP)
_sig('GdipGetImageGraphicsContext', P, PP)
_sig('GdipSetSmoothingMode', P, ctypes.c_int)
_sig('GdipSetTextRenderingHint', P, ctypes.c_int)
_sig('GdipSetPixelOffsetMode', P, ctypes.c_int)
_sig('GdipSetInterpolationMode', P, ctypes.c_int)
_sig('GdipGraphicsClear', P, U32)
_sig('GdipDeleteGraphics', P)
_sig('GdipDisposeImage', P)
_sig('GdipCreatePath', ctypes.c_int, PP)
_sig('GdipAddPathArc', P, F, F, F, F, F, F)
_sig('GdipClosePathFigure', P)
_sig('GdipDeletePath', P)
_sig('GdipCreateSolidFill', U32, PP)
_sig('GdipCreateLineBrushFromRect', ctypes.POINTER(RectF), U32, U32, ctypes.c_int, ctypes.c_int, PP)
_sig('GdipDeleteBrush', P)
_sig('GdipCreatePen1', U32, F, ctypes.c_int, PP)
_sig('GdipDeletePen', P)
_sig('GdipFillPath', P, P, P)
_sig('GdipDrawPath', P, P, P)
_sig('GdipFillEllipse', P, P, F, F, F, F)
_sig('GdipCreateFontFamilyFromName', W.LPCWSTR, P, PP)
_sig('GdipDeleteFontFamily', P)
_sig('GdipCreateFont', P, F, ctypes.c_int, ctypes.c_int, PP)
_sig('GdipDeleteFont', P)
_sig('GdipCreateStringFormat', ctypes.c_int, W.WORD, PP)
_sig('GdipSetStringFormatAlign', P, ctypes.c_int)
_sig('GdipSetStringFormatLineAlign', P, ctypes.c_int)
_sig('GdipSetStringFormatFlags', P, ctypes.c_int)
_sig('GdipSetStringFormatTrimming', P, ctypes.c_int)
_sig('GdipDeleteStringFormat', P)
_sig('GdipDrawString', P, W.LPCWSTR, ctypes.c_int, P, ctypes.POINTER(RectF), P, P)
_sig('GdipCreateHICONFromBitmap', P, PP)
_sig('GdipCreatePen2', P, F, ctypes.c_int, PP)
_sig('GdipStringFormatGetGenericTypographic', PP)
_sig('GdipCloneStringFormat', P, PP)
_sig('GdipMeasureString', P, W.LPCWSTR, ctypes.c_int, P, ctypes.POINTER(RectF), P, ctypes.POINTER(RectF),
     ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int))

gdi32.CreateDIBSection.restype = P
gdi32.CreateDIBSection.argtypes = [P, ctypes.POINTER(BITMAPINFOHEADER), W.UINT, PP, P, W.DWORD]
gdi32.CreateCompatibleDC.restype = P
gdi32.CreateCompatibleDC.argtypes = [P]
gdi32.SelectObject.restype = P
gdi32.SelectObject.argtypes = [P, P]
gdi32.DeleteObject.argtypes = [P]
gdi32.DeleteDC.argtypes = [P]

_token = ctypes.c_size_t()
_si = StartupInput(1, None, False, False)
gp.GdiplusStartup(ctypes.byref(_token), ctypes.byref(_si), None)

PARGB = 0x000E200B
PIXEL = 2  # UnitPixel


def cor(hexa, alfa=1.0):
    """'#RRGGBB' + opacidade 0..1 -> ARGB."""
    h = hexa.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (int(round(alfa * 255)) << 24) | (r << 16) | (g << 8) | b


NOME_FAMILIA = {}       # ponteiro da família GDI+ -> nome da fonte (para o GDI usar a mesma)


def _familia(nomes):
    for n in nomes:
        f = P()
        if gp.GdipCreateFontFamilyFromName(n, None, ctypes.byref(f)) == 0:
            NOME_FAMILIA[f.value] = n
            return f
    raise OSError('nenhuma fonte encontrada: %s' % (nomes,))


# --- texto pelo GDI (o mesmo motor do Windows: letras encaixadas na grade de pixels)
class SIZE(ctypes.Structure):
    _fields_ = [('cx', W.LONG), ('cy', W.LONG)]


gdi32.CreateFontW.restype = P
gdi32.CreateFontW.argtypes = [ctypes.c_int] * 5 + [W.DWORD] * 8 + [W.LPCWSTR]
gdi32.SetTextColor.argtypes = [P, W.DWORD]
gdi32.SetBkMode.argtypes = [P, ctypes.c_int]
gdi32.PatBlt.argtypes = [P, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.DWORD]
gdi32.GetTextExtentPoint32W.argtypes = [P, W.LPCWSTR, ctypes.c_int, ctypes.POINTER(SIZE)]
_user32 = ctypes.WinDLL('user32')
_user32.DrawTextW.argtypes = [P, W.LPCWSTR, ctypes.c_int, ctypes.POINTER(W.RECT), W.UINT]
_sig('GdipCreateImageAttributes', PP)
_sig('GdipDisposeImageAttributes', P)
_sig('GdipSetImageAttributesColorMatrix', P, ctypes.c_int, W.BOOL, P, P, ctypes.c_int)
_sig('GdipDrawImageRectRect', P, P, F, F, F, F, F, F, F, F, ctypes.c_int, P, P, P)
RGB32 = 0x00022009
MOTOR_TEXTO = 'gdi'      # 'gdi' (nítido, como o Windows) ou 'gdiplus' (o antigo)
QUALIDADE_TEXTO = 6      # 4 = tons de cinza, 5 = ClearType (convertido em cinza), 6 = ClearType natural
_FONTES_GDI = {}


def _fonte_gdi(fam, tam):
    k = (fam.value, int(round(tam)))
    if k not in _FONTES_GDI:
        _FONTES_GDI[k] = gdi32.CreateFontW(-int(round(tam)), 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, QUALIDADE_TEXTO, 0,
                                           NOME_FAMILIA[fam.value])
    return _FONTES_GDI[k]


FAM_TEXTO = _familia(['Segoe UI Variable Text', 'Segoe UI'])
FAM_TEXTO_SEMI = _familia(['Segoe UI Variable Text Semibold', 'Segoe UI Semibold', 'Segoe UI'])
FAM_TITULO = _familia(['Segoe UI Variable Display Semibold', 'Segoe UI Semibold', 'Segoe UI'])
FAM_ICONE = _familia(['Segoe Fluent Icons', 'Segoe MDL2 Assets'])


def _formato_tipografico():
    base, fmt = P(), P()
    gp.GdipStringFormatGetGenericTypographic(ctypes.byref(base))
    gp.GdipCloneStringFormat(base, ctypes.byref(fmt))
    gp.GdipSetStringFormatFlags(fmt, 0x1000 | 0x0800 | 0x4000)   # sem quebra, conta espaços, sem cortar
    return fmt


class Tela:
    """Uma imagem BGRA pré-multiplicada (DIB) com um Graphics do GDI+ por cima."""

    def __init__(self, larg, alt):
        self.larg, self.alt = larg, alt
        bi = BITMAPINFOHEADER()
        bi.biSize = ctypes.sizeof(bi)
        bi.biWidth, bi.biHeight, bi.biPlanes, bi.biBitCount = larg, -alt, 1, 32
        self.bits = P()
        self.dc = gdi32.CreateCompatibleDC(None)
        self.hbmp = gdi32.CreateDIBSection(self.dc, ctypes.byref(bi), 0, ctypes.byref(self.bits), None, 0)
        self._antigo = gdi32.SelectObject(self.dc, self.hbmp)
        self.bmp = P()
        gp.GdipCreateBitmapFromScan0(larg, alt, larg * 4, PARGB, self.bits, ctypes.byref(self.bmp))
        self.g = P()
        gp.GdipGetImageGraphicsContext(self.bmp, ctypes.byref(self.g))
        gp.GdipSetSmoothingMode(self.g, 4)        # antialias
        gp.GdipSetTextRenderingHint(self.g, 4)    # antialias sem ClearType (fundo transparente)
        gp.GdipSetPixelOffsetMode(self.g, 2)      # alta qualidade
        gp.GdipSetInterpolationMode(self.g, 5)    # imagens (o texto) copiadas pixel a pixel, sem borrar
        gp.GdipGraphicsClear(self.g, 0)
        self._fontes = {}
        self._rasc = None

    def _rascunho(self):
        """Uma segunda imagem do mesmo tamanho onde o GDI escreve branco no preto (vira a máscara do texto)."""
        if self._rasc is None:
            bi = BITMAPINFOHEADER()
            bi.biSize = ctypes.sizeof(bi)
            bi.biWidth, bi.biHeight, bi.biPlanes, bi.biBitCount = self.larg, -self.alt, 1, 32
            bits = P()
            dc = gdi32.CreateCompatibleDC(None)
            hb = gdi32.CreateDIBSection(dc, ctypes.byref(bi), 0, ctypes.byref(bits), None, 0)
            antigo = gdi32.SelectObject(dc, hb)
            bmp = P()
            gp.GdipCreateBitmapFromScan0(self.larg, self.alt, self.larg * 4, RGB32, bits, ctypes.byref(bmp))
            gdi32.SetBkMode(dc, 1)
            gdi32.SetTextColor(dc, 0xFFFFFF)
            attr = P()
            gp.GdipCreateImageAttributes(ctypes.byref(attr))
            self._rasc = dict(dc=dc, hb=hb, antigo=antigo, bmp=bmp, attr=attr)
        return self._rasc

    def fechar(self):
        if self._rasc:
            r = self._rasc
            gp.GdipDisposeImageAttributes(r['attr'])
            gp.GdipDisposeImage(r['bmp'])
            gdi32.SelectObject(r['dc'], r['antigo'])
            gdi32.DeleteObject(r['hb'])
            gdi32.DeleteDC(r['dc'])
        for f in self._fontes.values():
            gp.GdipDeleteFont(f)
        gp.GdipDeleteGraphics(self.g)
        gp.GdipDisposeImage(self.bmp)
        gdi32.SelectObject(self.dc, self._antigo)
        gdi32.DeleteObject(self.hbmp)
        gdi32.DeleteDC(self.dc)

    # --- formas
    def _caminho(self, x, y, w, h, r):
        p = P()
        gp.GdipCreatePath(0, ctypes.byref(p))
        r = max(0.5, min(r, w / 2, h / 2))
        d = r * 2
        gp.GdipAddPathArc(p, x, y, d, d, 180, 90)
        gp.GdipAddPathArc(p, x + w - d, y, d, d, 270, 90)
        gp.GdipAddPathArc(p, x + w - d, y + h - d, d, d, 0, 90)
        gp.GdipAddPathArc(p, x, y + h - d, d, d, 90, 90)
        gp.GdipClosePathFigure(p)
        return p

    def _degrade(self, x, y, w, h, cores, horizontal):
        b = P()
        ret = RectF(x - 1, y - 1, w + 2, h + 2)
        gp.GdipCreateLineBrushFromRect(ctypes.byref(ret), cores[0], cores[1], 0 if horizontal else 1, 0,
                                       ctypes.byref(b))
        return b

    def retangulo(self, x, y, w, h, r, preenche=None, gradiente=None, borda=None, espessura=1.0,
                  horizontal=False, borda_gradiente=None):
        p = self._caminho(x, y, w, h, r)
        if gradiente:
            b = self._degrade(x, y, w, h, gradiente, horizontal)
            gp.GdipFillPath(self.g, b, p)
            gp.GdipDeleteBrush(b)
        elif preenche is not None:
            b = P()
            gp.GdipCreateSolidFill(preenche, ctypes.byref(b))
            gp.GdipFillPath(self.g, b, p)
            gp.GdipDeleteBrush(b)
        if borda is not None or borda_gradiente is not None:
            pen = P()
            if borda_gradiente:
                bb = self._degrade(x, y, w, h, borda_gradiente, False)
                gp.GdipCreatePen2(bb, espessura, PIXEL, ctypes.byref(pen))
                gp.GdipDeleteBrush(bb)
            else:
                gp.GdipCreatePen1(borda, espessura, PIXEL, ctypes.byref(pen))
            gp.GdipDrawPath(self.g, pen, p)
            gp.GdipDeletePen(pen)
        gp.GdipDeletePath(p)

    def largura(self, s, tam, negrito=False, fam=None):
        """Largura do texto em pixels."""
        if MOTOR_TEXTO == 'gdi':
            r = self._rascunho()
            gdi32.SelectObject(r['dc'], _fonte_gdi(fam or FAM_TEXTO, tam))
            sz = SIZE()
            gdi32.GetTextExtentPoint32W(r['dc'], s, len(s), ctypes.byref(sz))
            return float(sz.cx)
        fonte = self._fonte(fam or FAM_TEXTO, tam, negrito)
        fmt = _formato_tipografico()
        caixa, saida = RectF(0, 0, 10000, 1000), RectF()
        gp.GdipMeasureString(self.g, s, -1, fonte, ctypes.byref(caixa), fmt, ctypes.byref(saida), None, None)
        gp.GdipDeleteStringFormat(fmt)
        return saida.Width

    def circulo(self, cx, cy, raio, preenche):
        b = P()
        gp.GdipCreateSolidFill(preenche, ctypes.byref(b))
        gp.GdipFillEllipse(self.g, b, cx - raio, cy - raio, raio * 2, raio * 2)
        gp.GdipDeleteBrush(b)

    # --- texto
    def _fonte(self, fam, tam, negrito):
        k = (id(fam), round(tam, 2), negrito)
        if k not in self._fontes:
            f = P()
            gp.GdipCreateFont(fam, tam, 1 if negrito else 0, PIXEL, ctypes.byref(f))
            self._fontes[k] = f
        return self._fontes[k]

    def texto(self, s, x, y, w, h, tam, cor_, negrito=False, alinha=0, valinha=1, fam=None, justo=False):
        """alinha: 0 esquerda, 1 centro, 2 direita. valinha: 0 topo, 1 meio, 2 base.
        justo=True: sem a folga que o GDI+ põe nas pontas (para encostar textos)."""
        if MOTOR_TEXTO == 'gdi':
            return self._texto_gdi(s, x, y, w, h, tam, cor_, alinha, valinha, fam or FAM_TEXTO)
        fonte = self._fonte(fam or FAM_TEXTO, tam, negrito)
        if justo:
            fmt = _formato_tipografico()
        else:
            fmt = P()
            gp.GdipCreateStringFormat(0x1000, 0, ctypes.byref(fmt))   # sem quebra de linha
        gp.GdipSetStringFormatAlign(fmt, alinha)
        gp.GdipSetStringFormatLineAlign(fmt, valinha)
        gp.GdipSetStringFormatTrimming(fmt, 3)                      # reticências
        b = P()
        gp.GdipCreateSolidFill(cor_, ctypes.byref(b))
        ret = RectF(x, y, w, h)
        gp.GdipDrawString(self.g, s, -1, fonte, ctypes.byref(ret), fmt, b)
        gp.GdipDeleteBrush(b)
        gp.GdipDeleteStringFormat(fmt)

    def _texto_gdi(self, s, x, y, w, h, tam, cor_, alinha, valinha, fam):
        r = self._rascunho()
        x0, y0 = int(round(x)), int(round(y))
        x1, y1 = int(round(x + w)), int(round(y + h))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(self.larg, x1), min(self.alt, y1)
        if x1 <= x0 or y1 <= y0:
            return
        dc = r['dc']
        gdi32.PatBlt(dc, x0, y0, x1 - x0, y1 - y0, 0x00000042)          # BLACKNESS
        gdi32.SelectObject(dc, _fonte_gdi(fam, tam))
        ret = W.RECT(x0, y0, x1, y1)
        fmt = 0x20 | 0x800 | 0x8000 | (0, 0x1, 0x2)[alinha] | (0, 0x4, 0x8)[valinha]
        _user32.DrawTextW(dc, s, -1, ctypes.byref(ret), fmt)            # SINGLELINE|NOPREFIX|END_ELLIPSIS
        gdi32.GdiFlush()
        # máscara (branco no preto) -> cor do texto com a opacidade proporcional ao branco
        a = ((cor_ >> 24) & 0xFF) / 255
        cr, cg, cb = ((cor_ >> 16) & 0xFF) / 255, ((cor_ >> 8) & 0xFF) / 255, (cor_ & 0xFF) / 255
        m = (F * 25)(*([0.0] * 25))
        m[0 * 5 + 3] = m[1 * 5 + 3] = m[2 * 5 + 3] = a / 3     # alfa = média dos canais (ClearType vira cinza)
        m[4 * 5 + 0], m[4 * 5 + 1], m[4 * 5 + 2] = cr, cg, cb
        gp.GdipSetImageAttributesColorMatrix(r['attr'], 0, True, ctypes.byref(m), None, 0)
        gp.GdipDrawImageRectRect(self.g, r['bmp'], x0, y0, x1 - x0, y1 - y0, x0, y0, x1 - x0, y1 - y0, PIXEL,
                                 r['attr'], None, None)

    def icone(self, glifo, cx, cy, tam, cor_):
        self.texto(glifo, cx - tam, cy - tam, tam * 2, tam * 2, tam, cor_, alinha=1, valinha=1, fam=FAM_ICONE)

    def hicon(self):
        h = P()
        gp.GdipCreateHICONFromBitmap(self.bmp, ctypes.byref(h))
        return h.value
