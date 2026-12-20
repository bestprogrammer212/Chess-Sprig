# display.py - ST7735R 160x128 SPI display driver for MicroPython (Hack Club Sprig / Pico W).
# 4bpp framebuffer (10 KB) + 5x7 font, flushed as RGB565 in row chunks.
import machine
import time
from font5x7 import FONT

try:
    _sleep_ms = time.sleep_ms
except AttributeError:  # CPython (PC tests)
    def _sleep_ms(ms):
        time.sleep(ms / 1000)

W, H = 160, 128

# Sprig pins
PIN_SCK, PIN_MOSI, PIN_MISO = 18, 19, 16
PIN_CS, PIN_DC, PIN_RST, PIN_BL = 20, 22, 26, 17

# Panel is used in landscape 160x128. MADCTL candidates (bit 0x08 clear = "BGR" per Adafruit ST7735R):
#   0x60 = MX|MV   0xA0 = MY|MV   (one of these matches CircuitPython rotation=270 on the Sprig;
#   if the picture is 180 deg off, flip to the other value)
MADCTL = 0x60
COLSTART, ROWSTART = 0, 0

# palette indices -> RGB565
PAL = (
    0x0000,  # 0 BLACK
    0xFFFF,  # 1 WHITE
    0xF6D6,  # 2 LIGHT square
    0xB44C,  # 3 DARK square
    0xFFE0,  # 4 HL yellow
    0x07E0,  # 5 SEL green
    0xF800,  # 6 RED
    0x18E3,  # 7 PANEL gray
    0x8410,  # 8 DIM
    0xFC00,  # 9 ORANGE
    0x051F,  # 10 BLUE
    0xFFFF,  # 11 LIGHT_HL
    0x07E0,  # 12 DARK_HL
    0x7BEF,  # 13 BORDER
    0xC618,  # 14 CREAM
    0x03E0,  # 15 GREEN_DIM
)
BLACK, WHITE, LIGHT, DARK, HL, SEL, RED, PANEL, DIM, ORANGE, BLUE, LIGHT_HL, DARK_HL, BORDER, CREAM, GREEN = range(16)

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
    def __init__(self):
        self.spi = machine.SPI(0, baudrate=40_000_000, polarity=0, phase=0,
                               sck=machine.Pin(PIN_SCK), mosi=machine.Pin(PIN_MOSI),
                               miso=machine.Pin(PIN_MISO))
        self.cs = machine.Pin(PIN_CS, machine.Pin.OUT, value=1)
        self.dc = machine.Pin(PIN_DC, machine.Pin.OUT, value=0)
        self.rst = machine.Pin(PIN_RST, machine.Pin.OUT, value=1)
        self.bl = machine.Pin(PIN_BL, machine.Pin.OUT, value=0)
        self.buf = bytearray(W * H // 2)
        self._lut = None
        self._init_hw()
        self.bl.value(1)
        self.fill(BLACK)
        self.show()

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

    # ---- 4bpp framebuffer primitives ----
    def pixel(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) >> 1
            if x & 1:
                self.buf[i] = (self.buf[i] & 0xF0) | (c & 15)
            else:
                self.buf[i] = (self.buf[i] & 0x0F) | ((c & 15) << 4)

    def getpixel(self, x, y):
        i = (y * W + x) >> 1
        return (self.buf[i] >> 4) if not (x & 1) else (self.buf[i] & 15)

    def fill(self, c):
        b = (c << 4) | c
        for i in range(len(self.buf)):
            self.buf[i] = b

    def fill_rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.pixel(xx, yy, c)

    def rect(self, x, y, w, h, c):
        self.fill_rect(x, y, w, 1, c)
        self.fill_rect(x, y + h - 1, w, 1, c)
        self.fill_rect(x, y, 1, h, c)
        self.fill_rect(x + w - 1, y, 1, h, c)

    def text(self, s, x, y, c, scale=1):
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
            x += 6 * scale

    def text_width(self, s, scale=1):
        return len(str(s)) * 6 * scale

    # ---- flush to panel ----
    def show(self):
        lut = self._lut
        if lut is None:
            lut = self._lut = [bytes((PAL[b >> 4] >> 8, PAL[b >> 4] & 255,
                                      PAL[b & 15] >> 8, PAL[b & 15] & 255)) for b in range(256)]
        self._set_window(0, 0, W - 1, H - 1)
        self.dc.value(1)
        self.cs.value(0)
        buf = self.buf
        for y0 in range(0, H, 8):
            chunk = bytearray(8 * W * 2)
            pos = 0
            for y in range(y0, y0 + 8):
                base = (y * W) >> 1
                for xb in range(W >> 1):
                    chunk[pos:pos + 4] = lut[buf[base + xb]]
                    pos += 4
            self.spi.write(chunk)
        self.cs.value(1)


def show_error(exc, tb_lines=()):
    """Red fatal-error screen (used by main.py)."""
    try:
        d = Display()
        d.fill(BLACK)
        d.rect(2, 2, W - 4, H - 4, RED)
        d.text('BOOT FAILED', 30, 10, RED, scale=2)
        y = 34
        for ln in (str(exc)[:26] for _ in [0]):
            d.text(ln, 4, y, WHITE)
            y += 9
        for ln in tb_lines:
            d.text(str(ln)[:26], 4, y, DIM)
            y += 9
            if y > H - 10:
                break
        d.show()
    except Exception:
        pass
