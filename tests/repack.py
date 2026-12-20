"""Repack main_src.py into payload.a85.  Run on a PC with CPython, never on
the Sprig (the device has no base64 module - it uses code.py's DEC85).

    cd /home/user/Chess-Sprig
    python3 tests/repack.py

The source is split into ~3KB chunks at statement boundaries (a boundary is
only used if the chunk compiled on its own), each chunk is zlib-compressed and
ascii85-encoded, and one line per chunk is written to payload.a85.  code.py
streams those lines on the device, so the whole payload is never in RAM.
"""
import base64
import os
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'main_src.py')
OUT = os.path.join(ROOT, 'payload.a85')
CHUNK = 3000


def _compiles(text):
    try:
        compile(text, '<chunk>', 'exec')
        return True
    except SyntaxError:
        return False


def split_source(src):
    lines = src.split('\n')
    chunks, cur = [], []
    for line in lines:
        cur.append(line)
        # only consider a break after a top-level line, and only if the chunk
        # is syntactically complete on its own (so try/except, multi-line
        # strings, brackets, ... are never split apart)
        if len('\n'.join(cur)) > CHUNK and line[:1] not in (' ', '\t'):
            candidate = '\n'.join(cur)
            if _compiles(candidate):
                chunks.append(candidate)
                cur = []
    if cur:
        chunks.append('\n'.join(cur))
    return chunks


def main():
    with open(SRC) as f:
        src = f.read()
    chunks = split_source(src)
    assert '\n'.join(chunks) == src, 'chunk roundtrip failed'
    for i, c in enumerate(chunks):
        compile(c, '<chunk%d>' % i, 'exec')
    payload = [base64.a85encode(zlib.compress(c.encode(), 8)).decode() for c in chunks]
    with open(OUT, 'w') as f:
        f.write('\n'.join(payload) + '\n')
    print('wrote %s: %d chunks, %d bytes' % (OUT, len(payload), os.path.getsize(OUT)))
    extra_src = os.path.join(ROOT, 'extra_src.py')
    if os.path.exists(extra_src):
        with open(extra_src) as f:
            esrc = f.read()
        echunks = split_source(esrc)
        assert '\n'.join(echunks) == esrc, 'extra chunk roundtrip failed'
        epayload = [base64.a85encode(zlib.compress(c.encode(), 8)).decode() for c in echunks]
        eout = os.path.join(ROOT, 'extra.a85')
        with open(eout, 'w') as f:
            f.write('\n'.join(epayload) + '\n')
        print('wrote %s: %d chunks, %d bytes' % (eout, len(epayload), os.path.getsize(eout)))


if __name__ == '__main__':
    main()
