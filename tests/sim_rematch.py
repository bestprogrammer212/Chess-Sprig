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


def playing(fen, color, last_move, status, secs, opp='opponent', myturn=False):
    return {'gameId': 'simgame1', 'fen': fen, 'color': color, 'lastMove': last_move,
            'status': {'id': 20, 'name': status}, 'isMyTurn': myturn, 'secondsLeft': secs,
            'opponent': {'username': opp}}


FEN0 = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
FEN_E4 = 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1'
FEN_E4_E5 = 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2'
FEN_E4_E5_F3 = 'rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPPP1PP/RNBQKB1R b KQkq - 1 2'


def main():
    posted = []
    lichess.account = lambda token: (200, {'username': 'tester'})
    lichess.move = lambda token, gid, uci: posted.append((gid, uci)) or 200
    lichess.resign = lambda token, gid: 200
    lichess.abort = lambda token, gid: 200
    lichess.draw_offer = lambda token, gid: 200

    # one scripted nowPlaying state per poll; game() polls every loop iteration
    # because we advance the fake clock by 2s per call
    states = (
        [{'nowPlaying': [playing(FEN0, 'black', '', 'started', 180, myturn=False)]}]
        + [{'nowPlaying': [playing(FEN_E4, 'black', 'e2e4', 'started', 178 - i, myturn=True)]} for i in range(3)]
        + [{'nowPlaying': [playing(FEN_E4_E5, 'black', 'e7e5', 'started', 174, myturn=False)]},
           {'nowPlaying': [playing(FEN_E4_E5_F3, 'black', 'g1f3', 'started', 173, myturn=True)]},
           {'nowPlaying': [playing(FEN_E4_E5_F3, 'black', 'g1f3', 'resigned', 172)]}]
    )
    # black cursor starts (3,6)=e2 view; e7 pawn is (3,1): W x5, I select, S x2 -> e5, I post
    # snap-in: one W jumps cursor (3,6)->e7, I selects, S,S -> e5, I posts e7e5
    # black start cursor (3,6) is already e7: I select, S snaps to e5, I posts e7e5
    presses = [None, 'I', 'S', 'I', None, None, 'I']
    state_q = list(states)
    press_q = list(presses)

    def fake_api_json(method, path, **kw):
        assert path == '/api/account/playing', path
        return 200, state_q.pop(0) if state_q else states[-1]

    mp_app.net.api_json = fake_api_json

    clock = [0.0]

    def fake_monotonic():
        clock[0] += 9.0   # poll interval up to 8s -> poll every iteration
        return clock[0]

    mp_app.monotonic = fake_monotonic

    class FakeButtons:
        def pressed(self):
            if press_q:
                p = press_q.pop(0)
                return {p} if p else set()
            return set()

        def held(self, n):
            return False

        def repeat(self, n, rate=0.11):
            return False

        def clear(self):
            pass

    a = mp_app.App()
    texts = []
    orig_text = a.disp.text

    def cap(s, x, y, c, scale=1, **kw):
        texts.append(str(s))
        return orig_text(s, x, y, c, scale, **kw)

    a.disp.text = cap
    a.btn = FakeButtons()
    a.username = 'tester'
    r = a.game('simgame1', 3, 2, bot=True)
    assert r == 'I', 'rematch key: %r' % r
    print('REMATCH OK: game returned I')
    assert posted == [('simgame1', 'e7e5')], 'posted: %r' % posted
    assert any('rematch' in t for t in texts), 'rematch hint missing'
    assert any('MYMOVE' in t for t in texts), 'MYMOVE not rendered'
    assert any('YOU' in t for t in texts), 'result screen missing: %r' % texts[-8:]
    print('SIM OK: posted=%r, result screen seen' % (posted,))
    print('last texts:', texts[-8:])


if __name__ == '__main__':
    main()
