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
#   exec(open('/code.py').read().split('try:')[0]); open('/main_src.py','w').write('\n'.join(zlib.decompress(DEC85(l.strip())).decode() for l in open('/payload.a85') if l.strip()))
TOKEN = 'lip_YOUR_TOKEN_HERE'   # <-- your token here
# debug: tee all print() output to /boot.log on the flash (readable over USB)
try:
    import sys as _sys
    _logf = open('/boot.log', 'a')
    _orig_stdout = _sys.stdout
    class _Tee:
        def write(self, d):
            try: _orig_stdout.write(d)
            except Exception: 0
            try: _logf.write(d)
            except Exception: 0
        def flush(self):
            try: _orig_stdout.flush()
            except Exception: 0
            try: _logf.flush()
            except Exception: 0
    _sys.stdout = _Tee()
except Exception as _e:
    pass
import zlib, gc, base64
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
try:
    _f = open('/payload.a85', 'r')
    for _line in _f:
        _line = _line.strip()
        if not _line:
            continue
        SRC = zlib.decompress(DEC85(_line))
        exec(SRC, globals())
        del SRC
        gc.collect()
    _f.close()
    print('payload loaded OK')
except Exception as _e:
    try:
        import traceback
        try: traceback.print_exception(_e)
        except TypeError: traceback.print_exc()
    except Exception: pass
    print('BOOT: payload exec failed:', _e)
