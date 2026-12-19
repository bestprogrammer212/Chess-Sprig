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
# Pre-allocate the 10KB display bitmap while the heap is still fresh at boot,
# before payload streaming fragments it; main_src picks it up as PRE_BMP.
try:
    import displayio as _dio
    PRE_BMP=_dio.Bitmap(160,128,16)
    del _dio
except Exception:
    PRE_BMP=None
try:
    __lf = open('/payload.a85', 'r')   # unique name: payload exec may clobber _f/_line/SRC
    for __line in __lf:
        __line = __line.strip()
        if not __line:
            continue
        SRC = zlib.decompress(DEC85(__line))
        exec(SRC, globals())
        del SRC
        gc.collect()
    try: __lf.close()
    except Exception: pass
    print('payload loaded OK')
except Exception as _e:
    try:
        import traceback
        try: traceback.print_exception(_e)
        except TypeError: traceback.print_exc()
    except Exception: pass
    print('BOOT: payload exec failed:', _e)
