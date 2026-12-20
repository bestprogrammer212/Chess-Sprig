# display.py - ST7735R 160x128 SPI display driver for MicroPython (Hack Club Sprig / Pico W).
#
# Performance (ideas from ramblinggeek.dev/raspberry-pi-pico-custom-u2f: overclock + 2nd core):
#  * RP2040 is overclocked to 250 MHz in main.py (machine.freq) -> ~2x faster Python.
#  * All drawing goes through framebuf.FrameBuffer (GS4_HMSB == our 4bpp layout), i.e. C code:
#    fill/fill_rect/rect/pixel are memset/memcpy speed, not per-pixel Python loops.
#  * 4bpp -> RGB565 conversion is a @micropython.viper loop (native code).
#  * The whole flush (window + expand + SPI write) runs on CORE 1 via _thread; show() copies the
#    frame into the front buffer (one 10 KB memcpy) and returns immediately, so the main loop
#    (buttons/network/game logic) is never blocked by the display.
#    (If _thread is unavailable it falls back to a synchronous flush.)
import machine
import time
from array import array
from font5x7 import FONT

try:
    _sleep_ms = time.sleep_ms
except AttributeError:  # CPython (PC tests)
    def _sleep_ms(ms):
        time.sleep(ms / 1000)

W, H = 160, 128
NBUF = (W * H) // 2          # 4bpp framebuffer bytes (10240)
CHUNK_ROWS = 8               # flush in 8-row chunks so the RGB565 staging buffer stays small
OUT_LEN = CHUNK_ROWS * W * 2  # 2560 bytes (heap is tight: TLS needs ~49 KB)

# Sprig pins
PIN_SCK, PIN_MOSI, PIN_MISO = 18, 19, 16
PIN_CS, PIN_DC, PIN_RST, PIN_BL = 20, 22, 26, 17

# 40 MHz is verified on this panel. ST7735R clones usually also run at 62.5 MHz
# (raise SPI_BAUD if the picture stays clean - the flush is async, so it is safe to try).
SPI_BAUD = 40_000_000

# Panel is used in landscape 160x128. MADCTL candidates (bit 0x08 clear = "BGR" per Adafruit ST7735R):
#   0x60 = MX|MV   0xA0 = MY|MV   (one of these matches CircuitPython rotation=270 on the Sprig;
#   if the picture is 180 deg off, flip to the other value)
MADCTL = 0x60
COLSTART, ROWSTART = 0, 0

# palette indices -> RGB565 (same 16 colors as the original CircuitPython build,
# converted from its RGB888 PALETTE_HEX so the design looks identical)
PAL = (0x0000, 0xFFDF, 0xB596, 0x2105, 0x07E0, 0x0000, 0xEF7A, 0x74AA,
       0xF7AD, 0xBE48, 0xDA49, 0x85A9, 0xE28A, 0x2124, 0xFFFF, 0x9CD3)
OUTLINE, WFILL, WSHADE, BFILL, GREEN, _O5, LIGHT, DARK, LIGHT_HL, DARK_HL, CHK, ACCENT, RED, PANEL, TEXT, DIM = range(16)

# ---- viper expander: one 4bpp byte -> two big-endian RGB565 pixels (4 bytes) ----
try:
    import micropython

    @micropython.viper
    def _expand(src: ptr8, dst: ptr8, lut: ptr16, n: int):
        for i in range(n):
            b = src[i]
            j = i << 2
            v = lut[b >> 4]
            dst[j] = v >> 8
            dst[j + 1] = v & 255
            v = lut[b & 15]
            dst[j + 2] = v >> 8
            dst[j + 3] = v & 255
except Exception:  # CPython (PC tests) - pure Python fallback
    def _expand(src, dst, lut, n):
        for i in range(n):
            b = src[i]
            j = i << 2
            v = lut[b >> 4]
            dst[j] = v >> 8
            dst[j + 1] = v & 255
            v = lut[b & 15]
            dst[j + 2] = v >> 8
            dst[j + 3] = v & 255


# ---- 16x16 piece bitmaps ('.'=empty 'o'=outline 'f'=fill 's'=shade) ----
# Symmetric by construction: every row of P/B/R/Q/K is generated from an 8-char
# left half mirrored to the right (palindrome). The knight is a profile, so the
# black knight is the exact mirror image of the white one.
def _rev(r):
    out = ''
    for i in range(len(r) - 1, -1, -1):
        out += r[i]
    return out


def _sym(h):
    return h + _rev(h)

_HALF = {
    'P': (
        "........",
        "......oo",
        ".....off",
        ".....sff",
        "......oo",
        "....oooo",
        "...offff",
        "...osfff",
        "....oooo",
        "...ooooo",
        "..offfff",
        "..osffff",
        "..oooooo",
        "........",
        "........",
        "........",
    ),
    'B': (
        "........",
        ".......o",
        "......of",
        "......oo",
        ".....off",
        "....offf",
        "....osff",
        "...offff",
        "...osfff",
        "....offf",
        "...offff",
        "..offfff",
        "..osffff",
        "..oooooo",
        "........",
        "........",
    ),
    'R': (
        "........",
        "..oo..oo",
        "..oooooo",
        "..offfff",
        "..osffff",
        "....oooo",
        "....offf",
        "...offff",
        "...osfff",
        "..offfff",
        "..osffff",
        "..oooooo",
        "........",
        "........",
        "........",
        "........",
    ),
    'Q': (
        "........",
        ".o.o.o.o",
        "..oooooo",
        "..osffff",
        "....oooo",
        "....offf",
        "...offff",
        "...osfff",
        "..offfff",
        "..osffff",
        ".offffff",
        ".osfffff",
        "..oooooo",
        "........",
        "........",
        "........",
    ),
    'K': (
        ".......o",
        ".......o",
        "..oooooo",
        "..oooooo",
        ".......o",
        "......oo",
        ".....off",
        ".....sff",
        "....offf",
        "...offff",
        "..offfff",
        "..osffff",
        "..oooooo",
        "........",
        "........",
        "........",
    ),
}

_N_ROWS = (
    "................",
    "...oo...........",
    "..offo..........",
    "..offfo.........",
    "..osfffo........",
    "..offfffo.......",
    "..offffffo......",
    "..offffffffo....",
    ".oooffffffffo...",
    ".ooooofffffo....",
    "....ooofffo.....",
    "...ooffffoo.....",
    "..ooffffffo.....",
    "..osffffffo.....",
    "..oooooooooo....",
    "................",
)

_PIECES = {}
for _c in 'PBRQK':
    _PIECES[_c] = tuple(_sym(h) for h in _HALF[_c])
    _PIECES[_c.lower()] = _PIECES[_c]
_PIECES['N'] = _N_ROWS
_PIECES['n'] = tuple(_rev(r) for r in _N_ROWS)


def _bake(rows, fillc, shadec):
    """Pre-render one piece into a 16x16 GS4_HMSB framebuffer (C-speed blit later)."""
    b = bytearray(16 * 8)                    # 16x16 4bpp = 128 bytes
    fb = _framebuf.FrameBuffer(b, 16, 16, _framebuf.GS4_HMSB)
    for yy in range(16):
        row = rows[yy]
        for xx in range(16):
            ch = row[xx]
            if ch == 'o':
                fb.pixel(xx, yy, OUTLINE)
            elif ch == 'f':
                fb.pixel(xx, yy, fillc)
            elif ch == 's':
                fb.pixel(xx, yy, shadec)
    return fb


try:
    import framebuf as _framebuf
    _PIECE_FB = {}
    for _ch, _rows in _PIECES.items():
        _w = _ch.isupper()
        _PIECE_FB[_ch] = _bake(_rows, WFILL if _w else BFILL, WSHADE if _w else DARK)
except Exception:                             # CPython PC tests: no framebuf module
    _framebuf = None
    _PIECE_FB = None


def draw_piece(d, pc, px, py):
    """16x16 bitmap chess piece. On the Pico this is a single C-speed framebuf blit
    of a pre-rendered sprite (the old per-pixel Python loop was the perf bottleneck)."""
    fb = _PIECE_FB.get(pc) if _PIECE_FB is not None else None
    if fb is not None and d.fb is not None:
        d.fb.blit(fb, px, py)
        return
    white = pc.isupper()
    rows = _PIECES[pc]
    f = WFILL if white else BFILL
    s = WSHADE if white else DARK   # highlight on black pieces
    for yy in range(16):
        row = rows[yy]
        y = py + yy
        for xx in range(16):
            ch = row[xx]
            if ch != '.':
                d.pixel(px + xx, y, OUTLINE if ch == 'o' else (f if ch == 'f' else s))


# Adafruit ST7735R init sequence (cmd, nargs|0x80=delay-follows, args..., delay)
_INIT = (
    b"\x01\x80\x96" b"\x11\x80\xff"
    b"\xb1\x03\x01\x2c\x2d" b"\xb2\x03\x01\x2c\x2d"
    b"\xb3\x06\x01\x2c\x2d\x01\x2c\x2d"
    b"\xb4\x01\x07"
    b"\xc0\x03\xa2\x02\x84" b"\xc1\x01\xc5"
    b"\xc2\x02\x0a\x00" b"\xc3\x02\x8a\x2a" b"\xc4\x02\x8a\xee"
    b"\xc5\x01\x0e" b"\x20\x00"
    b"\x3a\x01\x05"
    b"\xe0\x10\x02\x1c\x07\x12\x37\x32\x29\x2d\x29\x25\x2b\x39\x00\x01\x03\x10"
    b"\xe1\x10\x03\x1d\x07\x06\x2e\x2c\x29\x2d\x2e\x2e\x37\x3f\x00\x00\x02\x10"
    b"\x13\x80\x0a" b"\x29\x80\x64"
)


class Display:
    def __init__(self, start_thread=True):
        self.spi = machine.SPI(0, baudrate=SPI_BAUD, polarity=0, phase=0,
                               sck=machine.Pin(PIN_SCK), mosi=machine.Pin(PIN_MOSI),
                               miso=machine.Pin(PIN_MISO))
        self.cs = machine.Pin(PIN_CS, machine.Pin.OUT, value=1)
        self.dc = machine.Pin(PIN_DC, machine.Pin.OUT, value=0)
        self.rst = machine.Pin(PIN_RST, machine.Pin.OUT, value=1)
        self.bl = machine.Pin(PIN_BL, machine.Pin.OUT, value=0)
        self.buf = bytearray(NBUF)          # draw buffer (framebuf is bound to this one)
        self.fbuf = bytearray(NBUF)         # front buffer: core 1 flushes this
        self.out = bytearray(OUT_LEN)       # small RGB565 staging, reused per 8-row chunk
        self.lut16 = array('H', PAL)
        self._thr = False                   # render thread running?
        self._pending = 0                   # core1: a frame is waiting
        self._busy = 0                      # core1: currently flushing
        # framebuf in our exact 4bpp layout (high nibble = even x) -> all drawing in C
        try:
            import framebuf
            self.fb = framebuf.FrameBuffer(self.buf, W, H, framebuf.GS4_HMSB)
        except Exception:
            self.fb = None                  # CPython tests: python fallbacks below
        self._init_hw()
        self.bl.value(1)
        self.fill(OUTLINE)
        if start_thread:
            self._start_render_thread()
        self.show()

    # ---- core-1 render thread ----
    # Simple flag handshake (no locks -> no release-unlocked races):
    #   show(): wait until core1 is idle, copy frame to front buffer, mark pending.
    #   core1:  wait for pending, flush the front buffer, mark idle.
    # Main only draws into self.buf, core1 only reads self.fbuf, and the copy happens
    # only while core1 is idle -> no tearing.
    def start_render(self):
        """Start the core-1 flush thread (call AFTER WiFi is up: the thread stack
        allocation before the CYW43 driver buffers fragments the heap so badly
        that the TLS handshake would fail with ENOMEM)."""
        if not self._thr:
            self._start_render_thread()

    def _start_render_thread(self):
        try:
            import _thread
            try:
                _thread.stack_size(4 * 1024)
            except Exception:
                pass
            _thread.start_new_thread(self._render_loop, ())
            self._thr = True
            print('display: render thread on core 1')
        except Exception as e:
            print('display: render thread off (%s)' % e)
            self._thr = False

    def _render_loop(self):
        while True:
            while not self._pending:
                _sleep_ms(1)
            self._pending = 0
            try:
                self._flush(self.fbuf)
            except Exception as e:
                print('flush err', e)
            self._busy = 0

    def show(self):
        """Hand the drawn frame to core 1. Returns immediately; blocks at most one
        flush (~17 ms) if core 1 is still busy with the previous frame."""
        if not self._thr:
            self._flush(self.buf)
            return
        while self._busy:                   # wait until core1 finished the previous frame
            _sleep_ms(1)
        self.fbuf[:] = self.buf             # one 10 KB C memcpy
        self._busy = 1
        self._pending = 1

    def _flush(self, buf):
        self._set_window(0, 0, W - 1, H - 1)
        self.dc.value(1)
        self.cs.value(0)
        rowbytes = W >> 1                       # 4bpp bytes per row (80)
        for y0 in range(0, H, CHUNK_ROWS):
            n = min(CHUNK_ROWS, H - y0) * rowbytes
            base = (y0 * W) >> 1
            _expand(buf[base:base + n], self.out, self.lut16, n)
            self.spi.write(self.out[:n * 4])
        self.cs.value(1)

    def _cmd(self, c, args=b'', delay=0):
        self.dc.value(0)
        self.cs.value(0)
        self.spi.write(bytes((c,)))
        if args:
            self.dc.value(1)
            self.spi.write(args)
        self.cs.value(1)
        if delay:
            _sleep_ms(delay)

    def _init_hw(self):
        self.rst.value(1)
        _sleep_ms(10)
        self.rst.value(0)
        _sleep_ms(10)
        self.rst.value(1)
        _sleep_ms(150)
        i = 0
        b = _INIT
        while i < len(b):
            cmd = b[i]
            n = b[i + 1]
            cnt = n & 0x7F
            has_delay = n & 0x80
            args = b[i + 2:i + 2 + cnt]
            i += 2 + cnt
            delay = 0
            if has_delay:
                delay = b[i]
                i += 1
            self._cmd(cmd, args, delay)
        # MADCTL for landscape; color mode 16bpp was set above (0x3A 0x05).
        # "BGR" encoding for this panel = bit 0x08 clear (Adafruit ST7735R bgr=True -> 0xC0)
        self._cmd(0x36, bytes((MADCTL,)))

    def _set_window(self, x0, y0, x1, y1):
        self._cmd(0x2A, bytes(((x0 + COLSTART) >> 8, (x0 + COLSTART) & 255,
                               (x1 + COLSTART) >> 8, (x1 + COLSTART) & 255)))
        self._cmd(0x2B, bytes(((y0 + ROWSTART) >> 8, (y0 + ROWSTART) & 255,
                               (y1 + ROWSTART) >> 8, (y1 + ROWSTART) & 255)))
        self._cmd(0x2C)

    # ---- 4bpp framebuffer primitives (framebuf = C speed when available) ----
    def pixel(self, x, y, c):
        if self.fb is not None:
            self.fb.pixel(x, y, c & 15)
            return
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) >> 1
            if x & 1:
                self.buf[i] = (self.buf[i] & 0xF0) | (c & 15)
            else:
                self.buf[i] = (self.buf[i] & 0x0F) | ((c & 15) << 4)

    def getpixel(self, x, y):
        if self.fb is not None:
            return self.fb.pixel(x, y)
        i = (y * W + x) >> 1
        return (self.buf[i] >> 4) if not (x & 1) else (self.buf[i] & 15)

    def fill(self, c):
        if self.fb is not None:
            self.fb.fill(c & 15)
            return
        self.buf[:] = bytes((((c & 15) << 4) | (c & 15),)) * NBUF

    def fill_rect(self, x, y, w, h, c):
        if self.fb is not None:
            self.fb.fill_rect(x, y, w, h, c & 15)   # C, clips itself
            return
        # python fallback (CPython tests)
        if x < 0:
            w += x
            x = 0
        if y < 0:
            h += y
            y = 0
        if x + w > W:
            w = W - x
        if y + h > H:
            h = H - y
        if w <= 0 or h <= 0:
            return
        c &= 15
        hi = c << 4
        full = hi | c
        pat = bytes((full,)) * (w // 2 + 1)
        buf = self.buf
        if not (x & 1):
            n = w >> 1
            for yy in range(y, y + h):
                base = (yy * W + x) >> 1
                if n:
                    buf[base:base + n] = pat[:n]
                if w & 1:
                    i = base + n
                    buf[i] = (hi | (buf[i] & 0x0F))
        else:
            r = w - 1
            n = r >> 1
            for yy in range(y, y + h):
                i = (yy * W + x) >> 1
                buf[i] = (buf[i] & 0xF0) | c
                if n:
                    buf[i + 1:i + 1 + n] = pat[:n]
                if r & 1:
                    buf[i + 1 + n] = (hi | (buf[i + 1 + n] & 0x0F))

    def rect(self, x, y, w, h, c):
        if self.fb is not None:
            self.fb.rect(x, y, w, h, c & 15)
            return
        self.fill_rect(x, y, w, 1, c)
        self.fill_rect(x, y + h - 1, w, 1, c)
        self.fill_rect(x, y, 1, h, c)
        self.fill_rect(x + w - 1, y, 1, h, c)

    def text(self, s, x, y, c, scale=1, spacing=6):
        for ch in str(s):
            o = ord(ch)
            if o < 32 or o > 126:
                o = 32
            g = (o - 32) * 5
            for col in range(5):
                bits = FONT[g + col]
                for row in range(8):
                    if bits >> row & 1:
                        if scale == 1:
                            self.pixel(x + col, y + row, c)
                        else:
                            self.fill_rect(x + col * scale, y + row * scale, scale, scale, c)
            x += spacing * scale

    def text_width(self, s, scale=1, spacing=6):
        return len(str(s)) * spacing * scale

    def textc(self, s, y, c, scale=1, spacing=6):
        """Horizontally centered text."""
        s = str(s)
        self.text(s, max(0, (W - len(s) * spacing * scale) // 2), y, c, scale=scale, spacing=spacing)


def show_error(exc, tb_lines=()):
    """Red fatal-error screen (used by main.py)."""
    try:
        d = Display()
        d.fill(OUTLINE)
        d.rect(2, 2, W - 4, H - 4, RED)
        d.text('BOOT FAILED', 30, 10, RED, scale=2)
        y = 34
        for ln in (str(exc)[:26] for _ in [0]):
            d.text(ln, 4, y, TEXT)
            y += 9
        for ln in tb_lines:
            d.text(str(ln)[:26], 4, y, DIM)
            y += 9
            if y > H - 10:
                break
        d.show()
    except Exception:
        pass
