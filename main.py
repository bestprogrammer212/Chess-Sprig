# ============================================================================
#  main.py  --  Lichess client for the Hack Club Sprig handheld (RP2040 + CYW43439)
#  Single-file standalone CircuitPython program. Copy to CIRCUITPY as main.py
#  together with the libs: adafruit_st7735r, adafruit_display_text
#  (terminalio, displayio, busio, digitalio, wifi, socketpool, ssl are core).
#
#  1) Put your Lichess Personal Access Token in TOKEN below.
#     Create one at https://lichess.org/account/oauth/token
#     Scope "board:play" is needed to play games; read-only features work
#     with any token. The token is never printed or logged.
#  2) WiFi is NOT hardcoded: on first boot (or via "WiFi setup" in the menu)
#     a config screen asks for SSID + password and stores them in /wifi.json.
#
#  Controls: W/A/S/D = move cursor, I = select/confirm, J = back/cancel,
#            K = action menu, hold L for 1s = back / quit.
# ============================================================================

TOKEN = "lip_YOUR_TOKEN_HERE"   # <-- paste your token here (scope board:play)

HOST = "lichess.org"
STARTPOS = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

import time
import json
import gc

try:
    import board
    import busio
    import displayio
    import digitalio
    import terminalio
    import wifi
    import socketpool
    import ssl
    from adafruit_st7735r import ST7735R
    from adafruit_display_text import label
    CIRCUITPY = True
except ImportError:
    CIRCUITPY = False  # allows importing the chess logic on CPython for tests

# ---------------------------------------------------------------- palette --
# 8bpp bitmap, palette indices used everywhere below
C_OUTLINE = 0    # #000000
C_WFILL   = 1    # #F8F8F8  white piece fill
C_WSHADE  = 2    # #B0B0B0  white piece shade
C_BFILL   = 3    # #23232A  black piece fill
C_BSHADE  = 4    # #5A5A66  black piece shade
C_LIGHT   = 6    # #EEEED2  light square (chess.com)
C_DARK    = 7    # #769656  dark square  (chess.com)
C_LIGHT_HL= 8    # #F6F669  last-move highlight on light
C_DARK_HL = 9    # #BACA44  last-move highlight on dark
C_LIGHT_CHK=10   # #E86A6A  check on light
C_DARK_CHK =11   # #C04848  check on dark
C_DOT_L   = 12   # dot color on light squares
C_DOT_D   = 13   # dot color on dark squares
C_CURSOR  = 14   # #FFFFFF
C_PANEL   = 15   # #262421  panel bg
C_TEXT    = 16   # #FFFFFF
C_DIM     = 17   # #9A9A9A
C_ACCENT  = 18   # #81B64C
C_RED     = 19   # #E05252
C_YELLOW  = 20   # #F6F669
C_BLUE    = 21   # #5C9DED
C_BOX     = 22   # #3C3A36  dialog box bg

PALETTE_HEX = {
    0: 0x000000, 1: 0xF8F8F8, 2: 0xB0B0B0, 3: 0x23232A, 4: 0x5A5A66,
    6: 0xEEEED2, 7: 0x769656, 8: 0xF6F669, 9: 0xBACA44,
    10: 0xE86A6A, 11: 0xC04848, 12: 0x769656, 13: 0xEEEED2,
    14: 0xFFFFFF, 15: 0x262421, 16: 0xFFFFFF, 17: 0x9A9A9A,
    18: 0x81B64C, 19: 0xE05252, 20: 0xF6F669, 21: 0x5C9DED, 22: 0x3C3A36,
}
SPRITE_PAL = {"0": C_OUTLINE, "1": C_WFILL, "2": C_WSHADE, "3": C_BFILL, "4": C_BSHADE}

# ------------------------------------------------------------ 16x16 sprites --
# chars: '.'=transparent '0'=outline '1'=white fill '2'=white shade
#        black pieces are derived by mapping 1->3, 2->4
_WHITE_SPRITES = {
"P": [
"................",
"......00........",
".....0110.......",
"....011110......",
"....012210......",
"....011110......",
".....0110.......",
"....011110......",
"...0111110......",
"...0122210......",
"...0111110......",
"..01111110......",
"..01222210......",
"..01111110......",
".0111111110.....",
".0000000000.....",
],
"N": [
"................",
"..00............",
".0110...........",
".0110...........",
"011110..........",
"012210.....00...",
"011110....0110..",
".0110....011110.",
".00.....012210..",
"........011110..",
".......0111110..",
"....001111110...",
"..0011111110....",
".001222222210...",
".011111111110...",
".0000000000000..",
],
"B": [
"................",
".......0........",
"......0110......",
".....011110.....",
".....012210.....",
".....011110.....",
"......0110......",
"....0111110.....",
"...011111110....",
"...012222210....",
"...011111110....",
"..0111111110....",
"..0122222210....",
"..0111111110....",
".011111111110...",
".0000000000000..",
],
"R": [
"................",
".00..00..00..00.",
".0111111111110..",
"..01111111110...",
"..01111111110...",
"..01222221110...",
"..01111111110...",
"..01111111110...",
".011111111110...",
".012222222210...",
".011111111110...",
".011111111110...",
"..01111111110...",
"..01111111110...",
".011111111110...",
".0000000000000..",
],
"Q": [
"................",
"..0...0...0.....",
".0110110110110..",
".0111111111110..",
"..0111111110....",
"...012222210....",
"...0111110......",
"..0111111110....",
"..0122222210....",
".01111111110....",
".01222222210....",
".0111111111110..",
".0122222222210..",
".0111111111110..",
".0111111111110..",
".0000000000000..",
],
"K": [
"................",
".......0........",
"......010.......",
".......0........",
"....0001000.....",
".....011110.....",
".....011110.....",
"....0111110.....",
"...011111110....",
"...012222210....",
"...011111110....",
"..0111111110....",
"..0122222210....",
"..0111111110....",
".011111111110...",
".0000000000000..",
],
}

def _build_sprites():
    spr = {}
    for pc, rows in _WHITE_SPRITES.items():
        norm = [(r + "." * 16)[:16] for r in rows]
        spr[pc] = norm
        spr[pc.lower()] = [r.replace("1", "3").replace("2", "4") for r in norm]
    return spr

SPRITES = _build_sprites()

# ============================================================================
#  AUDIO (optional, MAX98357A I2S on GP9 data / GP10 bclk / GP11 lrclk)
# ============================================================================
class Sound:
    def __init__(self):
        self.ok = False
        self.synth = None
        if not CIRCUITPY:
            return
        try:
            import audiobusio
            import audiomixer
            import synthio
            self._synthio = synthio
            self.i2s = audiobusio.I2SOut(board.GP10, board.GP11, board.GP9)
            self.mixer = audiomixer.Mixer(voice_count=1, sample_rate=22050,
                                          channel_count=1, bits_per_sample=8,
                                          samples_signed=True)
            self.synth = synthio.Synthesizer(sample_rate=22050, channel_count=1,
                                             bits_per_sample=8, samples_signed=True)
            self.mixer.voice[0].play(self.synth)
            self.i2s.play(self.mixer)
            self.ok = True
        except Exception as e:
            print("audio init failed:", e)
            self.ok = False

    def tone(self, freq, dur=0.07, vol=0.30, wave=None, gap=0.0):
        if not self.ok:
            return
        try:
            synthio = self._synthio
            if wave is None:
                wave = synthio.WAVE_SQUARE
            env = synthio.Envelope(attack_time=0.004, attack_level=vol,
                                   decay_time=max(0.01, dur * 0.4),
                                   sustain_level=vol * 0.5, release_time=0.03)
            self.synth.note_on(synthio.Note(freq, envelope=env, waveform=wave))
            time.sleep(dur)
            self.synth.note_off()
            if gap:
                time.sleep(gap)
        except Exception:
            pass

    def play(self, name):
        """small 8-bit jingles for every action"""
        if not self.ok:
            return
        sq = self._synthio.WAVE_SQUARE
        tri = self._synthio.WAVE_TRIANGLE
        saw = self._synthio.WAVE_SAWTOOTH
        if name == "move":
            self.tone(520, 0.05, 0.25, sq)
        elif name == "capture":
            self.tone(300, 0.05, 0.3, saw)
            self.tone(170, 0.09, 0.3, sq)
        elif name == "select":
            self.tone(880, 0.045, 0.22, sq)
        elif name == "back":
            self.tone(440, 0.05, 0.22, sq)
        elif name == "error":
            self.tone(140, 0.20, 0.35, saw)
        elif name == "check":
            self.tone(1046, 0.07, 0.3, sq)
            self.tone(1318, 0.10, 0.3, sq)
        elif name == "boot":
            for f in (523, 659, 784, 1046):
                self.tone(f, 0.08, 0.28, tri, 0.02)
        elif name == "found":
            for f in (784, 988, 1175):
                self.tone(f, 0.09, 0.28, sq, 0.03)
        elif name == "win":
            for f in (523, 659, 784, 1046, 1318):
                self.tone(f, 0.09, 0.3, tri, 0.02)
        elif name == "lose":
            for f in (659, 523, 392, 262):
                self.tone(f, 0.11, 0.3, saw, 0.02)
        elif name == "draw":
            self.tone(660, 0.09, 0.25, sq)
            self.tone(660, 0.12, 0.25, sq)
        elif name == "puzzle_ok":
            for f in (659, 784, 988, 1319):
                self.tone(f, 0.08, 0.3, tri, 0.02)
        elif name == "puzzle_bad":
            self.tone(220, 0.12, 0.3, saw)
            self.tone(185, 0.16, 0.3, saw)
        elif name == "offer":
            self.tone(660, 0.07, 0.25, sq)
            self.tone(880, 0.07, 0.25, sq)
        elif name == "tick":
            self.tone(1568, 0.03, 0.18, sq)
        elif name == "promo":
            self.tone(988, 0.05, 0.25, sq)
            self.tone(1175, 0.07, 0.25, sq)

SND = None  # global, created in main()

# ============================================================================
#  INPUT (active-low buttons on the Sprig)
# ============================================================================
BUTTON_PINS = (("W", 5), ("A", 6), ("S", 7), ("D", 8),
               ("I", 12), ("J", 13), ("K", 14), ("L", 15))

class Input:
    def __init__(self):
        self.pins = {}
        self.prev = {}
        self.edge = {}
        self.t0 = {}
        self.last_rep = {}
        if not CIRCUITPY:
            return
        for name, gp in BUTTON_PINS:
            d = digitalio.DigitalInOut(getattr(board, "GP%d" % gp))
            d.direction = digitalio.Direction.INPUT
            d.pull = digitalio.Pull.UP
            self.pins[name] = d
            self.prev[name] = False

    def update(self):
        now = time.monotonic()
        for n, d in self.pins.items():
            raw = (d.value == False)
            p = self.prev.get(n, False)
            if raw and not p:
                self.edge[n] = True
                self.t0[n] = now
                self.last_rep[n] = now
            elif not raw and p:
                self.t0.pop(n, None)
            self.prev[n] = raw

    def down(self, n):
        return self.edge.get(n, False)

    def held(self, n):
        return self.prev.get(n, False)

    def hold_time(self, n):
        t = self.t0.get(n)
        return (time.monotonic() - t) if t is not None else 0.0

    def rep(self, n, delay=0.40, rate=0.09):
        """edge event or auto-repeat while held"""
        if self.edge.get(n):
            return True
        if n in self.t0:
            now = time.monotonic()
            if now - self.t0[n] >= delay and now - self.last_rep[n] >= rate:
                self.last_rep[n] = now
                return True
        return False

    def clear_edges(self):
        self.edge = {}

INP = None  # global

class Back(Exception):
    """raised on hold-L to leave the current screen"""
    pass

def check_back():
    if INP.hold_time("L") >= 1.0:
        raise Back()

# ============================================================================
#  DISPLAY  (160x128 ST7735R)
# ============================================================================
DISP = None
BMP = None
GRP = None

def init_display():
    global DISP, BMP, GRP
    if hasattr(board, "DISPLAY"):
        DISP = board.DISPLAY
    else:
        spi = busio.SPI(board.GP18, board.GP19, board.GP16)
        try:
            bl = digitalio.DigitalInOut(board.GP17)
            bl.direction = digitalio.Direction.OUTPUT
            bl.value = True  # backlight active-high
        except Exception as e:
            print("backlight:", e)
        ctrl = displayio.FourWire(spi, command=board.GP22, chip_select=board.GP20,
                                   reset=board.GP26)
        DISP = ST7735R(ctrl, width=160, height=128, rotation=270, bgr=True)
    try:
        DISP.auto_refresh = False
    except Exception:
        pass
    try:
        DISP.brightness = 1.0
    except Exception:
        pass
    BMP = displayio.Bitmap(160, 128, 256)
    pal = displayio.Palette(256)
    for idx, hexv in PALETTE_HEX.items():
        pal[idx] = hexv
    pal[5] = 0x000000
    GRP = displayio.Group()
    GRP.append(BMP)
    DISP.show(GRP)
    return DISP

def refresh():
    try:
        DISP.refresh()
    except Exception:
        pass

def fill_screen(c):
    BMP.fill(c)

# ------------------------------------------------------------- text labels --
class Txt:
    """a reusable display text label"""
    def __init__(self, x, y, color=C_TEXT, text=""):
        self.l = label.Label(terminalio.FONT, text=text, color=color, x=x, y=y)
        GRP.append(self.l)
        self.dirty = True
    def set(self, s):
        if self.l.text != s:
            self.l.text = s
            self.dirty = True
    def kill(self):
        try:
            GRP.remove(self.l)
        except Exception:
            pass

def kill_all_labels():
    # remove everything except the bitmap (index 0)
    while len(GRP) > 1:
        GRP.remove(GRP[-1])

# ============================================================================
#  GENERIC UI: menus, message line, text entry
# ============================================================================
MSG = {"text": "", "until": 0.0}

def msg(s, secs=3.0):
    MSG["text"] = s
    MSG["until"] = time.monotonic() + secs

def fmt_clock(ms):
    if ms < 0:
        ms = 0
    s = ms // 1000
    if s >= 60:
        return "%d:%02d" % (s // 60, s % 60)
    if s >= 10:
        return "%d.%d" % (s, (ms // 100) % 10)
    return "%.1f" % (ms / 1000.0)

def draw_menu(title, items, sel, footer="", top=0):
    """full-screen menu; items = list of strings, sel = index (may exceed view)"""
    fill_screen(C_PANEL)
    t = Txt(2, 2, C_ACCENT, title)
    n = len(items)
    view = 10
    start = 0
    if n > view:
        start = max(0, min(sel - view // 2, n - view))
    labels = []
    for i in range(view):
        idx = start + i
        if idx >= n:
            break
        col = C_YELLOW if idx == sel else C_TEXT
        pre = ">" if idx == sel else " "
        labels.append(Txt(4, 16 + i * 10, col, pre + items[idx][:25]))
    f = Txt(2, 118, C_DIM, footer[:26])
    refresh()
    for x in labels + [t, f]:
        x.kill()

def menu_select(title, items, footer="W/S choose  I ok  J back"):
    """returns selected index or None (J / hold-L)"""
    sel = 0
    while True:
        draw_menu(title, items, sel, footer)
        INP.update()
        check_back()
        if INP.rep("W"):
            sel = (sel - 1) % len(items); SND.play("move")
        elif INP.rep("S"):
            sel = (sel + 1) % len(items); SND.play("move")
        elif INP.down("I"):
            SND.play("select")
            INP.clear_edges()
            return sel
        elif INP.down("J"):
            SND.play("back")
            INP.clear_edges()
            return None
        INP.clear_edges()
        time.sleep(0.03)

CHARSET = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"
           "abcdefghijklmnopqrstuvwxyz"
           "0123456789 .,:;_-!@#$%&*()+=/<>?")

def text_entry(title, initial="", charset=CHARSET, maxlen=24):
    """character editor. A/D +-1 char, W/S +-10, I type char, J delete,
       K confirm, hold L cancel. Returns string or None."""
    text = initial
    ci = 0
    while True:
        fill_screen(C_PANEL)
        t = Txt(2, 2, C_ACCENT, title[:26])
        v = Txt(2, 22, C_TEXT, text[-26:] + "_")
        # charset window around cursor
        start = max(0, min(ci - 12, len(charset) - 26))
        row = charset[start:start + 26]
        cs = []
        for i, ch in enumerate(row):
            col = C_YELLOW if (start + i) == ci else C_DIM
            cs.append(Txt(2 + i * 6, 50, col, ch if ch != " " else "_"))
        hint = Txt(2, 70, C_DIM, "A/D +-1 W/S +-10")
        hint2 = Txt(2, 82, C_DIM, "I type J del K ok")
        hint3 = Txt(2, 94, C_DIM, "L hold = cancel")
        refresh()
        for x in [t, v] + cs + [hint, hint2, hint3]:
            x.kill()
        INP.update()
        check_back()
        if INP.rep("A"):
            ci = (ci - 1) % len(charset); SND.play("move")
        elif INP.rep("D"):
            ci = (ci + 1) % len(charset); SND.play("move")
        elif INP.rep("W"):
            ci = (ci - 10) % len(charset); SND.play("move")
        elif INP.rep("S"):
            ci = (ci + 10) % len(charset); SND.play("move")
        elif INP.down("I"):
            if len(text) < maxlen:
                text += charset[ci]; SND.play("select")
        elif INP.down("J"):
            if text:
                text = text[:-1]; SND.play("back")
        elif INP.down("K"):
            SND.play("select")
            INP.clear_edges()
            return text
        INP.clear_edges()
        time.sleep(0.03)

def info_screen(title, lines, footer="J back  L hold back", wait=0.0):
    """show text lines (scroll with W/S), returns when J pressed"""
    scroll = 0
    view = 10
    t0 = time.monotonic()
    while True:
        if wait and time.monotonic() - t0 > wait:
            return
        fill_screen(C_PANEL)
        t = Txt(2, 2, C_ACCENT, title[:26])
        n = len(lines)
        start = max(0, min(scroll, max(0, n - view)))
        labs = []
        for i in range(view):
            idx = start + i
            if idx >= n:
                break
            labs.append(Txt(2, 16 + i * 10, C_TEXT, lines[idx][:26]))
        f = Txt(2, 118, C_DIM, footer[:26])
        refresh()
        for x in labs + [t, f]:
            x.kill()
        INP.update()
        check_back()
        if INP.rep("W"):
            scroll = max(0, scroll - 1); SND.play("move")
        elif INP.rep("S"):
            scroll = min(max(0, n - view), scroll + 1); SND.play("move")
        elif INP.down("J") or INP.down("I"):
            SND.play("back")
            INP.clear_edges()
            return
        INP.clear_edges()
        time.sleep(0.03)

# ============================================================================
#  WIFI  (credentials in /wifi.json, entered via on-device config screen)
# ============================================================================
WIFI_FILE = "/wifi.json"

def load_wifi():
    try:
        with open(WIFI_FILE, "r") as f:
            d = json.load(f)
        return d.get("ssid", ""), d.get("password", "")
    except Exception:
        return None

def save_wifi(ssid, password):
    try:
        with open(WIFI_FILE, "w") as f:
            json.dump({"ssid": ssid, "password": password}, f)
        return True
    except Exception as e:
        print("save wifi failed:", e)
        return False

def wifi_config_screen():
    """ask for SSID + password, save to /wifi.json. Returns (ssid, pw)."""
    while True:
        ssid = text_entry("WiFi SSID:", maxlen=32)
        if ssid is None:
            continue  # hold-L restarts the form
        if not ssid:
            msg("SSID empty")
            continue
        pw = text_entry("WiFi password:", maxlen=64)
        if pw is None:
            continue
        save_wifi(ssid, pw)
        SND.play("win")
        return ssid, pw

def wifi_connected():
    try:
        if wifi.radio.ipv4_address is not None:
            return True
    except Exception:
        pass
    for attr in ("is_connected", "connected"):
        try:
            if getattr(wifi.radio, attr):
                return True
        except Exception:
            pass
    return False

def connect_wifi(ssid, password):
    """connect with fallback connect/connect_to_ap; returns True on success"""
    try:
        wifi.radio.enabled = True
    except Exception:
        pass
    try:
        wifi.radio.hostname = "sprig-lichess"
    except Exception:
        pass
    last_err = None
    for _ in range(3):
        if wifi_connected():
            return True
        try:
            try:
                wifi.radio.connect(ssid, password)
            except (AttributeError, TypeError):
                wifi.radio.connect_to_ap(ssid, password)
        except Exception as e:
            last_err = e
            print("wifi connect error:", e)
            time.sleep(1.0)
    t0 = time.monotonic()
    while not wifi_connected():
        if time.monotonic() - t0 > 25:
            print("wifi timeout:", last_err)
            return False
        time.sleep(0.4)
    print("wifi connected:", wifi.radio.ipv4_address)
    return True

def wifi_setup_and_connect():
    """load creds or run config screen, then connect. Retry loop w/ K=reconfig."""
    while True:
        creds = load_wifi()
        if creds is None:
            fill_screen(C_PANEL)
            t = Txt(2, 40, C_ACCENT, "No wifi.json found")
            t2 = Txt(2, 56, C_TEXT, "WiFi setup follows")
            refresh()
            for x in (t, t2):
                x.kill()
            time.sleep(0.8)
            creds = wifi_config_screen()
        ssid, pw = creds
        fill_screen(C_PANEL)
        t = Txt(2, 50, C_TEXT, "Connecting WiFi")
        t2 = Txt(2, 64, C_DIM, ssid[:20])
        refresh()
        for x in (t, t2):
            x.kill()
        if connect_wifi(ssid, pw):
            SND.play("found")
            return True
        msg("WiFi failed - K to reconfigure", 6)
        # wait for K (reconfigure) or L (retry anyway handled by loop)
        while True:
            INP.update()
            check_back()
            if INP.down("K"):
                SND.play("select")
                try:
                    import os
                    os.remove(WIFI_FILE)
                except Exception:
                    pass
                break
            if INP.down("I"):
                break  # retry with same creds
            INP.clear_edges()
            time.sleep(0.05)

# ============================================================================
#  HTTP(S) layer -- hand-rolled HTTP/1.1 over socketpool+ssl, no requests lib
# ============================================================================
POOL = None
SSLCTX = None
_last_req = 0.0

class ApiError(Exception):
    def __init__(self, code, body=b""):
        self.code = code
        try:
            self.body = body.decode("utf-8", "ignore") if isinstance(body, bytes) else str(body)
        except Exception:
            self.body = ""
        Exception.__init__(self, "HTTP %s: %s" % (code, self.body[:120]))

def is_timeout(e):
    en = getattr(e, "errno", None)
    if en in (110, 116, 11, 35, 10060, 138):
        return True
    if isinstance(e, TimeoutError):
        return True
    s = str(e).lower()
    return "timed out" in s or "timeout" in s

def throttle():
    """rate limit: >=1s between non-stream requests"""
    global _last_req
    d = 1.05 - (time.monotonic() - _last_req)
    if d > 0:
        time.sleep(d)
    _last_req = time.monotonic()

def _open_socket(timeout):
    addr = POOL.getaddrinfo(HOST, 443, POOL.AF_INET, POOL.SOCK_STREAM)[0][-1]
    raw = POOL.socket(POOL.AF_INET, POOL.SOCK_STREAM)
    raw.settimeout(timeout)
    s = SSLCTX.wrap_socket(raw, server_hostname=HOST)
    s.connect(addr)
    return s

class Reader:
    """buffered reader over a socket"""
    def __init__(self, sock):
        self.s = sock
        self.buf = b""

    def fill(self):
        d = self.s.recv(2048)
        if not d:
            raise EOFError("closed")
        self.buf += d

    def line(self):
        while True:
            i = self.buf.find(b"\n")
            if i >= 0:
                ln = self.buf[:i]
                self.buf = self.buf[i + 1:]
                return ln.rstrip(b"\r").decode("utf-8", "ignore")
            self.fill()

    def read(self, n):
        while len(self.buf) < n:
            self.fill()
        d = self.buf[:n]
        self.buf = self.buf[n:]
        return d

    def read_all(self, deadline):
        out = self.buf
        self.buf = b""
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError("body read timeout")
            try:
                d = self.s.recv(2048)
            except OSError as e:
                if is_timeout(e):
                    continue
                raise
            if not d:
                break
            out += d
        return out

    def body(self, headers, timeout=30):
        te = headers.get("transfer-encoding", "")
        if "chunked" in te.lower():
            out = b""
            while True:
                szln = self.line()
                try:
                    sz = int(szln.split(";")[0].strip() or "0", 16)
                except Exception:
                    sz = 0
                if sz == 0:
                    while True:
                        if self.line() == "":
                            break
                    break
                out += self.read(sz)
                self.read(2)  # CRLF after chunk
            return out
        cl = headers.get("content-length")
        if cl:
            return self.read(int(cl))
        return self.read_all(time.monotonic() + timeout)

def request(method, path, body=None, accept="application/json", ctype=None,
            timeout=30, stream=False):
    """one HTTP/1.1 request to lichess.org. Returns (code, headers, data|Reader, sock)."""
    throttle()
    s = _open_socket(timeout)
    try:
        head = [method + " " + path + " HTTP/1.1",
                "Host: " + HOST,
                "User-Agent: sprig-lichess/1.0",
                "Authorization: Bearer " + TOKEN,
                "Accept: " + accept,
                "Connection: close"]
        if body is not None:
            if isinstance(body, str):
                body = body.encode()
            head.append("Content-Type: " + (ctype or "application/json"))
            head.append("Content-Length: " + str(len(body)))
        s.write(("\r\n".join(head) + "\r\n\r\n").encode())
        if body:
            s.write(body)
        r = Reader(s)
        status = r.line()
        parts = status.split(" ")
        code = int(parts[1]) if len(parts) > 1 else 0
        headers = {}
        while True:
            ln = r.line()
            if ln == "":
                break
            k, _, v = ln.partition(":")
            headers[k.strip().lower()] = v.strip()
        if stream:
            return code, headers, r, s
        data = r.body(headers, timeout)
        try:
            s.close()
        except Exception:
            pass
        return code, headers, data
    except Exception:
        try:
            s.close()
        except Exception:
            pass
        raise

def qe(s):
    """percent-encode a query value"""
    out = []
    for ch in str(s):
        if ch.isalnum() or ch in "-._~":
            out.append(ch)
        else:
            for b in ch.encode("utf-8"):
                out.append("%%%02X" % b)
    return "".join(out)

def api_json(method, path, body=None, ctype=None, accept="application/json", timeout=30):
    code, h, data = request(method, path, body=body, ctype=ctype, accept=accept,
                            timeout=timeout)
    if code >= 400:
        raise ApiError(code, data if data else b"")
    if not data:
        return None
    return json.loads(data.decode("utf-8", "ignore"))

def api_get(path, **kw):
    return api_json("GET", path, **kw)

def api_post(path, body=None, ctype="application/x-www-form-urlencoded", **kw):
    return api_json("POST", path, body=body, ctype=ctype, **kw)

def api_delete(path, **kw):
    return api_json("DELETE", path, **kw)

def api_ndjson_list(path, timeout=60):
    code, h, data = request("GET", path, accept="application/x-ndjson", timeout=timeout)
    if code >= 400:
        raise ApiError(code, data if data else b"")
    out = []
    for ln in data.split(b"\n"):
        ln = ln.strip()
        if ln:
            try:
                out.append(json.loads(ln.decode("utf-8", "ignore")))
            except Exception:
                pass
    return out

# ---------------------------------------------------------- NDJSON streams --
class Ndjson:
    """incremental NDJSON reader on a chunked (or plain) HTTP response"""
    def __init__(self, sock, headers):
        self.s = sock
        self.buf = b""      # raw bytes from socket
        self.out = b""      # decoded body bytes
        self.chunked = "chunked" in headers.get("transfer-encoding", "").lower()
        self.chunk_left = 0
        self.eof = False
        self.last_data = time.monotonic()

    def _recv(self):
        try:
            d = self.s.recv(1024)
        except OSError as e:
            if is_timeout(e):
                return False
            raise
        if not d:
            raise EOFError("eof")
        self.buf += d
        self.last_data = time.monotonic()
        return True

    def _pump(self):
        """move bytes socket->out; False on timeout (no data right now)"""
        if not self.chunked:
            if self._recv():
                self.out += self.buf
                self.buf = b""
                return True
            return False
        if self.chunk_left == 0:
            if b"\n" not in self.buf:
                return self._recv()
            i = self.buf.index(b"\n")
            szln = self.buf[:i]
            self.buf = self.buf[i + 1:]
            try:
                sz = int(szln.split(b";")[0].strip() or b"0", 16)
            except Exception:
                sz = 0
            if sz == 0:
                while True:  # consume trailers
                    if b"\n" not in self.buf:
                        if not self._recv():
                            return False
                        continue
                    i = self.buf.index(b"\n")
                    t = self.buf[:i]
                    self.buf = self.buf[i + 1:]
                    if t.strip() == b"":
                        break
                self.eof = True
                return True
            self.chunk_left = sz
            return True
        need = self.chunk_left + 2
        if len(self.buf) < need:
            return self._recv()
        self.out += self.buf[:self.chunk_left]
        self.buf = self.buf[need:]
        self.chunk_left = 0
        return True

    def poll(self):
        """next line (str) or None on timeout; raises EOFError at stream end"""
        while True:
            if b"\n" in self.out:
                i = self.out.index(b"\n")
                ln = self.out[:i]
                self.out = self.out[i + 1:]
                return ln.decode("utf-8", "ignore").strip()
            if self.eof:
                if self.out:
                    ln = self.out
                    self.out = b""
                    return ln.decode("utf-8", "ignore").strip()
                raise EOFError("eof")
            if not self._pump():
                return None

class Stream:
    """reconnecting NDJSON stream with backoff 1s..30s, 45s silence -> reconnect"""
    def __init__(self, path, accept="application/x-ndjson"):
        self.path = path
        self.accept = accept
        self.backoff = 1.0
        self.nd = None
        self._open()

    def _open(self):
        code, h, r, s = request("GET", self.path, accept=self.accept, timeout=30,
                                stream=True)
        if code >= 400:
            d = r.body(h)
            try:
                s.close()
            except Exception:
                pass
            raise ApiError(code, d)
        s.settimeout(0.1)
        self.nd = Ndjson(s, h)
        self.backoff = 1.0

    def _reconnect(self):
        if self.nd is not None:
            try:
                self.nd.s.close()
            except Exception:
                pass
            self.nd = None
        time.sleep(self.backoff)
        self.backoff = min(self.backoff * 2, 30.0)
        try:
            self._open()
        except Exception as e:
            print("stream reconnect failed:", e)

    def poll(self):
        """list of parsed JSON events since last call (may be empty)"""
        out = []
        if self.nd is None:
            try:
                self._open()
            except Exception:
                time.sleep(self.backoff)
                self.backoff = min(self.backoff * 2, 30.0)
            return out
        if time.monotonic() - self.nd.last_data > 45:
            self._reconnect()
            return out
        for _ in range(10):
            try:
                ln = self.nd.poll()
            except (EOFError, OSError):
                self._reconnect()
                break
            if ln is None:
                break
            if ln:
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
        return out

    def close(self):
        if self.nd is not None:
            try:
                self.nd.s.close()
            except Exception:
                pass
            self.nd = None

# ============================================================================
#  CHESS LOGIC (pure python) -- board = list of 64 chars, index = r*8+f,
#  r=0 is rank 8 (top), f=0 is file a. '' = empty.
# ============================================================================
KNIGHT_D = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
KING_D = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
ROOK_D = ((1, 0), (-1, 0), (0, 1), (0, -1))
BISHOP_D = ((1, 1), (1, -1), (-1, 1), (-1, -1))

def sq(f, r):
    return r * 8 + f

def sq_name(s):
    return chr(ord("a") + (s & 7)) + str(8 - (s >> 3))

def name_sq(s):
    return (ord(s[0]) - 97) + (8 - int(s[1])) * 8

def parse_fen(fen):
    parts = fen.split()
    b = [""] * 64
    rows = parts[0].split("/")
    for r in range(8):
        f = 0
        for ch in rows[r] if r < len(rows) else "":
            if ch.isdigit():
                f += int(ch)
            else:
                if f < 8:
                    b[r * 8 + f] = ch
                f += 1
    active = parts[1] if len(parts) > 1 and parts[1] in ("w", "b") else "w"
    castling = parts[2] if len(parts) > 2 else "-"
    ep = parts[3] if len(parts) > 3 else "-"
    epsq = name_sq(ep) if ep != "-" and len(ep) == 2 else -1
    half = int(parts[4]) if len(parts) > 4 and parts[4].isdigit() else 0
    full = int(parts[5]) if len(parts) > 5 and parts[5].isdigit() else 1
    return [b, active, castling, epsq, half, full]

def to_fen(st):
    b = st[0]
    rows = []
    for r in range(8):
        row = ""
        empty = 0
        for f in range(8):
            p = b[r * 8 + f]
            if p:
                if empty:
                    row += str(empty)
                    empty = 0
                row += p
            else:
                empty += 1
        if empty:
            row += str(empty)
        rows.append(row)
    ep = "-" if st[3] < 0 else sq_name(st[3])
    return "%s %s %s %s %d %d" % ("/".join(rows), st[1], st[2], ep, st[4], st[5])

def attacked(b, tsq, by_white):
    """is square tsq attacked by the given color?"""
    tf = tsq & 7
    tr = tsq >> 3
    pr = tr + 1 if by_white else tr - 1
    pawn = "P" if by_white else "p"
    if 0 <= pr < 8:
        for df in (-1, 1):
            f = tf + df
            if 0 <= f < 8 and b[sq(f, pr)] == pawn:
                return True
    knight = "N" if by_white else "n"
    for df, dr in KNIGHT_D:
        f = tf + df
        r = tr + dr
        if 0 <= f < 8 and 0 <= r < 8 and b[sq(f, r)] == knight:
            return True
    king = "K" if by_white else "k"
    for df, dr in KING_D:
        f = tf + df
        r = tr + dr
        if 0 <= f < 8 and 0 <= r < 8 and b[sq(f, r)] == king:
            return True
    rq = ("R", "Q") if by_white else ("r", "q")
    for df, dr in ROOK_D:
        f = tf + df
        r = tr + dr
        while 0 <= f < 8 and 0 <= r < 8:
            p = b[sq(f, r)]
            if p:
                if p in rq:
                    return True
                break
            f += df
            r += dr
    bq = ("B", "Q") if by_white else ("b", "q")
    for df, dr in BISHOP_D:
        f = tf + df
        r = tr + dr
        while 0 <= f < 8 and 0 <= r < 8:
            p = b[sq(f, r)]
            if p:
                if p in bq:
                    return True
                break
            f += df
            r += dr
    return False

def pseudo_moves(st):
    """list of (frm, to, promo, flag); flag: 0 normal, 1 double push, 2 ep, 3 castle"""
    b, active, castling, ep = st[0], st[1], st[2], st[3]
    white = (active == "w")
    moves = []
    for s in range(64):
        p = b[s]
        if not p or p.isupper() != white:
            continue
        f = s & 7
        r = s >> 3
        pt = p.upper()
        if pt == "P":
            dr = -1 if white else 1
            start_r = 6 if white else 1
            promo_r = 0 if white else 7
            r1 = r + dr
            if 0 <= r1 < 8:
                t = sq(f, r1)
                if not b[t]:
                    if r1 == promo_r:
                        for pr in "qrbn":
                            moves.append((s, t, pr, 0))
                    else:
                        moves.append((s, t, "", 0))
                        if r == start_r and not b[sq(f, r + 2 * dr)]:
                            moves.append((s, sq(f, r + 2 * dr), "", 1))
                for df in (-1, 1):
                    f1 = f + df
                    if 0 <= f1 < 8:
                        t = sq(f1, r1)
                        tp = b[t]
                        if tp and tp.isupper() != white:
                            if r1 == promo_r:
                                for pr in "qrbn":
                                    moves.append((s, t, pr, 0))
                            else:
                                moves.append((s, t, "", 0))
                        elif t == ep and ep >= 0:
                            moves.append((s, t, "", 2))
        elif pt == "N" or pt == "K":
            for df, dr in (KNIGHT_D if pt == "N" else KING_D):
                f1 = f + df
                r1 = r + dr
                if 0 <= f1 < 8 and 0 <= r1 < 8:
                    t = sq(f1, r1)
                    tp = b[t]
                    if not tp or tp.isupper() != white:
                        moves.append((s, t, "", 0))
        else:
            dirs = ()
            if pt == "R":
                dirs = ROOK_D
            elif pt == "B":
                dirs = BISHOP_D
            else:
                dirs = ROOK_D + BISHOP_D
            for df, dr in dirs:
                f1 = f + df
                r1 = r + dr
                while 0 <= f1 < 8 and 0 <= r1 < 8:
                    t = sq(f1, r1)
                    tp = b[t]
                    if not tp:
                        moves.append((s, t, "", 0))
                    else:
                        if tp.isupper() != white:
                            moves.append((s, t, "", 0))
                        break
                    f1 += df
                    r1 += dr
        # castling
        if pt == "K":
            home = sq(4, 7) if white else sq(4, 0)
            if s == home:
                opp = not white
                ks = "K" if white else "k"
                qs = "Q" if white else "q"
                if ks in castling and not b[sq(5, r)] and not b[sq(6, r)] \
                   and not attacked(b, home, opp) and not attacked(b, sq(5, r), opp) \
                   and not attacked(b, sq(6, r), opp):
                    moves.append((home, sq(6, r), "", 3))
                if qs in castling and not b[sq(3, r)] and not b[sq(2, r)] and not b[sq(1, r)] \
                   and not attacked(b, home, opp) and not attacked(b, sq(3, r), opp) \
                   and not attacked(b, sq(2, r), opp):
                    moves.append((home, sq(2, r), "", 3))
    return moves

def apply_move(st, mv):
    """returns NEW state (copies board)"""
    b = st[0][:]
    frm, to, promo, flag = mv
    active, castling, _ep, half, full = st[1], st[2], st[3], st[4], st[5]
    p = b[frm]
    white = p.isupper()
    captured = b[to]
    if flag == 2:  # en passant
        cap = sq(to & 7, frm >> 3)
        captured = b[cap]
        b[cap] = ""
    b[to] = promo.upper() if (promo and white) else (promo.lower() if promo else p)
    b[frm] = ""
    if flag == 3:  # castle: move rook
        r = frm >> 3
        if (to & 7) == 6:
            b[sq(5, r)] = b[sq(7, r)]
            b[sq(7, r)] = ""
        else:
            b[sq(3, r)] = b[sq(0, r)]
            b[sq(0, r)] = ""
    nc = castling
    if p == "K":
        nc = nc.replace("K", "").replace("Q", "")
    elif p == "k":
        nc = nc.replace("k", "").replace("q", "")
    for s, ch in ((sq(7, 7), "K"), (sq(0, 7), "Q"), (sq(7, 0), "k"), (sq(0, 0), "q")):
        if frm == s or to == s:
            nc = nc.replace(ch, "")
    if nc == "":
        nc = "-"
    nep = (frm + to) // 2 if flag == 1 else -1  # square passed over on double push
    half = 0 if (p.upper() == "P" or captured) else half + 1
    if active == "b":
        full += 1
    return [b, "b" if active == "w" else "w", nc, nep, half, full]

def legal_moves(st):
    res = []
    white = st[1] == "w"
    opp = not white
    for mv in pseudo_moves(st):
        ns = apply_move(st, mv)
        ksq = ns[0].index("K" if white else "k")
        if not attacked(ns[0], ksq, opp):
            res.append(mv)
    return res

def in_check(st):
    white = st[1] == "w"
    ksq = st[0].index("K" if white else "k")
    return attacked(st[0], ksq, not white), ksq

def outcome(st):
    """None if ongoing, else (kind, winner_color or None)"""
    chk, ksq = in_check(st)
    if not legal_moves(st):
        if chk:
            return ("mate", "b" if st[1] == "w" else "w")
        return ("stalemate", None)
    if st[4] >= 100:
        return ("draw50", None)
    # insufficient material
    pieces = [p for p in st[0] if p]
    if all(p.upper() in ("K", "B", "N") for p in pieces):
        if len(pieces) <= 3:
            return ("insufficient", None)
        if len(pieces) == 4 and all(p.upper() in ("K", "B") for p in pieces):
            return ("insufficient", None)
    return None

def uci_of(mv):
    return sq_name(mv[0]) + sq_name(mv[1]) + mv[2]

def parse_uci(st, u):
    """find legal move matching a UCI string like e2e4 / e7e8q"""
    if len(u) < 4:
        return None
    try:
        frm = name_sq(u[0:2])
        to = name_sq(u[2:4])
    except Exception:
        return None
    promo = u[4].lower() if len(u) > 4 else ""
    for mv in legal_moves(st):
        if mv[0] == frm and mv[1] == to and mv[2] == promo:
            return mv
    if promo == "":  # be lenient: default promotion piece = queen
        for mv in legal_moves(st):
            if mv[0] == frm and mv[1] == to and mv[2] == "q":
                return mv
    return None

def san_of(st, mv):
    frm, to, promo, flag = mv
    b = st[0]
    p = b[frm]
    pt = p.upper()
    if flag == 3:
        s = "O-O" if (to & 7) == 6 else "O-O-O"
    else:
        s = ""
        if pt != "P":
            s += pt
            others = [m for m in legal_moves(st)
                      if m[1] == to and m[0] != frm and b[m[0]] == p]
            if others:
                sf = any((m[0] & 7) == (frm & 7) for m in others)
                sr = any((m[0] >> 3) == (frm >> 3) for m in others)
                if not sf:
                    s += chr(ord("a") + (frm & 7))
                elif not sr:
                    s += str(8 - (frm >> 3))
                else:
                    s += sq_name(frm)
        if b[to] or flag == 2:
            if pt == "P":
                s += chr(ord("a") + (frm & 7))
            s += "x"
        s += sq_name(to)
        if promo:
            s += "=" + promo.upper()
    ns = apply_move(st, mv)
    chk, ksq = in_check(ns)
    if chk:
        s += "#" if not legal_moves(ns) else "+"
    return s

def san_to_move(st, token):
    """match a SAN token against legal moves (for PGN parsing)"""
    t = token.strip().rstrip("+#?!").replace("0", "O")
    for mv in legal_moves(st):
        if san_of(st, mv).rstrip("+#?!") == t:
            return mv
    return None

class ChessGame:
    """mutable game: initial fen + applied UCI move list"""
    def __init__(self, fen=STARTPOS):
        self.initial_fen = fen
        self.st = parse_fen(fen)
        self.moves = []

    @property
    def board(self):
        return self.st[0]

    @property
    def active(self):
        return self.st[1]

    def fen(self):
        return to_fen(self.st)

    def push_uci(self, u):
        mv = parse_uci(self.st, u)
        if mv is None:
            return False
        self.st = apply_move(self.st, mv)
        self.moves.append(u if u[4:5] else uci_of(mv))
        return True

    def push_san(self, token):
        mv = san_to_move(self.st, token)
        if mv is None:
            return False
        self.st = apply_move(self.st, mv)
        self.moves.append(uci_of(mv))
        return True

    def set_moves(self, moves):
        """sync with a full UCI list (handles takebacks by rebuilding)"""
        moves = [m for m in moves if m]
        if len(moves) >= len(self.moves) and moves[:len(self.moves)] == self.moves:
            for u in moves[len(self.moves):]:
                if not self.push_uci(u):
                    self.rebuild(moves)
                    return
        else:
            self.rebuild(moves)

    def rebuild(self, moves=None):
        self.st = parse_fen(self.initial_fen)
        self.moves = []
        for u in (moves if moves is not None else self.moves):
            if not self.push_uci(u):
                break

    def legal(self):
        return legal_moves(self.st)

    def check_sq(self):
        chk, ksq = in_check(self.st)
        return ksq if chk else -1

# --- PGN movetext parsing (fallback for puzzle games without fen) ----------
def pgn_moves(pgn):
    """extract SAN move tokens from a PGN string"""
    out = []
    # remove comments and variations
    res = []
    depth = 0
    i = 0
    while i < len(pgn):
        ch = pgn[i]
        if ch == "{":
            j = pgn.find("}", i)
            i = (j + 1) if j >= 0 else len(pgn)
            continue
        if ch == "(":
            depth += 1
            i += 1
            continue
        if ch == ")":
            depth = max(0, depth - 1)
            i += 1
            continue
        if depth == 0:
            res.append(ch)
        i += 1
    text = "".join(res)
    # drop tag lines
    lines = [ln for ln in text.split("\n") if not ln.strip().startswith("[")]
    text = " ".join(lines)
    for tok in text.split():
        t = tok.strip()
        if not t:
            continue
        if t in ("1-0", "0-1", "1/2-1/2", "*"):
            continue
        if t.startswith("$"):
            continue
        if t.rstrip(".").isdigit() and set(t) <= set("0123456789."):
            continue
        if t.endswith("...") or t.endswith(".."):
            t = t.rstrip(".")
        if t:
            out.append(t)
    return out

def perft(st, d):
    if d == 0:
        return 1
    n = 0
    for mv in legal_moves(st):
        n += perft(apply_move(st, mv), d - 1)
    return n

# ============================================================================
#  BOARD RENDERER -- 128x128 board on the left, 32px panel on the right.
#  Only changed 16x16 tiles are redrawn (dirty tracking), then one refresh.
# ============================================================================
TILE = 16

def draw_sprite(piece, px, py):
    spr = SPRITES[piece]
    for dy in range(16):
        row = spr[dy]
        base = (py + dy) * 160 + px
        for dx in range(16):
            ch = row[dx]
            if ch != ".":
                BMP[base + dx] = SPRITE_PAL[ch]

class BoardView:
    def __init__(self, game, orient="w"):
        self.game = game
        self.orient = orient
        self.cursor = sq(4, 4) if orient == "w" else sq(4, 3)
        self.sel = -1
        self.dots = {}       # to_sq -> is_capture
        self.last_move = None
        self.check_sq = -1
        self.anim = None     # dict(piece, x0,y0,x1,y1, t0, dur)
        self.blink = True
        self._blink_t = time.monotonic()
        self.dirty = set()
        for tx in range(10):
            for ty in range(8):
                self.dirty.add((tx, ty))
        # panel labels (x=128..160 -> 5 chars at 6px)
        self.lab_top = Txt(128, 2, C_TEXT, "")
        self.lab_topclk = Txt(128, 12, C_TEXT, "")
        self.lab_botclk = Txt(128, 84, C_TEXT, "")
        self.lab_bot = Txt(128, 96, C_TEXT, "")
        self.lab_move = Txt(128, 50, C_DIM, "")
        self.lab_msg = Txt(128, 62, C_YELLOW, "")
        self.lab_extra = Txt(128, 74, C_DIM, "")

    # -- coordinate mapping -------------------------------------------------
    def tile_of(self, s):
        f = s & 7
        r = s >> 3
        if self.orient == "w":
            return f, r
        return 7 - f, 7 - r

    def sq_at(self, tx, ty):
        if self.orient == "w":
            return ty * 8 + tx
        return (7 - ty) * 8 + (7 - tx)

    def mark(self, s):
        tx, ty = self.tile_of(s)
        self.dirty.add((tx, ty))

    def mark_all(self):
        for tx in range(10):
            for ty in range(8):
                self.dirty.add((tx, ty))

    # -- drawing ------------------------------------------------------------
    def _fill_tile(self, tx, ty, c):
        x0 = tx * TILE
        y0 = ty * TILE
        for y in range(TILE):
            base = (y0 + y) * 160 + x0
            for x in range(TILE):
                BMP[base + x] = c

    def _draw_sprite(self, piece, px, py):
        draw_sprite(piece, px, py)

    def draw_tile(self, tx, ty):
        if tx >= 8:
            self._fill_tile(tx, ty, C_PANEL)
            return
        s = self.sq_at(tx, ty)
        f = s & 7
        r = s >> 3
        light = (f + r) % 2 == 0
        c = C_LIGHT if light else C_DARK
        if self.last_move and (s == self.last_move[0] or s == self.last_move[1]):
            c = C_LIGHT_HL if light else C_DARK_HL
        if s == self.check_sq:
            c = C_LIGHT_CHK if light else C_DARK_CHK
        self._fill_tile(tx, ty, c)
        x0 = tx * TILE
        y0 = ty * TILE
        # legal move dots / rings
        if s in self.dots:
            dc = C_DOT_L if light else C_DOT_D
            cx = x0 + 8
            cy = y0 + 8
            if self.dots[s]:  # capture: ring
                for dy in range(-5, 6):
                    for dx in range(-5, 6):
                        d2 = dx * dx + dy * dy
                        if 16 <= d2 <= 25:
                            BMP[(cy + dy) * 160 + cx + dx] = dc
            else:  # quiet: filled dot
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        if dx * dx + dy * dy <= 9:
                            BMP[(cy + dy) * 160 + cx + dx] = dc
        # piece (skip squares involved in an active animation)
        p = self.game.board[s]
        if p and self.anim:
            frm, to = self.anim["frm"], self.anim["to"]
            if s == frm or s == to:
                p = ""
        if p:
            self._draw_sprite(p, x0, y0)
        # cursor (blinking border)
        if s == self.cursor and self.blink:
            for i in range(16):
                BMP[y0 * 160 + x0 + i] = C_CURSOR
                BMP[(y0 + 15) * 160 + x0 + i] = C_CURSOR
                BMP[(y0 + i) * 160 + x0] = C_CURSOR
                BMP[(y0 + i) * 160 + x0 + 15] = C_CURSOR

    def draw_anim_piece(self):
        if not self.anim:
            return
        a = self.anim
        t = (time.monotonic() - a["t0"]) / a["dur"]
        if t >= 1.0:
            self.anim = None
            self.mark(a["frm"])
            self.mark(a["to"])
            return
        e = 1 - (1 - t) * (1 - t)  # ease-out
        px = int(a["x0"] + (a["x1"] - a["x0"]) * e)
        py = int(a["y0"] + (a["y1"] - a["y0"]) * e)
        self._draw_sprite(a["piece"], px, py)
        self.mark(a["frm"])
        self.mark(a["to"])

    def start_anim(self, frm, to, piece, dur=0.18):
        x0, y0 = self.tile_of(frm)
        x1, y1 = self.tile_of(to)
        self.anim = {"frm": frm, "to": to, "piece": piece,
                     "x0": x0 * TILE, "y0": y0 * TILE,
                     "x1": x1 * TILE, "y1": y1 * TILE,
                     "t0": time.monotonic(), "dur": dur}
        self.mark(frm)
        self.mark(to)

    def redraw(self):
        # blink toggle
        now = time.monotonic()
        if now - self._blink_t > 0.45:
            self._blink_t = now
            self.blink = not self.blink
            self.mark(self.cursor)
        if self.anim:
            self.draw_anim_piece()
        for (tx, ty) in self.dirty:
            self.draw_tile(tx, ty)
        self.dirty.clear()
        refresh()

    # -- panel text -----------------------------------------------------------
    def set_panel(self, top="", topclk="", botclk="", bot="", move="", m="", extra=""):
        self.lab_top.set(top[:5])
        self.lab_topclk.set(topclk[:5])
        self.lab_botclk.set(botclk[:5])
        self.lab_bot.set(bot[:5])
        self.lab_move.set(move[:5])
        self.lab_msg.set(m[:5])
        self.lab_extra.set(extra[:5])

    def kill(self):
        for x in (self.lab_top, self.lab_topclk, self.lab_botclk, self.lab_bot,
                  self.lab_move, self.lab_msg, self.lab_extra):
            x.kill()

    # -- interaction helpers --------------------------------------------------
    def move_cursor(self, df, dr):
        f = self.cursor & 7
        r = self.cursor >> 3
        if self.orient == "w":
            nf = f + df
            nr = r + dr
        else:
            nf = f - df
            nr = r - dr
        nf = max(0, min(7, nf))
        nr = max(0, min(7, nr))
        nc = sq(nf, nr)
        if nc != self.cursor:
            self.mark(self.cursor)
            self.cursor = nc
            self.mark(self.cursor)
            SND.play("move")

    def select(self, s):
        self.sel = s
        self.dots = {}
        p = self.game.board[s]
        if p:
            for mv in self.game.legal():
                if mv[0] == s:
                    self.dots[mv[1]] = self.game.board[mv[1]] != "" or mv[3] == 2
        for d in self.dots:
            self.mark(d)
        self.mark(s)

    def deselect(self):
        if self.sel >= 0:
            self.mark(self.sel)
        for d in self.dots:
            self.mark(d)
        self.sel = -1
        self.dots = {}

    def flip(self):
        self.orient = "b" if self.orient == "w" else "w"
        self.mark_all()

    def sync_from_game(self, last_two=True):
        """update check highlight + last move from game state"""
        cs = self.game.check_sq()
        if cs != self.check_sq:
            if self.check_sq >= 0:
                self.mark(self.check_sq)
            self.check_sq = cs
            if cs >= 0:
                self.mark(cs)
        lm = None
        if self.game.moves:
            u = self.game.moves[-1]
            try:
                lm = (name_sq(u[0:2]), name_sq(u[2:4]))
            except Exception:
                lm = None
        if lm != self.last_move:
            if self.last_move:
                self.mark(self.last_move[0])
                self.mark(self.last_move[1])
            self.last_move = lm
            if lm:
                self.mark(lm[0])
                self.mark(lm[1])

# ------------------------------------------------------- promotion dialog --
def promo_dialog(color):
    """choose promotion piece; A/D select, I confirm, J cancel.
       returns 'q','r','b','n' or None"""
    pieces = ["q", "r", "b", "n"]
    sel = 0
    # (no label pool needed)
    while True:
        # dim box in the middle of the board
        for ty in range(2, 6):
            for tx in range(1, 7):
                for y in range(TILE):
                    base = ((ty * TILE + y) * 160) + tx * TILE
                    for x in range(TILE):
                        BMP[base + x] = C_BOX
        for i, pc in enumerate(pieces):
            piece = pc.upper() if color == "w" else pc
            draw_sprite(piece, (1 + i) * TILE + 8, 2 * TILE + 8)
            if i == sel:
                x0 = (1 + i) * TILE
                y0 = 2 * TILE
                for k in range(16):
                    BMP[y0 * 160 + x0 + k] = C_YELLOW
                    BMP[(y0 + 15) * 160 + x0 + k] = C_YELLOW
                    BMP[(y0 + k) * 160 + x0] = C_YELLOW
                    BMP[(y0 + k) * 160 + x0 + 15] = C_YELLOW
        t = Txt(40, 100, C_TEXT, "Promote")
        refresh()
        t.kill()
        INP.update()
        check_back()
        if INP.rep("A"):
            sel = (sel - 1) % 4; SND.play("move")
        elif INP.rep("D"):
            sel = (sel + 1) % 4; SND.play("move")
        elif INP.down("I"):
            SND.play("promo")
            INP.clear_edges()
            return pieces[sel]
        elif INP.down("J"):
            SND.play("back")
            INP.clear_edges()
            return None
        INP.clear_edges()
        time.sleep(0.03)

# ============================================================================
#  SCREENS
# ============================================================================
MY_NAME = "me"
MY_ID = ""

def splash():
    fill_screen(C_PANEL)
    t1 = Txt(28, 30, C_ACCENT, "SPRIG")
    t2 = Txt(20, 48, C_TEXT, "lichess")
    t3 = Txt(8, 100, C_DIM, "v1.0")
    # a few pieces sliding in
    pieces = ["N", "P", "Q", "K"]
    targets = [20, 60, 100, 136]
    for frame in range(14):
        e = frame / 13.0
        e = 1 - (1 - e) * (1 - e)
        for i, pc in enumerate(pieces):
            x = int(160 + (targets[i] - 160) * e)
            # erase previous strip
            for y in range(64, 96):
                for xx in range(0, 160):
                    BMP[y * 160 + xx] = C_PANEL
            for i2, pc2 in enumerate(pieces):
                x2 = int(160 + (targets[i2] - 160) * e)
                draw_sprite(pc2, x2, 72)
        refresh()
        time.sleep(0.03)
    for x in (t1, t2, t3):
        pass
    refresh()
    SND.play("boot")
    time.sleep(0.7)
    for x in (t1, t2, t3):
        x.kill()
    fill_screen(C_PANEL)
    refresh()

def wait_event(stream, types, timeout=30, cancel=True):
    """poll a stream until an event of one of the given types; None on timeout/cancel"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        for ev in stream.poll():
            if ev.get("type") in types:
                return ev
        INP.update()
        check_back()
        if cancel and INP.down("J"):
            INP.clear_edges()
            return None
        INP.clear_edges()
        time.sleep(0.02)
    return None

def banner(title, text):
    """draw a non-blocking status screen; returns label list to kill later"""
    fill_screen(C_PANEL)
    t = Txt(2, 2, C_ACCENT, title[:26])
    labs = [t] + [Txt(2, 24 + i * 12, C_TEXT, ln[:26])
                  for i, ln in enumerate(text.split("\n")[:8])]
    refresh()
    return labs

def status_screen(title, text, wait=2.5):
    fill_screen(C_PANEL)
    t = Txt(2, 2, C_ACCENT, title[:26])
    lines = text.split("\n")
    labs = [Txt(2, 20 + i * 10, C_TEXT, ln[:26]) for i, ln in enumerate(lines[:10])]
    refresh()
    t0 = time.monotonic()
    while time.monotonic() - t0 < wait:
        INP.update()
        check_back()
        if INP.down("I") or INP.down("J"):
            break
        INP.clear_edges()
        time.sleep(0.05)
    for x in [t] + labs:
        x.kill()

# ---------------------------------------------------------------- Play ------
CONTROLS = [("Rapid 10+0", 10, 0), ("Rapid 10+5", 10, 5),
            ("Classical 15+10", 15, 10), ("Classical 30+0", 30, 0),
            ("Classical 30+20", 30, 20)]

def play_menu():
    items = [c[0] for c in CONTROLS] + ["Challenge player", "Lobby (events)",
                                         "Ongoing games", "Back"]
    while True:
        sel = menu_select("Play", items)
        if sel is None or sel == len(items) - 1:
            return
        try:
            if sel < len(CONTROLS):
                gid = seek_game(CONTROLS[sel][1], CONTROLS[sel][2])
            elif sel == len(CONTROLS):
                gid = challenge_flow()
            elif sel == len(CONTROLS) + 1:
                gid = lobby_flow()
            else:
                gid = ongoing_flow()
            if gid:
                game_screen(gid)
        except Back:
            return
        except ApiError as e:
            SND.play("error")
            status_screen("API %s" % e.code, e.body[:80], 3)
        gc.collect()

def seek_game(minutes, inc):
    """open event stream + seek stream; returns game id or None"""
    ev = Stream("/api/stream/event")
    body = "rated=true&time=%d&increment=%d&color=random" % (minutes, inc)
    code, h, r, s = request("POST", "/api/board/seek", body=body,
                            ctype="application/x-www-form-urlencoded",
                            accept="application/x-ndjson", timeout=30, stream=True)
    if code >= 400:
        d = r.body(h)
        s.close()
        ev.close()
        raise ApiError(code, d)
    s.settimeout(0.1)
    seek_nd = Ndjson(s, h)
    labs = banner("Seeking %d+%d" % (minutes, inc), "J cancel\nL hold back")
    try:
        t0 = time.monotonic()
        while time.monotonic() - t0 < 180:
            for e in ev.poll():
                if e.get("type") == "gameStart":
                    return e["game"]["id"]
            try:
                ln = seek_nd.poll()
                if ln:
                    try:
                        e = json.loads(ln)
                        if e.get("type") == "gameStart":
                            return e["game"]["id"]
                    except Exception:
                        pass
            except (EOFError, OSError):
                pass
            INP.update()
            check_back()
            if INP.down("J"):
                INP.clear_edges()
                try:
                    api_delete("/api/board/seek")
                except Exception:
                    pass
                return None
            INP.clear_edges()
            time.sleep(0.03)
        return None
    finally:
        for x in labs:
            x.kill()
        try:
            s.close()
        except Exception:
            pass
        ev.close()

def challenge_flow():
    name = text_entry("Challenge user:", charset=CHARSET[:62] + "-_", maxlen=20)
    if not name:
        return None
    body = "rated=false&clock.limit=600&clock.increment=0&color=random"
    res = api_post("/api/board/challenge/" + qe(name), body=body)
    cid = res.get("challenge", {}).get("id")
    if not cid:
        status_screen("Challenge", "failed", 2)
        return None
    labs = banner("Challenge sent", "%s\nJ cancel" % name[:12])
    ev = Stream("/api/stream/event")
    try:
        t0 = time.monotonic()
        while time.monotonic() - t0 < 90:
            for e in ev.poll():
                if e.get("type") == "gameStart":
                    return e["game"]["id"]
                if e.get("type") == "challengeCanceled":
                    status_screen("Challenge", "canceled", 2)
                    return None
            INP.update()
            check_back()
            if INP.down("J"):
                INP.clear_edges()
                try:
                    api_post("/api/challenge/%s/cancel" % cid, body="")
                except Exception:
                    pass
                return None
            INP.clear_edges()
            time.sleep(0.03)
        return None
    finally:
        for x in labs:
            x.kill()
        ev.close()

def lobby_flow():
    """listen to the event stream; accept/decline challenges, auto-open games"""
    ev = Stream("/api/stream/event")
    labs = banner("Lobby", "listening...\nL hold back")
    try:
        while True:
            for e in ev.poll():
                t = e.get("type")
                if t == "gameStart":
                    return e["game"]["id"]
                if t == "challenge":
                    ch = e.get("challenge", {})
                    cid = ch.get("id")
                    by = (ch.get("challenger") or {}).get("name", "?")
                    cl = ch.get("timeControl", {})
                    tc = cl.get("limit", 0) // 60 if cl.get("type") == "clock" else "?"
                    inc = cl.get("increment", 0) if cl.get("type") == "clock" else 0
                    items = ["Accept", "Decline"]
                    fill_screen(C_PANEL)
                    tt = Txt(2, 20, C_ACCENT, "Challenge!")
                    l1 = Txt(2, 40, C_TEXT, by[:13])
                    l2 = Txt(2, 52, C_TEXT, "%s+%s" % (tc, inc))
                    refresh()
                    SND.play("offer")
                    sel = menu_select("From %s" % by[:12], items, footer="I accept J decline")
                    for x in (tt, l1, l2):
                        x.kill()
                    if sel == 0:
                        api_post("/api/challenge/%s/accept" % cid, body="")
                    else:
                        try:
                            api_post("/api/challenge/%s/decline" % cid, body="")
                        except Exception:
                            pass
                elif t == "gameFinish":
                    pass
            INP.update()
            check_back()
            INP.clear_edges()
            time.sleep(0.03)
    finally:
        for x in labs:
            x.kill()
        ev.close()

def ongoing_flow():
    try:
        data = api_get("/api/account/playing")
    except ApiError:
        return None
    now = data.get("nowPlaying", [])
    if not now:
        status_screen("Ongoing", "none", 2)
        return None
    items = []
    for g in now:
        opp = (g.get("opponent") or {}).get("username", "?")
        items.append("%s %s" % (g.get("color", "?"), opp[:12]))
    sel = menu_select("Ongoing games", items)
    if sel is None:
        return None
    return now[sel].get("gameId")

# ------------------------------------------------------------- Live game ----
class LiveGame:
    def __init__(self, game_id):
        self.id = game_id
        self.stream = Stream("/api/board/game/stream/" + game_id)
        self.game = None
        self.my_color = "w"
        self.names = {"w": "?", "b": "?"}
        self.ratings = {"w": 0, "b": 0}
        self.wtime = 0
        self.btime = 0
        self.winc = 0
        self.binc = 0
        self.recv_t = time.monotonic()
        self.status = "started"
        self.winner = None
        self.offers = {"w": False, "b": False}   # draw offers
        self.takes = {"w": False, "b": False}    # takeback offers
        self.gone = False
        self.view = None
        self.result_shown = False
        self.panel_msg = ""
        self.panel_msg_t = 0
        self.last_sec = -1

    def clock(self, color):
        base = self.wtime if color == "w" else self.btime
        if self.game and self.game.active == color and self.status == "started":
            base -= int((time.monotonic() - self.recv_t) * 1000)
        return max(0, base)

    def handle(self, ev):
        t = ev.get("type")
        if t == "gameFull":
            self.game = ChessGame(ev.get("initialFen") or STARTPOS)
            for c, key in (("w", "white"), ("b", "black")):
                p = ev.get(key) or {}
                self.names[c] = (p.get("name") or p.get("id") or "?")[:5]
                self.ratings[c] = p.get("rating") or 0
                if MY_ID and str(p.get("id", "")).lower() == MY_ID:
                    self.my_color = c
            st = ev.get("state") or {}
            self.game.set_moves((st.get("moves") or "").split())
            self.apply_state(st)
        elif t == "gameState":
            if self.game is None:
                return
            pre_board = self.game.board[:]
            pre_n = len(self.game.moves)
            moves = (ev.get("moves") or "").split()
            self.game.set_moves(moves)
            self.apply_state(ev)
            if len(self.game.moves) > pre_n:
                u = self.game.moves[-1]
                try:
                    frm = name_sq(u[0:2])
                    to = name_sq(u[2:4])
                except Exception:
                    frm = to = -1
                if self.view and frm >= 0:
                    piece = self.game.board[to]
                    self.view.start_anim(frm, to, piece)
                    cap = pre_board[to] != "" or (piece.upper() == "P" and (to & 7) != (frm & 7) and pre_board[to] == "")
                    if self.game.check_sq() >= 0:
                        SND.play("check")
                    elif cap:
                        SND.play("capture")
                    else:
                        SND.play("move")
                self.view.sync_from_game() if self.view else None
        elif t == "chatLine":
            self.panel_msg = (ev.get("username", "")[:2] + ":" + ev.get("text", ""))[:5]
            self.panel_msg_t = time.monotonic()
        elif t == "opponentGone":
            self.gone = ev.get("gone", False)
            self.panel_msg = "gone" if self.gone else "back"
            self.panel_msg_t = time.monotonic()

    def apply_state(self, st):
        self.wtime = st.get("wtime", self.wtime)
        self.btime = st.get("btime", self.btime)
        self.winc = st.get("winc", self.winc)
        self.binc = st.get("binc", self.binc)
        self.recv_t = time.monotonic()
        if "status" in st:
            self.status = st.get("status", self.status)
        if "winner" in st:
            self.winner = st.get("winner")
        self.offers["w"] = bool(st.get("wdraw", False))
        self.offers["b"] = bool(st.get("bdraw", False))
        self.takes["w"] = bool(st.get("wtakeback", False))
        self.takes["b"] = bool(st.get("btakeback", False))
        if self.status != "started" and not self.result_shown:
            self.result_shown = True
            res = {"mate": "Checkmate", "resign": "Resigned", "outoftime": "Flag",
                   "draw": "Draw", "stalemate": "Stalemate", "timeout": "Timeout",
                   "variantEnd": "Variant end", "cheat": "Cheat", "noStart": "No start"}.get(self.status, self.status)
            if self.winner:
                won = self.winner == self.my_color
                self.panel_msg = "WIN!" if won else "LOSS"
                SND.play("win" if won else "lose")
            else:
                self.panel_msg = "DRAW"
                SND.play("draw")
            self.panel_msg_t = time.monotonic()
            self.result_text = res

def game_screen(game_id):
    lg = LiveGame(game_id)
    try:
        ev = wait_event(lg.stream, ("gameFull",), timeout=20)
        if ev is None:
            return
        lg.handle(ev)
        view = BoardView(lg.game, lg.my_color)
        lg.view = view
        view.sync_from_game()
        view.mark_all()

        while True:
            for ev in lg.stream.poll():
                lg.handle(ev)
                if lg.view:
                    lg.view.sync_from_game()
            INP.update()
            check_back()
            # cursor
            if INP.rep("W"):
                view.move_cursor(0, -1)
            elif INP.rep("S"):
                view.move_cursor(0, 1)
            elif INP.rep("A"):
                view.move_cursor(-1, 0)
            elif INP.rep("D"):
                view.move_cursor(1, 0)
            elif INP.down("I"):
                s = view.cursor
                p = lg.game.board[s]
                my_piece = p and ((p.isupper() and lg.my_color == "w") or (p.islower() and lg.my_color == "b"))
                if view.sel < 0:
                    if my_piece and lg.status == "started":
                        view.select(s)
                        SND.play("select")
                else:
                    if s == view.sel:
                        view.deselect()
                        SND.play("back")
                    elif s in view.dots:
                        # build uci
                        mv = None
                        promo = ""
                        for m in lg.game.legal():
                            if m[0] == view.sel and m[1] == s:
                                if m[2]:
                                    promo = promo_dialog(lg.my_color)
                                    if promo is None:
                                        mv = None
                                        break
                                    if m[2] == promo:
                                        mv = m
                                else:
                                    mv = m
                        if mv is not None:
                            uci = uci_of(mv)
                            view.deselect()
                            try:
                                api_post("/api/board/game/%s/move/%s" % (lg.id, uci), body="")
                                lg.game.push_uci(uci)
                                view.start_anim(mv[0], mv[1], lg.game.board[mv[1]])
                                if lg.game.check_sq() >= 0:
                                    SND.play("check")
                                else:
                                    SND.play("move")
                                view.sync_from_game()
                            except ApiError as e:
                                SND.play("error")
                                lg.panel_msg = "rej"
                                lg.panel_msg_t = time.monotonic()
                                print("move rejected:", e.code)
                        else:
                            SND.play("error")
                    elif my_piece:
                        view.deselect()
                        view.select(s)
                        SND.play("select")
                    else:
                        view.deselect()
                        SND.play("back")
            elif INP.down("J"):
                if view.sel >= 0:
                    view.deselect()
                    SND.play("back")
            elif INP.down("K"):
                if game_menu(lg, view):
                    return
            # clocks + panel (~10 Hz)
            now = time.monotonic()
            if int(now * 10) != lg.last_sec:
                lg.last_sec = int(now * 10)
                top = "b" if lg.my_color == "w" else "w"
                bot = lg.my_color
                ctop = lg.clock(top)
                cbot = lg.clock(bot)

                view.set_panel(
                    top=lg.names[top],
                    topclk=fmt_clock(ctop),
                    botclk=fmt_clock(cbot),
                    bot=lg.names[bot],
                    move=(lg.game.moves[-1] if lg.game.moves else ""),
                    m=(lg.panel_msg if now - lg.panel_msg_t < 6 else ("gone" if lg.gone else "")),
                    extra=lg.status[:5] if lg.status != "started" else "")
                # red clock under 10s
                if min(ctop, cbot) < 10000 and lg.status == "started":
                    if lg.game.active == top and ctop < 10000:
                        view.lab_topclk.l.color = C_RED
                    if lg.game.active == bot and cbot < 10000:
                        view.lab_botclk.l.color = C_RED
                else:
                    view.lab_topclk.l.color = C_TEXT
                    view.lab_botclk.l.color = C_TEXT
                if lg.status == "started" and min(ctop, cbot) < 10000 and int(now * 2) != getattr(lg, "_tick", -1):
                    lg._tick = int(now * 2)
                    SND.play("tick")
            view.redraw()
            INP.clear_edges()
            time.sleep(0.01)
    finally:
        lg.stream.close()
        if lg.view:
            lg.view.kill()

def game_menu(lg, view):
    """K menu inside a live game"""
    opp = "b" if lg.my_color == "w" else "w"
    entries = []
    if lg.status == "started":
        entries.append(("Resign", lambda: do_resign(lg)))
        if lg.offers[opp]:
            entries.append(("Accept draw", lambda: api_post("/api/board/game/%s/draw/yes" % lg.id, body="")))
        else:
            entries.append(("Offer draw", lambda: api_post("/api/board/game/%s/draw/yes" % lg.id, body="")))
        if lg.offers[opp]:
            entries.append(("Decline draw", lambda: api_post("/api/board/game/%s/draw/no" % lg.id, body="")))
        if lg.takes[opp]:
            entries.append(("Accept takeback", lambda: api_post("/api/board/game/%s/takeback/yes" % lg.id, body="")))
        else:
            entries.append(("Offer takeback", lambda: api_post("/api/board/game/%s/takeback/yes" % lg.id, body="")))
        entries.append(("Claim victory", lambda: api_post("/api/board/game/%s/claim-victory" % lg.id, body="")))
    entries.append(("Flip board", view.flip))
    entries.append(("Opening", lambda: explorer_screen(lg.game.moves)))
    entries.append(("Eval", lambda: eval_screen(lg.game.fen())))
    entries.append(("Close", None))
    sel = menu_select("Game menu", [e[0] for e in entries])
    if sel is None:
        return None
    label, fn = entries[sel]
    if fn is None:
        return "close"
    try:
        fn()
        SND.play("select")
    except ApiError as e:
        SND.play("error")
        print("action failed:", e.code, e.body[:80])
    except Back:
        pass
    return None

def do_resign(lg):
    sel = menu_select("Resign?", ["Yes, resign", "No"])
    if sel == 0:
        api_post("/api/board/game/%s/resign" % lg.id, body="")
        SND.play("lose")

# ------------------------------------------------------------- Puzzles ------
def puzzle_menu():
    sel = menu_select("Puzzles", ["Daily puzzle", "Next puzzle", "Back"])
    if sel == 0:
        puzzle_screen("daily")
    elif sel == 1:
        puzzle_screen("next")

def load_puzzle(mode):
    data = api_get("/api/puzzle/daily" if mode == "daily" else "/api/puzzle/next")
    puz = data.get("puzzle", {})
    gm = data.get("game", {})
    fen = puz.get("fen") or gm.get("fen")
    if fen:
        game = ChessGame(fen)
    else:
        game = ChessGame(STARTPOS)
        mv = gm.get("moves")
        if mv:
            for u in mv:
                game.push_uci(u)
        elif gm.get("pgn"):
            for tok in pgn_moves(gm["pgn"]):
                if not game.push_san(tok):
                    break
    return puz, game

def puzzle_screen(mode):
    while True:
        try:
            puz, game = load_puzzle(mode)
        except ApiError as e:
            SND.play("error")
            status_screen("Puzzle error", str(e.code), 2.5)
            return
        pid = puz.get("id", "")
        solution = puz.get("solution", [])
        rating = puz.get("rating", 0)
        themes = ",".join((puz.get("themes") or [])[:3])
        view = BoardView(game, "w" if game.active == "w" else "b")
        view.sync_from_game()
        view.mark_all()
        solved = False
        status_screen("Puzzle", "R:%d %s\nI solve  K skip" % (rating, themes[:12]), 2.0)
        try:
            while True:
                INP.update()
                check_back()
                if INP.rep("W"):
                    view.move_cursor(0, -1)
                elif INP.rep("S"):
                    view.move_cursor(0, 1)
                elif INP.rep("A"):
                    view.move_cursor(-1, 0)
                elif INP.rep("D"):
                    view.move_cursor(1, 0)
                elif INP.down("I"):
                    s = view.cursor
                    p = game.board[s]
                    mine = p and ((p.isupper() and game.active == "w") or (p.islower() and game.active == "b"))
                    if view.sel < 0:
                        if mine:
                            view.select(s)
                            SND.play("select")
                    else:
                        if s == view.sel:
                            view.deselect()
                        elif s in view.dots:
                            mv = None
                            promo = ""
                            for m in game.legal():
                                if m[0] == view.sel and m[1] == s:
                                    if m[2]:
                                        promo = promo_dialog(game.active)
                                        if promo is None:
                                            break
                                        if m[2] == promo:
                                            mv = m
                                    else:
                                        mv = m
                            if mv is not None:
                                uci = uci_of(mv)
                                view.deselect()
                                correct = bool(solution) and uci == solution[0]
                                if not correct and solution and len(uci) == len(solution[0]):
                                    # allow prefix-less compare
                                    correct = False
                                # best-effort record attempt (endpoint may be gone)
                                if pid:
                                    try:
                                        api_post("/api/puzzle/attempt/" + qe(pid), body="move=" + qe(uci))
                                    except Exception:
                                        pass
                                if correct:
                                    SND.play("puzzle_ok")
                                    # play out the whole solution
                                    for u in solution:
                                        if game.push_uci(u):
                                            view.start_anim(name_sq(u[0:2]), name_sq(u[2:4]), game.board[name_sq(u[2:4])])
                                            view.sync_from_game()
                                            view.redraw()
                                            time.sleep(0.25)
                                    solved = True
                                    status_screen("Correct!", "R:%d" % rating, 2.0)
                                    break
                                else:
                                    SND.play("puzzle_bad")
                                    status_screen("Wrong", "try again", 1.2)
                            else:
                                SND.play("error")
                        elif mine:
                            view.deselect()
                            view.select(s)
                            SND.play("select")
                        else:
                            view.deselect()
                elif INP.down("J"):
                    view.deselect()
                elif INP.down("K"):
                    sel = menu_select("Puzzle", ["Next puzzle", "Info", "Quit"])
                    if sel == 0:
                        break
                    elif sel == 1:
                        info_screen("Puzzle %s" % pid[:6], ["rating %s" % rating] + themes.split(",")[:8])
                    else:
                        return
                view.set_panel(top="puzzle", topclk=str(rating)[-5:],
                               botclk="", bot=("OK" if solved else "..."),
                               move=(game.moves[-1] if game.moves else ""),
                               m=themes[:5], extra=pid[:5])
                view.redraw()
                INP.clear_edges()
                time.sleep(0.01)
        except Back:
            return
        finally:
            view.kill()
        if solved or mode == "daily":
            # daily: one per day; next: loop for another
            if mode == "daily":
                return

# ------------------------------------------------------------------ TV ------
TV_CHANNELS = ("bullet", "blitz", "rapid", "classical", "best", "bot",
               "racingKings", "threeCheck", "computer")

def tv_screen():
    try:
        chans = api_get("/api/tv/channels")
    except ApiError as e:
        status_screen("TV error", str(e.code), 2.5)
        return
    names = [k for k in TV_CHANNELS if k in chans] or list(chans.keys())[:8]
    sel = menu_select("Watch TV", names)
    if sel is None:
        return
    chan = names[sel]
    tv_game(chan, chans[chan].get("gameId"))

def tv_game(chan, game_id):
    if not game_id:
        return
    lg = LiveGame.__new__(LiveGame)
    lg.id = game_id
    lg.stream = Stream("/api/stream/game/" + game_id)
    lg.game = None
    lg.my_color = "w"
    lg.names = {"w": "?", "b": "?"}
    lg.ratings = {"w": 0, "b": 0}
    lg.wtime = 0
    lg.btime = 0
    lg.winc = 0
    lg.binc = 0
    lg.recv_t = time.monotonic()
    lg.status = "started"
    lg.winner = None
    lg.offers = {"w": False, "b": False}
    lg.takes = {"w": False, "b": False}
    lg.gone = False
    lg.view = None
    lg.result_shown = False
    lg.panel_msg = ""
    lg.panel_msg_t = 0
    lg.last_sec = -1
    lg.result_text = ""
    try:
        ev = wait_event(lg.stream, ("gameFull",), timeout=20)
        if ev is None:
            return
        lg.handle(ev)
        view = BoardView(lg.game, "w")
        lg.view = view
        view.sync_from_game()
        view.mark_all()
        end_t = 0
        while True:
            for ev in lg.stream.poll():
                lg.handle(ev)
                view.sync_from_game()
                if lg.status != "started" and not end_t:
                    end_t = time.monotonic()
            INP.update()
            check_back()
            if INP.down("K"):
                sel = menu_select("TV %s" % chan[:8], ["Reload channel", "Flip board", "Close"])
                if sel == 0:
                    try:
                        chans = api_get("/api/tv/channels")
                        gid = chans.get(chan, {}).get("gameId")
                        if gid and gid != lg.id:
                            lg.stream.close()
                            lg.id = gid
                            lg.stream = Stream("/api/stream/game/" + gid)
                            lg.game = None
                            ev = wait_event(lg.stream, ("gameFull",), timeout=20)
                            if ev:
                                lg.handle(ev)
                                view.game = lg.game
                                view.orient = "w"
                                view.sync_from_game()
                                view.mark_all()
                    except Exception as e:
                        print("tv reload:", e)
                elif sel == 1:
                    view.flip()
                else:
                    return
            if end_t and time.monotonic() - end_t > 8:
                # game over: switch to whatever is on the channel now
                end_t = 0
                try:
                    chans = api_get("/api/tv/channels")
                    gid = chans.get(chan, {}).get("gameId")
                    if gid and gid != lg.id:
                        lg.stream.close()
                        lg.id = gid
                        lg.stream = Stream("/api/stream/game/" + gid)
                        lg.game = None
                        lg.status = "started"
                        ev = wait_event(lg.stream, ("gameFull",), timeout=20)
                        if ev:
                            lg.handle(ev)
                            view.game = lg.game
                            view.sync_from_game()
                            view.mark_all()
                except Exception as e:
                    print("tv next:", e)
            now = time.monotonic()
            if int(now * 10) != lg.last_sec:
                lg.last_sec = int(now * 10)
                view.set_panel(top=lg.names["b"], topclk=fmt_clock(lg.clock("b")),
                               botclk=fmt_clock(lg.clock("w")), bot=lg.names["w"],
                               move=(lg.game.moves[-1] if lg.game and lg.game.moves else ""),
                               m=chan[:5], extra=lg.status[:5] if lg.status != "started" else "")
            view.redraw()
            INP.clear_edges()
            time.sleep(0.02)
    finally:
        lg.stream.close()
        if lg.view:
            lg.view.kill()

# ------------------------------------------------------------ My games ------
def my_games_screen():
    try:
        games = api_ndjson_list("/api/games/user/%s?max=30&moves=true&opening=true" % qe(MY_NAME))
    except ApiError as e:
        status_screen("Games error", str(e.code), 2.5)
        return
    if not games:
        status_screen("My games", "none found", 2)
        return
    items = []
    for g in games:
        w = (g.get("players", {}).get("white", {}) or {})
        b = (g.get("players", {}).get("black", {}) or {})
        wn = ((w.get("user") or {}).get("name") or "?")[:8]
        bn = ((b.get("user") or {}).get("name") or "?")[:8]
        win = g.get("winner")
        res = {"white": "1-0", "black": "0-1", None: "1/2"}.get(win, "*")
        eco = (g.get("opening") or {}).get("eco", "")
        items.append("%s-%s %s %s" % (wn, bn, res, eco))
    sel = menu_select("My games", items, footer="I replay  J back")
    if sel is None:
        return
    replay_screen(games[sel])

def replay_screen(g):
    fen = g.get("initialFen") or STARTPOS
    mv = g.get("moves", "")
    moves = mv.split() if isinstance(mv, str) else list(mv)
    w = (g.get("players", {}).get("white", {}) or {})
    b = (g.get("players", {}).get("black", {}) or {})
    wn = ((w.get("user") or {}).get("name") or "White")
    bn = ((b.get("user") or {}).get("name") or "Black")
    my_white = wn.lower() == MY_NAME.lower()
    game = ChessGame(fen)
    view = BoardView(game, "w" if my_white else "b")
    view.mark_all()
    idx = 0
    status = g.get("status", "")
    try:
        while True:
            INP.update()
            check_back()
            if INP.rep("W"):
                view.move_cursor(0, -1)
            elif INP.rep("S"):
                view.move_cursor(0, 1)
            elif INP.rep("A"):
                view.move_cursor(-1, 0)
            elif INP.rep("D"):
                view.move_cursor(1, 0)
            elif INP.down("I"):
                if idx < len(moves):
                    u = moves[idx]
                    if game.push_uci(u):
                        idx += 1
                        view.start_anim(name_sq(u[0:2]), name_sq(u[2:4]), game.board[name_sq(u[2:4])])
                        SND.play("move")
                        view.sync_from_game()
            elif INP.down("J"):
                if idx > 0:
                    idx -= 1
                    game.rebuild(moves[:idx])
                    view.sync_from_game()
                    view.mark_all()
                    SND.play("back")
            elif INP.down("K"):
                entries = [("Opening", lambda: explorer_screen(moves[:idx])),
                           ("Eval", lambda: eval_screen(game.fen())),
                           ("Flip board", view.flip),
                           ("Close", None)]
                sel = menu_select("Replay", [e[0] for e in entries])
                if sel is None:
                    continue
                if entries[sel][1] is None:
                    return
                try:
                    entries[sel][1]()
                except Back:
                    return
                except ApiError as e:
                    status_screen("API %s" % e.code, e.body[:60], 2)
            view.set_panel(top=bn[:5], topclk="%d/%d" % (idx, len(moves)),
                           botclk="", bot=wn[:5],
                           move=(moves[idx - 1] if idx else ""),
                           m=status[:5], extra=(g.get("speed") or "")[:5])
            view.redraw()
            INP.clear_edges()
            time.sleep(0.01)
    except Back:
        return
    finally:
        view.kill()

# ------------------------------------------------------- Profile/search -----
def perf_lines(me):
    lines = []
    title = me.get("title")
    name = me.get("username", "?")
    lines.append(("%s%s" % ((title + " ") if title else "", name))[:26])
    perfs = me.get("perfs", {})
    for k in ("bullet", "blitz", "rapid", "classical", "puzzle", "correspondence"):
        p = perfs.get(k)
        if p:
            lines.append("%-12s %s" % (k, p.get("rating", "?")))
    cnt = me.get("count", {})
    if cnt:
        lines.append("W%s D%s L%s" % (cnt.get("win", 0), cnt.get("draw", 0), cnt.get("loss", 0)))
    pt = me.get("playTime", {})
    if pt:
        lines.append("time %dh" % (pt.get("total", 0) // 3600))
    return lines

def profile_screen():
    try:
        me = api_get("/api/account/me")
    except ApiError as e:
        status_screen("Profile error", str(e.code), 2.5)
        return
    global MY_NAME, MY_ID
    MY_NAME = me.get("username", MY_NAME)
    MY_ID = str(me.get("id", "")).lower()
    info_screen("Profile", perf_lines(me))

def search_screen():
    term = text_entry("Search player:", charset=CHARSET[:62], maxlen=16)
    if not term or len(term) < 3:
        return
    try:
        res = api_get("/api/player/autocomplete?term=" + qe(term))
    except ApiError as e:
        status_screen("Search error", str(e.code), 2.5)
        return
    names = []
    if isinstance(res, dict):
        res = res.get("result") or res.get("results") or []
    for it in res:
        if isinstance(it, dict):
            names.append(it.get("name") or it.get("id"))
        else:
            names.append(it)
    names = [n for n in names if n][:12]
    if not names:
        status_screen("Search", "no results", 2)
        return
    sel = menu_select("Players", names)
    if sel is None:
        return
    name = names[sel]
    try:
        u = api_get("/api/user/" + qe(name))
    except ApiError as e:
        status_screen("User error", str(e.code), 2.5)
        return
    lines = perf_lines(u)
    if u.get("disabled"):
        lines.append("(disabled)")
    info_screen(name[:13], lines)

# ------------------------------------------------------------- Openings -----
def openings_screen():
    txt = text_entry("Moves (uci):", charset=CHARSET[:62], maxlen=30, initial="")
    if not txt:
        return
    toks = txt.split()
    game = ChessGame(STARTPOS)
    ok = []
    for t in toks:
        if game.push_uci(t.lower()):
            ok.append(t.lower())
        else:
            break
    if not ok:
        SND.play("error")
        status_screen("Openings", "illegal move", 2)
        return
    explorer_screen(ok)

def explorer_screen(moves):
    if not moves:
        return
    play = ",".join(moves)
    lines = ["moves: " + " ".join(moves)[-26:]]
    try:
        res = api_get("/api/masters?play=%s&moves=8" % qe(play))
        op = res.get("opening") or {}
        if op:
            lines.append("%s %s" % (op.get("eco", ""), (op.get("name") or "")[:20]))
        tot = res.get("white", 0) + res.get("draws", 0) + res.get("black", 0)
        lines.append("games %d" % tot)
        lines.append("W%s D%s B%s" % (res.get("white", 0), res.get("draws", 0), res.get("black", 0)))
        for m in (res.get("moves") or [])[:8]:
            n = m.get("white", 0) + m.get("draws", 0) + m.get("black", 0)
            pct = (100 * m.get("white", 0) // n) if n else 0
            lines.append("%s %s%% w%d" % (m.get("san", m.get("uci", "?")), pct, n))
    except ApiError as e:
        lines.append("masters err %s" % e.code)
    try:
        res = api_get("/api/lichess?play=%s&moves=8" % qe(play))
        op = res.get("opening") or {}
        if op:
            lines.append("L:" + (op.get("name") or "")[:22])
        for m in (res.get("moves") or [])[:6]:
            n = m.get("white", 0) + m.get("draws", 0) + m.get("black", 0)
            pct = (100 * m.get("white", 0) // n) if n else 0
            lines.append("~%s %s%%" % (m.get("san", m.get("uci", "?")), pct))
    except ApiError:
        pass
    info_screen("Opening", lines)

def eval_screen(fen):
    try:
        res = api_get("/api/cloud-eval?fen=%s&multiPv=3" % qe(fen))
    except ApiError as e:
        status_screen("Eval", "not cached" if e.code == 404 else "err %s" % e.code, 2)
        return
    lines = []
    for pv in (res.get("pvs") or [])[:3]:
        if pv.get("mate") is not None:
            v = "mate %s" % pv["mate"]
        else:
            v = "%+.2f" % (pv.get("cp", 0) / 100.0)
        mv = (pv.get("moves") or "").split()
        san = ""
        if mv:
            g = ChessGame(fen)
            m = parse_uci(g.st, mv[0])
            if m:
                san = san_of(g.st, m)
        lines.append("%s %s" % (v, san))
    info_screen("Cloud eval", lines or ["no eval"])

# ------------------------------------------------------------------ main ----
MAIN_MENU = ["Play", "Puzzles", "Watch TV", "My games", "Profile",
             "Player search", "Openings", "WiFi setup", "Quit"]

def main():
    global SND, INP, POOL, SSLCTX
    init_display()
    SND = Sound()
    INP = Input()
    splash()
    wifi_setup_and_connect()
    POOL = socketpool.SocketPool(wifi.radio)
    SSLCTX = ssl.create_default_context()
    global MY_NAME, MY_ID
    try:
        me = api_get("/api/account/me")
        MY_NAME = me.get("username", "me")
        MY_ID = str(me.get("id", "")).lower()
    except Exception as e:
        print("account/me failed:", e)
        status_screen("Check token!", "read-only mode", 3)
    while True:
        try:
            sel = menu_select("SPRIG LICHESS", MAIN_MENU, footer=MY_NAME[:12] + " W/S I ok")
        except Back:
            break
        if sel is None:
            continue
        try:
            if sel == 0:
                play_menu()
            elif sel == 1:
                puzzle_menu()
            elif sel == 2:
                tv_screen()
            elif sel == 3:
                my_games_screen()
            elif sel == 4:
                profile_screen()
            elif sel == 5:
                search_screen()
            elif sel == 6:
                openings_screen()
            elif sel == 7:
                wifi_setup_and_connect()
            elif sel == 8:
                break
        except Back:
            pass
        except ApiError as e:
            print("api error:", e.code, e.body[:100])
            SND.play("error")
            status_screen("API %s" % e.code, e.body[:60], 3)
        except Exception as e:
            print("error:", e)
            SND.play("error")
            status_screen("Error", str(e)[:60], 3)
        gc.collect()
    fill_screen(C_PANEL)
    t = Txt(40, 56, C_ACCENT, "Bye!")
    refresh()
    SND.play("lose")
    time.sleep(0.8)
    t.kill()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("fatal:", e)
        try:
            fill_screen(C_PANEL)
            t = Txt(2, 50, C_RED, "Fatal error")
            t2 = Txt(2, 64, C_TEXT, str(e)[:26])
            refresh()
        except Exception:
            pass
        time.sleep(3)
