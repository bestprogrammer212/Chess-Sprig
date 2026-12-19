"""App-level tests: payload/source sync, Lichess event handling, input, local play."""
import base64
import os
import unittest
import zlib

import payload_loader

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


class PayloadSyncTests(unittest.TestCase):
    def test_payload_unpacks_to_main_src(self):
        with open(os.path.join(ROOT, 'payload.a85')) as f:
            lines = [l.strip() for l in f if l.strip()]
        unpacked = b'\n'.join(zlib.decompress(base64.a85decode(l)) for l in lines)
        with open(os.path.join(ROOT, 'main_src.py'), 'rb') as f:
            # autocrlf checkouts store CRLF on disk; the git blob (and the
            # payload packed from it) is LF — normalize before comparing
            src = f.read().replace(b'\r\n', b'\n')
        self.assertEqual(unpacked, src)

    def test_every_chunk_compiles(self):
        with open(os.path.join(ROOT, 'payload.a85')) as f:
            lines = [l.strip() for l in f if l.strip()]
        for i, line in enumerate(lines):
            src = zlib.decompress(base64.a85decode(line))
            compile(src, '<chunk%d>' % i, 'exec')  # raises on failure


class FakeInput:
    def __init__(self, script):
        self.script = list(script)
        self.frame = set()
        self.pins = {}

    def update(self):
        self.frame = self.script.pop(0) if self.script else set()

    def down(self, n):
        return n in self.frame

    def rep(self, n, delay=.4, rate=.09):
        return n in self.frame

    def held(self, n):
        return n in self.frame

    def hold_time(self, n):
        return 0.0

    def clear_edges(self):
        pass


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import mock_hardware
        cls.m = payload_loader.load_payload()
        cls.m['BMP'] = mock_hardware.displayio.Bitmap(160, 128, 16)
        cls.m['GRP'] = mock_hardware.displayio.Group()
        cls.m['DISP'] = mock_hardware.adafruit_st7735r.ST7735R()

    def test_init_display_keeps_scratch_when_bitmap_fits(self):
        # the 8KB body buffer is small enough to live next to the 10KB bitmap
        import mock_hardware
        m = self.m
        m['board'].DISPLAY = mock_hardware.adafruit_st7735r.ST7735R()
        m['SCRATCH'] = bytearray(8192)
        m['BMP'] = None
        m['GRP'] = None
        try:
            m['init_display']()
        finally:
            m['board'].DISPLAY = None
        self.assertIsInstance(m['SCRATCH'], bytearray)

    def test_init_display_drops_scratch_if_bitmap_fails(self):
        # round-2 regression: the bitmap allocation must be able to evict the
        # body buffer, which is then rebuilt while the heap is still compact
        import mock_hardware
        m = self.m
        m['board'].DISPLAY = mock_hardware.adafruit_st7735r.ST7735R()
        m['SCRATCH'] = bytearray(8192)
        m['BMP'] = None
        m['GRP'] = None
        real = mock_hardware.displayio.Bitmap
        seen = {'n': 0}
        def flaky(w, h, n):
            seen['n'] += 1
            if seen['n'] == 1:
                raise MemoryError('oom')
            return real(w, h, n)
        mock_hardware.displayio.Bitmap = flaky
        try:
            m['init_display']()
        finally:
            mock_hardware.displayio.Bitmap = real
            m['board'].DISPLAY = None
        self.assertEqual(seen['n'], 2)   # retried once
        self.assertIsInstance(m['SCRATCH'], bytearray)

    def test_lichess_game_full_event(self):
        m = self.m
        # avoid opening a real socket for the game stream
        m['Stream'] = lambda path, accept=None: type('S', (), {
            'poll': lambda self: [], 'close': lambda self: None})()
        lg = m['LiveGame']('game123')
        lg.handle({
            'type': 'gameFull', 'id': 'game123', 'rated': True, 'speed': 'rapid',
            'initialFen': m['STARTPOS'],
            'white': {'id': 'alice', 'name': 'Alice', 'rating': 1500},
            'black': {'id': 'bob', 'name': 'Bob', 'rating': 1600},
            'state': {'type': 'gameState', 'moves': 'e2e4 e7e5', 'wtime': 600000,
                      'btime': 600000, 'winc': 0, 'binc': 0, 'status': 'started'},
        })
        self.assertEqual(lg.names, {'w': 'Alice', 'b': 'Bob'})
        self.assertEqual(lg.game.fen(),
                         'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2')
        lg.handle({'type': 'gameState', 'moves': 'e2e4 e7e5 g1f3', 'wtime': 590000,
                   'btime': 600000, 'winc': 0, 'binc': 0, 'status': 'started'})
        self.assertTrue(lg.game.fen().endswith('5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2'))
        lg.handle({'type': 'chatLine', 'room': 'player', 'username': 'alice', 'text': 'hi'})
        self.assertEqual(lg.panel_msg, 'al:hi')
        lg.handle({'type': 'gameState', 'moves': 'e2e4 e7e5 g1f3', 'wtime': 1,
                   'btime': 2, 'winc': 0, 'binc': 0, 'status': 'resign', 'winner': 'white'})
        self.assertEqual(lg.status, 'resign')
        self.assertTrue(lg.result_shown)

    def test_lichess_game_full_startpos(self):
        # lichess sends initialFen:'startpos' for standard games; the board view
        # must not crash on it (regression: ValueError in in_check)
        m = self.m
        m['Stream'] = lambda path, accept=None: type('S', (), {
            'poll': lambda self: [], 'close': lambda self: None})()
        lg = m['LiveGame']('game123')
        lg.handle({
            'type': 'gameFull', 'id': 'game123', 'initialFen': 'startpos',
            'white': {'id': 'alice', 'name': 'Alice', 'rating': 1500},
            'black': {'id': 'bob', 'name': 'Bob', 'rating': 1600},
            'state': {'type': 'gameState', 'moves': 'e2e4 e7e5', 'wtime': 600000,
                      'btime': 600000, 'winc': 0, 'binc': 0, 'status': 'started'},
        })
        self.assertEqual(lg.game.fen(),
                         'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2')
        bv = m['BoardView'](lg.game, 'w')
        bv.sync_from_game()
        bv.mark_all()
        bv.redraw()
        bv.select(m['name_sq']('g1'))
        self.assertTrue(bv.dots)

    def test_gts_root_is_real_root(self):
        # Regression: GTS_ROOT_R4 war einmal versehentlich das WE1-Zwischenzertifikat
        # (subject != issuer) -> TLS Verify "unable to get local issuer" auf dem Geraet
        import ssl, tempfile, os
        m = self.m
        pem = m['GTS_ROOT_R4'] + '\n'
        with tempfile.NamedTemporaryFile('w', suffix='.pem', delete=False) as f:
            f.write(pem)
            path = f.name
        try:
            d = ssl._ssl._test_decode_cert(path)
        finally:
            os.unlink(path)
        self.assertEqual(d['subject'], d['issuer'])          # self-signed root
        self.assertIn('GTS Root R4', str(d['subject']))

    def test_api_endpoints_current(self):
        # /api/account/me gibt bei lichess 404 - korrekt ist /api/account
        m = self.m
        self.assertEqual(m['_Ac'], '/api/account')
        # explorer.lichess.ovh hat ein Let's-Encrypt-Zert -> ISRG Root X1 muss geladen werden
        self.assertIn('ISRG_ROOT_X1', m)
        self.assertIn('BEGIN CERTIFICATE', m['ISRG_ROOT_X1'])
        self.assertIn('END CERTIFICATE', m['ISRG_ROOT_X1'])

    def test_input_edges(self):
        inp = self.m['Input']()
        self.assertEqual(sorted(inp.pins), ['A', 'D', 'I', 'J', 'K', 'L', 'S', 'W'])
        pin = inp.pins['W']
        pin.value = False
        inp.update()
        self.assertTrue(inp.down('W'))
        inp.clear_edges()
        inp.update()
        self.assertFalse(inp.down('W'))
        self.assertTrue(inp.held('W'))
        pin.value = True
        inp.update()
        self.assertFalse(inp.held('W'))

    def test_board_view_draw(self):
        m = self.m
        g = m['ChessGame']()
        bv = m['BoardView'](g, 'w')
        bv.mark_all()
        bv.redraw()
        bv.select(m['name_sq']('e2'))
        self.assertTrue(bv.dots)
        bv.deselect()
        self.assertEqual(bv.dots, {})

    def test_local_game_promotion_prompts_once(self):
        """A promotion must open the promo dialog exactly once (regression test)."""
        m = self.m
        name_sq = m['name_sq']

        def moves_to(script, cur, target, orient):
            cf, cr = cur & 7, cur >> 3
            tf, tr = target & 7, target >> 3
            df, dr = tf - cf, tr - cr
            sdf, sdr = (df, dr) if orient == 'w' else (-df, -dr)
            if sdf > 0:
                script.append({'D'})
            elif sdf < 0:
                script.append({'A'})
            for _ in range(abs(sdf) - 1):
                script.append({'D'} if sdf > 0 else {'A'})
            if sdr > 0:
                script.append({'S'})
            elif sdr < 0:
                script.append({'W'})
            for _ in range(abs(sdr) - 1):
                script.append({'S'} if sdr > 0 else {'W'})
            return target

        moves = [('w', 'e2', 'e4'), ('b', 'd7', 'd5'), ('w', 'e4', 'd5'),
                 ('b', 'c7', 'c6'), ('w', 'd5', 'c6'), ('b', 'g8', 'f6'),
                 ('w', 'c6', 'b7'), ('b', 'a7', 'a6'), ('w', 'b7', 'a8')]
        script = []
        cur = m['sq'](4, 4)
        orient = 'w'
        for _color, frm, to in moves:
            cur = moves_to(script, cur, name_sq(frm), orient)
            script.append({'I'})
            cur = moves_to(script, cur, name_sq(to), orient)
            script.append({'I'})
            orient = 'b' if orient == 'w' else 'w'
            cur = name_sq(to)
        script.append({'K'})  # open the local menu
        script.append(set())

        m['INP'] = FakeInput(script)
        m['SND'] = m['SilentSound']()
        menu_calls = {'n': 0}

        def menu_select(title, items, footer=''):
            menu_calls['n'] += 1
            if title == 'Time control':
                return 0  # 1 min
            if title == 'Local 2P':
                return 3  # Quit
            return None

        promo_calls = {'n': 0}

        def promo_dialog(color):
            promo_calls['n'] += 1
            return 'q'

        m['menu_select'] = menu_select
        m['promo_dialog'] = promo_dialog
        m['status_screen'] = lambda *a, **k: None
        m['info_screen'] = lambda *a, **k: None
        m['local_play_screen']()
        self.assertEqual(promo_calls['n'], 1)


if __name__ == '__main__':
    unittest.main()
