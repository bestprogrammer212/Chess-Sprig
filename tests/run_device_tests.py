"""PC driver for the on-device self-test. Run with CPython on the PC:

    python3 tests/run_device_tests.py            # upload + hard reset + selftest
    python3 tests/run_device_tests.py --no-upload

Uploads code.py/payload.a85/extra.a85/boot.py/main_src.py/extra_src.py and
tests/device_selftest.py (as /selftest.py) to the CIRCUITPY drive in the short
window while code.py is running, then hard-resets the Pico and runs
`exec(open('/selftest.py').read())` in the REPL. Collects the SELFTEST lines.
"""
import os, re, subprocess, sys, time

import serial

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRATCH = os.path.dirname(ROOT)
PORT = os.environ.get('SPRIG_PORT', 'COM8')
UP_PS1 = os.path.join(SCRATCH, 'up4.ps1')

UPLOAD = ['code.py', 'payload.a85', 'extra.a85', 'boot.py', 'main_src.py', 'extra_src.py']


def drain(ser, secs):
    buf = b''; t0 = time.time()
    while time.time() - t0 < secs:
        try:
            d = ser.read(65536)
        except Exception:
            return buf, False
        if d:
            buf += d
    return buf, True


def fresh(ser, timeout=10):
    ser.write(b'\r\n'); buf = b''; t0 = time.time(); last = time.time()
    while time.time() - t0 < timeout:
        try:
            d = ser.read(65536)
        except Exception:
            return buf
        if d:
            buf += d; last = time.time()
        elif time.time() - last > 1.2 and buf.rstrip().endswith(b'>>>'):
            return buf
    return buf


def cmd(ser, c, wait=6):
    fresh(ser)
    ser.write(c.encode() + b'\r\n')
    b, _ = drain(ser, wait)
    return b.decode('utf-8', 'replace')


def open_port():
    for _ in range(60):
        try:
            s = serial.Serial(PORT, 115200, timeout=0.3)
            time.sleep(0.8); drain(s, 2)
            return s
        except Exception:
            time.sleep(1)
    raise RuntimeError('no %s - is the Sprig connected?' % PORT)


def upload():
    # copy selftest as /selftest.py too (up4.ps1 copies the UPLOAD list;
    # selftest is copied here directly in the same writable window)
    ps = UP_PS1
    if not os.path.exists(ps):
        raise RuntimeError('up4.ps1 not found in %s' % SCRATCH)
    ser = open_port()
    ser.write(b'\x03'); time.sleep(0.7)
    ser.write(b'\x04')          # soft reboot: code.py runs -> D: writable
    time.sleep(1)
    r = subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', ps],
                       capture_output=True)
    err = r.stderr.decode('utf-8', 'replace')
    if 'schreibgesch' in err or 'read-only' in err:
        raise RuntimeError('D: was read-only during upload - close Thonny and retry')
    # copy selftest.py as /selftest.py
    import shutil
    shutil.copy(os.path.join(HERE, 'device_selftest.py'), 'D:/selftest.py')
    ser.write(b'\x03'); time.sleep(1)
    ser.close()
    print('[upload OK]')


def hard_reset(ser):
    ser.write(b'\x03'); time.sleep(1.2); fresh(ser)
    cmd(ser, 'import microcontroller; microcontroller.reset()', 4)
    time.sleep(5)


def main():
    if '--no-upload' not in sys.argv:
        upload()
    ser = open_port()
    hard_reset(ser)
    # wait for re-enumeration, then into REPL and run the selftest
    buf = b''
    t0 = time.time(); alive = True
    while time.time() - t0 < 60 and alive:
        b, alive = drain(ser, 5); buf += b
    if not alive:
        try: ser.close()
        except Exception: pass
        ser = open_port()
    ser.write(b'\x03'); time.sleep(2); fresh(ser)
    out = cmd(ser, "exec(open('/selftest.py').read())", 500)
    ser.close()
    out = re.sub(r'lip_[A-Za-z0-9]+', 'lip_<t>', out)
    open(os.path.join(SCRATCH, 'device_selftest_result.txt'), 'w', encoding='utf-8').write(out)
    for line in out.splitlines():
        if 'SELFTEST' in line:
            print(line.strip())
    m = re.search(r'SELFTEST DONE ok=(\d+) fail=(\d+)', out)
    if m:
        print('RESULT ok=%s fail=%s' % (m.group(1), m.group(2)))
        sys.exit(0 if m.group(2) == '0' else 1)
    print('no SELFTEST DONE line - see device_selftest_result.txt')
    sys.exit(2)


if __name__ == '__main__':
    main()
