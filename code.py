# main entry - standalone Lichess client for Hack Club Sprig (RP2040 Pico W).
# TOKEN below = Lichess PAT (https://lichess.org/account/oauth/token, scope board:play).
# WiFi is set up on-device on first boot -> /wifi.json. Libs: adafruit_st7735r, adafruit_display_text.
#
# The program lives in /payload.a85 (one zlib+a85 chunk per line) and is streamed
# line by line (decompress -> exec -> free) so we never hold the whole payload in RAM.
# To edit the program (RUN ON YOUR PC with CPython, not on the Sprig - the device
# has no base64 module):
#   python3 -c "import zlib,base64;print('\n'.join(zlib.decompress(base64.a85decode(l.strip())).decode() for l in open('payload.a85') if l.strip()))" > main_src.py
# edit main_src.py, then repack on the PC (chunks split at top-level statements,
# ~3KB raw each) and overwrite payload.a85 with one a85(zlib(chunk)) per line.
# On the Sprig itself you can unpack with the built-in DEC85, e.g. in the REPL:
#   exec(open('/code.py').read().split('\ntry:')[0]); open('/main_src.py','w').write('\n'.join(zlib.decompress(DEC85(l.strip())).decode() for l in open('/payload.a85') if l.strip()))
TOKEN = 'lip_YOUR_TOKEN_HERE'   # <-- your token here
import zlib, gc
def DEC85(s):
    o = bytearray(); a = 0; n = 0
    for ch in s:
        if ch == 'z' and n == 0:
            o += b'\0\0\0\0'; continue
        a = a * 85 + ord(ch) - 33; n += 1
        if n == 5:
            o.append(a >> 24 & 255); o.append(a >> 16 & 255); o.append(a >> 8 & 255); o.append(a & 255)
            a = 0; n = 0
    if n:
        for _ in range(5 - n):
            a = a * 85 + 84
        o += bytes((a >> 24 & 255, a >> 16 & 255, a >> 8 & 255, a & 255))[:n - 1]
    return bytes(o)
# Kein PRE_BMP mehr: der Pico-W-Heap ist nur ~146KB gross - die 10KB Bitmap
# vor dem Streaming wuerden den TLS-Handshake-Platz kosten.
# WLAN vor dem Payload-Streaming verbinden, solange der Heap noch frisch ist
# (auf Soft-Reset-Heaps ist wifi.radio.connect sonst instabil: 'Unknown failure 1').
def _wifi_preconnect():
	try:
		import wifi, time, json
		try:
			c = json.load(open('/wifi.json'))
			ssid = c['ssid']; pw = c['password']
		except Exception:
			return
		try:
			if wifi.radio.ipv4_address: return
		except Exception: pass
		for att in range(3):
			try:
				if not wifi.radio.enabled:
					wifi.radio.enabled = True
				time.sleep(5)
				wifi.radio.connect(ssid, pw, timeout=30)
				if wifi.radio.ipv4_address:
					print('code.py: wifi connected', wifi.radio.ipv4_address)
					return
			except Exception as e:
				print('code.py: wifi attempt', att + 1, 'failed:', e)
			try:
				wifi.radio.enabled = False
				time.sleep(10)
			except Exception:
				pass
	except Exception as e:
		print('code.py: wifi preconnect skipped:', e)

# Zuerst WLAN (frischer Heap), dann TLS-Reserve pinnen, dann Payload streamen.
def _stream_payload():
    __lf = open('/payload.a85', 'r')   # unique name: payload exec may clobber _f/_line/SRC
    try:
        for __line in __lf:
            __line = __line.strip()
            if not __line:
                continue
            SRC = zlib.decompress(DEC85(__line))
            exec(SRC, globals())
            del SRC
            gc.collect()
    finally:
        try: __lf.close()
        except Exception: pass

def _show_boot_error(msg):
    # Display retten: roter Screen mit Fehlermeldung (sonst bleibt er schwarz)
    try:
        import board, busio, digitalio, displayio, terminalio
        from fourwire import FourWire
        from adafruit_st7735r import ST7735R
        from adafruit_display_text import label
        displayio.release_displays()
        spi = busio.SPI(board.GP18, board.GP19, board.GP16)
        bl = digitalio.DigitalInOut(board.GP17)
        bl.direction = digitalio.Direction.OUTPUT
        bl.value = True
        disp = ST7735R(FourWire(spi, command=board.GP22, chip_select=board.GP20, reset=board.GP26), width=160, height=128, rotation=270)
        bmp = displayio.Bitmap(160, 128, 2)
        pal = displayio.Palette(2)
        pal[0] = 0x000000
        pal[1] = 0xFF0000
        g = displayio.Group()
        g.append(displayio.TileGrid(bmp, pixel_shader=pal))
        disp.root_group = g
        bmp.fill(1)
        g.append(label.Label(terminalio.FONT, text='BOOT FAILED', color=0xFFFFFF, x=8, y=40))
        g.append(label.Label(terminalio.FONT, text=str(msg)[:24], color=0xFFFFFF, x=8, y=60))
    except Exception:
        pass


try:
    _wifi_preconnect()
except Exception:
    pass
# TLS-Reserve pinnen, solange der Heap nach dem Streaming noch kompakt ist;
# _open_socket() im Payload gibt sie vor jedem Handshake frei und pinnt danach neu.
try:
    TLSRES=bytearray(49152)
except MemoryError:
    try:
        TLSRES=bytearray(49152)
    except MemoryError:
        try:
            TLSRES=bytearray(32768)
        except MemoryError:
            TLSRES=None
try:print('tls reserve:',len(TLSRES) if TLSRES else 0,'free',gc.mem_free())
except Exception:pass

try:
    _stream_payload()
    print('payload loaded OK')
except MemoryError:
    gc.collect()
    TLSRES=None;gc.collect()   # drop reserve so payload fits
    try:
        _stream_payload()
        print('payload loaded OK (retry)')
    except Exception as _e:
        print('BOOT: payload exec failed:', _e)
        _show_boot_error(_e)
except Exception as _e:
    try:
        import traceback
        try: traceback.print_exception(_e)
        except TypeError: traceback.print_exc()
    except Exception: pass
    print('BOOT: payload exec failed:', _e)
    _show_boot_error(_e)

# Reserve nach dem Streaming nochmal (kleiner) versuchen, falls sie fürs Streaming weichen musste
if globals().get('TLSRES',1) is None:
    for _n in (32768,24576,16384,8192):
        try:
            TLSRES=bytearray(_n);break
        except MemoryError:pass
    try:print('tls reserve (post):',len(TLSRES) if TLSRES else 0,'free',gc.mem_free())
    except Exception:pass
