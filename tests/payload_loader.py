"""Load payload.a85 on a PC, exactly the way code.py streams it on the Sprig.

PC only (uses zlib + base64); the device uses code.py's built-in DEC85 instead.
Call install_mocks() before load_payload() so the CircuitPython hardware modules
resolve to test doubles.
"""
import base64
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAYLOAD = os.path.join(ROOT, 'payload.a85')

_mocks_installed = False


def install_mocks():
    """Install fake CircuitPython modules into sys.modules (idempotent)."""
    global _mocks_installed
    if not _mocks_installed:
        sys.path.insert(0, HERE)
        import mock_hardware
        mock_hardware.install()
        _mocks_installed = True
    return _mocks_installed


def load_payload(name='payload'):
    """Unpack and exec every payload chunk in a fresh namespace."""
    install_mocks()
    ns = {'__name__': name, '__file__': PAYLOAD}
    with open(PAYLOAD, 'r') as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            src = zlib.decompress(base64.a85decode(line))
            code = compile(src, '<chunk%d>' % i, 'exec')
            exec(code, ns)
    extra = os.path.join(ROOT, 'extra.a85')
    if os.path.exists(extra):
        with open(extra, 'r') as f:
            for i, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                src = zlib.decompress(base64.a85decode(line))
                exec(compile(src, '<extra%d>' % i, 'exec'), ns)
    return ns


def load_source(name='main_src'):
    """Exec main_src.py (the editable source) in a fresh namespace."""
    install_mocks()
    ns = {'__name__': name, '__file__': os.path.join(ROOT, 'main_src.py')}
    with open(os.path.join(ROOT, 'main_src.py'), 'r') as f:
        exec(compile(f.read(), ns['__file__'], 'exec'), ns)
    extra = os.path.join(ROOT, 'extra_src.py')
    if os.path.exists(extra):
        with open(extra, 'r') as f:
            exec(compile(f.read(), extra, 'exec'), ns)
    return ns
