#!/usr/bin/env python3
"""Tests for app.py on CPython with the hardware stubs from sim_game.
Run: python3 -m unittest tests.test_mp_app
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import sim_game as S  # installs machine/network stubs

import app as mp_app


class StopSim(Exception):
    pass


class FakeBtn:
    """Returns 'no press' once (so the first frame renders), then stops the loop."""

    def __init__(self):
        self.n = 0

    def pressed(self):
        self.n += 1
        if self.n >= 2:
            raise StopSim()
        return set()

    def held(self, n):
        return False

    def repeat(self, n, rate=0.11):
        return False

    def clear(self):
        pass


class GameClockTests(unittest.TestCase):
    def test_first_poll_does_not_debit_boot_uptime(self):
        # Regression: ts started at 0.0, so the first poll subtracted the whole
        # device uptime (monotonic() is seconds since boot) from the clock of
        # the side to move. Playing black, the white clock stayed too low.
        clock = [120.0]   # device has been up for 2 minutes

        def fake_monotonic():
            clock[0] += 0.02
            return clock[0]

        old_mono = mp_app.monotonic
        old_api = mp_app.net.api_json
        mp_app.monotonic = fake_monotonic
        state = {'nowPlaying': [S.playing(S.FEN0, 'black', '', 'started', 180)]}
        mp_app.net.api_json = lambda method, path, **kw: (200, state)

        a = mp_app.App()
        a.username = 'tester'
        a.btn = FakeBtn()
        drawn = []

        def fake_draw(game, mycolor, cursor, selected, wtime, btime, status,
                      names, flip, promo, blink, **kw):
            drawn.append((wtime, btime, game.active, mycolor))

        a.draw_game = fake_draw
        try:
            with self.assertRaises(StopSim):
                a.game('simgame1', 3, 0)   # 3+0 game: both clocks start at 180000 ms
        finally:
            mp_app.monotonic = old_mono
            mp_app.net.api_json = old_api

        self.assertEqual(len(drawn), 1)
        wtime, btime, active, mycolor = drawn[0]
        self.assertEqual(mycolor, 'b')
        self.assertEqual(active, 'w')          # opponent to move
        self.assertGreater(wtime, 175000)      # must not lose the 120 s uptime
        self.assertLessEqual(wtime, 180000)
        self.assertEqual(btime, 180000)        # own clock from secondsLeft


if __name__ == '__main__':
    unittest.main()
