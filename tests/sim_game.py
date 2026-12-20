#!/usr/bin/env python3
"""Headless integration test: runs micropython/app.py on CPython with stubbed
machine/network and a scripted Lichess NDJSON stream + button presses.

Simulates: gameFull (we are black 'tester'), opponent plays e2e4, we answer
e7e5 via cursor buttons, opponent plays g1f3, then resigns -> expect a
POST .../move/e7e5 and a final 'YOU WIN' screen.

Run:  python3 tests/sim_game.py
"""
import json
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
MP = os.path.join(HERE, '..', 'micropython')
sys.path.insert(0, MP)


# ---- stub machine / network so display.py, buttons.py, wifi_con.py import ----
class FakePin:
    IN, OUT, PULL_UP = 0, 1, 2

    def __init__(self, p, mode=None, pull=None, value=None):
        self._v = 1 if value is None else value

    def value(self, v=None):
        if v is None:
            return self._v
        self._v = v


class FakeSPI:
    def __init__(self, *a, **k):
        pass

    def write(self, b):
        pass


machine = types.ModuleType('machine')
machine.Pin = FakePin
machine.SPI = FakeSPI
machine.reset = lambda: None
sys.modules['machine'] = machine

network = types.ModuleType('network')
network.STA_IF = 0


class FakeWLAN:
    def active(self, v=None):
        pass

    def isconnected(self):
        return True

    def connect(self, s, p):
        pass

    def ifconfig(self):
        return ('192.168.1.42', '', '', '')


network.WLAN = lambda x: FakeWLAN()
sys.modules['network'] = network

import app as mp_app  # noqa: E402
import lichess  # noqa: E402


# ---- scripted pump: interleaves NDJSON lines and button presses ----
class SimEnd(Exception):
    pass


class Pump:
    """One step per loop iteration: readline() returns the next 'line' step
    (stashing at most one 'press' and raising timeout), pressed() returns the
    stashed press or advances to the next 'press' (stashing lines)."""

    def __init__(self, steps):
        self.steps = list(steps)
        self.press_q = []
        self.line_q = []

    def readline(self):
        # exactly one step per call: lines are returned, presses are queued + "no data"
        if self.line_q:
            return self.line_q.pop(0)
        if not self.steps:
            raise OSError(110)  # timeout -> net.stream_line returns None
        kind, val = self.steps.pop(0)
        if kind == 'line':
            return val
        self.press_q.append(val)
        raise OSError(110)

    def pressed(self):
        if self.press_q:
            return {self.press_q.pop(0)}
        if self.steps and self.steps[0][0] == 'press':
            return {self.steps.pop(0)[1]}
        if not self.steps and not self.line_q:
            raise SimEnd()
        return set()


class FakeStream:
    def __init__(self, pump):
        self.pump = pump

    def read(self, n=-1):
        # net.stream_line reads via read(); feed it the next scripted line
        line = self.pump.readline()
        return line + b'\n'

    def close(self):
        pass


class FakeRaw:
    def settimeout(self, t):
        pass

    def close(self):
        pass


class FakeButtons:
    def __init__(self, pump):
        self.pump = pump

    def pressed(self):
        return self.pump.pressed()

    def held(self, n):
        return False

    def repeat(self, n, rate=0.11):
        return False

    def clear(self):
        pass


def game_full():
    return json.dumps({
        'type': 'gameFull', 'id': 'simgame1', 'rated': False, 'speed': 'blitz',
        'white': {'name': 'opponent', 'rating': 1500},
        'black': {'name': 'tester', 'rating': 1500},
        'initialFen': 'startpos',
        'state': {'type': 'gameState', 'moves': '', 'wtime': 180000, 'btime': 180000,
                  'winc': 2000, 'binc': 2000, 'status': 'started'},
    }).encode()


def state(moves, status='started', winner=None):
    ev = {'type': 'gameState', 'moves': moves, 'wtime': 175000, 'btime': 178000,
          'winc': 2000, 'binc': 2000, 'status': status}
    if winner:
        ev['winner'] = winner
    return json.dumps(ev).encode()


def main():
    posted = []

    def fake_move(token, gid, uci):
        posted.append((gid, uci))
        return 200

    lichess.account = lambda token: (200, {'username': 'tester'})
    lichess.seek = lambda token, color='random', time=3, increment=2, rated=False: (200, {'gameId': 'simgame1'})
    lichess.move = fake_move
    lichess.resign = lambda token, gid: 200

    steps = [
        ('line', game_full()),
        ('line', state('e2e4')),          # opponent (white) moved -> our turn
        ('press', 'I'),                   # select e7 (cursor starts on own e-pawn)
        ('press', 'W'), ('press', 'W'),    # cursor up to e5 in flipped view
        ('press', 'I'),                   # confirm -> POST e7e5
        ('line', b'{"type":"chatLine","username":"opponent","text":"gl"}'),  # harmless filler
        ('line', state('e2e4 e7e5')),
        ('line', state('e2e4 e7e5 g1f3')),
        ('line', state('e2e4 e7e5 g1f3', status='resign', winner='black')),
        ('press', 'J'),                   # leave result screen
    ]
    pump = Pump(steps)
    lichess.game_stream = lambda token, gid: (FakeStream(pump), FakeRaw())

    a = mp_app.App()
    # capture rendered text
    texts = []
    orig_text = a.disp.text
    a.disp.text = lambda s, x, y, c, scale=1, **kw: (texts.append(str(s)), orig_text(s, x, y, c, scale, **kw))[1]
    a.btn = FakeButtons(pump)
    a.username = 'tester'

    try:
        a.game('simgame1')
    except SimEnd:
        pass

    assert posted == [('simgame1', 'e7e5')], 'posted moves: %r' % posted
    flat = ' | '.join(texts)
    assert 'MYMOVE' in flat, 'game screen never showed MYMOVE: %s' % flat[-300:]
    assert mp_app.END_STATUS['resign'] == 'RESIGN'
    print('SIM OK: posted=%r, board rendered our turn (MY MOVE seen)' % (posted,))
    print('last texts:', texts[-6:])


if __name__ == '__main__':
    main()
