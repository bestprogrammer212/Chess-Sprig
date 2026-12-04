# Sprig Lichess Client - clean single-file build for Hack Club Sprig (RP2040 Pico W, CircuitPython 10.x)
# TOKEN below = Lichess PAT (https://lichess.org/account/oauth/token, scope board:play)
# Copy this file as code.py + wifi.json {"ssid":...,"password":...} onto CIRCUITPY, then reset.
# Libs: circup install adafruit_st7735r adafruit_display_text
TOKEN = 'lip_YOUR_TOKEN_HERE'   # <-- your token here
HOST = 'lichess.org'
import time, json, gc
try:
    import board, busio, displayio, digitalio, terminalio, wifi, socketpool, ssl
    from fourwire import FourWire
    from adafruit_st7735r import ST7735R
    from adafruit_display_text import label
    CIRCUITPY = True
except ImportError:
    CIRCUITPY = False

# palette indices
C_OUTLINE, C_WFILL, C_WSHADE, C_BFILL, C_BSHADE = 5, 1, 2, 3, 4
C_LIGHT, C_DARK, C_LIGHT_HL, C_DARK_HL, C_LIGHT_CHK, C_DARK_CHK = 6, 7, 8, 9, 10, 11
C_TEXT, C_ACCENT, C_DIM, C_YELLOW, C_PANEL, C_BOX, C_RED, C_CURSOR, C_DOT_L, C_DOT_D = 12, 11, 13, 8, 5, 13, 12, 14, 15, 15
PALETTE_HEX = {5: 0x000000, 1: 0xF8F8F8, 2: 0xB0B0B0, 3: 0x232323, 4: 0x585858,
               6: 0xE8D8B0, 7: 0x7A5A30, 8: 0xF0E060, 9: 0xFFF0C0, 10: 0xD05050,
               11: 0xE0A040, 12: 0xF0F0F0, 13: 0x404040, 14: 0x60C0FF, 15: 0x30A030}
# engine constants
_A, _B, _D, _C, _E, _F, _T, _X, _b, _c, _d, _t = None, True, False, 'w', 'b', 'K', 'P', 'Q', ' ', 'k', 'q', 'mate'
_U, _i, _L = 'utf-8', 'ignore', b''
STARTPOS = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'

KNIGHT_D = (1,2),(2,1),(2,-1),(1,-2),(-1,-2),(-2,-1),(-2,1),(-1,2)
KING_D = (1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)
ROOK_D = (1,0),(-1,0),(0,1),(0,-1)
BISHOP_D = (1,1),(1,-1),(-1,1),(-1,-1)
QUEEN_D = KING_D + ROOK_D + BISHOP_D
# ---------------- chess engine (perft-tested, unchanged) ----------------
def sq(f,r):return r*8+f
def sq_name(s):return chr(ord('a')+(s&7))+str(8-(s>>3))
def name_sq(s):return ord(s[0])-97+(8-int(s[1]))*8
def parse_fen(fen):
	A=fen.split();F=['']*64;G=A[0].split('/')
	for C in range(8):
		B=0
		for D in G[C]if C<len(G)else'':
			if D.isdigit():B+=int(D)
			else:
				if B<8:F[C*8+B]=D
				B+=1
	H=A[1]if len(A)>1 and A[1]in(_C,_E)else _C;I=A[2]if len(A)>2 else'-';E=A[3]if len(A)>3 else'-';J=name_sq(E)if E!='-'and len(E)==2 else-1;K=int(A[4])if len(A)>4 and A[4].isdigit()else 0;L=int(A[5])if len(A)>5 and A[5].isdigit()else 1;return[F,H,I,J,K,L]
def to_fen(st):
	A=st;F=A[0];D=[]
	for G in range(8):
		C='';B=0
		for H in range(8):
			E=F[G*8+H]
			if E:
				if B:C+=str(B);B=0
				C+=E
			else:B+=1
		if B:C+=str(B)
		D.append(C)
	I='-'if A[3]<0 else sq_name(A[3]);return'%s %s %s %s %d %d'%('/'.join(D),A[1],A[2],I,A[4],A[5])
def attacked(b,tsq,by_white):
	E=by_white;G=tsq&7;F=tsq>>3;I=F+1 if E else F-1;J=_T if E else'p'
	if 0<=I<8:
		for C in(-1,1):
			A=G+C
			if 0<=A<8 and b[sq(A,I)]==J:return _B
	K='N'if E else'n'
	for(C,D)in KNIGHT_D:
		A=G+C;B=F+D
		if 0<=A<8 and 0<=B<8 and b[sq(A,B)]==K:return _B
	L=_F if E else _c
	for(C,D)in KING_D:
		A=G+C;B=F+D
		if 0<=A<8 and 0<=B<8 and b[sq(A,B)]==L:return _B
	M=('R',_X)if E else('r',_d)
	for(C,D)in ROOK_D:
		A=G+C;B=F+D
		while 0<=A<8 and 0<=B<8:
			H=b[sq(A,B)]
			if H:
				if H in M:return _B
				break
			A+=C;B+=D
	N=('B',_X)if E else(_E,_d)
	for(C,D)in BISHOP_D:
		A=G+C;B=F+D
		while 0<=A<8 and 0<=B<8:
			H=b[sq(A,B)]
			if H:
				if H in N:return _B
				break
			A+=C;B+=D
	return _D
def pseudo_moves(st):
	V='qrbn';A,W,S,T=st[0],st[1],st[2],st[3];G=W==_C;E=[]
	for D in range(64):
		Q=A[D]
		if not Q or Q.isupper()!=G:continue
		L=D&7;B=D>>3;K=Q.upper()
		if K==_T:
			I=-1 if G else 1;X=6 if G else 1;U=0 if G else 7;F=B+I
			if 0<=F<8:
				C=sq(L,F)
				if not A[C]:
					if F==U:
						for R in V:E.append((D,C,R,0))
					else:
						E.append((D,C,'',0))
						if B==X and not A[sq(L,B+2*I)]:E.append((D,sq(L,B+2*I),'',1))
				for M in(-1,1):
					H=L+M
					if 0<=H<8:
						C=sq(H,F);J=A[C]
						if J and J.isupper()!=G:
							if F==U:
								for R in V:E.append((D,C,R,0))
							else:E.append((D,C,'',0))
						elif C==T and T>=0:E.append((D,C,'',2))
		elif K=='N'or K==_F:
			for(M,I)in KNIGHT_D if K=='N'else KING_D:
				H=L+M;F=B+I
				if 0<=H<8 and 0<=F<8:
					C=sq(H,F);J=A[C]
					if not J or J.isupper()!=G:E.append((D,C,'',0))
		else:
			P=()
			if K=='R':P=ROOK_D
			elif K=='B':P=BISHOP_D
			else:P=ROOK_D+BISHOP_D
			for(M,I)in P:
				H=L+M;F=B+I
				while 0<=H<8 and 0<=F<8:
					C=sq(H,F);J=A[C]
					if not J:E.append((D,C,'',0))
					else:
						if J.isupper()!=G:E.append((D,C,'',0))
						break
					H+=M;F+=I
		if K==_F:
			O=sq(4,7)if G else sq(4,0)
			if D==O:
				N=not G;Y=_F if G else _c;Z=_X if G else _d
				if Y in S and not A[sq(5,B)]and not A[sq(6,B)]and not attacked(A,O,N)and not attacked(A,sq(5,B),N)and not attacked(A,sq(6,B),N):E.append((O,sq(6,B),'',3))
				if Z in S and not A[sq(3,B)]and not A[sq(2,B)]and not A[sq(1,B)]and not attacked(A,O,N)and not attacked(A,sq(3,B),N)and not attacked(A,sq(2,B),N):E.append((O,sq(2,B),'',3))
	return E

def apply_move(st,mv):
	C=st;A=C[0][:];D,E,H,I=mv;K,P,T,J,L=C[1],C[2],C[3],C[4],C[5];G=A[D];Q=G.isupper();M=A[E]
	if I==2:N=sq(E&7,D>>3);M=A[N];A[N]=''
	A[E]=H.upper()if H and Q else H.lower()if H else G;A[D]=''
	if I==3:
		F=D>>3
		if E&7==6:A[sq(5,F)]=A[sq(7,F)];A[sq(7,F)]=''
		else:A[sq(3,F)]=A[sq(0,F)];A[sq(0,F)]=''
	B=P
	if G==_F:B=B.replace(_F,'').replace(_X,'')
	elif G==_c:B=B.replace(_c,'').replace(_d,'')
	for(O,R)in((sq(7,7),_F),(sq(0,7),_X),(sq(7,0),_c),(sq(0,0),_d)):
		if D==O or E==O:B=B.replace(R,'')
	if B=='':B='-'
	S=(D+E)//2 if I==1 else-1;J=0 if G.upper()==_T or M else J+1
	if K==_E:L+=1
	return[A,_E if K==_C else _C,B,S,J,L]
def legal_moves(st):
	A=[];B=st[1]==_C;E=not B
	for C in pseudo_moves(st):
		D=apply_move(st,C);F=D[0].index(_F if B else _c)
		if not attacked(D[0],F,E):A.append(C)
	return A
def in_check(st):A=st[1]==_C;B=st[0].index(_F if A else _c);return attacked(st[0],B,not A),B
def outcome(st):
	C='insufficient';A=st;D,E=in_check(A)
	if not legal_moves(A):
		if D:return _t,_E if A[1]==_C else _C
		return _AX,_A
	if A[4]>=100:return'draw50',_A
	B=[A for A in A[0]if A]
	if all(A.upper()in(_F,'B','N')for A in B):
		if len(B)<=3:return C,_A
		if len(B)==4 and all(A.upper()in(_F,'B')for A in B):return C,_A
def uci_of(mv):return sq_name(mv[0])+sq_name(mv[1])+mv[2]
def parse_uci(st,u):
	if len(u)<4:return
	try:B=name_sq(u[0:2]);C=name_sq(u[2:4])
	except Exception:return
	D=u[4].lower()if len(u)>4 else''
	for A in legal_moves(st):
		if A[0]==B and A[1]==C and A[2]==D:return A
	if D=='':
		for A in legal_moves(st):
			if A[0]==B and A[1]==C and A[2]==_d:return A
def san_of(st,mv):
	B,C,G,H=mv;D=st[0];I=D[B];E=I.upper()
	if H==3:A='O-O'if C&7==6 else'O-O-O'
	else:
		A=''
		if E!=_T:
			A+=E;F=[A for A in legal_moves(st)if A[1]==C and A[0]!=B and D[A[0]]==I]
			if F:
				K=any(A[0]&7==B&7 for A in F);L=any(A[0]>>3==B>>3 for A in F)
				if not K:A+=chr(ord('a')+(B&7))
				elif not L:A+=str(8-(B>>3))
				else:A+=sq_name(B)
		if D[C]or H==2:
			if E==_T:A+=chr(ord('a')+(B&7))
			A+='x'
		A+=sq_name(C)
		if G:A+='='+G.upper()
	J=apply_move(st,mv);M,N=in_check(J)
	if M:A+='#'if not legal_moves(J)else'+'
	return A
def san_to_move(st,token):
	B='+#?!';C=token.strip().rstrip(B).replace('0','O')
	for A in legal_moves(st):
		if san_of(st,A).rstrip(B)==C:return A
class ChessGame:
	def __init__(A,fen=STARTPOS):A.initial_fen=fen;A.st=parse_fen(fen);A.moves=[]
	@property
	def board(self):return self.st[0]
	@property
	def active(self):return self.st[1]
	def fen(A):return to_fen(A.st)
	def push_uci(A,u):
		B=parse_uci(A.st,u)
		if B is _A:return _D
		A.st=apply_move(A.st,B);A.moves.append(u if u[4:5]else uci_of(B));return _B
	def push_san(A,token):
		B=san_to_move(A.st,token)
		if B is _A:return _D
		A.st=apply_move(A.st,B);A.moves.append(uci_of(B));return _B
	def set_moves(A,moves):
		B=moves;B=[A for A in B if A]
		if len(B)>=len(A.moves)and B[:len(A.moves)]==A.moves:
			for C in B[len(A.moves):]:
				if not A.push_uci(C):A.rebuild(B);return
		else:A.rebuild(B)
	def rebuild(A,moves=_A):
		B=moves;A.st=parse_fen(A.initial_fen);A.moves=[]
		for C in B if B is not _A else A.moves:
			if not A.push_uci(C):break
	def legal(A):return legal_moves(A.st)
	def check_sq(A):B,C=in_check(A.st);return C if B else-1
def pgn_moves(pgn):
	C=pgn;G=[];H=[];D=0;B=0
	while B<len(C):
		E=C[B]
		if E=='{':I=C.find('}',B);B=I+1 if I>=0 else len(C);continue
		if E=='(':D+=1;B+=1;continue
		if E==')':D=max(0,D-1);B+=1;continue
		if D==0:H.append(E)
		B+=1
	F=''.join(H);J=[A for A in F.split('\n')if not A.strip().startswith('[')];F=_b.join(J)
	for K in F.split():
		A=K.strip()
		if not A:continue
		if A in('1-0','0-1','1/2-1/2','*'):continue
		if A.startswith('$'):continue
		if A.rstrip('.').isdigit()and set(A)<=set('0123456789.'):continue
		if A.endswith('...')or A.endswith('..'):A=A.rstrip('.')
		if A:G.append(A)
	return G

def perft(st,d):
	if d==0:return 1
	A=0
	for B in legal_moves(st):A+=perft(apply_move(st,B),d-1)
	return A
TILE=16
def draw_sprite(piece,px,py):draw_piece(piece,px,py)

# ---------------- display ----------------
DISP = BMP = GRP = None
def init_display():
    global DISP, BMP, GRP
    if hasattr(board, 'DISPLAY'):
        DISP = board.DISPLAY
    else:
        try:
            spi = busio.SPI(board.GP18, board.GP19, board.GP16)
        except ValueError:
            displayio.release_displays()
            spi = busio.SPI(board.GP18, board.GP19, board.GP16)
        try:
            bl = digitalio.DigitalInOut(board.GP17)
            bl.direction = digitalio.Direction.OUTPUT
            bl.value = True
        except Exception as e:
            print('backlight:', e)
        DISP = ST7735R(FourWire(spi, command=board.GP22, chip_select=board.GP20, reset=board.GP26),
                       width=160, height=128, rotation=270)
    try: DISP.auto_refresh = False
    except Exception: pass
    try: DISP.brightness = 1.0
    except Exception: pass
    BMP = displayio.Bitmap(160, 128, 16)
    pal = displayio.Palette(16)
    for k, v in PALETTE_HEX.items(): pal[k] = v
    GRP = displayio.Group()
    GRP.append(displayio.TileGrid(BMP, pixel_shader=pal))
    try: DISP.root_group = GRP
    except AttributeError: DISP.show(GRP)
    return DISP

def refresh():
    try: DISP.refresh()
    except Exception: pass

def fill_screen(c): BMP.fill(c)

class Txt:
    def __init__(self, x, y, color, text=''):
        self.l = label.Label(terminalio.FONT, text=text, color=PALETTE_HEX.get(color, color), x=x, y=y)
        GRP.append(self.l)
    def set(self, s):
        if self.l.text != s: self.l.text = s
    def kill(self):
        try: GRP.remove(self.l)
        except Exception: pass

# ---------------- vector piece glyphs (no sprite RAM) ----------------
def _px(x, y, c):
    if 0 <= x < 160 and 0 <= y < 128: BMP[y * 160 + x] = c
def _rect(x, y, w, h, c):
    for j in range(y, y + h):
        for i in range(x, x + w): _px(i, j, c)
def draw_piece(pc, px, py):
    white = pc.isupper()
    o = C_OUTLINE; f = C_WFILL if white else C_BFILL
    u = pc.upper()
    _rect(px + 3, py + 11, 10, 3, o); _rect(px + 4, py + 12, 8, 1, f)
    if u == 'P':
        _rect(px + 5, py + 4, 6, 6, o); _rect(px + 6, py + 5, 4, 4, f)
    elif u == 'R':
        _rect(px + 4, py + 3, 3, 3, o); _rect(px + 9, py + 3, 3, 3, o); _rect(px + 4, py + 5, 8, 5, o); _rect(px + 5, py + 6, 6, 3, f)
    elif u == 'N':
        _rect(px + 4, py + 3, 4, 8, o); _rect(px + 8, py + 5, 4, 4, o); _rect(px + 5, py + 4, 3, 5, f); _rect(px + 8, py + 6, 2, 2, f)
    elif u == 'B':
        _rect(px + 6, py + 2, 4, 2, o)
        for i in range(5): _rect(px + 5 + (i // 2), py + 4 + i, 6 - (i // 2) * 2, 1, o)
        _rect(px + 6, py + 9, 4, 2, f)
    elif u == 'Q':
        _rect(px + 3, py + 2, 3, 3, o); _rect(px + 7, py + 1, 3, 4, o); _rect(px + 11, py + 2, 3, 3, o)
        _rect(px + 3, py + 5, 11, 5, o); _rect(px + 4, py + 6, 9, 3, f)
    elif u == 'K':
        _rect(px + 7, py + 1, 2, 4, o); _rect(px + 5, py + 2, 6, 2, o); _rect(px + 4, py + 5, 8, 5, o); _rect(px + 5, py + 6, 6, 3, f)

# ---------------- input ----------------
BUTTON_PINS = {'W': 6, 'S': 7, 'A': 8, 'D': 9, 'I': 10, 'J': 11, 'K': 12, 'L': 13}
class Input:
    def __init__(self):
        self.pins = {}; self.prev = {}; self.t0 = {}
        for name, pin in BUTTON_PINS.items():
            b = digitalio.DigitalInOut(getattr(board, 'GP%d' % pin))
            b.direction = digitalio.Direction.INPUT; b.pull = digitalio.Pull.UP
            self.pins[name] = b; self.prev[name] = False; self.t0[name] = None
    def update(self):
        for n, b in self.pins.items():
            down = not b.value
            if down and not self.prev[n]: self.t0[n] = time.monotonic()
            if not down: self.t0[n] = None
            self.prev[n] = down
    def down(self, n): return self.prev.get(n, False)
    def edge(self, n): return self.down(n) and self.t0.get(n) is not None and self.t0[n] == self.t0.get(n)
    def rep(self, n, delay=.35, rate=.09):
        if not self.down(n): return False
        t = self.t0.get(n)
        if t is None: return False
        el = time.monotonic() - t
        return el >= delay and (el - delay) % rate < .05
    def hold(self, n, secs):
        t = self.t0.get(n)
        return t is not None and time.monotonic() - t >= secs
    def clear(self):
        for n in self.pins: self.t0[n] = None if not self.prev[n] else self.t0[n]

INP = None
class Back(Exception): pass
def check_back():
    if INP.hold('L', 1.0): raise Back()

# ---------------- sound ----------------
class Sound:
    def __init__(self):
        self.ok = False; self.synth = None; self.st = None
        if not CIRCUITPY: return
        try:
            import audiobusio, audiomixer, synthio
            self.st = synthio
            i2s = audiobusio.I2SOut(board.GP10, board.GP11, board.GP9)
            try: mixer = audiomixer.Mixer(voice_count=1, sample_rate=22050, channel_count=1)
            except TypeError: mixer = audiomixer.Mixer(voice_count=1, sample_rate=22050, channel_count=1, bits_per_sample=8, samples_signed=True)
            for kw in ({}, {'bits_per_sample': 16, 'samples_signed': True}, {'bits_per_sample': 8, 'samples_signed': True}):
                try:
                    s = synthio.Synthesizer(sample_rate=22050, channel_count=1, **kw)
                    mixer.voice[0].play(s); self.synth = s; break
                except Exception: continue
            i2s.play(mixer); self.ok = True
        except Exception as e:
            print('audio init failed:', e)
    def tone(self, freq, dur=.07, vol=.3):
        if not self.ok: return
        try:
            st = self.st
            wave = getattr(st, 'WAVE_SQUARE', None) or st.WAVE_SINE
            env = st.Envelope(attack_time=.004, attack_level=vol, decay_time=max(.01, dur * .4), sustain_level=vol * .5, release_time=.03)
            self.synth.note_on(st.Note(freq, envelope=env, waveform=wave))
            time.sleep(dur); self.synth.note_off()
        except Exception: pass
    def play(self, name):
        if not self.ok: return
        if name == 'move': self.tone(520, .05, .25)
        elif name == 'select': self.tone(880, .045, .22)
        elif name == 'back': self.tone(440, .05, .22)
        elif name == 'error': self.tone(140, .2, .35)
        elif name == 'ok': self.tone(1046, .07, .3); self.tone(1318, .1, .3)
        elif name == 'boot':
            for f in (523, 659, 784, 1046): self.tone(f, .08, .28)

SND = None

# ---------------- wifi ----------------
WIFI_FILE = '/wifi.json'
def load_wifi():
    try:
        raw = open(WIFI_FILE, 'rb').read()
        if raw[:3] == b'\xef\xbb\xbf': raw = raw[3:]
        c = json.loads(raw.decode(_U, _i))
        return c.get('ssid'), c.get('password')
    except Exception as e:
        print('wifi.json read failed:', e)
        return None, None

def wifi_connected():
    try: return bool(wifi.radio.ipv4_address) or wifi.radio.ap_info is not None
    except Exception: return False

def _scan_ap(ssid):
    try:
        res = []
        try:
            for r in wifi.radio.start_scanning_networks(): res.append(r)
        except TypeError:
            wifi.radio.start_scanning_networks()
            res = list(getattr(wifi.radio, 'scan_results', []) or [])
        for r in res:
            try:
                if r.ssid.decode(_U, _i) == ssid: return r.channel, r.bssid
            except Exception: pass
    except Exception as e:
        print('scan failed:', e)
    return None, None

def connect_wifi(ssid, pw):
    print('wifi: connecting to %r ...' % ssid)
    try:
        if not wifi.radio.enabled:
            wifi.radio.enabled = True
            for _ in range(10):
                time.sleep(.5)
                if wifi.radio.enabled: break
        time.sleep(5.)
    except Exception as e:
        print('radio enable:', e)
    for attempt in range(4):
        if wifi_connected(): break
        gc.collect()
        print('wifi: attempt', attempt + 1)
        try:
            if attempt == 0: wifi.radio.connect(ssid, pw, timeout=30)
            elif attempt == 1:
                ch, bs = _scan_ap(ssid)
                print('wifi: scan ->', ch, bs)
                try: wifi.radio.connect(ssid, pw, timeout=30, channel=ch, bssid=bs)
                except TypeError: wifi.radio.connect(ssid, pw, timeout=30)
            else: wifi.radio.connect(ssid, pw)
        except Exception as e:
            print('wifi connect error:', e)
        t0 = time.monotonic(); pw_s = 60 + 15 * attempt
        while not wifi_connected() and time.monotonic() - t0 < pw_s:
            time.sleep(.5)
            if int(time.monotonic() - t0) % 5 == 0:
                try: print('wifi: poll ip =', wifi.radio.ipv4_address)
                except Exception: pass
        if wifi_connected(): break
        if attempt >= 1 and attempt < 3:
            try: wifi.radio.enabled = False; time.sleep(1); wifi.radio.enabled = True; time.sleep(5.)
            except Exception: pass
    if wifi_connected():
        print('wifi: CONNECTED, ip =', wifi.radio.ipv4_address)
        return True
    print('wifi: FAILED')
    return False

def wifi_setup():
    ssid, pw = load_wifi()
    if ssid is None:
        status_screen('No wifi.json', 'create it on CIRCUITPY', 4)
        return False
    if connect_wifi(ssid, pw): return True
    status_screen('WiFi failed', 'offline mode', 4)
    return False

# ---------------- RTC (Pico W has none -> TLS cert verify fails without it) ----------------
POOL = SSLCTX = None
def set_rtc():
    try:
        import rtc
        if rtc.RTC().datetime.tm_year >= 2024: return
    except Exception: pass
    try:
        s = POOL.socket(POOL.AF_INET, POOL.SOCK_DGRAM); s.settimeout(5)
        pkt = bytearray(48); pkt[0] = 0x1B
        s.sendto(bytes(pkt), ('216.239.35.0', 123))
        data, _ = s.recvfrom(48)
        import rtc
        secs = int.from_bytes(data[40:44], 'big') - 2208988800
        rtc.RTC().datetime = time.gmtime(secs)
        print('rtc set via NTP')
        return
    except Exception as e:
        print('ntp failed:', e)
    try:
        import rtc
        rtc.RTC().datetime = time.struct_time((2026, 12, 3, 12, 0, 0, 3, 337, 0))
        print('rtc set to fixed 2026-12-03')
    except Exception as e:
        print('rtc fixed failed:', e)

# ---------------- network ----------------
def make_sslctx():
    cands = []
    try: cands.append(ssl.create_default_context())
    except Exception as e: print('default ctx failed:', e)
    for ctx in cands:
        try:
            ctx.verify_mode = getattr(ssl, 'CERT_NONE', 0)
            print('ssl verify_mode =', ctx.verify_mode)
            return ctx
        except Exception as e:
            print('verify_mode not settable:', e)
    return cands[0]

def _doh(host):
    for ep in ('1.1.1.1', '8.8.8.8', '9.9.9.9'):
        for _ in range(3):
            try:
                gc.collect()
                s = POOL.socket(POOL.AF_INET, POOL.SOCK_STREAM)
                t = SSLCTX.wrap_socket(s)
                gc.collect(); t.connect((ep, 443)); t.settimeout(20)
                break
            except OSError as e:
                print('doh connect', ep, 'failed:', e)
                try: s.close()
                except Exception: pass
                if e.errno not in (113, 119, 110): raise
                time.sleep(2)
        else:
            continue
        t.write(('GET /dns-query?name=%s&type=A HTTP/1.1\r\nHost: cloudflare-dns.com\r\nAccept: application/dns-json\r\nConnection: close\r\n\r\n' % host).encode())
        r = Reader(t); r.line(); h = {}
        while True:
            l = r.line()
            if l == '': break
            k, _, v = l.partition(':'); h[k.strip().lower()] = v.strip()
        body = r.body(h, 20)
        try: t.close()
        except Exception: pass
        j = json.loads(body.decode(_U, _i))
        for an in j.get('Answer', []):
            if an.get('type') == 1: return (an['data'], 443)
    raise OSError(-2, 'doh: no A record for ' + host)

class Reader:
    def __init__(self, s): self.s = s; self.buf = b''
    def fill(self):
        d = self.s.recv(1024)
        if not d: raise EOFError('closed')
        self.buf += d
    def line(self):
        while True:
            i = self.buf.find(b'\n')
            if i >= 0:
                l = self.buf[:i]; self.buf = self.buf[i + 1:]
                return l.rstrip(b'\r').decode(_U, _i)
            self.fill()
    def read(self, n):
        while len(self.buf) < n: self.fill()
        d = self.buf[:n]; self.buf = self.buf[n:]; return d
    def body(self, headers, timeout=30):
        if 'chunked' in headers.get('transfer-encoding', '').lower():
            out = b''
            while True:
                sz = self.line()
                try: n = int(sz.split(';')[0].strip() or '0', 16)
                except Exception: n = 0
                if n == 0:
                    while self.line() != '': pass
                    break
                out += self.read(n); self.read(2)
            return out
        cl = headers.get('content-length')
        if cl: return self.read(int(cl))
        out = self.buf; self.buf = b''
        dl = time.monotonic() + timeout
        while time.monotonic() < dl:
            try:
                d = self.s.recv(1024)
                if not d: break
                out += d
            except OSError as e:
                if getattr(e, 'errno', None) in (110, 116, 11, 35): continue
                raise
        return out

def resolve(host):
    for _ in range(3):
        try: return POOL.getaddrinfo(host, 443, POOL.AF_INET, POOL.SOCK_STREAM)[0][-1]
        except OSError as e:
            print('dns failed:', e, getattr(wifi.radio, 'dns', None))
            gc.collect(); time.sleep(1)
    print('dns failed 3x, DoH fallback')
    return _doh(host)

def open_socket(timeout=30):
    addr = resolve(HOST)
    print('net: addr', addr)
    for _ in range(3):
        gc.collect()
        s = POOL.socket(POOL.AF_INET, POOL.SOCK_STREAM)
        try:
            t = SSLCTX.wrap_socket(s, server_hostname=HOST)
        except OSError:
            try: s.close()
            except Exception: pass
            gc.collect(); s = POOL.socket(POOL.AF_INET, POOL.SOCK_STREAM); t = SSLCTX.wrap_socket(s)
        try:
            t.connect(addr); t.settimeout(timeout)
            print('net: connected')
            return t
        except OSError as e:
            print('net: connect failed:', e)
            try: t.close()
            except Exception: pass
            if e.errno not in (113, 119, 110): raise
            time.sleep(2)
    raise OSError(113, 'connect failed after retries')

_last_req = 0.0
def request(method, path, body=None, timeout=30, stream=False):
    global _last_req
    dt = 1.05 - (time.monotonic() - _last_req)
    if dt > 0: time.sleep(dt)
    _last_req = time.monotonic()
    gc.collect()
    s = open_socket(timeout)
    try:
        req = [method + ' ' + path + ' HTTP/1.1', 'Host: ' + HOST, 'User-Agent: sprig-lichess/1.0',
               'Authorization: Bearer ' + TOKEN, 'Accept: application/json', 'Connection: close']
        b = body.encode() if isinstance(body, str) else body
        if b is not None:
            req += ['Content-Type: application/json', 'Content-Length: ' + str(len(b))]
        s.write(('\r\n'.join(req) + '\r\n\r\n').encode())
        if b: s.write(b)
        r = Reader(s)
        status = int(r.line().split()[1])
        h = {}
        while True:
            l = r.line()
            if l == '': break
            k, _, v = l.partition(':'); h[k.strip().lower()] = v.strip()
        if stream: return status, h, r, s
        data = r.body(h, timeout)
        try: s.close()
        except Exception: pass
        return status, h, data
    except Exception:
        try: s.close()
        except Exception: pass
        raise

def api_json(method, path, body=None, timeout=30):
    st, h, data = request(method, path, body=body, timeout=timeout)
    if st >= 400: raise OSError(st, data[:120])
    if not data: return None
    return json.loads(data.decode(_U, _i))

def api_get(path, **kw): return api_json('GET', path, **kw)
def api_post(path, body='', **kw): return api_json('POST', path, body=body, **kw)

# ---------------- UI ----------------
MENU_LABELS = []
def menu_hide():
    for t in MENU_LABELS: t.l.text = ''
    refresh()
def draw_menu(title, items, sel, footer=''):
    fill_screen(C_PANEL)
    n = len(items); A = 10
    top = max(0, min(sel - A // 2, n - A)) if n > A else 0
    need = 2 + min(A, n)
    while len(MENU_LABELS) < need: MENU_LABELS.append(Txt(4, 16, C_TEXT, ''))
    L = MENU_LABELS
    L[0].l.text = title[:25]; L[0].l.x = 2; L[0].l.y = 2; L[0].l.color = PALETTE_HEX[C_ACCENT]
    L[1].l.text = footer[:26]; L[1].l.x = 2; L[1].l.y = 118; L[1].l.color = PALETTE_HEX[C_DIM]
    for i in range(A):
        idx = top + i; t = L[2 + i]
        if idx >= n: t.l.text = ''; continue
        col = C_YELLOW if idx == sel else C_TEXT
        t.l.text = ('>' if idx == sel else ' ') + items[idx][:25]
        t.l.x = 4; t.l.y = 16 + i * 10; t.l.color = PALETTE_HEX[col]
    refresh()

def menu_select(title, items, footer='W/S choose  I ok  J back'):
    sel = 0
    while True:
        try: draw_menu(title, items, sel, footer)
        except Exception: gc.collect(); time.sleep(.1)
        INP.update(); check_back()
        if INP.rep('W'): sel = (sel - 1) % len(items); SND.play('move')
        elif INP.rep('S'): sel = (sel + 1) % len(items); SND.play('move')
        elif INP.down('I'): SND.play('select'); INP.clear(); menu_hide(); return sel
        elif INP.down('J'): SND.play('back'); INP.clear(); menu_hide(); return None
        INP.clear(); time.sleep(.03)

def status_screen(title, text, wait=2.5):
    fill_screen(C_PANEL)
    t1 = Txt(8, 50, C_ACCENT, title[:20]); t2 = Txt(8, 70, C_TEXT, text[:24])
    refresh(); time.sleep(wait)
    t1.kill(); t2.kill(); fill_screen(C_PANEL); refresh()

def splash():
    fill_screen(C_ACCENT); refresh(); time.sleep(.4)
    fill_screen(C_PANEL)
    t = Txt(28, 30, C_ACCENT, 'SPRIG'); t2 = Txt(20, 48, C_TEXT, 'lichess')
    refresh(); SND.play('boot'); time.sleep(.7)
    t.kill(); t2.kill(); fill_screen(C_PANEL); refresh()

# ---------------- board view ----------------
TILE = 16
class BoardView:
    def __init__(self, game, orient='w'):
        self.game = game; self.orient = orient
        self.cursor = sq(4, 4) if orient == 'w' else sq(4, 3)
        self.sel = -1; self.dots = {}; self.last_move = None; self.check_sq = -1
        self.anim = None; self.blink = True; self._blink_t = time.monotonic(); self.dirty = set()
        for c in range(10):
            for r in range(8): self.dirty.add((c, r))
        self.lab_top = Txt(128, 2, C_TEXT, ''); self.lab_bot = Txt(128, 96, C_TEXT, '')
        self.lab_move = Txt(128, 50, C_DIM, ''); self.lab_msg = Txt(128, 62, C_YELLOW, '')
        self.lab_clk_t = Txt(128, 12, C_TEXT, ''); self.lab_clk_b = Txt(128, 84, C_TEXT, '')
    def tile_of(self, s):
        f, r = s & 7, s >> 3
        return (f, r) if self.orient == 'w' else (7 - f, 7 - r)
    def sq_at(self, tx, ty):
        return ty * 8 + tx if self.orient == 'w' else (7 - ty) * 8 + (7 - tx)
    def mark(self, s):
        f, r = self.tile_of(s); self.dirty.add((f, r))
    def mark_all(self):
        for c in range(10):
            for r in range(8): self.dirty.add((c, r))
    def _fill_tile(self, tx, ty, c):
        x, y = tx * TILE, ty * TILE
        for j in range(TILE):
            base = (y + j) * 160 + x
            for i in range(TILE): BMP[base + i] = c
    def draw_tile(self, tx, ty):
        if tx >= 8: self._fill_tile(tx, ty, C_PANEL); return
        s = self.sq_at(tx, ty); f, r = s & 7, s >> 3
        light = (f + r) % 2 == 0
        c = C_LIGHT if light else C_DARK
        if self.last_move and s in self.last_move: c = C_LIGHT_HL if light else C_DARK_HL
        if s == self.check_sq: c = C_LIGHT_CHK if light else C_DARK_CHK
        self._fill_tile(tx, ty, c)
        x, y = tx * TILE, ty * TILE
        if s in self.dots:
            dot = C_DOT_L if light else C_DOT_D
            big = self.dots[s]
            rad = 5 if big else 3
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    if dx * dx + dy * dy <= rad * rad + 1: _px(x + 8 + dx, y + 8 + dy, dot)
        pc = self.game.board[s]
        if pc and self.anim and (s == self.anim['frm'] or s == self.anim['to']): pc = ''
        if pc: draw_piece(pc, x, y)
        if s == self.cursor and self.blink:
            for i in range(16):
                BMP[y * 160 + x + i] = C_CURSOR; BMP[(y + 15) * 160 + x + i] = C_CURSOR
                BMP[(y + i) * 160 + x] = C_CURSOR; BMP[(y + i) * 160 + x + 15] = C_CURSOR
    def draw_anim(self):
        if not self.anim: return
        a = self.anim; p = (time.monotonic() - a['t0']) / a['dur']
        if p >= 1: self.anim = None; self.mark(a['frm']); self.mark(a['to']); return
        e = 1 - (1 - p) * (1 - p)
        x = int(a['x0'] + (a['x1'] - a['x0']) * e); y = int(a['y0'] + (a['y1'] - a['y0']) * e)
        draw_piece(a['piece'], x, y); self.mark(a['frm']); self.mark(a['to'])
    def start_anim(self, frm, to, piece, dur=.18):
        fx, fy = self.tile_of(frm); tx, ty = self.tile_of(to)
        self.anim = {'frm': frm, 'to': to, 'piece': piece, 'x0': fx * TILE, 'y0': fy * TILE, 'x1': tx * TILE, 'y1': ty * TILE, 't0': time.monotonic(), 'dur': dur}
        self.mark(frm); self.mark(to)
    def redraw(self):
        t = time.monotonic()
        if t - self._blink_t > .45: self._blink_t = t; self.blink = not self.blink; self.mark(self.cursor)
        if self.anim: self.draw_anim()
        for (c, r) in self.dirty: self.draw_tile(c, r)
        self.dirty.clear(); refresh()
    def set_panel(self, top='', bot='', move='', msg='', clkt='', clkb=''):
        self.lab_top.set(top[:5]); self.lab_bot.set(bot[:5]); self.lab_move.set(move[:5]); self.lab_msg.set(msg[:5])
        self.lab_clk_t.set(clkt[:5]); self.lab_clk_b.set(clkb[:5])
    def move_cursor(self, df, dr):
        f, r = self.cursor & 7, self.cursor >> 3
        if self.orient == 'w': f, r = f + df, r + dr
        else: f, r = f - df, r - dr
        f = max(0, min(7, f)); r = max(0, min(7, r))
        ns = sq(f, r)
        if ns != self.cursor: self.mark(self.cursor); self.cursor = ns; self.mark(ns); SND.play('move')
    def select(self, s):
        self.sel = s; self.dots = {}
        pc = self.game.board[s]
        if pc:
            for m in self.game.legal():
                if m[0] == s: self.dots[m[1]] = self.game.board[m[1]] != '' or m[2]
        for d in self.dots: self.mark(d)
        self.mark(s)
    def deselect(self):
        if self.sel >= 0: self.mark(self.sel)
        for d in self.dots: self.mark(d)
        self.sel = -1; self.dots = {}
    def flip(self):
        self.orient = 'b' if self.orient == 'w' else 'w'; self.mark_all()
    def sync(self):
        c = self.game.check_sq()
        if c != self.check_sq:
            if self.check_sq >= 0: self.mark(self.check_sq)
            self.check_sq = c
            if c >= 0: self.mark(c)
        lm = None
        if self.game.moves:
            mv = self.game.moves[-1]
            try: lm = (name_sq(mv[0:2]), name_sq(mv[2:4]))
            except Exception: lm = None
        if lm != self.last_move:
            if self.last_move: self.mark(self.last_move[0]); self.mark(self.last_move[1])
            self.last_move = lm
            if lm: self.mark(lm[0]); self.mark(lm[1])
    def kill(self):
        for t in (self.lab_top, self.lab_bot, self.lab_move, self.lab_msg, self.lab_clk_t, self.lab_clk_b): t.kill()

def game_end(g):
    if not g.legal():
        chk, _ = in_check(g.st)
        if chk: return ('Checkmate', 'Black wins' if g.active == 'w' else 'White wins')
        return ('Draw', 'Stalemate')
    pcs = [p for p in g.board if p]
    if all(p in 'Kk' for p in pcs): return ('Draw', 'bare kings')
    if len(pcs) <= 3 and all(p in 'KkBbNn' for p in pcs): return ('Draw', 'insufficient')
    return None

def fmt_clock(ms):
    s = max(0, ms) // 1000
    return '%d:%02d' % (s // 60, s % 60)

def promo_dialog(color):
    opts = ['q', 'r', 'b', 'n']; sel = 0
    while True:
        for i in range(2, 6):
            for j in range(1, 7):
                k = (i * TILE + j) * 160 + TILE
                for l in range(TILE): BMP[k + l] = C_BOX
        for i, p in enumerate(opts):
            draw_piece(p.upper() if color == 'w' else p, (1 + i) * TILE + 8, 2 * TILE + 8)
            if i == sel:
                bx, by = (1 + i) * TILE, 2 * TILE
                for d in range(16):
                    BMP[by * 160 + bx + d] = C_YELLOW; BMP[(by + 15) * 160 + bx + d] = C_YELLOW
                    BMP[(by + d) * 160 + bx] = C_YELLOW; BMP[(by + d) * 160 + bx + 15] = C_YELLOW
        t = Txt(40, 100, C_TEXT, 'Promote'); refresh(); t.kill()
        INP.update(); check_back()
        if INP.rep('A'): sel = (sel - 1) % 4; SND.play('move')
        elif INP.rep('D'): sel = (sel + 1) % 4; SND.play('move')
        elif INP.down('I'): INP.clear(); return opts[sel]
        elif INP.down('J'): INP.clear(); return None
        INP.clear(); time.sleep(.03)

# ---------------- local 2P ----------------
def local_play():
    tc = menu_select('Time control', ['1 min', '3 min', '5 min', '10 min', 'no clock'])
    if tc is None: return
    mins = [1, 3, 5, 10, 0][tc]
    g = ChessGame(STARTPOS)
    v = BoardView(g, 'w'); v.sync(); v.mark_all()
    clocks = {'w': mins * 60000, 'b': mins * 60000}; lt = time.monotonic()
    try:
        while True:
            INP.update(); check_back()
            now = time.monotonic()
            if mins > 0:
                clocks[g.active] -= int((now - lt) * 1000)
                if clocks[g.active] <= 0:
                    status_screen('Flag', 'Black wins' if g.active == 'w' else 'White wins', 3)
                    break
            lt = now
            if INP.rep('W'): v.move_cursor(0, -1)
            elif INP.rep('S'): v.move_cursor(0, 1)
            elif INP.rep('A'): v.move_cursor(-1, 0)
            elif INP.rep('D'): v.move_cursor(1, 0)
            elif INP.down('I'):
                c = v.cursor; pc = g.board[c]
                mine = pc and ((pc.isupper() and g.active == 'w') or (pc.islower() and g.active == 'b'))
                if v.sel < 0:
                    if mine: v.select(c); SND.play('select')
                    else: SND.play('error')
                elif c == v.sel: v.deselect()
                elif c in v.dots:
                    mv = None; promo = ''
                    for m in g.legal():
                        if m[0] == v.sel and m[1] == c:
                            if m[2]:
                                promo = promo_dialog(g.active)
                                if promo is None: break
                                mv = m if m[2] == promo else None
                            else: mv = m
                            if mv is not None: break
                    if mv is not None and g.push_uci(uci_of(mv)):
                        u = uci_of(mv); v.deselect()
                        v.start_anim(name_sq(u[0:2]), name_sq(u[2:4]), g.board[name_sq(u[2:4])])
                        SND.play('move'); v.sync(); v.flip(); v.mark_all()
                        e = game_end(g)
                        if e: status_screen(e[0], e[1], 3); break
                    else: SND.play('error')
                elif mine: v.deselect(); v.select(c); SND.play('select')
                else: v.deselect()
            elif INP.down('J'): v.deselect()
            elif INP.down('K'):
                m = menu_select('Local 2P', ['Resume', 'Flip', 'Quit'])
                if m == 1: v.flip()
                elif m == 2 or m is None: return
            top = 'Black' if g.active == 'w' else 'White'
            bot = 'White' if g.active == 'w' else 'Black'
            v.set_panel(top=top, bot=bot, move=g.moves[-1] if g.moves else '', msg='local',
                        clkt=fmt_clock(clocks['b' if g.active == 'w' else 'w']) if mins > 0 else '',
                        clkb=fmt_clock(clocks[g.active]) if mins > 0 else '')
            v.redraw(); INP.clear(); time.sleep(.01)
    except Back: pass
    finally: v.kill()

# ---------------- lichess play (minimal) ----------------
def play_online():
    global MY_NAME
    try:
        st, h, r, s = request('POST', '/api/board/seek', body=json.dumps({'rated': False, 'variant': 'standard'}), timeout=30, stream=True)
    except Exception as e:
        _dbg(e); status_screen('Seek failed', (str(e) or type(e).__name__)[:20], 2.5); return
    g = None; v = None; my = 'w'
    try:
        while True:
            line = r.line()
            if not line: break
            try: ev = json.loads(line)
            except Exception: continue
            t = ev.get('type')
            if t == 'gameStart':
                gid = ev['game']['id']
                my = ev['game'].get('color', 'w')
                g = ChessGame(ev['game'].get('initialFen') or STARTPOS)
                for m in ev['game'].get('moves', '').split():
                    if m: g.push_uci(m)
                v = BoardView(g, my); v.sync(); v.mark_all()
            elif t == 'gameState' and g is not None:
                for m in ev.get('moves', '').split():
                    if m and m not in g.moves: g.push_uci(m)
                v.sync(); v.mark_all()
                if ev.get('status') not in ('started', None):
                    status_screen('Game over', str(ev.get('status'))[:20], 3); return
            if v is not None:
                INP.update(); check_back()
                if INP.rep('W'): v.move_cursor(0, -1)
                elif INP.rep('S'): v.move_cursor(0, 1)
                elif INP.rep('A'): v.move_cursor(-1, 0)
                elif INP.rep('D'): v.move_cursor(1, 0)
                elif INP.down('I') and g is not None:
                    c = v.cursor; pc = g.board[c]
                    mine = pc and ((pc.isupper() and g.active == my == 'w') or (pc.islower() and g.active == my == 'b'))
                    if v.sel < 0 and mine: v.select(c); SND.play('select')
                    elif v.sel >= 0 and c in v.dots:
                        mv = None
                        for m in g.legal():
                            if m[0] == v.sel and m[1] == c: mv = m; break
                        if mv is not None:
                            u = uci_of(mv)
                            if mv[2]: u += promo_dialog(my) or 'q'
                            try: api_post('/api/board/game/%s/move/%s' % (gid, u))
                            except Exception as e: print('move post failed:', e)
                            g.push_uci(u); v.deselect(); v.start_anim(name_sq(u[0:2]), name_sq(u[2:4]), g.board[name_sq(u[2:4])]); v.sync(); v.mark_all(); SND.play('move')
                    elif v.sel >= 0: v.deselect()
                v.set_panel(top='opp', bot=MY_NAME[:5], move=g.moves[-1] if g and g.moves else '')
                v.redraw(); INP.clear(); time.sleep(.02)
    except Back: pass
    finally:
        try: s.close()
        except Exception: pass
        if v is not None: v.kill()

def _dbg(e):
    try:
        import traceback
        try: traceback.print_exception(e)
        except TypeError: traceback.print_exc()
    except Exception: pass
    print('EXC', type(e).__name__, 'errno=', getattr(e, 'errno', None), repr(e))

# ---------------- main ----------------
MY_NAME = 'me'
MAIN_MENU = ['Play online', 'Local 2P', 'Profile', 'WiFi setup', 'Quit']
def main():
    global SND, INP, POOL, SSLCTX
    gc.collect()
    init_display(); SND = Sound(); INP = Input()
    gc.collect(); splash(); gc.collect()
    wifi_setup()
    gc.collect()
    POOL = socketpool.SocketPool(wifi.radio)
    set_rtc()
    SSLCTX = make_sslctx()
    gc.collect()
    print('free heap:', gc.mem_free())
    if not TOKEN or TOKEN.startswith('lip_YOUR'):
        status_screen('Set TOKEN', 'edit code.py first', 4)
    else:
        try:
            me = api_get('/api/account/me')
            MY_NAME = me.get('username', 'me')
            print('login OK:', MY_NAME)
        except Exception as e:
            _dbg(e); status_screen('Login failed', (str(e) or type(e).__name__)[:20], 3)
    while True:
        try: sel = menu_select('SPRIG LICHESS', MAIN_MENU, footer=MY_NAME[:12])
        except Back: break
        if sel is None: continue
        try:
            if sel == 0: play_online()
            elif sel == 1: local_play()
            elif sel == 2:
                try:
                    me = api_get('/api/account/me')
                    status_screen('Profile', str(me.get('username'))[:20], 3)
                except Exception as e: status_screen('Profile failed', (str(e) or type(e).__name__)[:18], 2.5)
            elif sel == 3: wifi_setup()
            elif sel == 4: break
        except Back: pass
        except Exception as e:
            _dbg(e); SND.play('error'); status_screen('Error', (str(e) or type(e).__name__)[:24], 3)
        gc.collect()
    fill_screen(C_PANEL); t = Txt(40, 56, C_ACCENT, 'Bye!'); refresh(); SND.play('back'); time.sleep(.8); t.kill()

if __name__ == '__main__':
    try: main()
    except Exception as e:
        print('fatal:', e)
        try:
            fill_screen(C_PANEL)
            t = Txt(2, 50, C_RED, 'Fatal'); t2 = Txt(2, 64, C_TEXT, (str(e) or type(e).__name__)[:26])
            refresh()
        except Exception: pass
        time.sleep(3)
