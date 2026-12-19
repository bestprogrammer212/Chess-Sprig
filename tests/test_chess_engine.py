"""Chess engine tests: perft suites, FEN round-trips, SAN/UCI, PGN, outcomes."""
import unittest

import payload_loader


class ChessEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = payload_loader.load_payload()

    def test_payload_loads(self):
        self.assertTrue(self.m['CIRCUITPY'])
        for name in ('main', 'perft', 'parse_fen', 'to_fen', 'san_of',
                     'parse_uci', 'uci_of', 'pgn_moves', 'Reader', 'Ndjson'):
            self.assertIn(name, self.m)

    def test_perft_standard_suites(self):
        suites = [
            ('startpos', self.m['STARTPOS'],
             [20, 400, 8902, 197281]),
            ('kiwipete', 'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1',
             [48, 2039, 97862]),
            ('position 3', '8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1',
             [14, 191, 2812, 43238]),
            ('position 4', 'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1',
             [6, 264, 9467]),
            ('position 5', 'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8',
             [44, 1486, 62379]),
        ]
        for label, fen, expected in suites:
            st = self.m['parse_fen'](fen)
            for depth, want in enumerate(expected, start=1):
                with self.subTest(position=label, depth=depth):
                    self.assertEqual(self.m['perft'](st, depth), want)

    def test_parse_fen_startpos(self):
        # lichess sends initialFen:'startpos' for standard games (gameFull, /api/games/user)
        m = self.m
        self.assertEqual(m['parse_fen']('startpos'), m['parse_fen'](m['STARTPOS']))
        self.assertEqual(m['to_fen'](m['parse_fen']('startpos')), m['STARTPOS'])
        g = m['ChessGame']('startpos')
        self.assertEqual(len(g.legal()), 20)
        self.assertTrue(g.push_uci('e2e4'))
        self.assertEqual(g.fen(), 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1')
        g.rebuild(['e2e4', 'e7e5'])
        self.assertEqual(g.fen(), 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2')

    def test_fen_roundtrip(self):
        fens = [
            self.m['STARTPOS'],
            '4k3/8/8/8/8/8/8/4K3 w - - 0 1',
            'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',
            'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1',
            '8/8/8/8/8/8/8/8 w - - 0 1',
        ]
        for fen in fens:
            with self.subTest(fen=fen):
                self.assertEqual(self.m['to_fen'](self.m['parse_fen'](fen)), fen)

    def test_uci_and_san(self):
        st = self.m['parse_fen'](self.m['STARTPOS'])
        self.assertEqual(self.m['uci_of']((52, 36, '', 0)), 'e2e4')
        self.assertEqual(self.m['parse_uci'](st, 'e2e4'), (52, 36, '', 1))
        self.assertEqual(self.m['san_of'](st, (52, 36, '', 1)), 'e4')
        self.assertEqual(self.m['san_to_move'](st, 'e4'), (52, 36, '', 1))
        # castling SAN (e1 -> g1 / c1)
        st = self.m['parse_fen']('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1')
        self.assertEqual(self.m['san_of'](st, (60, 62, '', 3)), 'O-O')
        self.assertEqual(self.m['san_of'](st, (60, 58, '', 3)), 'O-O-O')
        self.assertEqual(self.m['parse_uci'](st, 'e1g1'), (60, 62, '', 3))
        # promotion defaults to queen when the piece is omitted
        st = self.m['parse_fen']('4k3/P7/8/8/8/8/8/4K3 w - - 0 1')
        self.assertEqual(self.m['parse_uci'](st, 'a7a8'), (8, 0, 'q', 0))
        self.assertEqual(self.m['parse_uci'](st, 'a7a8n'), (8, 0, 'n', 0))

    def test_chess_game_push_san_and_rebuild(self):
        g = self.m['ChessGame']()
        for san in ('e4', 'e5', 'Nf3', 'Nc6', 'Bb5', 'a6', 'Ba4', 'Nf6', 'O-O'):
            self.assertTrue(g.push_san(san), san)
        self.assertEqual(g.fen(), 'r1bqkb1r/1ppp1ppp/p1n2n2/4p3/B3P3/5N2/PPPP1PPP/RNBQ1RK1 b kq - 3 5')
        g2 = self.m['ChessGame']()
        g2.set_moves(g.moves)
        self.assertEqual(g2.fen(), g.fen())
        g2.rebuild(g.moves[:2])
        self.assertEqual(g2.moves, ['e2e4', 'e7e5'])

    def test_pgn_moves(self):
        pgn = '1. e4 {good} e5 2. Nf3 (2. Nc3 Nc6) Nc6 3. Bb5 a6'
        self.assertEqual(self.m['pgn_moves'](pgn), ['e4', 'e5', 'Nf3', 'Nc6', 'Bb5', 'a6'])
        self.assertEqual(self.m['pgn_moves']('1. f3 e5 2. g4 Qh4#'), ['f3', 'e5', 'g4', 'Qh4#'])
        self.assertEqual(self.m['pgn_moves']('1. e4 e5 1-0'), ['e4', 'e5'])

    def test_outcome_and_game_end(self):
        m = self.m
        st = m['parse_fen']('rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3')
        self.assertEqual(m['outcome'](st), ('mate', 'b'))
        g = m['ChessGame']('8/8/8/8/8/8/8/K6k w - - 0 1')
        self.assertEqual(m['game_end'](g), ('Draw', 'bare kings'))
        g = m['ChessGame']('8/8/8/8/8/8/8/KB5k w - - 0 1')
        self.assertEqual(m['game_end'](g), ('Draw', 'insufficient'))


if __name__ == '__main__':
    unittest.main()
