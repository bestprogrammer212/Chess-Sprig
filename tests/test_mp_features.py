#!/usr/bin/env python3
"""Tests for the ported features: openings explorer, cloud eval, player search,
lobby/challenges, ongoing games, daily/next puzzles, text entry, query encoding.
Run: python3 -m unittest tests.test_mp_features
"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import sim_game as S  # noqa: F401  (installs machine/network stubs)

import app as mp_app


class ScriptBtn:
    """Returns scripted button sets from pressed()."""

    def __init__(self, script, default=None):
        self.script = list(script)
        self.default = default

    def pressed(self):
        if self.script:
            return set(self.script.pop(0))
        if self.default is not None:
            return set(self.default)
        return set()

    def held(self, n):
        return False

    def repeat(self, n, rate=0.11):
        return False

    def clear(self):
        pass


class QueryEncodeTests(unittest.TestCase):
    def test_qe(self):
        self.assertEqual(mp_app.qe('a b/c?d=e&f,g'), 'a%20b%2Fc%3Fd%3De%26f%2Cg')
        self.assertEqual(mp_app.qe('e2e4'), 'e2e4')
        self.assertEqual(mp_app.qe('a-b._~'), 'a-b._~')


class PerfLinesTests(unittest.TestCase):
    def test_profile_lines(self):
        u = {'username': 'alice', 'title': 'WGM',
             'perfs': {'bullet': {'rating': 2100}, 'blitz': {'rating': 2050}, 'rapid': {}},
             'count': {'win': 10, 'draw': 2, 'loss': 3},
             'playTime': {'total': 7200}}
        lines = mp_app._perf_lines(u)
        self.assertEqual(lines[0], 'WGM alice')
        self.assertIn('bullet 2100', lines)
        self.assertIn('blitz 2050', lines)
        self.assertIn('W10 D2 L3', lines)
        self.assertIn('time 2h', lines)
        self.assertFalse(any(l.startswith('rapid') for l in lines))


class TextEntryTests(unittest.TestCase):
    def test_type_backspace_and_ok(self):
        a = mp_app.App()
        # charset 'abc': I=type a, D=right, I=type b, D, I=type c, J=delete, K=ok
        a.btn = ScriptBtn([{'I'}, {'D'}, {'I'}, {'D'}, {'I'}, {'J'}, {'K'}])
        self.assertEqual(a.text_entry('T', charset='abc', maxlen=5), 'ab')

    def test_cancel(self):
        a = mp_app.App()
        a.btn = ScriptBtn([{'L'}])
        self.assertIsNone(a.text_entry('T', charset='abc'))


class _FeatureBase(unittest.TestCase):
    def setUp(self):
        self.a = mp_app.App()
        self.infos = []
        self.statuses = []
        self.a.info = lambda title, lines, footer='': self.infos.append((title, list(lines)))
        self.a.status = self._status
        self.presses = []
        self.old_api = mp_app.net.api_json
        self.old_req = mp_app.net.request
        self.calls = []

    def tearDown(self):
        mp_app.net.api_json = self.old_api
        mp_app.net.request = self.old_req

    def _status(self, title, lines, wait=2.0, footer=''):
        self.statuses.append((title, list(lines)))
        if title == 'CHALLENGE!' and self.presses:
            return self.presses.pop(0)
        return set() if wait == 0 else None

    def _mock(self, handler):
        def fake(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            self.calls.append((method, path, body, host))
            return handler(method, path, body, host)
        mp_app.net.api_json = fake


class EvalTests(_FeatureBase):
    def test_cloud_eval_lines(self):
        self._mock(lambda m, p, b, h: (200, {'pvs': [{'cp': 35, 'moves': 'e2e4 e7e5'},
                                                      {'mate': -3, 'moves': 'd2d4'}]}))
        self.a.eval_screen('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')
        self.assertEqual(self.infos[0][0], 'CLOUD EVAL')
        self.assertEqual(self.infos[0][1], ['+0.35 e4', 'mate -3 d4'])
        self.assertIn('multiPv=3', self.calls[0][1])
        self.assertIn('fen=', self.calls[0][1])

    def test_cloud_eval_not_cached(self):
        self._mock(lambda m, p, b, h: (404, {'error': 'not found'}))
        self.a.eval_screen('8/8/8/8/8/8/8/K6k w - - 0 1')
        self.assertEqual(self.statuses[0][0], 'EVAL')
        self.assertEqual(self.statuses[0][1], ['not cached', 'J: menu'])


class ExplorerTests(_FeatureBase):
    def test_explorer_lines_and_host(self):
        def handler(m, p, b, h):
            if p.startswith('/masters'):
                return 200, {'opening': {'eco': 'C20', 'name': "King's Pawn Game"},
                             'white': 100, 'draws': 50, 'black': 50,
                             'moves': [{'san': 'Nf3', 'white': 40, 'draws': 20, 'black': 10},
                                       {'san': 'Bc4', 'white': 10, 'draws': 10, 'black': 20}]}
            return 200, {'opening': {'name': 'Open Game'},
                         'moves': [{'san': 'Nf3', 'white': 30, 'draws': 20, 'black': 10}]}
        self._mock(handler)
        self.a.explorer_screen(['e2e4', 'e7e5'])
        title, lines = self.infos[0]
        self.assertEqual(title, 'OPENING')
        self.assertEqual(lines[0], 'moves: e2e4 e7e5')
        self.assertIn("C20 King's Pawn Game", lines)
        self.assertIn('masters 200', lines)
        self.assertIn('W100 D50 B50', lines)
        self.assertIn('Nf3 57% n70', lines)
        self.assertIn('L:Open Game', lines)
        self.assertIn('~Nf3 50% n60', lines)
        self.assertTrue(all(c[3] == 'explorer.lichess.org' for c in self.calls))
        self.assertIn('/masters?moves=8&topGames=0&play=e2e4%2Ce7e5', self.calls[0][1])
        self.assertIn('/lichess?moves=6&topGames=0&recentGames=0&play=e2e4%2Ce7e5', self.calls[1][1])

    def test_openings_input(self):
        got = []
        self.a.text_entry = lambda title, **kw: 'e2e4 e7e5'
        self.a.explorer_screen = lambda moves: got.append(list(moves))
        self.a.openings()
        self.assertEqual(got, [['e2e4', 'e7e5']])

    def test_openings_rejects_illegal_move(self):
        self.a.text_entry = lambda title, **kw: 'e2e5'
        self.a.openings()
        self.assertEqual(self.statuses[0][0], 'OPENINGS')
        self.assertEqual(self.statuses[0][1], ['illegal move', 'J: menu'])

    def test_local_game_k_menu_opens_eval(self):
        evals = []
        self.a.menu = lambda title, items, **kw: 0
        self.a.eval_screen = lambda fen: evals.append(fen)
        self.a.btn = ScriptBtn([{'K'}, {'J'}])
        self.a.local_game()
        self.assertEqual(len(evals), 1)
        self.assertIn('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR', evals[0])

    def test_replay_k_menu_opens_explorer(self):
        explored = []
        self.a.menu = lambda title, items, **kw: 1
        self.a.explorer_screen = lambda moves: explored.append(list(moves))
        self.a.btn = ScriptBtn([{'K'}, {'J'}])
        self.a.replay(({'White': 'W', 'Black': 'B', 'Result': '1-0'}, ['e4', 'e5']))
        self.assertEqual(explored, [[]])


class SearchTests(_FeatureBase):
    def test_search_flow(self):
        self.a.text_entry = lambda title, **kw: 'magnus'

        def handler(m, p, b, h):
            if p.startswith('/api/player/autocomplete'):
                return 200, ['DrNykterstein', 'magnuscarlsen']
            if p.startswith('/api/user/magnuscarlsen'):
                return 200, {'username': 'magnuscarlsen', 'perfs': {'blitz': {'rating': 2900}},
                             'count': {'win': 1, 'draw': 2, 'loss': 3}}
            return 404, None
        self._mock(handler)
        self.a.menu = lambda title, items, **kw: 1
        self.a.search()
        self.assertEqual(self.infos[0][0], 'MAGNUSCARLSEN')
        self.assertIn('blitz 2900', self.infos[0][1])
        self.assertIn('W1 D2 L3', self.infos[0][1])

    def test_search_no_results(self):
        self.a.text_entry = lambda title, **kw: 'zzz'
        self._mock(lambda m, p, b, h: (200, []))
        self.a.search()
        self.assertEqual(self.statuses[0][0], 'SEARCH')
        self.assertEqual(self.statuses[0][1], ['no results', 'J: menu'])


class PuzzleTests(_FeatureBase):
    FEN = '5rk1/6p1/4b2p/1p1p4/p2P1R2/2P1p1P1/P1B1RrK1/8 w - - 1 1'

    def test_load_daily_puzzle_with_fen(self):
        def fake(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            self.calls.append((method, path))
            return 200, {'game': {'pgn': 'e4 e6'}, 'puzzle': {'id': 'hXNHy', 'rating': 1728,
                                                             'fen': self.FEN, 'solution': ['e2f2', 'e3f2']}}
        mp_app.net.api_json = fake
        p, game, st = self.a._load_puzzle('daily')
        self.assertEqual(self.calls[0], ('GET', '/api/puzzle/daily'))
        self.assertEqual(p['id'], 'hXNHy')
        self.assertEqual(game.fen(), self.FEN)
        self.assertEqual(st, 200)

    def test_load_next_puzzle_from_pgn(self):
        def fake(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            self.calls.append((method, path))
            return 200, {'game': {'pgn': '1. e4 e5 2. Nf3 Nc6'},
                         'puzzle': {'id': 'abcde', 'solution': ['f1c4']}}
        mp_app.net.api_json = fake
        p, game, st = self.a._load_puzzle('next')
        self.assertEqual(self.calls[0], ('GET', '/api/puzzle/next'))
        self.assertEqual(game.moves, ['e2e4', 'e7e5', 'g1f3', 'b8c6'])
        self.assertEqual(game.active, 'w')

    def test_load_puzzle_failure(self):
        mp_app.net.api_json = lambda *a, **k: (500, None)
        p, game, st = self.a._load_puzzle('daily')
        self.assertIsNone(p)
        self.assertIsNone(game)
        self.assertEqual(st, 500)

    def test_puzzle_menu_routes_daily_and_next(self):
        calls = []
        self.a.puzzle = lambda mode='next': calls.append(mode)
        self.a.menu = lambda title, items, **kw: 0
        self.a.puzzle_menu()
        self.a.menu = lambda title, items, **kw: 1
        self.a.puzzle_menu()
        self.a.menu = lambda title, items, **kw: 2
        self.a.puzzle_menu()
        self.assertEqual(calls, ['daily', 'next'])

    def test_solve_next_puzzle_autoplays_solution(self):
        import chess
        p = {'id': 'hXNHy', 'rating': 1728, 'solution': ['e2f2', 'e3f2']}
        game = chess.ChessGame(self.FEN)
        self.a._load_puzzle = lambda mode: (p, game, 200)
        self.a._board_input = lambda g, c, s, pr, f: (c, None, None, 'e2f2', False, False)
        self.a.btn = ScriptBtn([{'J'}])
        self.a.puzzle('next')
        self.assertEqual(game.moves, ['e2f2', 'e3f2'])
        self.assertIn(('SOLVED', ['rating 1728', 'I: next  J: menu']), self.statuses)


class OnlineFlowTests(_FeatureBase):
    def setUp(self):
        super().setUp()
        self.old_token = mp_app.TOKEN
        mp_app.TOKEN = 'lip_TEST'
        self.old_open = mp_app.net.open_stream
        self.old_line = mp_app.net.stream_line
        self.old_close = mp_app.net.close_stream
        self.old_req = mp_app.net.request
        self.reqs = []

        def fake_req(method, path, body=None, token=None, accept='application/json',
                     ctype='application/x-www-form-urlencoded', timeout=25, host=mp_app.net.HOST):
            self.reqs.append((method, path))
            return 200, b''
        mp_app.net.request = fake_req

    def tearDown(self):
        mp_app.TOKEN = self.old_token
        mp_app.net.open_stream = self.old_open
        mp_app.net.stream_line = self.old_line
        mp_app.net.close_stream = self.old_close
        mp_app.net.request = self.old_req
        super().tearDown()

    def test_challenge_flow_success(self):
        self.a.text_entry = lambda title, **kw: 'bob'
        polls = [{'nowPlaying': []}, {'nowPlaying': [{'gameId': 'cid1'}]}]

        def fake(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            self.calls.append((method, path, body))
            if path == '/api/challenge/bob':
                return 200, {'id': 'cid1', 'status': 'created'}
            if path == '/api/account/playing':
                return 200, polls.pop(0) if len(polls) > 1 else polls[0]
            return 404, None
        mp_app.net.api_json = fake
        self.a.btn = ScriptBtn([], default=set())
        gid = self.a.challenge_flow()
        self.assertEqual(gid, 'cid1')
        self.assertEqual(self.calls[0][0], 'POST')
        self.assertEqual(self.calls[0][1], '/api/challenge/bob')
        self.assertIn('clock.limit=600', self.calls[0][2])

    def test_challenge_flow_cancel(self):
        self.a.text_entry = lambda title, **kw: 'bob'

        def fake(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            if path == '/api/challenge/bob':
                return 200, {'id': 'cid1', 'status': 'created'}
            if path == '/api/account/playing':
                return 200, {'nowPlaying': []}
            return 200, {'ok': True}
        mp_app.net.api_json = fake
        self.a.btn = ScriptBtn([{'J'}], default=set())
        self.assertIsNone(self.a.challenge_flow())
        self.assertIn(('POST', '/api/challenge/cid1/cancel'), self.reqs)

    def test_challenge_failed(self):
        self.a.text_entry = lambda title, **kw: 'nobody'
        mp_app.net.api_json = lambda method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST: (404, {'error': 'user not found'})
        self.assertIsNone(self.a.challenge_flow())
        self.assertEqual(self.statuses[0][0], 'CHALLENGE')
        self.assertIn('HTTP 404', self.statuses[0][1])

    def _lobby_mocks(self, lines):
        opened = []
        closed = []

        def fake_open(path, token=None, host=mp_app.net.HOST, poll_timeout=0.1):
            opened.append(path)
            return ('ss', 'raw')

        def fake_line(ss):
            if lines:
                return lines.pop(0)
            return None

        def fake_close(ss, raw=None):
            closed.append((ss, raw))
        mp_app.net.open_stream = fake_open
        mp_app.net.stream_line = fake_line
        mp_app.net.close_stream = fake_close
        return opened, closed

    def test_lobby_accept_challenge(self):
        lines = [json.dumps({'type': 'challenge', 'challenge': {
            'id': 'cid9', 'challenger': {'name': 'bob'},
            'timeControl': {'type': 'clock', 'limit': 600, 'increment': 0}}}).encode()]
        opened, closed = self._lobby_mocks(lines)
        self.calls = []

        def fake_api(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            self.calls.append((method, path))
            return 200, {'ok': True}
        mp_app.net.api_json = fake_api
        self.presses = [{'I'}]
        self.a.btn = ScriptBtn([], default=set())
        res = self.a.lobby_flow()
        self.assertEqual(res, ('cid9', 10, 0))
        self.assertEqual(opened, ['/api/stream/event'])
        self.assertIn(('POST', '/api/challenge/cid9/accept'), self.calls)
        self.assertEqual(closed, [('ss', 'raw')])

    def test_lobby_decline_challenge(self):
        lines = [json.dumps({'type': 'challenge', 'challenge': {
            'id': 'cid9', 'challenger': {'name': 'bob'},
            'timeControl': {'type': 'clock', 'limit': 180, 'increment': 2}}}).encode()]
        opened, closed = self._lobby_mocks(lines)
        self.presses = [{'J'}]
        self.a.btn = ScriptBtn([{'J'}], default=set())
        self.assertIsNone(self.a.lobby_flow())
        self.assertIn(('POST', '/api/challenge/cid9/decline'), self.reqs)
        self.assertEqual(closed, [('ss', 'raw')])

    def test_lobby_back_exits_and_closes_stream(self):
        opened, closed = self._lobby_mocks([])
        self.a.btn = ScriptBtn([{'J'}], default=set())
        self.assertIsNone(self.a.lobby_flow())
        self.assertEqual(closed, [('ss', 'raw')])

    def test_lobby_stream_error(self):
        def fake_open(path, token=None, host=mp_app.net.HOST, poll_timeout=0.1):
            raise OSError('tls failed')
        mp_app.net.open_stream = fake_open
        self.assertIsNone(self.a.lobby_flow())
        self.assertEqual(self.statuses[0][0], 'LOBBY FAIL')

    def test_ongoing_flow(self):
        def fake(method, path, body=None, token=None, timeout=25, host=mp_app.net.HOST):
            return 200, {'nowPlaying': [{'gameId': 'g1', 'color': 'white', 'opponent': {'username': 'bob'}},
                                        {'gameId': 'g2', 'color': 'black', 'opponent': {'username': 'eve'}}]}
        mp_app.net.api_json = fake
        self.a.menu = lambda title, items, **kw: 1
        self.assertEqual(self.a.ongoing_flow(), 'g2')

    def test_ongoing_flow_none(self):
        mp_app.net.api_json = lambda *a, **k: (200, {'nowPlaying': []})
        self.assertIsNone(self.a.ongoing_flow())


if __name__ == '__main__':
    unittest.main()
