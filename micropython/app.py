# app.py - Chess-Sprig MicroPython UI: menu, seek, live game over the Lichess Board API.
import time
from tutil import monotonic
import gc
import json

import display
import buttons
import wifi_con
import net
import lichess
import chess

try:
    import config
    TOKEN = getattr(config, 'TOKEN', '')
    WIFI_SSID = getattr(config, 'WIFI_SSID', '')
    WIFI_PASSWORD = getattr(config, 'WIFI_PASSWORD', '')
except ImportError:
    TOKEN = WIFI_SSID = WIFI_PASSWORD = ''
if not TOKEN:
    try:
        TOKEN = open('/token.txt').read().strip()
    except Exception:
        pass

D = display  # shortcuts
SQ = 16          # board square px (8*16 = 128)
PANEL_X = 130    # side panel starts here

END_STATUS = {'mate': 'MATE', 'resign': 'RESIGN', 'draw': 'DRAW', 'stalemate': 'STALEMATE',
              'timeout': 'TIMEOUT', 'outoftime': 'TIMEOUT', 'aborted': 'ABORTED',
              'noStart': 'NO START', 'cheat': 'CHEAT', 'variantEnd': 'END'}

# NOTE: lichess board seeks only allow time*60 + 40*inc >= 480s (min 8+0) -> rapid/classical only
# time controls (minutes, increment seconds). < 8 min -> played vs the AI bot
# (board seeks only allow time*60 + 40*inc >= 480s); >= 8 min -> lobby seek vs humans.
TIMES = [('Bullet 1+0', 1, 0), ('Blitz 3+0', 3, 0), ('Blitz 3+2', 3, 2), ('Blitz 5+0', 5, 0),
         ('Rapid 10+0', 10, 0), ('Rapid 15+10', 15, 10), ('Classical 30+0', 30, 0)]


def fmt_clock(ms):
    ms = max(0, int(ms))
    return '%d:%02d' % (ms // 60000, (ms // 1000) % 60)


class App:
    def __init__(self):
        self.disp = display.Display()
        self.btn = buttons.Buttons()
        self.username = ''
        self.bot_level = 3

    # ---------- generic screens ----------
    def splash(self):
        d = self.disp
        d.fill(D.OUTLINE)
        d.text('CHESS-SPRIG', 22, 30, D.ACCENT, scale=2)
        d.text('MicroPython', 34, 52, D.TEXT, scale=1)
        d.text('heap %dK' % (gc.mem_free() // 1024), 40, 70, D.DIM)
        d.text('lichess.org', 46, 84, D.DIM)
        d.show()
        time.sleep(1.2)

    def status(self, title, lines, wait=2.0, footer=''):
        d = self.disp
        d.fill(D.PANEL)
        d.rect(2, 2, D.W - 4, D.H - 4, D.DIM)
        d.text(title[:13], max(4, (160 - len(title[:13]) * 12) // 2), 8, D.ACCENT, scale=2)
        y = 30
        for ln in lines[:9]:
            d.text(str(ln)[:24], 6, y, D.TEXT)
            y += 10
        if footer:
            d.text(footer[:26], 6, D.H - 10, D.DIM)
        d.show()
        if wait:
            t0 = monotonic()
            while monotonic() - t0 < wait:
                time.sleep(0.1)
        else:
            self.btn.clear()
            while not self.btn.pressed():
                time.sleep(0.05)

    def menu(self, title, items, footer='W/S choose  I ok'):
        sel = 0
        while True:
            d = self.disp
            d.fill(D.OUTLINE)
            d.text(title[:26], max(2, (160 - len(title[:26]) * 6) // 2), 4, D.ACCENT, scale=1)
            d.fill_rect(0, 16, D.W, 1, D.DIM)
            y = 22
            for i, it in enumerate(items):
                if i == sel:
                    d.fill_rect(0, y - 1, D.W, 9, D.ACCENT)
                    d.text('>' + str(it)[:24], 4, y, D.TEXT)
                else:
                    d.text(' ' + str(it)[:24], 4, y, D.DIM)
                y += 10
            d.text(footer[:26], 4, D.H - 9, D.DIM)
            d.show()
            pr = self.btn.pressed()
            if 'W' in pr or (self.btn.held('W') and self.btn.repeat('W')):
                sel = (sel - 1) % len(items)
            elif 'S' in pr or (self.btn.held('S') and self.btn.repeat('S')):
                sel = (sel + 1) % len(items)
            elif 'I' in pr:
                return sel
            elif 'J' in pr:
                return None
            time.sleep(0.03)

    # ---------- boot ----------
    def boot(self):
        self.splash()
        if not TOKEN:
            self.status('NO TOKEN', ['set TOKEN in', 'config.py or', '/token.txt'], wait=4)
        try:
            w = wifi_con.ensure(WIFI_SSID, WIFI_PASSWORD)
        except Exception as e:
            print('wifi error', e)
            w = None
        if w is None:
            self.status('NO WIFI', ['check config.py', 'WIFI_*'], wait=3)
        else:
            self.status('WIFI OK', [w.ifconfig()[0]], wait=1.0)
        try:
            st, user = lichess.account(TOKEN)
        except Exception as e:
            print('account error', e)
            st, user = None, None
        if st == 200 and user:
            self.username = str(user.get('username') or user.get('id') or '').lower()
            self.status('LOGIN OK', [self.username[:20], 'heap %dK' % (gc.mem_free() // 1024)], wait=1.5)
        else:
            self.status('LOGIN FAIL', ['HTTP %s' % st, 'check token', 'scope board:play'], wait=3)

    def _wifi_ok(self):
        try:
            import network
            return network.WLAN(network.STA_IF).isconnected()
        except Exception:
            return False

    def _ensure_wifi(self):
        if self._wifi_ok():
            return
        self.status('WIFI LOST', ['reconnecting...'], wait=0.5)
        try:
            wifi_con.ensure(WIFI_SSID, WIFI_PASSWORD)
        except Exception as e:
            print('wifi recover err', e)

    def menu_loop(self):
        while True:
            self._ensure_wifi()
            items = (['Local 2P']
                     + ['%s%s' % (t[0], ' vsBot' if t[1] < 8 else '') for t in TIMES]
                     + ['Bot Level L%d' % self.bot_level, 'Training', 'TV', 'My games', 'Profile', 'Reboot'])
            sel = self.menu('CHESS-SPRIG', items)
            if sel is None:
                continue
            if sel == 0:
                self.local_game()
                continue
            if 1 <= sel <= len(TIMES):
                _, tc, inc = TIMES[sel - 1]
                self.play(tc, inc, 'random', vs_bot=(tc < 8))
                continue
            base = 1 + len(TIMES)
            if sel == base:  # cycle bot level 1..8
                self.bot_level = self.bot_level % 8 + 1
                continue
            tag = ['puzzle', 'tv', 'games', 'profile', 'reboot'][sel - base - 1]
            if tag == 'reboot':
                import machine
                machine.reset()
            elif tag == 'puzzle':
                self.puzzle()
            elif tag == 'tv':
                self.tv()
            elif tag == 'games':
                self.my_games()
            elif tag == 'profile':
                self.profile()

    # ---------- game ----------
    def play(self, tc, inc, color, vs_bot=False):
        if vs_bot:
            self.status('VS BOT', ['Stockfish L%d' % self.bot_level, '%d+%d' % (tc, inc)], wait=0.8)
            body = 'level=%d&clock.limit=%d&clock.increment=%d&color=%s&rated=false' % (
                self.bot_level, tc * 60, inc, color)
            try:
                st, ch = net.api_json('POST', '/api/challenge/ai', body=body, token=TOKEN)
            except Exception as e:
                print('bot challenge err', e)
                st, ch = None, None
            gid = (ch or {}).get('id') or lichess.my_game(TOKEN)
            if st != 200 or not gid:
                self.status('BOT FAIL', ['HTTP %s' % st, str(ch)[:20]], wait=3)
                return
            self.game(gid)
            return
        self.status('SEEKING', ['%d+%d' % (tc, inc), color, 'waiting...'], wait=0.8)
        try:
            st, body = lichess.seek(TOKEN, color=color, time=tc, increment=inc)
        except Exception as e:
            print('seek error', e)
            st, body = None, None
        gid = None
        if st != 200:
            gid = lichess.my_game(TOKEN)  # maybe a game is already running
            if not gid:
                self.status('SEEK FAILED', ['HTTP %s' % st, str(body)[:22]], wait=3)
                return
        else:
            t0 = monotonic()
            while monotonic() - t0 < 240:
                gid = lichess.my_game(TOKEN)
                if gid:
                    break
                self.status('WAITING', ['%d+%d %s' % (tc, inc, color), 'opponent...', '%ds' % int(monotonic() - t0)], wait=1.0)
                if 'J' in self.btn.pressed():
                    return
            if not gid:
                self.status('NO MATCH', ['timeout 240s', 'J: menu'], wait=0)
                return
        self.game(gid)

    def game(self, gid):
        d = self.disp
        btn = self.btn
        ss = None
        raw = None
        game = None
        mycolor = None
        names = {'w': '?', 'b': '?'}
        wtime = btime = 0.0
        ts = 0.0
        status = 'created'
        winner = None
        cursor = (4, 6)   # file, screen-row (start on e2 for white)
        selected = None
        flip = False
        promo = None      # [idx, frm, to] while promotion dialog open
        dirty = True
        last_second = -1
        blink = True
        blink_t = 0.0
        while True:
            # (re)open stream
            if ss is None:
                try:
                    ss, raw = lichess.game_stream(TOKEN, gid)
                except Exception as e:
                    print('stream err', e)
                    self.status('STREAM ERR', [str(e)[:22]], wait=1.5)
                    time.sleep(1)
                    continue
            # read one event (short timeout -> we also poll buttons)
            try:
                line = net.stream_line(ss)
            except OSError as e:
                print('stream lost', e)
                try:
                    ss.close()
                    raw.close()
                except Exception:
                    pass
                ss = None
                raw = None
                gc.collect()
                self._ensure_wifi()
                time.sleep(0.5)
                continue
            if line:
                try:
                    ev = json.loads(line.decode())
                except Exception:
                    ev = None
                if isinstance(ev, dict):
                    t = ev.get('type')
                    if t == 'gameFull':
                        game = chess.ChessGame(ev.get('initialFen') or 'startpos')
                        game.set_moves((ev.get('state') or {}).get('moves', '').split())
                        for side in ('white', 'black'):
                            p = ev.get(side) or {}
                            names['w' if side == 'white' else 'b'] = str(p.get('name') or '?')
                        st0 = ev.get('state') or {}
                        wtime, btime = st0.get('wtime', 0), st0.get('btime', 0)
                        ts = monotonic()
                        status = st0.get('status', 'started')
                        winner = st0.get('winner')
                        mycolor = None
                        for c, n in names.items():
                            if n.lower() == self.username:
                                mycolor = c
                        if mycolor is None:
                            mycolor = 'w' if names['w'].lower() != self.username else 'b'
                        # flipped view (black at bottom): screen(c,r) -> file=7-c, rank=7-r
                        cursor = (4, 6) if mycolor == 'w' else (3, 6)  # own e-pawn
                        dirty = True
                    elif t == 'gameState' and game is not None:
                        game.set_moves(ev.get('moves', '').split())
                        wtime, btime = ev.get('wtime', wtime), ev.get('btime', btime)
                        ts = monotonic()
                        status = ev.get('status', status)
                        winner = ev.get('winner', winner)
                        dirty = True
            # ---- input ----
            pr = btn.pressed()
            if promo is not None:
                # promo = [idx, frm_sq, to_sq]
                if 'A' in pr or 'W' in pr:
                    promo[0] = (promo[0] - 1) % 4
                    dirty = True
                elif 'D' in pr or 'S' in pr:
                    promo[0] = (promo[0] + 1) % 4
                    dirty = True
                elif 'I' in pr and game is not None:
                    frm, to = promo[1], promo[2]
                    want = 'qrbn'[promo[0]]
                    mv = None
                    for m in game.legal():
                        if m[0] == frm and m[1] == to and m[2] == want:
                            mv = m
                            break
                    if mv:
                        st = lichess.move(TOKEN, gid, chess.uci_of(mv))
                        if st != 200:
                            self.flash('ILLEGAL %s' % st)
                    promo = None
                    selected = None
                    dirty = True
                elif 'J' in pr:
                    promo = None
                    selected = None
                    dirty = True
            else:
                if 'J' in pr:
                    if selected is not None:
                        selected = None
                        dirty = True
                    else:
                        break  # back to menu
                if 'L' in pr:
                    flip = not flip
                    dirty = True
                if 'K' in pr and status in ('started', 'created'):
                    lichess.resign(TOKEN, gid)
                if game is not None and status in ('started', 'created') and game.active == mycolor:
                    c = cursor
                    moved = False
                    for name, df, dr in (('A', -1, 0), ('D', 1, 0), ('W', 0, -1), ('S', 0, 1)):
                        if name in pr or (btn.held(name) and btn.repeat(name)):
                            c = ((c[0] + df) % 8, (c[1] + dr) % 8)
                            moved = True
                    if moved:
                        cursor = c
                        dirty = True
                    if 'I' in pr:
                        sq = c[1] * 8 + c[0]  # screen row = board rank (top = rank 8)
                        if flip or mycolor == 'b':
                            sq = (7 - c[1]) * 8 + (7 - c[0])
                        if selected is None:
                            pc = game.board[sq]
                            if pc and (pc.isupper() == (mycolor == 'w')):
                                selected = (c, sq)
                                dirty = True
                        else:
                            frm = selected[1]
                            mvs = [m for m in game.legal() if m[0] == frm and m[1] == sq]
                            if mvs:
                                if len(mvs) > 1 and game.board[frm].upper() == 'P':
                                    promo = [0, frm, sq]  # idx, from, to
                                    dirty = True
                                else:
                                    u = chess.uci_of(mvs[0])
                                    st = lichess.move(TOKEN, gid, u)
                                    if st != 200:
                                        self.flash('ILLEGAL %s' % st)
                                    selected = None
                                    dirty = True
                            else:
                                selected = None
                                dirty = True
            # ---- game over? ----
            if status not in ('started', 'created', None) and game is not None:
                if ss:
                    try:
                        ss.close()
                        raw.close()
                    except Exception:
                        pass
                    ss = None
                    raw = None
                if winner:
                    res = 'YOU WIN' if winner == mycolor else 'YOU LOSE'
                else:
                    res = END_STATUS.get(status, str(status).upper())
                self.status(res, ['%s' % END_STATUS.get(status, status),
                                  'vs %s' % names['b' if mycolor == 'w' else 'w'][:20], 'J: menu'], wait=0)
                return
            # ---- render ----
            now = monotonic()
            sec = int(now)
            if now - blink_t > 0.45:
                blink = not blink
                blink_t = now
                dirty = True
            if game is not None and (dirty or sec != last_second):
                last_second = sec
                wt = wtime - (now - ts) * 1000 if game.active == 'w' else wtime
                bt = btime - (now - ts) * 1000 if game.active == 'b' else btime
                self.draw_game(game, mycolor, cursor, selected, wt, bt, status, names, flip, promo, blink)
                dirty = False
            time.sleep(0.03)

    def flash(self, msg):
        d = self.disp
        d.fill_rect(20, D.H - 18, 120, 12, D.RED)
        d.text(msg[:20], 24, D.H - 16, D.TEXT)
        d.show()
        time.sleep(0.8)

    # ---------- board rendering (same design as the original CircuitPython build) ----------
    def draw_game(self, game, mycolor, cursor, selected, wtime, btime, status, names, flip, promo, blink):
        d = self.disp
        d.fill(D.PANEL)
        flipped = flip or mycolor == 'b'
        board = game.board
        last = game.moves[-1] if game.moves else ''
        lf = chess.name_sq(last[0:2]) if len(last) >= 4 else -1
        lt = chess.name_sq(last[2:4]) if len(last) >= 4 else -1
        # legal-target dots for the selected piece
        dots = {}
        if selected is not None:
            fsq = selected[1]
            for m in game.legal():
                if m[0] == fsq:
                    dots[m[1]] = board[m[1]] != '' or m[3] == 2
        chk = game.check_sq()
        for ty in range(8):
            for tx in range(8):
                file = 7 - tx if flipped else tx
                rank = 7 - ty if flipped else ty
                s = rank * 8 + file
                x, y = tx * SQ, ty * SQ
                light = (file + rank) % 2 == 0
                c = D.LIGHT if light else D.DARK
                if s == lf or s == lt:
                    c = D.LIGHT_HL if light else D.DARK_HL
                if s == chk:
                    c = D.CHK
                d.fill_rect(x, y, SQ, SQ, c)
                if s in dots:
                    dotc = D.DARK if light else D.LIGHT
                    cx, cy = x + 8, y + 8
                    if dots[s]:
                        for dy in range(-5, 6):
                            for dx in range(-5, 6):
                                q = dx * dx + dy * dy
                                if 16 <= q <= 25:
                                    d.pixel(cx + dx, cy + dy, dotc)
                    else:
                        for dy in range(-3, 4):
                            for dx in range(-3, 4):
                                if dx * dx + dy * dy <= 9:
                                    d.pixel(cx + dx, cy + dy, dotc)
                pc = board[s]
                if pc:
                    display.draw_piece(d, pc, x, y)
                if (tx, ty) == cursor and blink:
                    for j in range(16):
                        d.pixel(x + j, y, D.GREEN)
                        d.pixel(x + j, y + 15, D.GREEN)
                        d.pixel(x, y + j, D.GREEN)
                        d.pixel(x + 15, y + j, D.GREEN)
        # side panel (x=128..159), same fields as the original
        d.fill_rect(128, 0, 32, D.H, D.PANEL)
        top = names['b' if mycolor == 'w' else 'w'][:6]
        bot = names[mycolor][:6] if mycolor else '?'
        topclk = fmt_clock(btime if mycolor == 'w' else wtime)
        botclk = fmt_clock(wtime if mycolor == 'w' else btime)
        st_txt = 'MYMOVE' if (game.active == mycolor and status == 'started') else ('OPP' if status == 'started' else END_STATUS.get(status, status or '')[:6])
        d.text(top, 128, 2, D.DIM, spacing=5)
        d.text(topclk, 128, 12, D.TEXT, spacing=5)
        d.text(st_txt, 128, 26, D.GREEN if st_txt == 'MYMOVE' else D.DIM, spacing=5)
        d.text('mv%d' % len(game.moves), 128, 38, D.DIM, spacing=5)
        d.text(game.moves[-1][:6] if game.moves else '', 128, 50, D.ACCENT, spacing=5)
        d.text(botclk, 128, 84, D.TEXT, spacing=5)
        d.text(bot, 128, 96, D.DIM, spacing=5)
        d.text('Kres', 128, 112, D.DIM, spacing=5)
        if promo is not None:
            for ty2 in range(2, 6):
                for tx2 in range(1, 7):
                    d.fill_rect(tx2 * SQ, ty2 * SQ, SQ, SQ, D.PANEL)
            for e, pc in enumerate('QRBN'):
                display.draw_piece(d, pc if mycolor == 'w' else pc.lower(), (1 + e) * SQ + 8, 2 * SQ + 8)
                if e == promo[0]:
                    bx, by = (1 + e) * SQ, 2 * SQ
                    d.rect(bx, by, SQ, SQ, D.LIGHT_HL)
            d.text('Promote', 40, 100, D.TEXT)
        d.show()


    # ---------- helpers ----------
    def _cursor_sq(self, cursor, flipped):
        if flipped:
            return (7 - cursor[1]) * 8 + (7 - cursor[0])
        return cursor[1] * 8 + cursor[0]

    def _board_input(self, game, cursor, selected, promo, flipped):
        """Shared cursor/promo input. Returns (cursor, selected, promo, uci, back, flip)."""
        btn = self.btn
        pr = btn.pressed()
        if promo is not None:
            if 'A' in pr or 'W' in pr:
                promo[0] = (promo[0] - 1) % 4
            elif 'D' in pr or 'S' in pr:
                promo[0] = (promo[0] + 1) % 4
            elif 'I' in pr:
                frm, to = promo[1], promo[2]
                want = 'qrbn'[promo[0]]
                for m in game.legal():
                    if m[0] == frm and m[1] == to and m[2] == want:
                        return cursor, None, None, chess.uci_of(m), False, False
                return cursor, None, None, None, False, False
            elif 'J' in pr:
                return cursor, None, None, None, False, False
            return cursor, selected, promo, None, False, False
        back = False
        flip = 'L' in pr
        if 'J' in pr:
            if selected is not None:
                selected = None
            else:
                back = True
        moved = False
        for name, df, dr in (('A', -1, 0), ('D', 1, 0), ('W', 0, -1), ('S', 0, 1)):
            if name in pr or (btn.held(name) and btn.repeat(name)):
                cursor = ((cursor[0] + df) % 8, (cursor[1] + dr) % 8)
                moved = True
        if 'I' in pr:
            sq = self._cursor_sq(cursor, flipped)
            if selected is None:
                pc = game.board[sq]
                if pc and (pc.isupper() == (game.active == 'w')):
                    selected = (cursor, sq)
            else:
                frm = selected[1]
                mvs = [m for m in game.legal() if m[0] == frm and m[1] == sq]
                if mvs:
                    if len(mvs) > 1 and game.board[frm].upper() == 'P':
                        promo = [0, frm, sq]
                    else:
                        return cursor, None, None, chess.uci_of(mvs[0]), back, flip
                else:
                    selected = None
        return cursor, selected, promo, None, back, flip

    def _render_board(self, game, mycolor, cursor, selected, promo, flip, blink, names, status='started', wt=0, bt=0):
        self.draw_game(game, mycolor, cursor, selected, wt, bt, status, names, flip, promo, blink)

    # ---------- local 2-player ----------
    def local_game(self):
        game = chess.ChessGame()
        names = {'w': 'White', 'b': 'Black'}
        cursor = (4, 6)
        selected = None
        promo = None
        flip = False
        blink = True
        blink_t = 0.0
        dirty = True
        while True:
            flipped = flip or game.active == 'b'
            cursor, selected, promo, uci, back, lflip = self._board_input(game, cursor, selected, promo, flipped)
            if lflip:
                flip = not flip
                dirty = True
            if back:
                return
            if uci:
                game.push_uci(uci)
                cursor = (4, 6) if game.active == 'w' else (3, 6)
                out = chess.outcome(game.st)
                dirty = True
                if out:
                    res = {'mate': 'MATE', 'stalemate': 'STALEMATE', 'draw50': 'DRAW 50', 'insufficient': 'DRAW'}[out[0]]
                    if out[0] == 'mate':
                        res = '%s WINS' % ('WHITE' if out[1] == 'w' else 'BLACK')
                    self.status(res, ['J: menu'], wait=0)
                    return
            now = monotonic()
            if now - blink_t > 0.45:
                blink = not blink
                blink_t = now
                dirty = True
            if dirty:
                self._render_board(game, game.active, cursor, selected, promo, flip, blink, names)
                dirty = False
            time.sleep(0.03)

    # ---------- training (puzzles) ----------
    def puzzle(self):
        while True:
            self.status('TRAINING', ['loading...'], wait=0.5)
            try:
                st, d = net.api_json('GET', '/api/puzzle/next', token=TOKEN)
            except Exception as e:
                print('puzzle err', e)
                st, d = None, None
            if st != 200 or not d or 'puzzle' not in (d or {}):
                self.status('PUZZLE FAIL', ['HTTP %s' % st, 'J: menu'], wait=0)
                return
            p = d['puzzle']
            game = chess.ChessGame(p['fen'])
            sol = p.get('solution') or []
            names = {'w': 'White', 'b': 'Black'}
            cursor = (4, 6) if game.active == 'w' else (3, 6)
            selected = None
            promo = None
            flip = False
            blink = True
            blink_t = 0.0
            dirty = True
            solved = False
            while not solved:
                flipped = flip or game.active == 'b'
                cursor, selected, promo, uci, back, lflip = self._board_input(game, cursor, selected, promo, flipped)
                if lflip:
                    flip = not flip
                    dirty = True
                if back:
                    return
                if uci:
                    want = sol[len(game.moves)] if len(game.moves) < len(sol) else None
                    mv = chess.parse_uci(game.st, uci)
                    if mv and want and chess.uci_of(mv) == want:
                        game.push_uci(uci)
                        dirty = True
                        # auto-play the rest of the solution
                        while len(game.moves) < len(sol):
                            game.push_uci(sol[len(game.moves)])
                            self._render_board(game, game.active, cursor, None, None, flip, blink, names)
                            time.sleep(0.4)
                        solved = True
                    else:
                        self.flash('WRONG')
                        dirty = True
                now = monotonic()
                if now - blink_t > 0.45:
                    blink = not blink
                    blink_t = now
                    dirty = True
                if dirty:
                    self._render_board(game, game.active, cursor, selected, promo, flip, blink, names)
                    dirty = False
                time.sleep(0.03)
            self.status('SOLVED', ['rating %s' % p.get('rating'), 'I: next  J: menu'], wait=0)
            self.btn.clear()
            while True:
                pr = self.btn.pressed()
                if 'I' in pr:
                    break
                if 'J' in pr:
                    return
                time.sleep(0.05)

    # ---------- TV (poll /api/tv/{channel} PGN snapshots; board stream is our-games-only) ----------
    def tv(self):
        channels = ['best', 'blitz', 'bullet', 'rapid', 'classical', 'computer', 'bot']
        while True:
            sel = self.menu('TV', channels, footer='I watch  J back')
            if sel is None:
                return
            self.tv_watch(channels[sel])

    def tv_watch(self, ch):
        last_gid = None
        game = None
        names = {'w': '?', 'b': '?'}
        flip = False
        blink = True
        blink_t = 0.0
        dirty = True
        last_poll = 0.0
        while True:
            pr = self.btn.pressed()
            if 'J' in pr:
                return
            if 'L' in pr:
                flip = not flip
                dirty = True
            now = monotonic()
            if now - last_poll > 4 or game is None:
                last_poll = now
                try:
                    st, body = net.request('GET', '/api/tv/%s' % ch, token=TOKEN, accept='application/x-chess-pgn')
                except Exception as e:
                    print('tv err', e)
                    st, body = None, b''
                if st == 200 and body:
                    games = chess.pgn_games(body.decode())
                    if games:
                        h, san = games[0]
                        gid = h.get('GameId')
                        if gid != last_gid or len(san) != (len(game.moves) if game else -1):
                            last_gid = gid
                            game = chess.ChessGame()
                            for m in san:
                                if not game.push_san(m):
                                    break
                            names = {'w': h.get('White', '?')[:10], 'b': h.get('Black', '?')[:10]}
                            dirty = True
            if now - blink_t > 0.45:
                blink = not blink
                blink_t = now
                dirty = True
            if game is not None and dirty:
                self._render_board(game, 'w', (4, 6), None, None, flip, blink, names, status='TV')
                dirty = False
            time.sleep(0.05)

    # ---------- my games + replay ----------
    def my_games(self):
        if not self.username:
            self.status('NO USER', ['login first', 'J: menu'], wait=0)
            return
        self.status('MY GAMES', ['loading...'], wait=0.5)
        try:
            st, body = net.request('GET', '/api/games/user/%s?max=15&moves=true' % self.username,
                                   token=TOKEN, accept='application/x-chess-pgn')
        except Exception as e:
            print('games err', e)
            st, body = None, b''
        if st != 200:
            self.status('GAMES FAIL', ['HTTP %s' % st, 'J: menu'], wait=0)
            return
        games = chess.pgn_games(body.decode())
        if not games:
            self.status('NO GAMES', ['J: menu'], wait=0)
            return
        items = []
        for h, mv in games:
            items.append('%s-%s %s' % (h.get('White', '?')[:7], h.get('Black', '?')[:7], h.get('Result', '*')))
        while True:
            sel = self.menu('MY GAMES', items, footer='I replay  J back')
            if sel is None:
                return
            self.replay(games[sel])

    def replay(self, gm):
        headers, san = gm
        names = {'w': headers.get('White', 'W')[:10], 'b': headers.get('Black', 'B')[:10]}
        idx = 0
        flip = False
        blink = True
        blink_t = 0.0
        dirty = True
        while True:
            pr = self.btn.pressed()
            if 'J' in pr or 'K' in pr:
                return
            if 'L' in pr:
                flip = not flip
                dirty = True
            if 'D' in pr or (self.btn.held('D') and self.btn.repeat('D')):
                if idx < len(san):
                    idx += 1
                    dirty = True
            if 'A' in pr or (self.btn.held('A') and self.btn.repeat('A')):
                if idx > 0:
                    idx -= 1
                    dirty = True
            if 'S' in pr:  # auto-play
                if idx < len(san):
                    idx = len(san)
                    dirty = True
            now = monotonic()
            if now - blink_t > 0.45:
                blink = not blink
                blink_t = now
                dirty = True
            if dirty:
                game = chess.ChessGame()
                for m in san[:idx]:
                    if not game.push_san(m):
                        break
                self._render_board(game, 'w', (4, 6), None, None, flip, blink, names,
                                   status='%s %d/%d' % (headers.get('Result', '*'), idx, len(san)))
                dirty = False
            time.sleep(0.03)

    # ---------- profile ----------
    def profile(self):
        try:
            st, u = lichess.account(TOKEN)
        except Exception as e:
            print('profile err', e)
            st, u = None, None
        if st == 200 and u:
            perfs = u.get('perfs') or {}
            cnt = u.get('count') or {}
            lines = [str(u.get('username')), 'games %s' % cnt.get('all'), 'puzzles %s' % cnt.get('puzzle')]
            for k in ('bullet', 'blitz', 'rapid', 'classical', 'puzzle'):
                p = perfs.get(k) or {}
                if p and p.get('rating'):
                    lines.append('%s %s' % (k, p.get('rating')))
            self.status('PROFILE', lines[:9], footer='J back', wait=0)
        else:
            self.status('PROFILE FAIL', ['HTTP %s' % st, 'J: menu'], wait=0)


def main():
    a = App()
    a.boot()
    a.menu_loop()
