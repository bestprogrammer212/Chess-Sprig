# Sprig Lichess Client - loader. The program is streamed from /payload.a85
# (one zlib+a85 chunk per line: decompress -> exec -> free) so the 264KB RAM
# of the RP2040 is never filled by the whole source at once.
# TOKEN = Lichess PAT (https://lichess.org/account/oauth/token, scope board:play):
TOKEN = 'lip_YOUR_TOKEN_HERE'   # <-- your token here
# To edit the program ON YOUR PC (CircuitPython has no base64 module):
#   python3 -c "import zlib,base64;print('\n'.join(zlib.decompress(base64.a85decode(l.strip())).decode() for l in open('payload.a85') if l.strip()))" > main_src.py
# edit main_src.py, repack on the PC (~3KB statement-boundary chunks), overwrite payload.a85.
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
try:
    f = open('/payload.a85', 'r')
    for line in f:
        line = line.strip()
        if not line:
            continue
        SRC = zlib.decompress(DEC85(line))
        exec(SRC, globals())
        del SRC
        gc.collect()
    f.close()
    print('payload loaded OK')
except Exception as e:
    try:
        import traceback
        try: traceback.print_exception(e)
        except TypeError: traceback.print_exc()
    except Exception: pass
    print('BOOT: payload exec failed:', e)
