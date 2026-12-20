#!/usr/bin/env python3
"""Tests for the snap-in cursor (_snap_target) and the menu scroll window.
Runs micropython/app.py on CPython with stubbed hardware (same stubs as sim_game).
Run: python3 -m unittest tests.test_snap  (or discover)
"""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MP = os.path.join(HERE, '..', 'micropython')
sys.path.insert(0, MP)
sys.path.insert(0, HERE)

import sim_game as S  # installs machine/network stubs, defines Pump, FakeButtons

import app as mp_app
import chess


class SnapTargetTests(unittest.TestCase):
    def setUp(self):
        self.a = mp_app.App()
        self.a.btn = S.FakeButtons(S.Pump([]))

    def test_snap_to_own_piece_horizontal(self):
        g = chess.ChessGame()  # startpos; cursor (4,6) = e2
        # D (right) -> f2 pawn
        self.assertEqual(self.a._snap_target(g, (4, 6), None, 1, 0, False, True), (5, 6))
        # A (left) -> d2 pawn
        self.assertEqual(self.a._snap_target(g, (4, 6), None, -1, 0, False, True), (3, 6))

    def test_snap_wraps_in_ray(self):
        g = chess.ChessGame()
        # W (up) from e2: e3..e8 empty/enemy, wraps to e1 = white king
        self.assertEqual(self.a._snap_target(g, (4, 6), None, 0, -1, False, True), (4, 7))

    def test_snap_to_legal_target_when_selected(self):
        g = chess.ChessGame()
        e2 = 6 * 8 + 4  # screen (4,6) -> board sq (row-major from rank8): e2
        sel = ((4, 6), e2)
        # W from e2 with e2 selected -> e3 (legal target), not e1
        self.assertEqual(self.a._snap_target(g, (4, 6), sel, 0, -1, False, True), (4, 5))
        # another W -> e4
        self.assertEqual(self.a._snap_target(g, (4, 5), sel, 0, -1, False, True), (4, 4))

    def test_snap_no_target_stays(self):
        g = chess.ChessGame('8/8/8/8/8/8/8/4K2k w - - 0 1')  # K on e1, k on h1
        # W from e2 (4,6): ray e3..e8 then wraps to e1 = white king -> (4,7)
        self.assertEqual(self.a._snap_target(g, (4, 6), None, 0, -1, False, True), (4, 7))
        # D from e2 (4,6): ray f2..h2,a2..d2 all empty -> stays
        self.assertEqual(self.a._snap_target(g, (4, 6), None, 1, 0, False, True), (4, 6))

    def test_snap_respects_flip(self):
        g = chess.ChessGame()
        # flipped: screen (3,6) maps to e7 (black pawn); screen +x maps to -file,
        # so D from (3,6) finds d7 = screen (4,6)
        self.assertEqual(self.a._snap_target(g, (3, 6), None, 1, 0, True, False), (4, 6))


class MenuScrollTests(unittest.TestCase):
    def test_menu_scrolls_and_returns_selection(self):
        a = mp_app.App()
        # 13 items, press S 12 times -> last item, then I
        pump = S.Pump([('press', 'S')] * 12 + [('press', 'I')])
        a.btn = S.FakeButtons(pump)
        sel = a.menu('T', ['item%02d' % i for i in range(13)])
        self.assertEqual(sel, 12)

    def test_menu_j_returns_none(self):
        a = mp_app.App()
        pump = S.Pump([('press', 'J')])
        a.btn = S.FakeButtons(pump)
        self.assertIsNone(a.menu('T', ['a', 'b']))


if __name__ == '__main__':
    unittest.main()
