"""Tests for micropython/chess.py (pure-Python engine) on CPython."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'micropython'))
import chess  # noqa: E402


class MpChessTests(unittest.TestCase):
    def test_perft_suites(self):
        suites = [
            ('startpos', chess.STARTPOS, [20, 400, 8902, 197281]),
            ('kiwipete', 'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1',
             [48, 2039, 97862]),
            ('pos3', '8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', [14, 191, 2812, 43238]),
            ('pos4', 'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', [6, 264, 9467]),
            ('pos5', 'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8', [44, 1486, 62379]),
        ]
        for label, fen, expected in suites:
            st = chess.parse_fen(fen)
            for depth, want in enumerate(expected, start=1):
                with self.subTest(pos=label, d=depth):
                    self.assertEqual(chess.perft(st, depth), want)

    def test_fen_roundtrip_and_startpos(self):
        self.assertEqual(chess.parse_fen('startpos'), chess.parse_fen(chess.STARTPOS))
        for fen in (chess.STARTPOS,
                    '4k3/8/8/8/8/8/8/4K3 w - - 0 1',
                    'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',
                    'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1'):
            self.assertEqual(chess.to_fen(chess.parse_fen(fen)), fen)

    def test_game_uci_san(self):
        g = chess.ChessGame('startpos')
        self.assertEqual(len(g.legal()), 20)
        self.assertTrue(g.push_uci('e2e4'))
        self.assertEqual(g.fen(), 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1')
        self.assertTrue(g.push_san('e5'))
        self.assertTrue(g.push_uci('g1f3'))
        self.assertEqual(g.moves, ['e2e4', 'e7e5', 'g1f3'])
        self.assertEqual(chess.san_of(g.st, chess.parse_uci(g.st, 'b8c6')), 'Nc6')
        # idempotent set_moves from lichess stream
        g.set_moves(['e2e4', 'e7e5', 'g1f3', 'b8c6'])
        self.assertEqual(g.moves, ['e2e4', 'e7e5', 'g1f3', 'b8c6'])
        g.set_moves(['e2e4', 'e7e5', 'g1f3'])  # shorter -> rebuild
        self.assertEqual(g.moves, ['e2e4', 'e7e5', 'g1f3'])

    def test_outcomes(self):
        mate = chess.parse_fen('rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3')
        self.assertEqual(chess.outcome(mate), ('mate', 'b'))
        stale = chess.parse_fen('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1')
        self.assertEqual(chess.outcome(stale), ('stalemate', None))
        self.assertIsNone(chess.outcome(chess.parse_fen(chess.STARTPOS)))

    def test_promotion_and_castling(self):
        g = chess.ChessGame('8/P7/8/8/8/8/k6K/8 w - - 0 1')
        self.assertTrue(g.push_uci('a7a8q'))
        self.assertEqual(g.board[chess.name_sq('a8')], 'Q')
        g2 = chess.ChessGame('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1')
        self.assertTrue(g2.push_uci('e1g1'))
        self.assertEqual(g2.board[chess.name_sq('g1')], 'K')
        self.assertEqual(g2.board[chess.name_sq('f1')], 'R')

    def test_pgn_moves_compact_numbering(self):
        # Zugnummern ohne Leerzeichen ("1.e4", "1...e5") muessen gestrippt werden
        self.assertEqual(chess.pgn_moves('1.e4 c5 2.Nf3 d6'), ['e4', 'c5', 'Nf3', 'd6'])
        self.assertEqual(chess.pgn_moves('1...e5 2.Nf3 Nc6 1-0'), ['e5', 'Nf3', 'Nc6'])

    def test_pgn_moves_semicolon_comment(self):
        pgn = '1. e4 e5 ; Kommentar (mit Klammern) bis Zeilenende\n2. Nf3 2...Nc6 1-0'
        self.assertEqual(chess.pgn_moves(pgn), ['e4', 'e5', 'Nf3', 'Nc6'])

    def test_pgn_moves_keeps_existing_features(self):
        pgn = ('[Event "Casual"]\n\n1. e4 {king pawn} e5 (1... c5 2. Nf3) '
               '2. Nf3 $1 Nc6 1/2-1/2')
        self.assertEqual(chess.pgn_moves(pgn), ['e4', 'e5', 'Nf3', 'Nc6'])

    def test_pgn_games_headerless(self):
        # PGN ohne '[Event ']-Header: gesamter Text ist eine Partie
        games = chess.pgn_games('1. e4 e5 2. Nf3 Nc6 1-0')
        self.assertEqual(len(games), 1)
        headers, moves = games[0]
        self.assertEqual(headers, {})
        self.assertEqual(moves, ['e4', 'e5', 'Nf3', 'Nc6'])
        # mit Headern weiter wie bisher
        games2 = chess.pgn_games('[Event "A"]\n\n1. e4 c5\n\n[Event "B"]\n\n1. d4 d5')
        self.assertEqual(len(games2), 2)
        self.assertEqual(games2[0][0].get('Event'), 'A')
        self.assertEqual(games2[0][1], ['e4', 'c5'])
        self.assertEqual(games2[1][0].get('Event'), 'B')
        self.assertEqual(games2[1][1], ['d4', 'd5'])

    def test_san_to_move_annotation_suffix(self):
        st = chess.parse_fen(chess.STARTPOS)
        mv = chess.san_to_move(st, 'Nf3!?')
        self.assertIsNotNone(mv)
        self.assertEqual(mv, (chess.name_sq('g1'), chess.name_sq('f3'), '', 0))
        self.assertEqual(chess.san_of(st, mv), 'Nf3')
        self.assertIsNotNone(chess.san_to_move(st, 'Nf3?'))
        self.assertIsNotNone(chess.san_to_move(st, 'e4!'))

    def test_outcome_insufficient_material(self):
        insuff = [
            '8/8/8/8/8/8/8/K6k w - - 0 1',    # KVKV
            '8/8/8/8/8/8/8/KB5k w - - 0 1',   # KBvK
            '8/8/8/8/8/8/8/KN5k w - - 0 1',   # KNvK
            '8/8/8/8/8/8/8/KB4kb w - - 0 1',  # KBvKb
            '8/8/8/8/8/8/8/KB4kn w - - 0 1',  # KBvKN
        ]
        for fen in insuff:
            with self.subTest(fen=fen):
                self.assertEqual(chess.outcome(chess.parse_fen(fen)), ('insufficient', None))
        # KNNvK: Matt moeglich -> KEIN insufficient
        self.assertIsNone(chess.outcome(chess.parse_fen('8/8/8/8/8/8/8/KNN4k w - - 0 1')))
        # zwei Leichtfiguren auf einer Seite -> auch nicht insufficient
        self.assertIsNone(chess.outcome(chess.parse_fen('8/8/8/8/8/8/8/KNN3kn w - - 0 1')))
        # Turm/Dame/Bauer vorhanden -> nicht insufficient
        self.assertIsNone(chess.outcome(chess.parse_fen('8/8/8/8/8/8/8/KR5k w - - 0 1')))
        self.assertIsNone(chess.outcome(chess.parse_fen('8/8/8/8/8/8/8/KP5k w - - 0 1')))


if __name__ == '__main__':
    unittest.main()
