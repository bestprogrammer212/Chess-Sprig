# tutil.py - time compat: rp2 MicroPython has no time.monotonic, use ticks_ms.
import time

try:
    monotonic = time.monotonic
except AttributeError:
    def monotonic():
        return time.ticks_ms() / 1000


def sleep_ms(ms):
    try:
        time.sleep_ms(ms)
    except AttributeError:
        time.sleep(ms / 1000)
