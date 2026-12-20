#!/usr/bin/env python3
"""Headless test for the Local 2P mode: two scripted moves (e2e4, e7e5) via
cursor buttons, then J back to menu. Run: python3 tests/sim_local.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'micropython'))
sys.path.insert(0, HERE)

import sim_game as S  # reuses machine/network stubs, Pump, FakeButtons
import app as mp_app
import chess


def main():
    steps = [
        ('press', 'I'),                 # select e2 (cursor starts at e2)
        ('press', 'W'), ('press', 'W'),  # cursor to e4
        ('press', 'I'),                 # confirm -> e2e4
        ('press', 'I'),                 # select e7 (cursor auto-resets for black)
        ('press', 'W'), ('press', 'W'),  # cursor to e5
        ('press', 'I'),                 # confirm -> e7e5
        ('press', 'J'),                 # back to menu
    ]
    pump = S.Pump(steps)
    a = mp_app.App()
    a.btn = S.FakeButtons(pump)

    moves_seen = []
    orig_push = chess.ChessGame.push_uci

    def rec_push(self, u):
        r = orig_push(self, u)
        if r:
            moves_seen.append(u)
        return r
    chess.ChessGame.push_uci = rec_push

    a.local_game()
    assert moves_seen == ['e2e4', 'e7e5'], 'moves: %r' % moves_seen
    print('SIM LOCAL 2P OK: moves=%r' % moves_seen)


if __name__ == '__main__':
    main()
