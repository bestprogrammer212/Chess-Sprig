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



def _heap_k():
    """Free heap in KB (0 on CPython tests)."""
    try:
        return gc.mem_free() // 1024
    except Exception:
        return 0


def fmt_clock(ms):
    ms = max(0, int(ms))
    return '%d:%02d' % (ms // 60000, (ms // 1000) % 60)


class App:
    def __init__(self, disp=None):
        # Display buffers want a fresh contiguous heap -> main.py creates the
        # Display before importing the rest and passes it in. Buttons + render
        # thread are started in boot() after WiFi (heap layout).
        self.disp = disp if disp is not None else display.Display(start_thread=False)
        self.btn = None
        self.username = ''
        self.bot_level = 3

    # ---------- generic screens ----------
    def splash(self):
        d = self.disp
        d.fill(D.OUTLINE)
        d.text('CHESS-SPRIG', 22, 30, D.ACCENT, scale=2)
        d.text('MicroPython', 34, 52, D.TEXT, scale=1)
        d.text('heap %dK' % _heap_k(), 40, 70, D.DIM)
        d.text('lichess.org', 46, 84, D.DIM)
        d.show()
        time.sleep(1.2)

    def status(self, title, lines, wait=2.0, footer=''):
        d = self.disp
        d.fill(D.PANEL)
        d.rect(2, 2, D.W - 4, D.H - 4, D.DIM)
        d.rect(3, 3, D.W - 6, D.H - 6, D.DIM)
        # title bar
        d.fill_rect(4, 4, D.W - 8, 17, D.OUTLINE)
        d.textc(title[:13], 8, D.ACCENT, scale=2)
        y = 32
        for ln in lines[:9]:
            d.text(str(ln)[:24], 8, y, D.TEXT)
            y += 10
        if footer:
            d.text(footer[:26], 8, D.H - 11, D.DIM)
        d.show()
        if wait:
            t0 = monotonic()
            while monotonic() - t0 < wait:
                time.sleep(0.1)
            return None
        self.btn.clear()
        while True:
            pr = self.btn.pressed()
            if pr:
                return pr
            time.sleep(0.03)

    def confirm(self, title, lines):
        """Modal yes/no popup over the current frame. Returns True on I, False on J."""
        d = self.disp
        d.fill_rect(14, 38, D.W - 28, 52, D.PANEL)
        d.rect(14, 38, D.W - 28, 52, D.ACCENT)
        d.rect(15, 39, D.W - 30, 50, D.ACCENT)
        d.textc(title[:14], 44, D.ACCENT)
        for i, ln in enumerate(lines[:2]):
            d.text(str(ln)[:22], 22, 58 + i * 10, D.TEXT)
        d.text('I ja  J nein', 22, 80, D.DIM)
        d.show()
        self.btn.clear()
        while True:
            pr = self.btn.pressed()
            if 'I' in pr:
                return True
            if 'J' in pr:
                return False
            time.sleep(0.03)

    def menu(self, title, items, icons=None, footer='W/S  I ok  J back', extra=()):
        """Scrollable menu with header bar, piece icons and heap footer.
        Returns selected index, or None on J (back)."""
        ROWH = 16
        Y0 = 20
        MAXV = 6                      # visible rows (20..116), footer at 119
        n = len(items)
        sel = 0
        scroll = 0
        while True:
            if sel < scroll:
                scroll = sel
            if sel >= scroll + MAXV:
                scroll = sel - MAXV + 1
            d = self.disp
            d.fill(D.OUTLINE)
            # header bar
            d.fill_rect(0, 0, D.W, 17, D.PANEL)
            d.textc(title[:18], 5, D.ACCENT)
            d.fill_rect(0, 17, D.W, 1, D.DIM)
            if scroll > 0:
                d.text('^', D.W - 9, 5, D.ACCENT)
            # rows
            for i in range(scroll, min(n, scroll + MAXV)):
                y = Y0 + (i - scroll) * ROWH
                if i == sel:
                    d.fill_rect(0, y, D.W, ROWH - 2, D.ACCENT)
                    tc = D.OUTLINE
                else:
                    tc = D.TEXT
                if icons and i < len(icons) and icons[i]:
                    display.draw_piece(d, icons[i], 3, y)
                d.text(str(items[i])[:19], 23, y + 5, tc)
            # footer: legend + heap + scroll arrow
            d.fill_rect(0, D.H - 9, D.W, 1, D.DIM)
            d.text(footer[:21], 3, D.H - 8, D.DIM)
            if scroll + MAXV < n:
                d.text('v', D.W - 8, D.H - 8, D.ACCENT)
            d.text('%dK' % _heap_k(), D.W - 22, D.H - 8, D.DIM)
            d.show()
            pr = self.btn.pressed()
            for k in extra:
                if k in pr:
                    return k
            if 'W' in pr or (self.btn.held('W') and self.btn.repeat('W')):
                sel = (sel - 1) % n
            elif 'S' in pr or (self.btn.held('S') and self.btn.repeat('S')):
                sel = (sel + 1) % n
            elif 'I' in pr:
                return sel
            elif 'J' in pr:
                return None
            time.sleep(0.02)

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
        # buttons + render thread only AFTER WiFi: allocating them before the
        # CYW43 driver buffers fragments the heap so TLS fails with ENOMEM
        self.btn = buttons.Buttons()
        self.disp.start_render()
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
            self.status('LOGIN OK', [self.username[:20], 'heap %dK' % _heap_k()], wait=1.5)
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
            sel = self.menu('CHESS-SPRIG',
                            ['Local 2P', 'Online', 'Bot', 'Training', 'TV', 'My games', 'Profile', 'Reboot'],
                            icons=['P', 'N', 'q', 'B', 'R', 'K', 'k', 'r'])
            if sel is None:
                continue
            tag = ['local', 'online', 'bot', 'puzzle', 'tv', 'games', 'profile', 'reboot'][sel]
            if tag == 'local':
                self.local_game()
            elif tag == 'online':
                items = [t[0] for t in TIMES] + ['Back']
                s2 = self.menu('ONLINE', items, icons=['P'] * len(TIMES) + [None])
                if s2 is None or s2 == len(TIMES):
                    continue
                _, tc, inc = TIMES[s2]
                self.play(tc, inc, 'random', vs_bot=False)
            elif tag == 'bot':
                fast = [t for t in TIMES if t[1] < 8]
                while True:
                    items = [t[0] for t in fast] + ['Level L%d' % self.bot_level, 'Back']
                    s2 = self.menu('VS BOT', items, icons=['P'] * len(fast) + ['q', None],
                                   footer='W/S I ok A/D lvl J back', extra=('A', 'D'))
                    if s2 == 'A':
                        self.bot_level = self.bot_level - 1 if self.bot_level > 1 else 8
                        continue
                    if s2 == 'D':
                        self.bot_level = self.bot_level % 8 + 1
                        continue
                    if s2 is None or s2 == len(items) - 1:
                        break
                    if s2 == len(fast):  # I on the level row cycles too
                        self.bot_level = self.bot_level % 8 + 1
                        continue
                    _, tc, inc = fast[s2]
                    self.play(tc, inc, 'random', vs_bot=True)
                    break
            elif tag == 'puzzle':
                self.puzzle()
            elif tag == 'tv':
                self.tv()
            elif tag == 'games':
                self.my_games()
            elif tag == 'profile':
                self.profile()
            elif tag == 'reboot':
                import machine
                machine.reset()

    # ---------- game ----------
    def play(self, tc, inc, color, vs_bot=False):
        if vs_bot:
            while True:   # I on the result screen = rematch, J = back to menu
                self.status('VS BOT', ['Stockfish L%d' % self.bot_level, '%d+%d' % (tc, inc)], wait=0.8)
                body = 'level=%d&clock.limit=%d&clock.increment=%d&color=%s&rated=false' % (
                    self.bot_level, tc * 60, inc, color)
                try:
                    st, ch = net.api_json('POST', '/api/challenge/ai', body=body, token=TOKEN)
                except Exception as e:
                    print('bot challenge err', e)
                    st, ch = None, None
                gid = (ch or {}).get('id') or lichess.my_game(TOKEN)
                if st not in (200, 201) or not gid:   # /api/challenge/ai answers 201
                    self.status('BOT FAIL', ['HTTP %s' % st, str(ch)[:20]], wait=3)
                    return
                if self.game(gid, tc, inc, bot=True) != 'I':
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
            self.btn.clear()
            while monotonic() - t0 < 240:
                gid = lichess.my_game(TOKEN)
                if gid:
                    break
                self.status('WAITING', ['%d+%d %s' % (tc, inc, color), 'opponent...',
                                        '%ds' % int(monotonic() - t0)], wait=0.5,
                            footer='J: cancel seek')
                if 'J' in self.btn.pressed():
                    try:
                        lichess.seek_cancel(TOKEN)
                    except Exception as e:
                        print('seek cancel err', e)
                    self.status('CANCELED', ['seek aborted', 'J: menu'], wait=0)
                    return
            if not gid:
                self.status('NO MATCH', ['timeout 240s', 'J: menu'], wait=0)
                return
        self.game(gid, tc, inc)

    def _snap_target(self, game, cursor, selected, df, dr, flipped, white_owns):
        """Snap-in cursor: jump to the next interesting square in direction (df, dr)
        (cyclic over the ray). Nothing selected -> nearest own piece;
        piece selected -> nearest legal move target of that piece."""
        cx, cy = cursor
        if selected is not None:
            frm = selected[1]
            targets = [m[1] for m in game.legal() if m[0] == frm]
        else:
            targets = None
        for step in range(1, 9):
            nx = (cx + df * step) % 8
            ny = (cy + dr * step) % 8
            sq = self._cursor_sq((nx, ny), flipped)
            if targets is None:
                pc = game.board[sq]
                if pc and (pc.isupper() == white_owns):
                    return (nx, ny)
            elif sq in targets:
                return (nx, ny)
        return cursor

    def game(self, gid, tc=10, inc=0, bot=False):
        """Live game via POLLING GET /api/account/playing every 1.5s (FEN + lastMove +
        status + isMyTurn + secondsLeft). Robust on the Pico: normal HTTPS requests
        work reliably, the long-lived NDJSON stream often stalls."""
        d = self.disp
        btn = self.btn
        game = chess.ChessGame()   # board renders immediately; FEN fills it on first poll
        mycolor = None
        names = {'w': '?', 'b': '?'}
        wtime = btime = tc * 60 * 1000
        ts = 0.0
        status = 'created'
        cursor = (4, 6)
        selected = None
        flip = False
        promo = None
        opt = False
        dirty = True
        last_second = -1
        blink = True
        blink_t = 0.0
        last_fen = ''
        last_move = ''
        last_poll = 0.0
        poll_err = 0
        seen_game = False
        miss = 0
        color_seen = False
        dots_key = None
        dots = {}
        chk = None
        while True:
            now = monotonic()
            # ---- poll game state ----
            # Poll FAST only while the opponent is to move (we must hear their move);
            # while it is OUR turn, poll rarely - each poll is a full TLS handshake
            # (~1-2 s on the Pico) that blocks input and rendering.
            opp_turn = mycolor is not None and game.active != mycolor
            interval = 1.5 if opp_turn else 8.0
            if now - last_poll > interval:
                last_poll = now
                try:
                    st, obj = net.api_json('GET', '/api/account/playing', token=TOKEN, timeout=12)
                    poll_err = 0
                except Exception as e:
                    print('poll err', e)
                    poll_err += 1
                    st, obj = None, None
                    if poll_err > 12:
                        self._ensure_wifi()
                    if poll_err > 30:
                        self.status('NET FAIL', ['no connection', 'J: menu'], wait=0)
                        return
                if st == 200 and obj:
                    entries = [g for g in (obj.get('nowPlaying') or []) if g.get('gameId') == gid]
                    if entries:
                        seen_game = True
                        miss = 0
                        g = entries[0]
                        fen = g.get('fen') or ''
                        if fen and fen != last_fen:
                            try:
                                game = chess.ChessGame(fen)
                                last_fen = fen
                                dirty = True
                            except Exception as e:
                                print('fen err', e)
                        c = g.get('color')
                        if c in ('white', 'black'):
                            mycolor = 'w' if c == 'white' else 'b'
                        if mycolor:
                            names[mycolor] = self.username or '?'
                            opp = (g.get('opponent') or {}).get('username') or '?'
                            names['b' if mycolor == 'w' else 'w'] = str(opp)
                            if not color_seen:
                                color_seen = True
                                cursor = (4, 6) if mycolor == 'w' else (3, 6)
                        lm = g.get('lastMove') or ''
                        if lm != last_move:
                            last_move = lm
                            dirty = True
                        stt = (g.get('status') or {}).get('name')
                        if stt:
                            status = stt
                        # clocks: tick locally, correct our own from the server each poll
                        elapsed = (now - ts) * 1000
                        if game.active == 'w':
                            wtime = max(0, wtime - elapsed)
                        else:
                            btime = max(0, btime - elapsed)
                        ts = now
                        secs = g.get('secondsLeft')
                        if secs is not None and mycolor:
                            if mycolor == 'w':
                                wtime = secs * 1000
                            else:
                                btime = secs * 1000
                    elif seen_game:
                        # game missing from nowPlaying: only end after several
                        # consecutive misses (a single 200 can be partial/rate-limited)
                        miss += 1
                        if miss >= 3:
                            status = 'finished'
                            dirty = True
            # ---- game over? ----
            if status not in ('started', 'created', None):
                if status == 'finished':
                    res = 'GAME OVER'
                else:
                    # mate/resign/timeout: side to move loses
                    winner = 'b' if game.active == 'w' else 'w'
                    if status in ('draw', 'stalemate', 'aborted', 'noStart', 'cheat', 'variantEnd'):
                        winner = None
                    res = 'YOU WIN' if winner == mycolor else ('YOU LOSE' if winner else END_STATUS.get(status, status.upper()))
                lines = ['%s' % END_STATUS.get(status, status),
                         'vs %s' % names['b' if mycolor == 'w' else 'w'][:20]]
                if bot:
                    lines.append('I: rematch  J: menue')
                    key = self.status(res, lines, wait=0)
                    return 'I' if key and 'I' in key else None
                self.status(res, lines + ['J: menu'], wait=0)
                return None
            # ---- input ----
            pr = btn.pressed()
            if promo is not None:
                if 'A' in pr or 'W' in pr:
                    promo[0] = (promo[0] - 1) % 4
                    dirty = True
                elif 'D' in pr or 'S' in pr:
                    promo[0] = (promo[0] + 1) % 4
                    dirty = True
                elif 'I' in pr:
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
                        else:
                            game.push_uci(chess.uci_of(mv))
                            if mycolor == 'w':
                                wtime += inc * 1000
                            else:
                                btime += inc * 1000
                            last_fen = ''   # force FEN refresh next poll
                    promo = None
                    selected = None
                    dirty = True
                elif 'J' in pr:
                    promo = None
                    selected = None
                    dirty = True
            elif opt:
                if 'I' in pr:
                    opt = False
                    if status in ('created', 'started'):
                        if status == 'created':
                            lichess.abort(TOKEN, gid)
                            self.flash('ABORT')
                        else:
                            lichess.resign(TOKEN, gid)
                            self.flash('RESIGN')
                    dirty = True
                elif 'L' in pr:
                    opt = False
                    lichess.draw_offer(TOKEN, gid)
                    self.flash('DRAW?')
                    dirty = True
                elif 'J' in pr or 'K' in pr:
                    opt = False
                    dirty = True
            else:
                if 'K' in pr and status in ('started', 'created'):
                    opt = True
                    dirty = True
                if 'J' in pr:
                    if selected is not None:
                        selected = None
                        dirty = True
                    elif self.confirm('LEAVE GAME?', ['I: resign+leave', 'J: cancel']):
                        try:
                            if status == 'created':
                                lichess.abort(TOKEN, gid)
                            else:
                                lichess.resign(TOKEN, gid)
                        except Exception:
                            pass
                        return
                    else:
                        dirty = True
                if 'L' in pr:
                    flip = not flip
                    dirty = True
                if status == 'started' and game.active == mycolor:
                    flipped = flip or mycolor == 'b'
                    for name, df, dr in (('A', -1, 0), ('D', 1, 0), ('W', 0, -1), ('S', 0, 1)):
                        if name in pr or (btn.held(name) and btn.repeat(name)):
                            cursor = self._snap_target(game, cursor, selected, df, dr, flipped, mycolor == 'w')
                            dirty = True
                    if 'I' in pr:
                        sq = self._cursor_sq(cursor, flipped)
                        if selected is None:
                            pc = game.board[sq]
                            if pc and (pc.isupper() == (mycolor == 'w')):
                                selected = (cursor, sq)
                                dirty = True
                        else:
                            frm = selected[1]
                            mvs = [m for m in game.legal() if m[0] == frm and m[1] == sq]
                            if mvs:
                                if len(mvs) > 1 and game.board[frm].upper() == 'P':
                                    promo = [0, frm, sq]
                                    dirty = True
                                else:
                                    u = chess.uci_of(mvs[0])
                                    st = lichess.move(TOKEN, gid, u)
                                    if st != 200:
                                        self.flash('ILLEGAL %s' % st)
                                    else:
                                        game.push_uci(u)
                                        if mycolor == 'w':
                                            wtime += inc * 1000
                                        else:
                                            btime += inc * 1000
                                        last_fen = ''
                                    selected = None
                                    dirty = True
                            else:
                                selected = None
                                dirty = True
            # ---- render ----
            sec = int(now)
            if now - blink_t > 0.8:
                blink = not blink
                blink_t = now
                dirty = True
            if dirty or sec != last_second:
                last_second = sec
                dkey = (last_fen, selected)
                if dkey != dots_key:
                    dots_key = dkey
                    dots = {}
                    if selected is not None:
                        fsq = selected[1]
                        for m in game.legal():
                            if m[0] == fsq:
                                dots[m[1]] = game.board[m[1]] != '' or m[3] == 2
                    chk = game.check_sq()
                wt = wtime - (now - ts) * 1000 if game.active == 'w' else wtime
                bt = btime - (now - ts) * 1000 if game.active == 'b' else btime
                self.draw_game(game, mycolor, cursor, selected, wt, bt, status, names, flip, promo, blink,
                               dots=dots, chk=chk)
                dirty = False
            time.sleep(0.02)

    def flash(self, msg):
        d = self.disp
        d.fill_rect(20, D.H - 18, 120, 12, D.RED)
        d.text(msg[:20], 24, D.H - 16, D.TEXT)
        d.show()
        time.sleep(0.8)

    # ---------- board rendering (same design as the original CircuitPython build) ----------
    def draw_game(self, game, mycolor, cursor, selected, wtime, btime, status, names, flip, promo, blink,
                  chat='', draw_offered=False, opt=False, dots=None, chk=None):
        d = self.disp
        d.fill(D.PANEL)
        flipped = flip or mycolor == 'b'
        board = game.board
        last = game.moves[-1] if game.moves else ''
        lf = chess.name_sq(last[0:2]) if len(last) >= 4 else -1
        lt = chess.name_sq(last[2:4]) if len(last) >= 4 else -1
        # legal-target dots for the selected piece (cached by the caller)
        if dots is None:
            dots = {}
            if selected is not None:
                fsq = selected[1]
                for m in game.legal():
                    if m[0] == fsq:
                        dots[m[1]] = board[m[1]] != '' or m[3] == 2
        if chk is None:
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
                # coordinates on the edges (file letter left column, rank number bottom row)
                if tx == 0:
                    d.text(chr(ord('a') + file), x + 1, y + 9, D.DIM, spacing=5)
                if ty == 7:
                    d.text(str(rank + 1), x + 11, y + 1, D.DIM, spacing=5)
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
                # selection highlight (2px frame)
                if selected is not None and s == selected[1]:
                    d.rect(x, y, SQ, SQ, D.ACCENT)
                    d.rect(x + 1, y + 1, SQ - 2, SQ - 2, D.ACCENT)
                pc = board[s]
                if pc:
                    display.draw_piece(d, pc, x, y)
                if (tx, ty) == cursor and blink:
                    for j in range(16):
                        d.pixel(x + j, y, D.GREEN)
                        d.pixel(x + j, y + 15, D.GREEN)
                        d.pixel(x, y + j, D.GREEN)
                        d.pixel(x + 15, y + j, D.GREEN)
        # side panel (x=128..159, 32px wide, 6 chars at spacing=5)
        d.fill_rect(128, 0, 32, D.H, D.PANEL)
        d.fill_rect(128, 0, 1, D.H, D.DIM)
        top = names['b' if mycolor == 'w' else 'w'][:7]
        bot = names[mycolor][:7] if mycolor else '?'
        topclk = fmt_clock(btime if mycolor == 'w' else wtime)
        botclk = fmt_clock(wtime if mycolor == 'w' else btime)
        if status == 'started':
            st_txt = 'MYMOVE' if game.active == mycolor else 'OPP'
        elif status == 'created':
            st_txt = 'LINK..'
        else:
            st_txt = END_STATUS.get(status, status or '')[:7]
        d.text(top[:7], 129, 2, D.DIM, spacing=4)
        d.text(topclk, 129, 11, D.TEXT, spacing=4)
        d.fill_rect(129, 20, 29, 1, D.DIM)
        d.text(st_txt[:7], 129, 24, D.GREEN if st_txt == 'MYMOVE' else (D.ACCENT if draw_offered else D.DIM), spacing=4)
        if draw_offered and status == 'started':
            d.text('REMIS!', 129, 33, D.ACCENT, spacing=4)
        d.text('mv%d' % len(game.moves), 129, 42, D.DIM, spacing=4)
        d.text((game.moves[-1] if game.moves else '')[:7], 129, 51, D.ACCENT, spacing=4)
        if chat:
            d.text(chat[:7], 129, 60, D.LIGHT_HL, spacing=4)
        d.fill_rect(129, 68, 29, 1, D.DIM)
        d.text(botclk, 129, 72, D.TEXT, spacing=4)
        d.text(bot[:7], 129, 81, D.DIM, spacing=4)
        d.fill_rect(129, 90, 29, 1, D.DIM)
        d.text('K:opt', 129, 94, D.DIM, spacing=4)
        d.text('L:flip', 129, 103, D.DIM, spacing=4)
        d.text('J:menu', 129, 112, D.DIM, spacing=4)
        if promo is not None:
            # centered promotion popup
            bx, by, bw, bh = 24, 40, 80, 48
            d.fill_rect(bx, by, bw, bh, D.PANEL)
            d.rect(bx, by, bw, bh, D.ACCENT)
            d.rect(bx + 1, by + 1, bw - 2, bh - 2, D.ACCENT)
            d.textc('Promote', by + 5, D.ACCENT)
            for e, pc in enumerate('QRBN'):
                px = bx + 8 + e * 18
                display.draw_piece(d, pc if mycolor == 'w' else pc.lower(), px, by + 16)
                if e == promo[0]:
                    d.rect(px - 1, by + 15, 18, 18, D.GREEN)
            d.textc('I ok J no', by + 36, D.DIM)
        if opt:
            # centered options popup
            bx, by, bw, bh = 20, 40, 104, 48
            d.fill_rect(bx, by, bw, bh, D.PANEL)
            d.rect(bx, by, bw, bh, D.ACCENT)
            d.rect(bx + 1, by + 1, bw - 2, bh - 2, D.ACCENT)
            d.textc('Optionen', by + 5, D.ACCENT)
            d.text('I Aufgeben', bx + 8, by + 18, D.RED)
            d.text('L Remis', bx + 8, by + 27, D.TEXT)
            d.text('J Zuruck', bx + 8, by + 36, D.DIM)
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
        for name, df, dr in (('A', -1, 0), ('D', 1, 0), ('W', 0, -1), ('S', 0, 1)):
            if name in pr or (btn.held(name) and btn.repeat(name)):
                # snap-in: jump to next own piece / legal target in that direction
                cursor = self._snap_target(game, cursor, selected, df, dr, flipped, game.active == 'w')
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
            if now - blink_t > 0.8:
                blink = not blink
                blink_t = now
                dirty = True
            if dirty:
                self._render_board(game, game.active, cursor, selected, promo, flip, blink, names)
                dirty = False
            time.sleep(0.02)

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
                        # auto-play the rest of the solution (bounded: break on illegal)
                        while len(game.moves) < len(sol):
                            if not game.push_uci(sol[len(game.moves)]):
                                break
                            self._render_board(game, game.active, cursor, None, None, flip, blink, names)
                            time.sleep(0.4)
                        solved = True
                    else:
                        self.flash('WRONG')
                        dirty = True
                now = monotonic()
                if now - blink_t > 0.8:
                    blink = not blink
                    blink_t = now
                    dirty = True
                if dirty:
                    self._render_board(game, game.active, cursor, selected, promo, flip, blink, names)
                    dirty = False
                time.sleep(0.02)
            self.status('SOLVED', ['rating %s' % p.get('rating'), 'I: next  J: menu'], wait=0)
            self.btn.clear()
            while True:
                pr = self.btn.pressed()
                if 'I' in pr:
                    break
                if 'J' in pr:
                    return
                time.sleep(0.03)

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
                        if gid != last_gid or game is None:
                            # new game: rebuild from scratch
                            last_gid = gid
                            game = chess.ChessGame()
                            for m in san:
                                if not game.push_san(m):
                                    break
                            names = {'w': h.get('White', '?')[:10], 'b': h.get('Black', '?')[:10]}
                            dirty = True
                        elif len(san) > len(game.moves):
                            # same game, more moves: push only the new ones (incremental)
                            while len(game.moves) < len(san):
                                if not game.push_san(san[len(game.moves)]):
                                    break
                            dirty = True
            if now - blink_t > 0.8:
                blink = not blink
                blink_t = now
                dirty = True
            if game is not None and dirty:
                self._render_board(game, 'w', (4, 6), None, None, flip, blink, names, status='TV')
                dirty = False
            time.sleep(0.03)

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
        game = chess.ChessGame()   # cached: forward = push, backward = rebuild (no O(n^2))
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
                    if game.push_san(san[idx]):
                        idx += 1
                        dirty = True
            if 'A' in pr or (self.btn.held('A') and self.btn.repeat('A')):
                if idx > 0:
                    idx -= 1
                    game = chess.ChessGame()
                    for m in san[:idx]:
                        if not game.push_san(m):
                            break
                    dirty = True
            if 'S' in pr:  # auto-play to end
                if idx < len(san):
                    game = chess.ChessGame()
                    for m in san:
                        if not game.push_san(m):
                            break
                    idx = len(san)
                    dirty = True
            now = monotonic()
            if now - blink_t > 0.8:
                blink = not blink
                blink_t = now
                dirty = True
            if dirty:
                self._render_board(game, 'w', (4, 6), None, None, flip, blink, names,
                                   status='%s %d/%d' % (headers.get('Result', '*'), idx, len(san)))
                dirty = False
            time.sleep(0.02)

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


def main(disp=None):
    a = App(disp)
    a.boot()
    a.menu_loop()
