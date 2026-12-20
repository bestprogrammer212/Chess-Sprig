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

MENU = [('Blitz 3+2', 3, 2, 'random'),
        ('Bullet 1+0', 1, 0, 'random'),
        ('Rapid 10+0', 10, 0, 'random'),
        ('Blitz 3+2 White', 3, 2, 'white'),
        ('Blitz 3+2 Black', 3, 2, 'black'),
        ('Reboot', None, None, None)]


def fmt_clock(ms):
    ms = max(0, int(ms))
    return '%d:%02d' % (ms // 60000, (ms // 1000) % 60)


class App:
    def __init__(self):
        self.disp = display.Display()
        self.btn = buttons.Buttons()
        self.username = ''

    # ---------- generic screens ----------
    def splash(self):
        d = self.disp
        d.fill(D.BLACK)
        d.text('CHESS-SPRIG', 22, 30, D.ORANGE, scale=2)
        d.text('MicroPython', 34, 52, D.WHITE, scale=1)
        d.text('heap %dK' % (gc.mem_free() // 1024), 40, 70, D.DIM)
        d.text('lichess.org', 46, 84, D.DIM)
        d.show()
        time.sleep(1.2)

    def status(self, title, lines, wait=2.0, footer=''):
        d = self.disp
        d.fill(D.PANEL)
        d.rect(2, 2, D.W - 4, D.H - 4, D.BORDER)
        d.text(title[:20], 6, 8, D.ORANGE, scale=2)
        y = 30
        for ln in lines[:9]:
            d.text(str(ln)[:24], 6, y, D.WHITE)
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
            d.fill(D.BLACK)
            d.text(title[:26], 4, 4, D.ORANGE, scale=1)
            d.fill_rect(0, 16, D.W, 1, D.BORDER)
            y = 22
            for i, it in enumerate(items):
                if i == sel:
                    d.fill_rect(0, y - 1, D.W, 9, D.BLUE)
                    d.text('>' + str(it)[:24], 4, y, D.WHITE)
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

    def menu_loop(self):
        while True:
            sel = self.menu('CHESS-SPRIG', [m[0] for m in MENU])
            if sel is None:
                continue
            label, tc, inc, color = MENU[sel]
            if tc is None:
                import machine
                machine.reset()
            self.play(tc, inc, color)

    # ---------- game ----------
    def play(self, tc, inc, color):
        self.status('SEEKING', ['%d+%d' % (tc, inc), color, 'waiting...'], wait=0.8)
        try:
            st, body = lichess.seek(TOKEN, color=color, time=tc, increment=inc)
        except Exception as e:
            print('seek error', e)
            st, body = None, None
        if st != 200 or not body or 'gameId' not in (body or {}):
            self.status('SEEK FAILED', ['HTTP %s' % st, str(body)[:22]], wait=3)
            return
        self.game(body['gameId'])

    def game(self, gid):
        d = self.disp
        btn = self.btn
        ss = None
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
        promo = None      # list index while promotion dialog open
        dirty = True
        last_second = -1
        while True:
            # (re)open stream
            if ss is None:
                try:
                    ss = lichess.game_stream(TOKEN, gid)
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
                except Exception:
                    pass
                ss = None
                gc.collect()
                time.sleep(0.5)
                continue
            if line:
                try:
                    ev = json.loads(line.decode())
                except Exception:
                    ev = None
                if ev:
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
                    except Exception:
                        pass
                    ss = None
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
            if game is not None and (dirty or sec != last_second):
                last_second = sec
                wt = wtime - (now - ts) * 1000 if game.active == 'w' else wtime
                bt = btime - (now - ts) * 1000 if game.active == 'b' else btime
                self.draw_game(game, mycolor, cursor, selected, wt, bt, status, names, flip, promo)
                dirty = False
            time.sleep(0.03)

    def flash(self, msg):
        d = self.disp
        d.fill_rect(20, D.H - 18, 120, 12, D.RED)
        d.text(msg[:20], 24, D.H - 16, D.WHITE)
        d.show()
        time.sleep(0.8)

    # ---------- board rendering ----------
    def draw_game(self, game, mycolor, cursor, selected, wtime, btime, status, names, flip, promo):
        d = self.disp
        d.fill(D.BLACK)
        flipped = flip or mycolor == 'b'
        board = game.board
        last = game.moves[-1] if game.moves else ''
        lf = chess.name_sq(last[0:2]) if len(last) >= 4 else -1
        lt = chess.name_sq(last[2:4]) if len(last) >= 4 else -1
        for r in range(8):
            for c in range(8):
                file = 7 - c if flipped else c
                rank = 7 - r if flipped else r
                s = rank * 8 + file
                x, y = c * SQ, r * SQ
                base = D.LIGHT if (file + rank) % 2 == 0 else D.DARK
                if s == lf or s == lt:
                    base = D.HL
                d.fill_rect(x, y, SQ, SQ, base)
                if (c, r) == cursor:
                    d.rect(x, y, SQ, SQ, D.SEL)
                if selected is not None and (c, r) == (selected[0][0], selected[0][1]):
                    d.rect(x + 1, y + 1, SQ - 2, SQ - 2, D.HL)
                    d.rect(x + 2, y + 2, SQ - 4, SQ - 4, D.HL)
                pc = board[s]
                if pc:
                    self.draw_piece(x, y, pc, base)
        chk = game.check_sq()
        if chk >= 0:
            f, r = chk & 7, chk >> 3
            c = f if not flipped else 7 - f
            rr = r if not flipped else 7 - r
            d.rect(c * SQ + 1, rr * SQ + 1, SQ - 2, SQ - 2, D.RED)
        # side panel
        d.fill_rect(PANEL_X, 0, D.W - PANEL_X, D.H, D.PANEL)
        d.fill_rect(PANEL_X - 1, 0, 1, D.H, D.BORDER)
        px = PANEL_X + 2
        top = names['b' if mycolor == 'w' else 'w'][:5]
        bot = names[mycolor][:5] if mycolor else '?'
        d.text(top, px, 2, D.DIM)
        d.text(fmt_clock(btime if mycolor == 'w' else wtime), px, 12, D.WHITE)
        d.text('---', px, 26, D.BORDER)
        st_txt = 'MY MOVE' if (game.active == mycolor and status == 'started') else \
                 ('OPP' if status == 'started' else END_STATUS.get(status, status or '')[:5])
        d.text(st_txt[:5], px, 38, D.ORANGE if st_txt == 'MY MOVE' else D.DIM)
        d.text('mv %d' % len(game.moves), px, 50, D.DIM)
        if len(game.moves):
            d.text(game.moves[-1][:5], px, 60, D.WHITE)
        d.text(bot, px, 76, D.DIM)
        d.text(fmt_clock(wtime if mycolor == 'w' else btime), px, 86, D.WHITE)
        d.text('K resign', px, 104, D.DIM)
        d.text('J menu', px, 114, D.DIM)
        if promo is not None:
            bx, by, bw, bh = 40, 44, 80, 32
            d.fill_rect(bx, by, bw, bh, D.PANEL)
            d.rect(bx, by, bw, bh, D.ORANGE)
            d.text('PROMO?', bx + 18, by + 4, D.WHITE)
            for i, p in enumerate('QRBN'):
                cc = D.SEL if i == promo[0] else D.DIM
                d.text(p, bx + 12 + i * 16, by + 16, cc, scale=1)
        d.show()

    def draw_piece(self, x, y, pc, base):
        d = self.disp
        white = pc.isupper()
        contrast = D.BLACK if base in (D.LIGHT, D.HL) else D.WHITE
        ch = pc.upper()
        if white:
            d.fill_rect(x, y, SQ, SQ, contrast)
            d.text(ch, x + 3, y + 1, base if base != D.HL else D.DARK, scale=2)
        else:
            d.text(ch, x + 3, y + 1, contrast, scale=2)


def main():
    a = App()
    a.boot()
    a.menu_loop()
