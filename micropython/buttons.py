# buttons.py - 8 buttons of the Sprig (active-low, internal pull-ups).
# W=GP5 A=GP6 S=GP7 D=GP8  I=GP12 J=GP13 K=GP14 L=GP15
import machine
import time
from tutil import monotonic

PINS = {'W': 5, 'A': 6, 'S': 7, 'D': 8, 'I': 12, 'J': 13, 'K': 14, 'L': 15}
NAMES = ('W', 'A', 'S', 'D', 'I', 'J', 'K', 'L')


class Buttons:
    def __init__(self):
        self.pins = {n: machine.Pin(p, machine.Pin.IN, machine.Pin.PULL_UP) for n, p in PINS.items()}
        self.prev = {n: False for n in NAMES}
        self.t0 = {n: 0.0 for n in NAMES}

    def down(self, n):
        return self.pins[n].value() == 0

    def pressed(self):
        """Set of buttons that went down since the last call (edge)."""
        out = set()
        for n in NAMES:
            d = self.down(n)
            if d and not self.prev[n]:
                out.add(n)
                self.t0[n] = monotonic()
            self.prev[n] = d
        return out

    def held(self, n):
        return self.down(n) and monotonic() - self.t0[n] > 0.35

    def repeat(self, n, rate=0.11):
        """True if button n is held and a repeat tick is due."""
        if not self.down(n):
            return False
        el = monotonic() - self.t0[n]
        return el > 0.35 and (el % rate) < 0.05

    def clear(self):
        self.prev = {n: self.down(n) for n in NAMES}
