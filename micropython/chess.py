# chess.py - pure-Python chess engine (MicroPython, no dependencies).
# Board state: [board(64 list, index = rank*8+file, rank 0 = rank 8),
#               active color 'w'/'b', castling string, ep square or -1,
#               halfmove clock, fullmove number]
# Move tuple: (frm, to, promo(''/'q'/'r'/'b'/'n'), flag)  flag: 0 normal,
#             1 double pawn push, 2 en passant, 3 castle.
STARTPOS = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'

KNIGHT_D = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
KING_D = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
ROOK_D = ((1, 0), (-1, 0), (0, 1), (0, -1))
BISHOP_D = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def sq(f, r):
    return r * 8 + f


def sq_name(s):
    return chr(ord('a') + (s & 7)) + str(8 - (s >> 3))


def name_sq(s):
    return ord(s[0]) - 97 + (8 - int(s[1])) * 8


def parse_fen(fen):
    if fen == 'startpos':  # lichess sends initialFen:'startpos'
        fen = STARTPOS
    a = fen.split()
    board = [''] * 64
    rows = a[0].split('/')
    for r in range(8):
        f = 0
        for ch in rows[r] if r < len(rows) else '':
            if ch.isdigit():
                f += int(ch)
            else:
                if f < 8:
                    board[r * 8 + f] = ch
                f += 1
    active = a[1] if len(a) > 1 and a[1] in ('w', 'b') else 'w'
    castling = a[2] if len(a) > 2 else '-'
    ep = a[3] if len(a) > 3 else '-'
    epsq = name_sq(ep) if ep != '-' and len(ep) == 2 else -1
    half = int(a[4]) if len(a) > 4 and a[4].isdigit() else 0
    full = int(a[5]) if len(a) > 5 and a[5].isdigit() else 1
    return [board, active, castling, epsq, half, full]


def to_fen(st):
    board = st[0]
    rows = []
    for r in range(8):
        c = ''
        empty = 0
        for f in range(8):
            p = board[r * 8 + f]
            if p:
                if empty:
                    c += str(empty)
                    empty = 0
                c += p
            else:
                empty += 1
        if empty:
            c += str(empty)
        rows.append(c)
    ep = '-' if st[3] < 0 else sq_name(st[3])
    return '%s %s %s %s %d %d' % ('/'.join(rows), st[1], st[2], ep, st[4], st[5])


def attacked(b, tsq, by_white):
    """Is square tsq attacked by the given side?"""
    f, r = tsq & 7, tsq >> 3
    pr = r + 1 if by_white else r - 1
    pawn = 'P' if by_white else 'p'
    if 0 <= pr < 8:
        for df in (-1, 1):
            ff = f + df
            if 0 <= ff < 8 and b[sq(ff, pr)] == pawn:
                return True
    knight = 'N' if by_white else 'n'
    for df, dr in KNIGHT_D:
        ff, rr = f + df, r + dr
        if 0 <= ff < 8 and 0 <= rr < 8 and b[sq(ff, rr)] == knight:
            return True
    king = 'K' if by_white else 'k'
    for df, dr in KING_D:
        ff, rr = f + df, r + dr
        if 0 <= ff < 8 and 0 <= rr < 8 and b[sq(ff, rr)] == king:
            return True
    rq = ('R', 'Q') if by_white else ('r', 'q')
    for df, dr in ROOK_D:
        ff, rr = f + df, r + dr
        while 0 <= ff < 8 and 0 <= rr < 8:
            p = b[sq(ff, rr)]
            if p:
                if p in rq:
                    return True
                break
            ff += df
            rr += dr
    bq = ('B', 'Q') if by_white else ('b', 'q')
    for df, dr in BISHOP_D:
        ff, rr = f + df, r + dr
        while 0 <= ff < 8 and 0 <= rr < 8:
            p = b[sq(ff, rr)]
            if p:
                if p in bq:
                    return True
                break
            ff += df
            rr += dr
    return False


def pseudo_moves(st):
    """All pseudo-legal moves for the side to move."""
    promo = 'qrbn'
    board, active, castling, ep = st[0], st[1], st[2], st[3]
    white = active == 'w'
    out = []
    for d in range(64):
        p = board[d]
        if not p or p.isupper() != white:
            continue
        f, r = d & 7, d >> 3
        k = p.upper()
        if k == 'P':
            dr = -1 if white else 1
            start = 6 if white else 1
            last = 0 if white else 7
            rr = r + dr
            if 0 <= rr < 8:
                t = sq(f, rr)
                if not board[t]:
                    if rr == last:
                        for pr in promo:
                            out.append((d, t, pr, 0))
                    else:
                        out.append((d, t, '', 0))
                        if r == start and not board[sq(f, r + 2 * dr)]:
                            out.append((d, sq(f, r + 2 * dr), '', 1))
                for df in (-1, 1):
                    ff = f + df
                    if 0 <= ff < 8:
                        t = sq(ff, rr)
                        tp = board[t]
                        if tp and tp.isupper() != white:
                            if rr == last:
                                for pr in promo:
                                    out.append((d, t, pr, 0))
                            else:
                                out.append((d, t, '', 0))
                        elif t == ep and ep >= 0:
                            out.append((d, t, '', 2))
        elif k == 'N' or k == 'K':
            for df, dr in KNIGHT_D if k == 'N' else KING_D:
                ff, rr = f + df, r + dr
                if 0 <= ff < 8 and 0 <= rr < 8:
                    t = sq(ff, rr)
                    tp = board[t]
                    if not tp or tp.isupper() != white:
                        out.append((d, t, '', 0))
        else:
            dirs = ()
            if k == 'R':
                dirs = ROOK_D
            elif k == 'B':
                dirs = BISHOP_D
            else:
                dirs = ROOK_D + BISHOP_D
            for df, dr in dirs:
                ff, rr = f + df, r + dr
                while 0 <= ff < 8 and 0 <= rr < 8:
                    t = sq(ff, rr)
                    tp = board[t]
                    if not tp:
                        out.append((d, t, '', 0))
                    else:
                        if tp.isupper() != white:
                            out.append((d, t, '', 0))
                        break
                    ff += df
                    rr += dr
        if k == 'K':
            home = sq(4, 7) if white else sq(4, 0)
            if d == home:
                enemy = not white
                kside = 'K' if white else 'k'
                qside = 'Q' if white else 'Q'
                qcastle = 'Q' if white else 'q'
                if kside in castling and not board[sq(5, r)] and not board[sq(6, r)] \
                   and not attacked(board, home, enemy) and not attacked(board, sq(5, r), enemy) \
                   and not attacked(board, sq(6, r), enemy):
                    out.append((home, sq(6, r), '', 3))
                if qcastle in castling and not board[sq(3, r)] and not board[sq(2, r)] and not board[sq(1, r)] \
                   and not attacked(board, home, enemy) and not attacked(board, sq(3, r), enemy) \
                   and not attacked(board, sq(2, r), enemy):
                    out.append((home, sq(2, r), '', 3))
    return out


def apply_move(st, mv):
    board = st[0][:]
    frm, to, promo, flag = mv
    active, castling, ep, half, full = st[1], st[2], st[3], st[4], st[5]
    p = board[frm]
    white = p.isupper()
    captured = board[to]
    if flag == 2:  # en passant: remove the captured pawn
        cap = sq(to & 7, frm >> 3)
        captured = board[cap]
        board[cap] = ''
    board[to] = promo.upper() if promo and white else promo.lower() if promo else p
    board[frm] = ''
    if flag == 3:  # castle: move the rook
        r = frm >> 3
        if to & 7 == 6:
            board[sq(5, r)] = board[sq(7, r)]
            board[sq(7, r)] = ''
        else:
            board[sq(3, r)] = board[sq(0, r)]
            board[sq(0, r)] = ''
    if castling != '-':
        if p == 'K':
            castling = castling.replace('K', '').replace('Q', '')
        elif p == 'k':
            castling = castling.replace('k', '').replace('q', '')
        for corner, right in ((sq(7, 7), 'K'), (sq(0, 7), 'Q'), (sq(7, 0), 'k'), (sq(0, 0), 'q')):
            if frm == corner or to == corner:
                castling = castling.replace(right, '')
        if castling == '':
            castling = '-'
    epsq = (frm + to) // 2 if flag == 1 else -1
    half = 0 if p.upper() == 'P' or captured else half + 1
    if active == 'b':
        full += 1
    return [board, 'b' if active == 'w' else 'w', castling, epsq, half, full]


def legal_moves(st):
    out = []
    white = st[1] == 'w'
    enemy = not white
    for mv in pseudo_moves(st):
        ns = apply_move(st, mv)
        ksq = ns[0].index('K' if white else 'k')
        if not attacked(ns[0], ksq, enemy):
            out.append(mv)
    return out


def in_check(st):
    white = st[1] == 'w'
    ksq = st[0].index('K' if white else 'k')
    return attacked(st[0], ksq, not white), ksq


def outcome(st):
    """('mate'/'stalemate'/'draw50'/'insufficient', winner or None) or None if game continues."""
    chk, _ = in_check(st)
    if not legal_moves(st):
        if chk:
            return 'mate', 'b' if st[1] == 'w' else 'w'
        return 'stalemate', None
    if st[4] >= 100:
        return 'draw50', None
    pieces = [p for p in st[0] if p]
    if all(p.upper() in ('K', 'B', 'N') for p in pieces):
        # unzureichendes Material: keine Bauern/Tuerme/Damen, pro Seite hoechstens
        # 1 Leichtfigur (KBvK, KNvK, KBvKB, KBvKN ja; KNNvK nein - Matt moeglich)
        wmin = sum(1 for p in pieces if p.isupper() and p != 'K')
        bmin = sum(1 for p in pieces if p.islower() and p != 'k')
        if wmin <= 1 and bmin <= 1:
            return 'insufficient', None
    return None


def uci_of(mv):
    return sq_name(mv[0]) + sq_name(mv[1]) + mv[2]


def parse_uci(st, u):
    if len(u) < 4:
        return None
    try:
        frm = name_sq(u[0:2])
        to = name_sq(u[2:4])
    except Exception:
        return None
    promo = u[4].lower() if len(u) > 4 else ''
    for mv in legal_moves(st):
        if mv[0] == frm and mv[1] == to and mv[2] == promo:
            return mv
    if promo == '':
        for mv in legal_moves(st):
            if mv[0] == frm and mv[1] == to and mv[2] == 'q':
                return mv
    return None


def san_of(st, mv):
    frm, to, promo, flag = mv
    board = st[0]
    p = board[frm]
    kind = p.upper()
    if flag == 3:
        s = 'O-O' if to & 7 == 6 else 'O-O-O'
    else:
        s = ''
        if kind != 'P':
            s += kind
            others = [m for m in legal_moves(st) if m[1] == to and m[0] != frm and board[m[0]] == p]
            if others:
                same_file = any(m[0] & 7 == frm & 7 for m in others)
                same_rank = any(m[0] >> 3 == frm >> 3 for m in others)
                if not same_file:
                    s += chr(ord('a') + (frm & 7))
                elif not same_rank:
                    s += str(8 - (frm >> 3))
                else:
                    s += sq_name(frm)
        if board[to] or flag == 2:
            if kind == 'P':
                s += chr(ord('a') + (frm & 7))
            s += 'x'
        s += sq_name(to)
        if promo:
            s += '=' + promo.upper()
    ns = apply_move(st, mv)
    chk, _ = in_check(ns)
    if chk:
        s += '#' if not legal_moves(ns) else '+'
    return s


def san_to_move(st, token):
    suffix = '+#?!'
    want = token.strip().rstrip(suffix).replace('0', 'O')
    for mv in legal_moves(st):
        if san_of(st, mv).rstrip(suffix) == want:
            return mv
    return None


class ChessGame:
    def __init__(self, fen=STARTPOS):
        self.initial_fen = fen if fen != 'startpos' else STARTPOS
        self.st = parse_fen(self.initial_fen)
        self.moves = []

    @property
    def board(self):
        return self.st[0]

    @property
    def active(self):
        return self.st[1]

    def fen(self):
        return to_fen(self.st)

    def push_uci(self, u):
        mv = parse_uci(self.st, u)
        if mv is None:
            return False
        self.st = apply_move(self.st, mv)
        self.moves.append(u if u[4:5] else uci_of(mv))
        return True

    def push_san(self, token):
        mv = san_to_move(self.st, token)
        if mv is None:
            return False
        self.st = apply_move(self.st, mv)
        self.moves.append(uci_of(mv))
        return True

    def set_moves(self, moves):
        """Sync with a full UCI move list (idempotent)."""
        moves = [m for m in moves if m]
        if len(moves) >= len(self.moves) and moves[:len(self.moves)] == self.moves:
            for u in moves[len(self.moves):]:
                if not self.push_uci(u):
                    self.rebuild(moves)
                    return
        else:
            self.rebuild(moves)

    def rebuild(self, moves=None):
        moves = moves if moves is not None else self.moves
        self.st = parse_fen(self.initial_fen)
        self.moves = []
        for u in moves:
            if not self.push_uci(u):
                break

    def legal(self):
        return legal_moves(self.st)

    def check_sq(self):
        chk, ksq = in_check(self.st)
        return ksq if chk else -1


def pgn_moves(pgn):
    """Extract SAN move tokens from a PGN movetext (strips headers, comments,
    variations, NAGs, move numbers, results)."""
    # ';' Zeilenkommentare: ab ';' bis Zeilenende verwerfen (vor dem Tokenisieren,
    # damit Klammern im Kommentar das Variations-Tracking nicht stoeren)
    pgn = '\n'.join(l.split(';', 1)[0] for l in pgn.split('\n'))
    out = []
    chars = []
    depth = 0
    i = 0
    while i < len(pgn):
        c = pgn[i]
        if c == '{':
            j = pgn.find('}', i)
            i = j + 1 if j >= 0 else len(pgn)
            continue
        if c == '(':
            depth += 1
            i += 1
            continue
        if c == ')':
            depth = max(0, depth - 1)
            i += 1
            continue
        if depth == 0:
            chars.append(c)
        i += 1
    text = ''.join(chars)
    lines = [l for l in text.split('\n') if not l.strip().startswith('[')]
    text = ' '.join(lines)
    for tok in text.split():
        t = tok.strip()
        if not t:
            continue
        if t in ('1-0', '0-1', '1/2-1/2', '*'):
            continue
        if t.startswith('$'):
            continue
        # Zugnummern ohne Leerzeichen ("1.e4", "1...e5"): fuehrende Ziffern/Punkte strippen
        t = t.lstrip('0123456789.')
        if t.endswith('...') or t.endswith('..'):
            t = t.rstrip('.')
        if t:
            out.append(t)
    return out


def pgn_games(pgn_text):
    """Split a multi-game PGN export into (headers dict, san moves list) per game."""
    games = []
    if '[Event ' not in pgn_text:
        # headerloses PGN: gesamter Text ist eine einzige Partie (Header {})
        return [({}, pgn_moves(pgn_text))]
    chunks = pgn_text.split('[Event ')
    for ch in chunks[1:]:
        headers = {}
        movetext = ''
        body = '[Event ' + ch
        lines = body.split('\n')
        i = 0
        while i < len(lines) and lines[i].strip().startswith('['):
            ln = lines[i].strip()
            try:
                k, v = ln[1:-1].split(' ', 1)
                headers[k] = v.strip('"')
            except Exception:
                pass
            i += 1
        movetext = '\n'.join(lines[i:])
        games.append((headers, pgn_moves(movetext)))
    return games


def perft(st, d):
    if d == 0:
        return 1
    n = 0
    for mv in legal_moves(st):
        n += perft(apply_move(st, mv), d - 1)
    return n


# ---- perf: compile the move-gen hot path to native code on MicroPython ----
# (guarded: on CPython the tests keep the plain Python versions; if a function
#  uses something the native emitter does not support, it stays Python)
try:
    import micropython as _mp
    attacked = _mp.native(attacked)
    pseudo_moves = _mp.native(pseudo_moves)
    apply_move = _mp.native(apply_move)
    legal_moves = _mp.native(legal_moves)
    in_check = _mp.native(in_check)
except Exception:
    pass
