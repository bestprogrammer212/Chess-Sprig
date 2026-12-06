"""Mock CircuitPython hardware environment for testing the Sprig payload on PC."""
import sys, types, time

class _Pin:
    def __init__(self, n): self.n = n; self.value = True

class board:
    GP0 = _Pin(0); GP1 = _Pin(1); GP5 = _Pin(5); GP6 = _Pin(6); GP7 = _Pin(7)
    GP8 = _Pin(8); GP9 = _Pin(9); GP10 = _Pin(10); GP11 = _Pin(11); GP12 = _Pin(12)
    GP13 = _Pin(13); GP14 = _Pin(14); GP15 = _Pin(15); GP16 = _Pin(16); GP17 = _Pin(17)
    GP18 = _Pin(18); GP19 = _Pin(19); GP20 = _Pin(20); GP22 = _Pin(22); GP26 = _Pin(26)
    DISPLAY = None

class busio:
    class SPI:
        def __init__(self, *a, **k): pass

class fourwire:
    class FourWire:
        def __init__(self, *a, **k): pass

class digitalio:
    class Direction:
        INPUT = 'in'; OUTPUT = 'out'
    class Pull:
        UP = 'up'
    class DigitalInOut:
        def __init__(self, pin): self.pin = pin; self.direction = None; self.pull = None; self.value = True
        def deinit(self): pass

class displayio:
    class Bitmap:
        def __init__(self, w, h, n): self.w = w; self.h = h; self.n = n; self.data = [0]*(w*h)
        def fill(self, c):
            for i in range(len(self.data)): self.data[i] = c
        def __setitem__(self, i, v): self.data[i] = v
        def __getitem__(self, i): return self.data[i]
    class Palette:
        def __init__(self, n): self.n = n; self.data = [0]*n
        def __setitem__(self, i, v): self.data[i] = v
        def __getitem__(self, i): return self.data[i]
    class Group:
        def __init__(self): self.items = []
        def append(self, x): self.items.append(x)
        def remove(self, x):
            if x in self.items: self.items.remove(x)
        def __len__(self): return len(self.items)
        def __getitem__(self, i): return self.items[i]
    class TileGrid:
        def __init__(self, bmp, pixel_shader=None): self.bmp = bmp; self.pixel_shader = pixel_shader
    @staticmethod
    def release_displays(): pass

class terminalio:
    FONT = object()

class label:
    class Label:
        def __init__(self, font, text='', color=0, x=0, y=0):
            self.font = font; self.text = text; self.color = color; self.x = x; self.y = y

class adafruit_st7735r:
    class ST7735R:
        def __init__(self, *a, **k): self.root_group = None; self.auto_refresh = True; self.brightness = 1.0
        def refresh(self): pass
        def show(self, g): self.root_group = g

class adafruit_display_text:
    label = label

class socketpool:
    class SocketPool:
        def __init__(self, radio): self.radio = radio
        AF_INET = 2; SOCK_STREAM = 1; SOCK_DGRAM = 2
        def socket(self, *a, **k): raise OSError('no network in mock')
        def getaddrinfo(self, *a, **k): raise OSError('no dns in mock')

class wifi:
    class _Radio:
        enabled = True
        ipv4_address = None
        ap_info = None
        dns = ('1.1.1.1',)
        hostname = ''
        def connect(self, *a, **k): pass
        def connect_to_ap(self, *a, **k): pass
        def start_scanning_networks(self): return []
        def stop_scanning_networks(self): pass
    radio = _Radio()

class rtc:
    class RTC:
        def __init__(self): self.datetime = time.struct_time((2026,12,5,12,0,0,3,339,0))

class audiobusio:
    class I2SOut:
        def __init__(self, *a, **k): pass
        def play(self, *a, **k): pass
class audiomixer:
    class Mixer:
        def __init__(self, *a, **k): self.voice = [types.SimpleNamespace(play=lambda *a, **k: None)]
class synthio:
    WAVE_SQUARE = 'sq'; WAVE_SINE = 'sin'; WAVE_TRIANGLE = 'tri'; WAVE_SAWTOOTH = 'saw'
    class Envelope:
        def __init__(self, **k): pass
    class Note:
        def __init__(self, *a, **k): pass
    class Synthesizer:
        def __init__(self, **k): pass
        def note_on(self, *a, **k): pass
        def note_off(self, *a, **k): pass

def install():
    mods = {}
    for name, obj in [
        ('board', board), ('busio', busio), ('fourwire', fourwire),
        ('digitalio', digitalio), ('displayio', displayio), ('terminalio', terminalio),
        ('socketpool', socketpool), ('wifi', wifi), ('rtc', rtc),
        ('adafruit_st7735r', adafruit_st7735r), ('adafruit_display_text', adafruit_display_text),
        ('audiobusio', audiobusio), ('audiomixer', audiomixer), ('synthio', synthio),
    ]:
        mods[name] = obj
    # label must be importable as adafruit_display_text.label (attribute works)
    sys.modules.update(mods)
    return mods
