# main.py - standalone Lichess client for Hack Club Sprig (RP2040 Pico W).
# TOKEN below = Lichess PAT (https://lichess.org/account/oauth/token, scope board:play).
# WiFi is set up on-device on first boot -> /wifi.json. Libs: adafruit_st7735r, adafruit_display_text.
_Ac='/api/account'   # /api/account/me gibt 404 - korrekt ist /api/account
_Ab='classical'
_Aa='Next puzzle'
_AZ='initialFen'
_AY='Ongoing games'
_AX='stalemate'
_AW='application/x-www-form-urlencoded'
_AV='transfer-encoding'
_AU='puzzle_bad'
_AT='puzzle_ok'
_AS='WAVE_SQUARE'
_AR='....0111110.....'
_AQ='......0110......'
_AP='.0110...........'
_AO='..01111110......'
_AN='.....0110.......'
_AM='opening'
_AL='My games'
_AK='/api/tv/channels'
_AJ='puzzle'
_AI='Close'
_AH='Opening'
_AG='Flip board'
_AF='winner'
_AE='status'
_AD='rating'
_AC='%s %s'
_AB='challenge'
_AA='/api/stream/event'
_A9='API %s'
_A8='application/x-ndjson'
_A7='application/json'
_A6='check'
_A5='..0122222210....'
_A4='...012222210....'
_A3='.......0........'
_A2='...0111110......'
_A1='....011110......'
_A0='user'
_z='players'
_y='daily'
_x='gameId'
_w='gameStart'
_v='to'
_u='frm'
_t='mate'
_s='draw'
_r='lose'
_q='win'
_p='...011111110....'
_o='.....011110.....'
_n='gameFull'
_m='username'
_l='game'
_k='.0111111111110..'
_j='.0000000000000..'
_i='ignore'
_h='..01111111110...'
_g='..0111111110....'
_f='................'
_e='moves'
_d='q'
_c='k'
_b=' '
_a='S'
_Z='W'
_Y='.011111111110...'
_X='Q'
_W='black'
_V=b'\n'
_U='utf-8'
_T='P'
_S='name'
_R='type'
_Q='white'
_P='I'
_O='error'
_N='back'
_M='select'
_L=b''
_K='started'
_J='id'
_I='J'
_H='?'
_G='move'
_F='K'
_E='b'
_D=False
_C='w'
_B=True
_A=None

HOST='lichess.org'
GTS_ROOT_R4='# Operating CA: Google Trust Services LLC\n# Subject: C = US, O = Google Trust Services LLC, CN = GTS Root R4\n# Issuer: C = US, O = Google Trust Services LLC, CN = GTS Root R4\n# Label: "GTS Root R4"\n# Serial: 0203E5C068EF631A9C72905052\n# MD5 Fingerprint=43:96:83:77:19:4D:76:B3:9D:65:52:E4:1D:22:A5:E8\n# SHA1 Fingerprint=77:D3:03:67:B5:E0:0C:15:F6:0C:38:61:DF:7C:E1:3B:92:46:4D:47\n# SHA256 Fingerprint=34:9D:FA:40:58:C5:E2:63:12:3B:39:8A:E7:95:57:3C:4E:13:13:C8:3F:E6:8F:93:55:6C:D5:E8:03:1B:3C:7D\n-----BEGIN CERTIFICATE-----\nMIICCTCCAY6gAwIBAgINAgPlwGjvYxqccpBQUjAKBggqhkjOPQQDAzBHMQswCQYD\nVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2VzIExMQzEUMBIG\nA1UEAxMLR1RTIFJvb3QgUjQwHhcNMTYwNjIyMDAwMDAwWhcNMzYwNjIyMDAwMDAw\nWjBHMQswCQYDVQQGEwJVUzEiMCAGA1UEChMZR29vZ2xlIFRydXN0IFNlcnZpY2Vz\nIExMQzEUMBIGA1UEAxMLR1RTIFJvb3QgUjQwdjAQBgcqhkjOPQIBBgUrgQQAIgNi\nAATzdHOnaItgrkO4NcWBMHtLSZ37wWHO5t5GvWvVYRg1rkDdc/eJkTBa6zzuhXyi\nQHY7qca4R9gq55KRanPpsXI5nymfopjTX15YhmUPoYRlBtHci8nHc8iMai/lxKvR\nHYqjQjBAMA4GA1UdDwEB/wQEAwIBhjAPBgNVHRMBAf8EBTADAQH/MB0GA1UdDgQW\nBBSATNbrdP9JNqPV2Py1PsVq8JQdjDAKBggqhkjOPQQDAwNpADBmAjEA6ED/g94D\n9J+uHXqnLrmvT/aDHQ4thQEd0dlq7A/Cr8deVl5c1RxYIigL9zC2L7F8AjEA8GE8\np/SgguMh1YQdc4acLa/KNJvxn7kjNuK8YAOdgLOaVsjh4rsUecrNIdSUtUlD\n-----END CERTIFICATE-----'
ISRG_ROOT_X1='-----BEGIN CERTIFICATE-----\nMIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAw\nTzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2Vh\ncmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4\nWhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJu\nZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBY\nMTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygc\nh77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+\n0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6U\nA5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sW\nT8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyH\nB5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UC\nB5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUv\nKBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWn\nOlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTn\njh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbw\nqHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CI\nrU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNV\nHRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkq\nhkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZL\nubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ\n3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KK\nNFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5\nORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7Ur\nTkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdC\njNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVc\noyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq\n4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPA\nmRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57d\nemyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc=\n-----END CERTIFICATE-----'
STARTPOS='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
import time,json,gc,os
try:import board,busio,displayio,digitalio,terminalio,socketpool,ssl;from adafruit_st7735r import ST7735R;from adafruit_display_text import label;CIRCUITPY=_B
except ImportError:CIRCUITPY=_D
try:import wifi
except ImportError:wifi=_A  # plain Raspberry Pi Pico (RP2040, no CYW43 radio) - needs external network path
C_OUTLINE=5
C_WFILL=1
C_WSHADE=2
C_BFILL=3
C_BSHADE=4
C_LIGHT=6
C_DARK=7
C_LIGHT_HL=8
C_DARK_HL=9
C_LIGHT_CHK=10
C_DARK_CHK=10
C_DOT_L=7
C_DOT_D=6
C_CURSOR=14
C_PANEL=13
C_TEXT=14
C_DIM=15
C_ACCENT=11
C_RED=12
C_YELLOW=8
C_BLUE=11
C_BOX=13
PALETTE_HEX={5:0,1:16316664,2:11579568,3:2302762,4:5921382,6:15658706,7:7771734,8:16184937,9:12241476,10:14174280,11:8500812,12:14701138,13:2499617,14:16777215,15:10132122}
def _px(x,y,c):
	if BMP is not _A and 0<=x<160 and 0<=y<128:BMP[y*160+x]=c
def _rect(x,y,w,h,c):
	for j in range(y,y+h):
		for i in range(x,x+w):_px(i,j,c)
def draw_piece(pc,px,py):
	white=pc.isupper();o=C_OUTLINE;f=C_WFILL if white else C_BFILL;s=C_WSHADE if white else C_BSHADE
	u=pc.upper()
	_rect(px+3,py+11,10,3,o);_rect(px+4,py+12,8,1,f)
	if u=='P':
		_rect(px+5,py+4,6,6,o);_rect(px+6,py+5,4,4,f)
	elif u=='R':
		_rect(px+4,py+3,3,3,o);_rect(px+9,py+3,3,3,o);_rect(px+4,py+5,8,5,o);_rect(px+5,py+6,6,3,f)
	elif u=='N':
		_rect(px+4,py+3,4,8,o);_rect(px+8,py+5,4,4,o);_rect(px+5,py+4,3,5,f);_rect(px+8,py+6,2,2,f)
	elif u=='B':
		_rect(px+6,py+2,4,2,o)
		for i in range(5):_rect(px+5+(i//2),py+4+i,6-(i//2)*2,1,o)
		_rect(px+6,py+9,4,2,f)
	elif u=='Q':
		_rect(px+3,py+2,3,3,o);_rect(px+7,py+1,3,4,o);_rect(px+11,py+2,3,3,o)
		_rect(px+3,py+5,11,5,o);_rect(px+4,py+6,9,3,f)
	elif u=='K':
		_rect(px+7,py+1,2,4,o);_rect(px+5,py+2,6,2,o);_rect(px+4,py+5,8,5,o);_rect(px+5,py+6,6,3,f)

class Sound:
	def __init__(A):
		C='samples_signed';B='bits_per_sample';A.ok=_D;A.synth=_A
		if not CIRCUITPY:return
		try:
			import audiobusio as G,audiomixer as D,synthio as E;A._synthio=E;A.i2s=G.I2SOut(board.GP10,board.GP11,board.GP9)
			try:A.mixer=D.Mixer(voice_count=1,sample_rate=22050,channel_count=1)
			except TypeError:A.mixer=D.Mixer(voice_count=1,sample_rate=22050,channel_count=1,bits_per_sample=8,samples_signed=_B)
			A.synth=_A
			for H in({},{B:16,C:_B},{B:16,C:_D},{B:8,C:_B}):
				try:F=E.Synthesizer(sample_rate=22050,channel_count=1,**H);A.mixer.voice[0].play(F);A.synth=F;break
				except Exception:continue
			if A.synth is _A:raise RuntimeError('no matching synthio config')
			A.i2s.play(A.mixer);A.ok=_B
		except Exception as I:print('audio init failed:',I);A.ok=_D
	def tone(A,freq,dur=.07,vol=.3,wave=_A,gap=.0):
		C=wave
		if not A.ok:return
		try:
			B=A._synthio
			if C is _A:C=getattr(B,_AS,_A)or getattr(B,'WAVE_SINE',_A)
			D=B.Envelope(attack_time=.004,attack_level=vol,decay_time=max(.01,dur*.4),sustain_level=vol*.5,release_time=.03);A.synth.note_on(B.Note(freq,envelope=D,waveform=C));time.sleep(dur);A.synth.note_off()
			if gap:time.sleep(gap)
		except Exception:0
	def play(A,name):
		B=name
		if not A.ok:return
		F=getattr;C=F(A._synthio,_AS,_A);G=F(A._synthio,'WAVE_TRIANGLE',C);E=F(A._synthio,'WAVE_SAWTOOTH',C)
		if B==_G:A.tone(520,.05,.25,C)
		elif B=='capture':A.tone(300,.05,.3,E);A.tone(170,.09,.3,C)
		elif B==_M:A.tone(880,.045,.22,C)
		elif B==_N:A.tone(440,.05,.22,C)
		elif B==_O:A.tone(140,.2,.35,E)
		elif B==_A6:A.tone(1046,.07,.3,C);A.tone(1318,.1,.3,C)
		elif B=='boot':
			for D in(523,659,784,1046):A.tone(D,.08,.28,G,.02)
		elif B=='found':
			for D in(784,988,1175):A.tone(D,.09,.28,C,.03)
		elif B==_q:
			for D in(523,659,784,1046,1318):A.tone(D,.09,.3,G,.02)
		elif B==_r:
			for D in(659,523,392,262):A.tone(D,.11,.3,E,.02)
		elif B==_s:A.tone(660,.09,.25,C);A.tone(660,.12,.25,C)
		elif B==_AT:
			for D in(659,784,988,1319):A.tone(D,.08,.3,G,.02)
		elif B==_AU:A.tone(220,.12,.3,E);A.tone(185,.16,.3,E)
		elif B=='offer':A.tone(660,.07,.25,C);A.tone(880,.07,.25,C)
		elif B=='tick':A.tone(1568,.03,.18,C)
		elif B=='promo':A.tone(988,.05,.25,C);A.tone(1175,.07,.25,C)
class SilentSound:
	ok=_D
	def play(A,name):return
	def tone(A,*args,**kwargs):return
SND=SilentSound()
BUTTON_PINS=(_Z,5),('A',6),(_a,7),('D',8),(_P,12),(_I,13),(_F,14),('L',15)
class Input:
	def __init__(A):
		A.pins={};A.prev={};A.edge={};A.t0={};A.last_rep={}
		if not CIRCUITPY:return
		for(C,D)in BUTTON_PINS:B=digitalio.DigitalInOut(getattr(board,'GP%d'%D));B.direction=digitalio.Direction.INPUT;B.pull=digitalio.Pull.UP;A.pins[C]=B;A.prev[C]=_D
	def update(A):
		D=time.monotonic()
		for(B,F)in A.pins.items():
			C=F.value==_D;E=A.prev.get(B,_D)
			if C and not E:A.edge[B]=_B;A.t0[B]=D;A.last_rep[B]=D
			elif not C and E:A.t0.pop(B,_A)
			A.prev[B]=C
	def down(A,n):return A.edge.get(n,_D)
	def held(A,n):return A.prev.get(n,_D)
	def hold_time(B,n):A=B.t0.get(n);return time.monotonic()-A if A is not _A else .0
	def rep(A,n,delay=.4,rate=.09):
		if A.edge.get(n):return _B
		if n in A.t0:
			B=time.monotonic()
			if B-A.t0[n]>=delay and B-A.last_rep[n]>=rate:A.last_rep[n]=B;return _B
		return _D
	def clear_edges(A):A.edge={}
INP=_A
class Back(Exception):0
def check_back():
	if INP.hold_time('L')>=1.:raise Back()
DISP=_A
BMP=_A
GRP=_A
def init_display():
	global DISP,BMP,GRP,SCRATCH
	try:_init_display_hw()
	except MemoryError:
		if SCRATCH is not _A:
			# the 10KB bitmap did not fit next to the body buffer: drop the buffer,
			# take the bitmap, then rebuild the buffer while the heap is still compact
			SCRATCH=_A;gc.collect()
			try:_init_display_hw()
			except MemoryError:pass
			else:_scratch();return
		print('NOT ENOUGH RAM for the display bitmap.');print('Boot code.py from flash instead: copy it to the CIRCUITPY drive over USB, then reset.');print('(Do not use %Run in the web editor - it duplicates the source in RAM.)');raise

def _init_display_hw():
	global DISP,BMP,GRP
	D0=getattr(board,'DISPLAY',_A)
	if D0 is not _A:DISP=D0
	else:
		A=_A
		try:A=busio.SPI(board.GP18,board.GP19,board.GP16)
		except ValueError:
			try:displayio.release_displays()
			except Exception as B:print('release_displays:',B)
			A=busio.SPI(board.GP18,board.GP19,board.GP16)
		try:C=digitalio.DigitalInOut(board.GP17);C.direction=digitalio.Direction.OUTPUT;C.value=_B
		except Exception as B:print('backlight:',B)
		try:from fourwire import FourWire
		except ImportError:from displayio import FourWire
		E=FourWire(A,command=board.GP22,chip_select=board.GP20,reset=board.GP26);DISP=ST7735R(E,width=160,height=128,rotation=270,bgr=_B)
	try:DISP.auto_refresh=_D
	except Exception:0
	try:DISP.brightness=1.
	except Exception:0
	if BMP is _A:
		B=globals().get('PRE_BMP',_A)
		if B is not _A:
			BMP=B
			try:del globals()['PRE_BMP']
			except Exception:0
		else:BMP=displayio.Bitmap(160,128,16)
	D=displayio.Palette(16)
	for(F,G)in PALETTE_HEX.items():D[F]=G
	GRP=displayio.Group();GRP.append(displayio.TileGrid(BMP,pixel_shader=D))
	try:DISP.root_group=GRP
	except AttributeError:DISP.show(GRP)
	return DISP

def release_display_for_tls():
	global DISP,GRP,BMP
	try:
		if DISP is not _A:DISP.root_group=_A
	except Exception:0
	try:displayio.release_displays()
	except Exception:0
	# free the 40KB bitmap as well: the mbedTLS handshake needs that contiguous
	# block far more than the display does; main() re-creates the display after login
	DISP=_A;GRP=_A;BMP=_A;gc.collect()

def refresh():
	if BMP is _A:
		try:init_display()
		except Exception:return
	try:DISP.refresh()
	except Exception:0
def fill_screen(c):
	if BMP is _A:
		try:init_display()
		except Exception:return
	BMP.fill(c)
class Txt:
	def __init__(A,x,y,color=C_TEXT,text=''):B=color;A.l=label.Label(terminalio.FONT,text=text,color=PALETTE_HEX.get(B,B),x=x,y=y);GRP.append(A.l);A.dirty=_B
	def set(A,s):
		if A.l.text!=s:A.l.text=s;A.dirty=_B
	def kill(A):
		try:GRP.remove(A.l)
		except Exception:0
def kill_all_labels():
	while len(GRP)>1:GRP.remove(GRP[-1])
MSG={'text':'','until':.0}
def msg(s,secs=3.):MSG['text']=s;MSG['until']=time.monotonic()+secs
def fmt_clock(ms):
	A=ms
	if A<0:A=0
	B=A//1000
	if B>=60:return'%d:%02d'%(B//60,B%60)
	if B>=10:return'%d.%d'%(B,A//100%10)
	return'%.1f'%(A/1e3)
_MENU_LABELS=[]
def _menu_hide():
	for T in _MENU_LABELS:T.l.text=''
	refresh()
def draw_menu(title,items,sel,footer='',top=0):
	E=items;C=sel;fill_screen(C_PANEL);D=len(E);A=10
	F=max(0,min(C-A//2,D-A))if D>A else 0
	need=2+min(A,D)
	while len(_MENU_LABELS)<need:_MENU_LABELS.append(Txt(4,16,C_TEXT,''))
	L=_MENU_LABELS
	L[0].l.text=title[:25];L[0].l.x=2;L[0].l.y=2;L[0].l.color=PALETTE_HEX.get(C_ACCENT,C_ACCENT)
	L[1].l.text=footer[:26];L[1].l.x=2;L[1].l.y=118;L[1].l.color=PALETTE_HEX.get(C_DIM,C_DIM)
	for H in range(min(A,D)):
		B=F+H;T=L[2+H]
		if B>=D:T.l.text='';continue
		J=C_YELLOW if B==C else C_TEXT;K='>'if B==C else _b
		T.l.text=K+E[B][:25];T.l.x=4;T.l.y=16+H*10;T.l.color=PALETTE_HEX.get(J,J)
	refresh()
def menu_select(title,items,footer='W/S choose  I ok  J back'):
	B=items;A=0
	while _B:
		try:draw_menu(title,B,A,footer)
		except Exception as E:gc.collect();print('draw_menu failed:',E);time.sleep(.1)
		INP.update();check_back()
		if INP.rep(_Z):A=(A-1)%len(B);SND.play(_G)
		elif INP.rep(_a):A=(A+1)%len(B);SND.play(_G)
		elif INP.down(_P):SND.play(_M);INP.clear_edges();_menu_hide();return A
		elif INP.down(_I):SND.play(_N);INP.clear_edges();_menu_hide();return
		INP.clear_edges();time.sleep(.03)
CHARSET='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;_-!@#$%&*()+=/<>?'
def text_entry(title,initial='',charset=CHARSET,maxlen=24):
	B=charset;C=initial;A=0
	while _B:
		fill_screen(C_PANEL);H=Txt(2,2,C_ACCENT,title[:26]);I=Txt(2,22,C_TEXT,C[-26:]+'_');D=max(0,min(A-12,len(B)-26));J=B[D:D+26];E=[]
		for(F,G)in enumerate(J):K=C_YELLOW if D+F==A else C_DIM;E.append(Txt(2+F*6,50,K,G if G!=_b else'_'))
		L=Txt(2,70,C_DIM,'A/D +-1 W/S +-10');M=Txt(2,82,C_DIM,'I type J del K ok');N=Txt(2,94,C_DIM,'L hold = cancel');refresh()
		for O in[H,I]+E+[L,M,N]:O.kill()
		INP.update();check_back()
		if INP.rep('A'):A=(A-1)%len(B);SND.play(_G)
		elif INP.rep('D'):A=(A+1)%len(B);SND.play(_G)
		elif INP.rep(_Z):A=(A-10)%len(B);SND.play(_G)
		elif INP.rep(_a):A=(A+10)%len(B);SND.play(_G)
		elif INP.down(_P):
			if len(C)<maxlen:C+=B[A];SND.play(_M)
		elif INP.down(_I):
			if C:C=C[:-1];SND.play(_N)
		elif INP.down(_F):SND.play(_M);INP.clear_edges();return C
		INP.clear_edges();time.sleep(.03)

def info_screen(title,lines,footer='J back  L hold back',wait=.0):
	D=lines;A=0;B=10;H=time.monotonic()
	while _B:
		if wait and time.monotonic()-H>wait:return
		fill_screen(C_PANEL);I=Txt(2,2,C_ACCENT,title[:26]);C=len(D);J=max(0,min(A,max(0,C-B)));E=[]
		for F in range(B):
			G=J+F
			if G>=C:break
			E.append(Txt(2,16+F*10,C_TEXT,D[G][:26]))
		K=Txt(2,118,C_DIM,footer[:26]);refresh()
		for L in E+[I,K]:L.kill()
		INP.update();check_back()
		if INP.rep(_Z):A=max(0,A-1);SND.play(_G)
		elif INP.rep(_a):A=min(max(0,C-B),A+1);SND.play(_G)
		elif INP.down(_I)or INP.down(_P):SND.play(_N);INP.clear_edges();return
		INP.clear_edges();time.sleep(.03)
WIFI_FILE='/wifi.json'
def load_wifi():
	try:
		with open(WIFI_FILE,'rb')as D:A=D.read()
		if A[:3]==b'\xef\xbb\xbf':A=A[3:]
		C=json.loads(A.decode(_U));B=str(C.get('ssid','')).strip();E=str(C.get('password',''))
		if not B:return
		print('wifi: loaded creds for',B);return B,E
	except Exception as F:print('wifi: cannot read',WIFI_FILE,'-',F);return
def save_wifi(ssid,password):
	try:
		with open(WIFI_FILE,_C)as A:json.dump({'ssid':ssid,'password':password},A)
		return _B
	except Exception as B:print('save wifi failed:',B);return _D
def wifi_config_screen():
	while _B:
		A=text_entry('WiFi SSID:',maxlen=32)
		if A is _A:continue
		if not A:msg('SSID empty');continue
		B=text_entry('WiFi password:',maxlen=64)
		if B is _A:continue
		save_wifi(A,B);SND.play(_q);return A,B
def wifi_connected():
	try:
		if wifi.radio.ipv4_address is not _A:return _B
	except Exception:0
	try:
		if wifi.radio.ap_info is not _A:return _B
	except Exception:0
	for A in('is_connected','connected'):
		try:
			if getattr(wifi.radio,A):return _B
		except Exception:0
	return _D
def _scan_networks():
	A=[]
	try:
		B=wifi.radio.start_scanning_networks()
		if B is not _A:
			for C in B:A.append(C)
	except Exception:
		try:A=list(wifi.radio.scan_networks())
		except Exception:0
	try:wifi.radio.stop_scanning_networks()
	except Exception:0
	return A
def _radio_warmup():
	try:
		if not wifi.radio.enabled:wifi.radio.enabled=_B
		for I in range(10):
			time.sleep(.5)
			if wifi.radio.enabled:break
		time.sleep(5.)
		print('wifi: radio enabled:',wifi.radio.enabled)
	except Exception as C:print('wifi: radio enable error:',C)
def _radio_reset():
	try:
		wifi.radio.enabled=_D;time.sleep(10.);gc.collect()
	except Exception:0
	_radio_warmup()
def _poweroff_radio():
	try:
		wifi.radio.enabled=_D;time.sleep(10.);gc.collect()
	except Exception:0
def _scan_ap(ssid):
	for _ in range(2):
		res=[]
		try:
			for r in wifi.radio.start_scanning_networks():res.append(r)
		except TypeError:
			wifi.radio.start_scanning_networks()
			res=list(getattr(wifi.radio,'scan_results',[])or[])
		except Exception:
			try:res=list(wifi.radio.scan_networks()or[])
			except Exception as E:print('wifi: scan failed:',E);res=[]
		def _ssid(r):
			s=getattr(r,'ssid','')
			return s.decode(_U,_i)if isinstance(s,bytes)else str(s)
		print('wifi: scan found',len(res),'networks:',[_ssid(r)[:12]for r in res[:8]])
		for r in res:
			try:
				if _ssid(r)==ssid:return r.channel,r.bssid
			except Exception:0
		time.sleep(2)
	return _A,_A
def _scan_ap_all(ssid):
	# all (channel,bssid) of the SSID - mesh/repeaters expose several
	res=[]
	try:
		for r in wifi.radio.start_scanning_networks():res.append(r)
	except TypeError:
		wifi.radio.start_scanning_networks()
		res=list(getattr(wifi.radio,'scan_results',[])or[])
	except Exception:
		try:res=list(wifi.radio.scan_networks()or[])
		except Exception:res=[]
	out=[]
	for r in res:
		try:
			s=getattr(r,'ssid','')
			s=s.decode(_U,_i)if isinstance(s,bytes)else str(s)
			if s==ssid:out.append((r.channel,r.bssid))
		except Exception:0
	return out
_APS=[]
def connect_wifi(ssid,password):
	global _APS,_BF
	G='wifi connect error (attempt %d):';B=password;A=ssid;print('wifi: connecting to %r (pw len %d) ...'%(A,len(B)))
	_radio_warmup()
	E=_A
	for D in range(10):
		if wifi_connected():break
		if D>=1:_radio_reset()
		if D>=5 and not _BF:
			print('wifi keeps failing on this boot -> /bootflag + hard reset')
			try:open('/bootflag','w').write('1')
			except Exception:pass
			_poweroff_radio()
			import microcontroller;microcontroller.reset()
		# re-scan on every retry so channel/bssid are fresh (mesh/repeater APs)
		if D>=1:
			APS=_scan_ap_all(A);_APS=APS
			print('wifi: scan -> %d AP(s) for %r'%(len(APS),A))
		print('wifi: attempt',D+1)
		try:wifi.radio.stop_scanning_networks()
		except Exception:0
		RAISED=_D
		try:
			if D==0:wifi.radio.connect(A,B,timeout=30)
			else:
				# alternate: odd retries pin a scanned (channel,bssid), even retries plain connect
				APS=_APS
				if APS and D%2==1:
					CH,BS=APS[D%len(APS)]
					print('wifi: attempt bssid',BS,'channel',CH)
					try:wifi.radio.connect(A,B,timeout=30,channel=CH,bssid=BS)
					except TypeError:wifi.radio.connect(A,B,timeout=30)
				else:wifi.radio.connect(A,B,timeout=30)
		except TypeError:
			try:wifi.radio.connect(A,B)
			except Exception as C:E=C;RAISED=_B;print(G%(D+1),C)
		except Exception as C:E=C;RAISED=_B;print(G%(D+1),C)
		# if connect() already raised, the driver gave up -> poll only briefly
		H=time.monotonic();F=.0;PW=(2 if RAISED else 40)+10*D
		while not wifi_connected()and time.monotonic()-H<PW:
			time.sleep(.5)
			if time.monotonic()-F>5:
				F=time.monotonic()
				try:print('wifi: poll ip =',wifi.radio.ipv4_address)
				except Exception:0
		if wifi_connected():break
		try:print('wifi: ap_info after fail:',wifi.radio.ap_info)
		except Exception:0
	if wifi_connected():
		try:wifi.radio.hostname='sprig-lichess'
		except Exception:0
		print('wifi: CONNECTED, ip =',wifi.radio.ipv4_address);return _B
	print('wifi: TIMEOUT/FAILED -',E);return _D

def wifi_setup_and_connect(force_setup=_D):
	while _B:
		A=load_wifi() if not force_setup else _A
		if A is _A:
			fill_screen(C_PANEL);B=Txt(2,40,C_ACCENT,'No wifi.json found');C=Txt(2,56,C_TEXT,'WiFi setup follows');refresh()
			for D in(B,C):D.kill()
			time.sleep(.8);A=wifi_config_screen()
		E,F=A;fill_screen(C_PANEL);B=Txt(2,50,C_TEXT,'Connecting WiFi');C=Txt(2,64,C_DIM,E[:20]);refresh()
		for D in(B,C):D.kill()
		if connect_wifi(E,F):SND.play('found');return _B
		msg('WiFi failed - offline mode (menu: WiFi setup)',6)
		return _D
POOL=globals().get('POOL',_A)
SSLCTX=globals().get('SSLCTX',_A)
LIVE=globals().get('LIVE',_A)
LIVE_HOST=globals().get('LIVE_HOST','')
_BF=_D
_last_req=.0
class ApiError(Exception):
	def __init__(A,code,body=_L):
		B=body;A.code=code
		try:A.body=bytes(B).decode(_U,_i)if isinstance(B,(bytes,bytearray))else str(B)
		except Exception:A.body=''
		Exception.__init__(A,'HTTP %s: %s'%(code,A.body[:120]))
def is_timeout(e):
	B=getattr(e,'errno',_A)
	if B in(110,116,11,35,10060,138):return _B
	if isinstance(e,TimeoutError):return _B
	A=str(e).lower();return'timed out'in A or'timeout'in A
def throttle():
	global _last_req;A=1.05-(time.monotonic()-_last_req)
	if A>0:time.sleep(A)
	_last_req=time.monotonic()
def _doh(host):
	for ep in('1.1.1.1','8.8.8.8','9.9.9.9'):
		for ct in range(3):
			try:
				gc.collect()
				A=POOL.socket(POOL.AF_INET,POOL.SOCK_STREAM)
				gc.collect()
				B=SSLCTX.wrap_socket(A)
				gc.collect();B.connect((ep,443));B.settimeout(20)
				break
			except OSError as E:
				print('doh connect',ep,'failed:',E)
				try:A.close()
				except Exception:0
				if E.errno not in(113,119,110):raise
				time.sleep(2)
		else:
			_snd(B,('GET /dns-query?name=%s&type=A HTTP/1.1\r\nHost: cloudflare-dns.com\r\nAccept: application/dns-json\r\nConnection: close\r\n\r\n'%host).encode())
			C=Reader(B);C.line();H={}
			while _B:
				L=C.line()
				if L=='':break
				K,N,V=L.partition(':');H[K.strip().lower()]=V.strip()
			body=C.body(H,20)
			try:B.close()
			except Exception:0
			J=json.loads(body.decode(_U,_i))
			for an in J.get('Answer',[]):
				if an.get('type')==1:return(an['data'],443)
	raise OSError(-2,'doh: no A record for '+host)
def _repin():
	# re-pin the contiguous reserve after a TLS handshake (the heap is compact again then)
	global TLSRES
	if TLSRES is not _A:return
	gc.collect()
	for _n in(65536,49152,32768,24576,16384,8192,4096):
		try:TLSRES=bytearray(_n);return
		except MemoryError:0
	TLSRES=_A
def _open_socket(timeout):
	global SCRATCH,TLSRES,BMP,GRP,DISP,LIVE,LIVE_HOST
	if LIVE is not _A and LIVE_HOST==HOST:
		try:LIVE.settimeout(timeout);print('net: reusing live TLS socket');return LIVE
		except Exception:LIVE=_A
	gc.collect()
	if TLSRES is not _A:
		# free the pinned contiguous reserve so the mbedTLS handshake can grab it
		TLSRES=_A;gc.collect()
	if SCRATCH is not _A and 0<_memfree()<98304:
		# heap is fragmented after WiFi (observed ~73KB free before login):
		# give the TLS handshake room up front instead of retrying into MemoryError
		print('net: low heap',_memfree(),'- drop body buffer before TLS')
		SCRATCH=_A;gc.collect()
	print('net: getaddrinfo',HOST)
	C=_A
	# resolver order: current (DHCP) resolver first, then public resolvers;
	# each tried twice because the DHCP resolver flakes with -2 but works again later
	_cur=getattr(wifi.radio,'dns',None)
	_srvs=[]
	if _cur:
		try:_srvs.append(tuple(str(x)for x in _cur))
		except Exception:
			try:_srvs.append((str(_cur),))
			except Exception:0
	for _s in('1.1.1.1','8.8.8.8','9.9.9.9'):
		if(_s,)not in _srvs:_srvs.append((_s,))
	for _i,_srv in enumerate(_srvs):
		for _try in range(4):
			try:
				try:wifi.radio.dns=_srv
				except Exception:0
				gc.collect()
				C=POOL.getaddrinfo(HOST,443,POOL.AF_INET,POOL.SOCK_STREAM)[0][-1]
				print('net: dns ok via',_srv);break
			except OSError as E:
				print('net: dns failed:',E,'server:',_srv,'try',_try)
				gc.collect();time.sleep(1+_i+_try)
		if C is not _A:break
	if C is _A:
		# Some Pico W/router DNS combinations return -2 even though IP traffic works.
		# Avoid the memory-heavy DoH/TLS fallback and use Cloudflare's current Lichess edge IP.
		print('net: DNS unavailable; using IP fallback with SNI')
		C={'lichess.org':[('104.20.23.26',443),('172.66.163.69',443)],'explorer.lichess.ovh':[('104.26.2.101',443),('104.26.3.101',443),('172.67.75.8',443)]}.get(HOST)
		if C is _A:raise OSError(-2,'dns failed for '+HOST)
	if isinstance(C,tuple):C=[C]
	for ct in range(4):
		A=_A;B=_A
		try:
			gc.collect();A=POOL.socket(POOL.AF_INET,POOL.SOCK_STREAM);gc.collect()
			try:gc.collect();B=SSLCTX.wrap_socket(A,server_hostname=HOST)
			except (OSError,TypeError):
				try:A.close()
				except Exception:0
				gc.collect();A=POOL.socket(POOL.AF_INET,POOL.SOCK_STREAM);gc.collect();B=SSLCTX.wrap_socket(A)
			A=_A
			B.settimeout(timeout);B.connect(C[ct%len(C)]);print('net: addr',C[ct%len(C)])
			print('net: connected');_repin()
			if BMP is _A:
				try:init_display()
				except Exception as E:print('net: display re-init deferred:',E)
			return B
		except MemoryError:
			print('net: socket/TLS MemoryError, freeing and retrying')
			try:
				if B is not _A:B.close()
			except Exception:0
			try:
				if A is not _A:A.close()
			except Exception:0
			if SCRATCH is not _A:SCRATCH=_A;print('net: dropping body buffer for TLS retry')
			if TLSRES is not _A:TLSRES=_A
			if ct>=1 and BMP is not _A:
				# last resort: free the 40KB display bitmap for the handshake
				try:displayio.release_displays()
				except Exception:0
				BMP=_A;GRP=_A;DISP=_A;print('net: released display bitmap for TLS retry')
			gc.collect();gc.collect()
			if ct==3:
				if BMP is _A:
					try:init_display()
					except Exception:pass
				raise
			time.sleep(.5+ct*.5)
		except OSError as E:
			print('net: connect/TLS failed:',E)
			try:
				if B is not _A:B.close()
			except Exception:0
			try:
				if A is not _A:A.close()
			except Exception:0
			gc.collect()
			if E.errno not in(113,119,110,9,116,-32640):raise  # 9=EBADF, 116=ETIMEDOUT, -32640=TLS HW accel: retry
			time.sleep(2)
	raise OSError(113,'connect failed after retries')

def _snd(s,b):
	# CP 10.3.2: callable() can be False for native socket methods -> try calling instead.
	for nm in('send','write'):
		f=getattr(s,nm,None)
		if f is not None:
			try:return f(b)
			except (AttributeError,TypeError):pass
	raise AttributeError('socket has no send/write')
def _rcv(s,n):
	for nm in('recv','read'):
		f=getattr(s,nm,None)
		if f is not None:
			try:return f(n)
			except Exception:pass
	# CP 10.3.2 sockets expose recv_into(buf) (not readinto)
	for nm in('recv_into','readinto'):
		f=getattr(s,nm,None)
		if f is not None:
			for buf in(bytearray(n),memoryview(bytearray(n))):
				try:
					r=f(buf)
					if isinstance(r,int)and r>=0:return bytes(buf[:r])
					return bytes(buf)
				except Exception:pass
	try:print('rcv: no method worked, dir=',dir(s))
	except Exception:0
	raise AttributeError('socket has no recv/read/recv_into')
SCRATCH=_A  # HTTP body buffer (8KB); allocated by _scratch() while the heap is still compact
TLSRES=globals().get('TLSRES',_A)   # may be pre-pinned by code.py before streaming; freed only during TLS handshakes
def _memfree():
	try:return gc.mem_free()
	except Exception:return-1
def _scratch():
	global SCRATCH
	if SCRATCH is _A:
		gc.collect()
		try:SCRATCH=bytearray(8192)
		except MemoryError:return
	SCRATCH[:]=b''
class Reader:
	def __init__(A,sock,scratch=_B):
		A.s=sock;A.off=0
		if scratch:
			_scratch();A.buf=SCRATCH if SCRATCH is not _A else bytearray()
		else:A.buf=bytearray()
	def _compact(A):
		if A.off>4096:A.buf[:A.off]=b'';A.off=0
	def fill(A):
		gc.collect();A._compact()
		B=_rcv(A.s,512)
		if not B:raise EOFError('closed')
		A.buf+=B
	def _fill(A):
		gc.collect()
		B=_rcv(A.s,512)
		if not B:raise EOFError('closed')
		A.buf+=B
	def line(A):
		while _B:
			B=A.buf.find(_V,A.off)
			if B>=0:
				C=bytes(A.buf[A.off:B]);A.off=B+1;A._compact()
				return C.rstrip(b'\r').decode(_U,_i)
			A.fill()
	def _line(A):
		while _B:
			B=A.buf.find(_V,A.off)
			if B>=0:
				C=bytes(A.buf[A.off:B]);A.off=B+1
				return C.rstrip(b'\r').decode(_U,_i)
			A._fill()
	def read(A,n):
		while len(A.buf)-A.off<n:A.fill()
		B=bytes(A.buf[A.off:A.off+n]);A.off+=n;A._compact();return B
	def _read(A,n):
		while len(A.buf)-A.off<n:A._fill()
		B=bytes(A.buf[A.off:A.off+n]);A.off+=n;return B
	def read_all(A,deadline):
		A.buf[:A.off]=b'';A.off=0
		while _B:
			if time.monotonic()>deadline:raise TimeoutError('body read timeout')
			try:C=_rcv(A.s,512)
			except OSError as D:
				if is_timeout(D):continue
				raise
			if not C:break
			A.buf+=C
		return A.buf
	def body(A,headers,timeout=30):
		gc.collect()
		C=headers;F=C.get(_AV,'')
		if'chunked'in F.lower():
			# decode chunks in place inside SCRATCH; each chunk is copied in
			# small pieces so no second big contiguous block is ever allocated
			w=0
			while _B:
				G=A._line()
				try:B=int(G.split(';')[0].strip()or'0',16)
				except Exception:B=0
				if B==0:
					while _B:
						if A._line()=='':break
					break
				left=B
				while left>0:
					m=left if left<256 else 256
					d=A._read(m)
					if w+m>len(A.buf):A.buf+=bytes(w+m-len(A.buf))
					A.buf[w:w+m]=d
					w+=m;left-=m
				A._read(2)
			A.buf[w:]=b''
			D=A.buf;A.buf=SCRATCH;return D
		E=C.get('content-length')
		if E:
			n=int(E)
			while len(A.buf)-A.off<n:
				try:A.fill()
				except MemoryError:
					gc.collect();A._compact();A.fill()
			A.buf[:A.off]=b'';A.buf[n:]=b'';A.off=0
			B=A.buf;A.buf=SCRATCH;return B
		return A.read_all(time.monotonic()+timeout)
def _dbg_exc(B):
	try:
		import traceback
		try:traceback.print_exception(B)
		except TypeError:traceback.print_exc()
	except Exception:0
	print('EXC',type(B).__name__,'errno=',getattr(B,'errno',_A),'repr=',repr(B))
def request(method,path,body=_A,accept=_A7,ctype=_A,timeout=30,stream=_D,_retry=_B):
	global SCRATCH,LIVE
	F=timeout;A=body;throttle();gc.collect()
	E=[method+_b+path+' HTTP/1.1','Host: '+HOST,'User-Agent: sprig-lichess/1.0','Authorization: Bearer '+TOKEN,'Accept: '+accept,'Connection: keep-alive']
	if A is not _A:
		if isinstance(A,str):A=A.encode()
		E.append('Content-Type: '+(ctype or _A7));E.append('Content-Length: '+str(len(A)))
	REQ=('\r\n'.join(E)+'\r\n\r\n').encode()
	if A:REQ+=A
	# pre-alloc the body buffer only when the heap can afford 8KB through the
	# TLS handshake; on a tight/fragmented heap _open_socket drops it and
	# Reader re-allocs it lazily after the handshake
	gc.collect()
	if _memfree()>=98304:_scratch()
	try:B=_open_socket(F)
	except MemoryError:
		# the handshake needs a bigger contiguous block than the body buffer
		# leaves: drop the buffer, retry, then rebuild it for the body
		print('net: MemoryError on socket, free=',_memfree(),'- drop body buffer and retry')
		SCRATCH=_A;gc.collect();time.sleep(1);gc.collect()
		B=_open_socket(F)
	gc.collect();_scratch()  # rebuild body buffer: the handshake has freed its big blocks
	try:
		_snd(B,REQ)
		C=Reader(B);J=C.line();G=J.split(_b);H=int(G[1])if len(G)>1 else 0;D={}
		while _B:
			I=C.line()
			if I=='':break
			K,N,L=I.partition(':');D[K.strip().lower()]=L.strip()
		if stream:return H,D,C,B
		M=C.body(D,F)
		LIVE=B  # keep-alive: reuse this TLS socket for the next request
		gc.collect()
		return H,D,M
	except OSError as E:
		if B is LIVE:LIVE=_A
		try:B.close()
		except Exception:0
		gc.collect()
		if _retry and getattr(E,'errno',_A) in(141,104,32,113):
			# EPIPE/ECONNRESET/ETIMEDOUT right after connect: one full retry
			print('net: OSError',E.errno,'on send/read - one full retry')
			return request(method,path,body=body,accept=accept,ctype=ctype,timeout=timeout,stream=stream,_retry=_D)
		raise
	except Exception:
		if B is LIVE:LIVE=_A
		try:B.close()
		except Exception:0
		gc.collect()
		raise
def qe(s):
	B=[]
	for A in str(s):
		if('a'<=A<='z')or('A'<=A<='Z')or('0'<=A<='9')or A in'-._~':B.append(A)
		else:
			for C in A.encode(_U):B.append('%%%02X'%C)
	return''.join(B)
def api_json(method,path,body=_A,ctype=_A,accept=_A7,timeout=30):
	B,C,A=request(method,path,body=body,ctype=ctype,accept=accept,timeout=timeout)
	if B>=400:raise ApiError(B,A if A else _L)
	if not A:return
	# parse directly from bytes/bytearray - decoding to str would need another big contiguous alloc
	try:return json.loads(A)
	except Exception:return json.loads(A.decode(_U,_i))
def api_get(path,**A):return api_json('GET',path,**A)
def api_post(path,body=_A,ctype=_AW,**A):return api_json('POST',path,body=body,ctype=ctype,**A)
def api_delete(path,**A):return api_json('DELETE',path,**A)
def api_ndjson_list(path,timeout=60):
	# stream the NDJSON list through Ndjson instead of buffering the whole
	# body in SCRATCH (a 30-game list is ~20KB, larger than the 8KB buffer)
	C,E,G,B=request('GET',path,accept=_A8,timeout=timeout,stream=_B)
	if C>=400:
		F=G.body(E)
		try:B.close()
		except Exception:0
		raise ApiError(C,F)
	B.settimeout(.1);nd=Ndjson(B,E)
	if G.off<len(G.buf):nd.buf=bytes(G.buf[G.off:])+nd.buf
	D=[];dl=time.monotonic()+timeout
	try:
		while time.monotonic()<dl:
			try:A=nd.poll()
			except EOFError:break
			if not A:continue
			try:D.append(json.loads(A))
			except Exception:0
	finally:
		try:B.close()
		except Exception:0
	return D
class Ndjson:
	def __init__(A,sock,headers):A.s=sock;A.buf=_L;A.out=_L;A.chunked='chunked'in headers.get(_AV,'').lower();A.chunk_left=0;A.eof=_D;A.last_data=time.monotonic()
	def _recv(A):
		try:B=A.s.recv(512)
		except OSError as C:
			if is_timeout(C):return _D
			raise
		if not B:raise EOFError('eof')
		A.buf+=B;A.last_data=time.monotonic();return _B
	def _pump(A):
		if not A.chunked:
			try:B=A._recv()
			except EOFError:A.eof=_B;return _B
			if B:A.out+=A.buf;A.buf=_L;return _B
			return _D
		if A.chunk_left==0:
			if _V not in A.buf:return A._recv()
			B=A.buf.index(_V);E=A.buf[:B];A.buf=A.buf[B+1:]
			try:C=int(E.split(b';')[0].strip()or b'0',16)
			except Exception:C=0
			if C==0:
				while _B:
					if _V not in A.buf:
						if not A._recv():return _D
						continue
					B=A.buf.index(_V);F=A.buf[:B];A.buf=A.buf[B+1:]
					if F.strip()==_L:break
				A.eof=_B;return _B
			A.chunk_left=C;return _B
		D=A.chunk_left+2
		if len(A.buf)<D:return A._recv()
		A.out+=A.buf[:A.chunk_left];A.buf=A.buf[D:];A.chunk_left=0;return _B
	def poll(A):
		while _B:
			if _V in A.out:C=A.out.index(_V);B=A.out[:C];A.out=A.out[C+1:];return B.decode(_U,_i).strip()
			if A.eof:
				if A.out:B=A.out;A.out=_L;return B.decode(_U,_i).strip()
				raise EOFError('eof')
			if not A._pump():return

class Stream:
	def __init__(A,path,accept=_A8):A.path=path;A.accept=accept;A.backoff=1.;A.nd=_A;A._open()
	def _open(A):
		C,D,E,B=request('GET',A.path,accept=A.accept,timeout=30,stream=_B)
		if C>=400:
			F=E.body(D)
			try:B.close()
			except Exception:0
			raise ApiError(C,F)
		B.settimeout(.1);A.nd=Ndjson(B,D)
		if E.off<len(E.buf):A.nd.buf=bytes(E.buf[E.off:])+A.nd.buf
		A.backoff=1.
	def _reconnect(A):
		if A.nd is not _A:
			try:A.nd.s.close()
			except Exception:0
			A.nd=_A
		time.sleep(A.backoff);A.backoff=min(A.backoff*2,3e1)
		try:A._open()
		except Exception as B:print('stream reconnect failed:',B)
	def poll(A):
		B=[]
		if A.nd is _A:
			try:A._open()
			except Exception:time.sleep(A.backoff);A.backoff=min(A.backoff*2,3e1)
			return B
		if time.monotonic()-A.nd.last_data>45:A._reconnect();return B
		for D in range(10):
			try:C=A.nd.poll()
			except(EOFError,OSError):A._reconnect();break
			if C is _A:break
			if C:
				try:B.append(json.loads(C))
				except Exception:0
		return B
	def close(A):
		if A.nd is not _A:
			try:A.nd.s.close()
			except Exception:0
			A.nd=_A
KNIGHT_D=(1,2),(2,1),(2,-1),(1,-2),(-1,-2),(-2,-1),(-2,1),(-1,2)
KING_D=(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)
ROOK_D=(1,0),(-1,0),(0,1),(0,-1)
BISHOP_D=(1,1),(1,-1),(-1,1),(-1,-1)
def sq(f,r):return r*8+f
def sq_name(s):return chr(ord('a')+(s&7))+str(8-(s>>3))
def name_sq(s):return ord(s[0])-97+(8-int(s[1]))*8
def parse_fen(fen):
	if fen=='startpos':fen=STARTPOS   # lichess sends initialFen:'startpos' for standard games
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
class BoardView:
	def __init__(A,game,orient=_C):
		B=orient;A.game=game;A.orient=B;A.cursor=sq(4,4)if B==_C else sq(4,3);A.sel=-1;A.dots={};A.last_move=_A;A.check_sq=-1;A.anim=_A;A.blink=_B;A._blink_t=time.monotonic();A.dirty=set()
		for C in range(10):
			for D in range(8):A.dirty.add((C,D))
		A.lab_top=Txt(128,2,C_TEXT,'');A.lab_topclk=Txt(128,12,C_TEXT,'');A.lab_botclk=Txt(128,84,C_TEXT,'');A.lab_bot=Txt(128,96,C_TEXT,'');A.lab_move=Txt(128,50,C_DIM,'');A.lab_msg=Txt(128,62,C_YELLOW,'');A.lab_extra=Txt(128,74,C_DIM,'')
	def tile_of(C,s):
		A=s&7;B=s>>3
		if C.orient==_C:return A,B
		return 7-A,7-B
	def sq_at(A,tx,ty):
		if A.orient==_C:return ty*8+tx
		return(7-ty)*8+(7-tx)
	def mark(A,s):B,C=A.tile_of(s);A.dirty.add((B,C))
	def mark_all(A):
		for B in range(10):
			for C in range(8):A.dirty.add((B,C))
	def _fill_tile(F,tx,ty,c):
		A=tx*TILE;B=ty*TILE
		for C in range(TILE):
			D=(B+C)*160+A
			for E in range(TILE):BMP[D+E]=c
	def _draw_sprite(A,piece,px,py):draw_sprite(piece,px,py)
	def draw_tile(A,tx,ty):
		G=tx
		if G>=8:A._fill_tile(G,ty,C_PANEL);return
		B=A.sq_at(G,ty);O=B&7;P=B>>3;H=(O+P)%2==0;K=C_LIGHT if H else C_DARK
		if A.last_move and(B==A.last_move[0]or B==A.last_move[1]):K=C_LIGHT_HL if H else C_DARK_HL
		if B==A.check_sq:K=C_LIGHT_CHK if H else C_DARK_CHK
		A._fill_tile(G,ty,K);E=G*TILE;F=ty*TILE
		if B in A.dots:
			L=C_DOT_L if H else C_DOT_D;M=E+8;N=F+8
			if A.dots[B]:
				for C in range(-5,6):
					for D in range(-5,6):
						Q=D*D+C*C
						if 16<=Q<=25:BMP[(N+C)*160+M+D]=L
			else:
				for C in range(-3,4):
					for D in range(-3,4):
						if D*D+C*C<=9:BMP[(N+C)*160+M+D]=L
		I=A.game.board[B]
		if I and A.anim:
			R,S=A.anim[_u],A.anim[_v]
			if B==R or B==S:I=''
		if I:A._draw_sprite(I,E,F)
		if B==A.cursor and A.blink:
			for J in range(16):BMP[F*160+E+J]=C_CURSOR;BMP[(F+15)*160+E+J]=C_CURSOR;BMP[(F+J)*160+E]=C_CURSOR;BMP[(F+J)*160+E+15]=C_CURSOR
	def draw_anim_piece(B):
		if not B.anim:return
		A=B.anim;C=(time.monotonic()-A['t0'])/A['dur']
		if C>=1.:B.anim=_A;B.mark(A[_u]);B.mark(A[_v]);return
		D=1-(1-C)*(1-C);E=int(A['x0']+(A['x1']-A['x0'])*D);F=int(A['y0']+(A['y1']-A['y0'])*D);B._draw_sprite(A['piece'],E,F);B.mark(A[_u]);B.mark(A[_v])
	def start_anim(A,frm,to,piece,dur=.18):B=frm;C,D=A.tile_of(B);E,F=A.tile_of(to);A.anim={_u:B,_v:to,'piece':piece,'x0':C*TILE,'y0':D*TILE,'x1':E*TILE,'y1':F*TILE,'t0':time.monotonic(),'dur':dur};A.mark(B);A.mark(to)
	def redraw(A):
		B=time.monotonic()
		if B-A._blink_t>.45:A._blink_t=B;A.blink=not A.blink;A.mark(A.cursor)
		if A.anim:A.draw_anim_piece()
		for(C,D)in A.dirty:A.draw_tile(C,D)
		A.dirty.clear();refresh()
	def set_panel(A,top='',topclk='',botclk='',bot='',move='',m='',extra=''):A.lab_top.set(top[:5]);A.lab_topclk.set(topclk[:5]);A.lab_botclk.set(botclk[:5]);A.lab_bot.set(bot[:5]);A.lab_move.set(move[:5]);A.lab_msg.set(m[:5]);A.lab_extra.set(extra[:5])
	def kill(A):
		for B in(A.lab_top,A.lab_topclk,A.lab_botclk,A.lab_bot,A.lab_move,A.lab_msg,A.lab_extra):B.kill()
	def move_cursor(A,df,dr):
		D=A.cursor&7;E=A.cursor>>3
		if A.orient==_C:B=D+df;C=E+dr
		else:B=D-df;C=E-dr
		B=max(0,min(7,B));C=max(0,min(7,C));F=sq(B,C)
		if F!=A.cursor:A.mark(A.cursor);A.cursor=F;A.mark(A.cursor);SND.play(_G)
	def select(A,s):
		A.sel=s;A.dots={};C=A.game.board[s]
		if C:
			for B in A.game.legal():
				if B[0]==s:A.dots[B[1]]=A.game.board[B[1]]!=''or B[3]==2
		for D in A.dots:A.mark(D)
		A.mark(s)
	def deselect(A):
		if A.sel>=0:A.mark(A.sel)
		for B in A.dots:A.mark(B)
		A.sel=-1;A.dots={}
	def flip(A):A.orient=_E if A.orient==_C else _C;A.mark_all()
	def sync_from_game(A,last_two=_B):
		C=A.game.check_sq()
		if C!=A.check_sq:
			if A.check_sq>=0:A.mark(A.check_sq)
			A.check_sq=C
			if C>=0:A.mark(C)
		B=_A
		if A.game.moves:
			D=A.game.moves[-1]
			try:B=name_sq(D[0:2]),name_sq(D[2:4])
			except Exception:B=_A
		if B!=A.last_move:
			if A.last_move:A.mark(A.last_move[0]);A.mark(A.last_move[1])
			A.last_move=B
			if B:A.mark(B[0]);A.mark(B[1])

def promo_dialog(color):
	F=[_d,'r',_E,'n'];A=0
	while _B:
		for H in range(2,6):
			for I in range(1,7):
				for J in range(TILE):
					K=(H*TILE+J)*160+I*TILE
					for L in range(TILE):BMP[K+L]=C_BOX
		for(E,G)in enumerate(F):
			M=G.upper()if color==_C else G;draw_sprite(M,(1+E)*TILE+8,2*TILE+8)
			if E==A:
				B=(1+E)*TILE;C=2*TILE
				for D in range(16):BMP[C*160+B+D]=C_YELLOW;BMP[(C+15)*160+B+D]=C_YELLOW;BMP[(C+D)*160+B]=C_YELLOW;BMP[(C+D)*160+B+15]=C_YELLOW
		N=Txt(40,100,C_TEXT,'Promote');refresh();N.kill();INP.update();check_back()
		if INP.rep('A'):A=(A-1)%4;SND.play(_G)
		elif INP.rep('D'):A=(A+1)%4;SND.play(_G)
		elif INP.down(_P):SND.play('promo');INP.clear_edges();return F[A]
		elif INP.down(_I):SND.play(_N);INP.clear_edges();return
		INP.clear_edges();time.sleep(.03)
MY_NAME='me'
MY_ID=''
def splash():
	fill_screen(C_ACCENT);refresh();time.sleep(.4)
	fill_screen(C_PANEL);C=Txt(28,30,C_ACCENT,'SPRIG');D=Txt(20,48,C_TEXT,'lichess');E=Txt(8,100,C_DIM,'v1.0');F=['N',_T,_X,_F];G=[20,60,100,136]
	for H in range(14):
		A=H/13.;A=1-(1-A)*(1-A)
		for(I,O)in enumerate(F):
			B=int(160+(G[I]-160)*A)
			for J in range(64,96):
				for K in range(0,160):BMP[J*160+K]=C_PANEL
			for(L,M)in enumerate(F):N=int(160+(G[L]-160)*A);draw_sprite(M,N,72)
		refresh();time.sleep(.03)
	for B in(C,D,E):0
	refresh();SND.play('boot');time.sleep(.7)
	for B in(C,D,E):B.kill()
	fill_screen(C_PANEL);refresh()
def wait_event(stream,types,timeout=30,cancel=_B):
	B=time.monotonic()
	while time.monotonic()-B<timeout:
		for A in stream.poll():
			if A.get(_R)in types:return A
		INP.update();check_back()
		if cancel and INP.down(_I):INP.clear_edges();return
		INP.clear_edges();time.sleep(.02)
def banner(title,text):fill_screen(C_PANEL);A=Txt(2,2,C_ACCENT,title[:26]);B=[A]+[Txt(2,24+A*12,C_TEXT,B[:26])for(A,B)in enumerate(text.split('\n')[:8])];refresh();return B
def status_screen(title,text,wait=2.5):
	fill_screen(C_PANEL);A=Txt(2,2,C_ACCENT,title[:26]);B=text.split('\n');C=[Txt(2,20+A*10,C_TEXT,B[:26])for(A,B)in enumerate(B[:10])];refresh();D=time.monotonic()
	while time.monotonic()-D<wait:
		INP.update();check_back()
		if INP.down(_P)or INP.down(_I):break
		INP.clear_edges();time.sleep(.05)
	for E in[A]+C:E.kill()
CONTROLS=[('Rapid 10+0',10,0),('Rapid 10+5',10,5),('Classical 15+10',15,10),('Classical 30+0',30,0),('Classical 30+20',30,20)]
def play_menu():
	C=[A[0]for A in CONTROLS]+['Challenge player','Lobby (events)',_AY,'Back']
	while _B:
		A=menu_select('Play',C)
		if A is _A or A==len(C)-1:return
		try:
			if A<len(CONTROLS):B=seek_game(CONTROLS[A][1],CONTROLS[A][2])
			elif A==len(CONTROLS):B=challenge_flow()
			elif A==len(CONTROLS)+1:B=lobby_flow()
			else:B=ongoing_flow()
			if B:game_screen(B)
		except Back:return
		except ApiError as D:SND.play(_O);status_screen(_A9%D.code,D.body[:80],3)
		gc.collect()
def seek_game(minutes,inc):
	H='/api/board/seek';D=minutes;C=Stream(_AA);I='rated=true&time=%d&increment=%d&color=random'%(D,inc);E,F,J,B=request('POST',H,body=I,ctype=_AW,accept=_A8,timeout=30,stream=_B)
	if E>=400:K=J.body(F);B.close();C.close();raise ApiError(E,K)
	B.settimeout(.1);L=Ndjson(B,F)
	if J.off<len(J.buf):L.buf=bytes(J.buf[J.off:])+L.buf
	M=banner('Seeking %d+%d'%(D,inc),'J cancel\nL hold back')
	try:
		N=time.monotonic()
		while time.monotonic()-N<180:
			for A in C.poll():
				if A.get(_R)==_w:return A[_l][_J]
			try:
				G=L.poll()
				if G:
					try:
						A=json.loads(G)
						if A.get(_R)==_w:return A[_l][_J]
					except Exception:0
			except(EOFError,OSError):0
			INP.update();check_back()
			if INP.down(_I):
				INP.clear_edges()
				try:api_delete(H)
				except Exception:0
				return
			INP.clear_edges();time.sleep(.03)
		return
	finally:
		for O in M:O.kill()
		try:B.close()
		except Exception:0
		C.close()

def challenge_flow():
	E='Challenge';A=text_entry('Challenge user:',charset=CHARSET[:62]+'-_',maxlen=20)
	if not A:return
	F='rated=false&clock.limit=600&clock.increment=0&color=random';G=api_post('/api/board/challenge/'+qe(A),body=F);C=G.get(_AB,{}).get(_J)
	if not C:status_screen(E,'failed',2);return
	H=banner('Challenge sent','%s\nJ cancel'%A[:12]);D=Stream(_AA)
	try:
		I=time.monotonic()
		while time.monotonic()-I<90:
			for B in D.poll():
				if B.get(_R)==_w:return B[_l][_J]
				if B.get(_R)=='challengeCanceled':status_screen(E,'canceled',2);return
			INP.update();check_back()
			if INP.down(_I):
				INP.clear_edges()
				try:api_post('/api/challenge/%s/cancel'%C,body='')
				except Exception:0
				return
			INP.clear_edges();time.sleep(.03)
		return
	finally:
		for J in H:J.kill()
		D.close()
def lobby_flow():
	I='clock';F=Stream(_AA);J=banner('Lobby','listening...\nL hold back')
	try:
		while _B:
			for B in F.poll():
				C=B.get(_R)
				if C==_w:return B[_l][_J]
				if C==_AB:
					D=B.get(_AB,{});G=D.get(_J);H=(D.get('challenger')or{}).get(_S,_H);A=D.get('timeControl',{});K=A.get('limit',0)//60 if A.get(_R)==I else _H;L=A.get('increment',0)if A.get(_R)==I else 0;M=['Accept','Decline'];fill_screen(C_PANEL);N=Txt(2,20,C_ACCENT,'Challenge!');O=Txt(2,40,C_TEXT,H[:13]);P=Txt(2,52,C_TEXT,'%s+%s'%(K,L));refresh();SND.play('offer');Q=menu_select('From %s'%H[:12],M,footer='I accept J decline')
					for E in(N,O,P):E.kill()
					if Q==0:api_post('/api/challenge/%s/accept'%G,body='')
					else:
						try:api_post('/api/challenge/%s/decline'%G,body='')
						except Exception:0
				elif C=='gameFinish':0
			INP.update();check_back();INP.clear_edges();time.sleep(.03)
	finally:
		for E in J:E.kill()
		F.close()
def ongoing_flow():
	try:E=api_get('/api/account/playing')
	except ApiError:return
	A=E.get('nowPlaying',[])
	if not A:status_screen('Ongoing','none',2);return
	B=[]
	for C in A:F=(C.get('opponent')or{}).get(_m,_H);B.append(_AC%(C.get('color',_H),F[:12]))
	D=menu_select(_AY,B)
	if D is _A:return
	return A[D].get(_x)
class LiveGame:
	def __init__(A,game_id):B=game_id;A.id=B;A.stream=Stream('/api/board/game/stream/'+B);A.game=_A;A.my_color=_C;A.names={_C:_H,_E:_H};A.ratings={_C:0,_E:0};A.wtime=0;A.btime=0;A.winc=0;A.binc=0;A.recv_t=time.monotonic();A.status=_K;A.winner=_A;A.offers={_C:_D,_E:_D};A.takes={_C:_D,_E:_D};A.gone=_D;A.view=_A;A.result_shown=_D;A.panel_msg='';A.panel_msg_t=0;A.last_sec=-1
	def clock(A,color):
		B=color;C=A.wtime if B==_C else A.btime
		if A.game and A.game.active==B and A.status==_K:C-=int((time.monotonic()-A.recv_t)*1000)
		return max(0,C)
	def handle(A,ev):
		B=ev;D=B.get(_R)
		if D==_n:
			A.game=ChessGame(B.get(_AZ)or STARTPOS)
			for(G,L)in((_C,_Q),(_E,_W)):
				E=B.get(L)or{};A.names[G]=(E.get(_S)or E.get(_J)or _H)[:5];A.ratings[G]=E.get(_AD)or 0
				if MY_ID and str(E.get(_J,'')).lower()==MY_ID:A.my_color=G
			H=B.get('state')or{};A.game.set_moves((H.get(_e)or'').split());A.apply_state(H)
		elif D=='gameState':
			if A.game is _A:return
			I=A.game.board[:];M=len(A.game.moves);N=(B.get(_e)or'').split();A.game.set_moves(N);A.apply_state(B)
			if len(A.game.moves)>M:
				J=A.game.moves[-1]
				try:F=name_sq(J[0:2]);C=name_sq(J[2:4])
				except Exception:F=C=-1
				if A.view and F>=0:
					K=A.game.board[C];A.view.start_anim(F,C,K);O=I[C]!=''or K.upper()==_T and C&7!=F&7 and I[C]==''
					if A.game.check_sq()>=0:SND.play(_A6)
					elif O:SND.play('capture')
					else:SND.play(_G)
				A.view.sync_from_game()if A.view else _A
		elif D=='chatLine':A.panel_msg=(B.get(_m,'')[:2]+':'+B.get('text',''))[:5];A.panel_msg_t=time.monotonic()
		elif D=='opponentGone':A.gone=B.get('gone',_D);A.panel_msg='gone'if A.gone else _N;A.panel_msg_t=time.monotonic()
	def apply_state(A,st):
		B=st;A.wtime=B.get('wtime',A.wtime);A.btime=B.get('btime',A.btime);A.winc=B.get('winc',A.winc);A.binc=B.get('binc',A.binc);A.recv_t=time.monotonic()
		if _AE in B:A.status=B.get(_AE,A.status)
		if _AF in B:A.winner=B.get(_AF)
		A.offers[_C]=bool(B.get('wdraw',_D));A.offers[_E]=bool(B.get('bdraw',_D));A.takes[_C]=bool(B.get('wtakeback',_D));A.takes[_E]=bool(B.get('btakeback',_D))
		if A.status!=_K and not A.result_shown:
			A.result_shown=_B;D={_t:'Checkmate','resign':'Resigned','outoftime':'Flag',_s:'Draw',_AX:'Stalemate','timeout':'Timeout','variantEnd':'Variant end','cheat':'Cheat','noStart':'No start'}.get(A.status,A.status)
			if A.winner:C=A.winner==A.my_color;A.panel_msg='WIN!'if C else'LOSS';SND.play(_q if C else _r)
			else:A.panel_msg='DRAW';SND.play(_s)
			A.panel_msg_t=time.monotonic();A.result_text=D

def game_screen(game_id):
	A=LiveGame(game_id)
	try:
		G=wait_event(A.stream,(_n,),timeout=20)
		if G is _A:return
		A.handle(G);B=BoardView(A.game,A.my_color);A.view=B;B.sync_from_game();B.mark_all()
		while _B:
			for G in A.stream.poll():
				A.handle(G)
				if A.view:A.view.sync_from_game()
			INP.update();check_back()
			if INP.rep(_Z):B.move_cursor(0,-1)
			elif INP.rep(_a):B.move_cursor(0,1)
			elif INP.rep('A'):B.move_cursor(-1,0)
			elif INP.rep('D'):B.move_cursor(1,0)
			elif INP.down(_P):
				D=B.cursor;J=A.game.board[D];N=J and(J.isupper()and A.my_color==_C or J.islower()and A.my_color==_E)
				if B.sel<0:
					if N and A.status==_K:B.select(D);SND.play(_M)
				elif D==B.sel:B.deselect();SND.play(_N)
				elif D in B.dots:
					C=_A
					for E in A.game.legal():
						if E[0]==B.sel and E[1]==D:
							if E[2]:
								K=promo_dialog(A.my_color)
								if K is _A:break
								for F in A.game.legal():
									if F[0]==B.sel and F[1]==D and F[2]==K:C=F;break
							else:C=E
							break
					if C is not _A:
						O=uci_of(C);B.deselect()
						try:
							api_post('/api/board/game/%s/move/%s'%(A.id,O),body='');A.game.push_uci(O);B.start_anim(C[0],C[1],A.game.board[C[1]])
							if A.game.check_sq()>=0:SND.play(_A6)
							else:SND.play(_G)
							B.sync_from_game()
						except ApiError as P:SND.play(_O);A.panel_msg='rej';A.panel_msg_t=time.monotonic();print('move rejected:',P.code)
					else:SND.play(_O)
				elif N:B.deselect();B.select(D);SND.play(_M)
				else:B.deselect();SND.play(_N)
			elif INP.down(_I):
				if B.sel>=0:B.deselect();SND.play(_N)
			elif INP.down(_F):
				if game_menu(A,B):return
			F=time.monotonic()
			if int(F*10)!=A.last_sec:
				A.last_sec=int(F*10);L=_E if A.my_color==_C else _C;M=A.my_color;H=A.clock(L);I=A.clock(M);B.set_panel(top=A.names[L],topclk=fmt_clock(H),botclk=fmt_clock(I),bot=A.names[M],move=A.game.moves[-1]if A.game.moves else'',m=A.panel_msg if F-A.panel_msg_t<6 else'gone'if A.gone else'',extra=A.status[:5]if A.status!=_K else'')
				if min(H,I)<10000 and A.status==_K:
					if A.game.active==L and H<10000:B.lab_topclk.l.color=PALETTE_HEX[C_RED]
					if A.game.active==M and I<10000:B.lab_botclk.l.color=PALETTE_HEX[C_RED]
				else:B.lab_topclk.l.color=PALETTE_HEX[C_TEXT];B.lab_botclk.l.color=PALETTE_HEX[C_TEXT]
				if A.status==_K and min(H,I)<10000 and int(F*2)!=getattr(A,'_tick',-1):A._tick=int(F*2);SND.play('tick');gc.collect()
			B.redraw();INP.clear_edges();time.sleep(.01)
	finally:
		A.stream.close()
		if A.view:A.view.kill()
def game_menu(lg,view):
	H='/api/board/game/%s/takeback/yes';G='/api/board/game/%s/draw/yes';A=lg;C=_E if A.my_color==_C else _C;B=[]
	if A.status==_K:
		B.append(('Resign',lambda:do_resign(A)))
		if A.offers[C]:B.append(('Accept draw',lambda:api_post(G%A.id,body='')))
		else:B.append(('Offer draw',lambda:api_post(G%A.id,body='')))
		if A.offers[C]:B.append(('Decline draw',lambda:api_post('/api/board/game/%s/draw/no'%A.id,body='')))
		if A.takes[C]:B.append(('Accept takeback',lambda:api_post(H%A.id,body='')))
		else:B.append(('Offer takeback',lambda:api_post(H%A.id,body='')))
		B.append(('Claim victory',lambda:api_post('/api/board/game/%s/claim-victory'%A.id,body='')))
	B.append((_AG,view.flip));B.append((_AH,lambda:explorer_screen(A.game.moves)));B.append(('Eval',lambda:eval_screen(A.game.fen())));B.append((_AI,_A));D=menu_select('Game menu',[A[0]for A in B])
	if D is _A:return
	I,E=B[D]
	if E is _A:return'close'
	try:E();SND.play(_M)
	except ApiError as F:SND.play(_O);print('action failed:',F.code,F.body[:80])
	except Back:0
def do_resign(lg):
	A=menu_select('Resign?',['Yes, resign','No'])
	if A==0:api_post('/api/board/game/%s/resign'%lg.id,body='');SND.play(_r)

def puzzle_menu():
	A=menu_select('Puzzles',['Daily puzzle',_Aa,'Back'])
	if A==0:puzzle_screen(_y)
	elif A==1:puzzle_screen('next')
def load_puzzle(mode):
	H='pgn';G='fen';C=api_get('/api/puzzle/daily'if mode==_y else'/api/puzzle/next');D=C.get(_AJ,{});A=C.get(_l,{});E=D.get(G)or A.get(G)
	if E:B=ChessGame(E)
	else:
		B=ChessGame(STARTPOS);F=A.get(_e)
		if F:
			for I in F:B.push_uci(I)
		elif A.get(H):
			for J in pgn_moves(A[H]):
				if not B.push_san(J):break
	return D,B
def puzzle_screen(mode):
	T='Puzzle';K=mode
	while _B:
		try:F,B=load_puzzle(K)
		except ApiError as U:SND.play(_O);status_screen('Puzzle error',str(U.code),2.5);return
		G=F.get(_J,'');E=F.get('solution',[]);H=F.get(_AD,0);L=','.join((F.get('themes')or[])[:3]);A=BoardView(B,_C if B.active==_C else _E);A.sync_from_game();A.mark_all();M=_D;status_screen(T,'R:%d %s\nI solve  K skip'%(H,L[:12]),2.)
		try:
			while _B:
				INP.update();check_back()
				if INP.rep(_Z):A.move_cursor(0,-1)
				elif INP.rep(_a):A.move_cursor(0,1)
				elif INP.rep('A'):A.move_cursor(-1,0)
				elif INP.rep('D'):A.move_cursor(1,0)
				elif INP.down(_P):
					C=A.cursor;N=B.board[C];R=N and(N.isupper()and B.active==_C or N.islower()and B.active==_E)
					if A.sel<0:
						if R:A.select(C);SND.play(_M)
					elif C==A.sel:A.deselect()
					elif C in A.dots:
						I=_A
						for D in B.legal():
							if D[0]==A.sel and D[1]==C:
								if D[2]:
									O=promo_dialog(B.active)
									if O is _A:break
									for E2 in B.legal():
										if E2[0]==A.sel and E2[1]==C and E2[2]==O:I=E2;break
								else:I=D
								break
						if I is not _A:
							P=uci_of(I);A.deselect();Q=bool(E)and P==E[0]
							if not Q and E and len(P)==len(E[0]):Q=_D
							if G:
								try:api_post('/api/puzzle/attempt/'+qe(G),body='move='+qe(P))
								except Exception:0
							if Q:
								SND.play(_AT)
								for J in E:
									if B.push_uci(J):A.start_anim(name_sq(J[0:2]),name_sq(J[2:4]),B.board[name_sq(J[2:4])]);A.sync_from_game();A.redraw();time.sleep(.25)
								M=_B;status_screen('Correct!','R:%d'%H,2.);break
							else:SND.play(_AU);status_screen('Wrong','try again',1.2)
						else:SND.play(_O)
					elif R:A.deselect();A.select(C);SND.play(_M)
					else:A.deselect()
				elif INP.down(_I):A.deselect()
				elif INP.down(_F):
					S=menu_select(T,[_Aa,'Info','Quit'])
					if S==0:break
					elif S==1:info_screen('Puzzle %s'%G[:6],['rating %s'%H]+L.split(',')[:8])
					else:return
				A.set_panel(top=_AJ,topclk=str(H)[-5:],botclk='',bot='OK'if M else'...',move=B.moves[-1]if B.moves else'',m=L[:5],extra=G[:5]);A.redraw();INP.clear_edges();time.sleep(.01)
		except Back:return
		finally:A.kill()
		if M or K==_y:
			if K==_y:return
TV_CHANNELS='bullet','blitz','rapid',_Ab,'best','bot','racingKings','threeCheck','computer'
def tv_screen():
	try:A=api_get(_AK)
	except ApiError as E:status_screen('TV error',str(E.code),2.5);return
	B=[B for B in TV_CHANNELS if B in A]or list(A.keys())[:8];C=menu_select('Watch TV',B)
	if C is _A:return
	D=B[C];tv_game(D,A[D].get(_x))
def tv_game(chan,game_id):
	J='/api/stream/game/';G=game_id;F=chan
	if not G:return
	A=LiveGame.__new__(LiveGame);A.id=G;A.stream=Stream(J+G);A.game=_A;A.my_color=_C;A.names={_C:_H,_E:_H};A.ratings={_C:0,_E:0};A.wtime=0;A.btime=0;A.winc=0;A.binc=0;A.recv_t=time.monotonic();A.status=_K;A.winner=_A;A.offers={_C:_D,_E:_D};A.takes={_C:_D,_E:_D};A.gone=_D;A.view=_A;A.result_shown=_D;A.panel_msg='';A.panel_msg_t=0;A.last_sec=-1;A.result_text=''
	try:
		C=wait_event(A.stream,(_n,),timeout=20)
		if C is _A:return
		A.handle(C);B=BoardView(A.game,_C);A.view=B;B.sync_from_game();B.mark_all();E=0
		while _B:
			for C in A.stream.poll():
				A.handle(C);B.sync_from_game()
				if A.status!=_K and not E:E=time.monotonic()
			INP.update();check_back()
			if INP.down(_F):
				K=menu_select('TV %s'%F[:8],['Reload channel',_AG,_AI])
				if K==0:
					try:
						H=api_get(_AK);D=H.get(F,{}).get(_x)
						if D and D!=A.id:
							A.stream.close();A.id=D;A.stream=Stream(J+D);A.game=_A;C=wait_event(A.stream,(_n,),timeout=20)
							if C:A.handle(C);B.game=A.game;B.orient=_C;B.sync_from_game();B.mark_all()
					except Exception as I:print('tv reload:',I)
				elif K==1:B.flip()
				else:return
			if E and time.monotonic()-E>8:
				E=0
				try:
					H=api_get(_AK);D=H.get(F,{}).get(_x)
					if D and D!=A.id:
						A.stream.close();A.id=D;A.stream=Stream(J+D);A.game=_A;A.status=_K;C=wait_event(A.stream,(_n,),timeout=20)
						if C:A.handle(C);B.game=A.game;B.sync_from_game();B.mark_all()
				except Exception as I:print('tv next:',I)
			L=time.monotonic()
			if int(L*10)!=A.last_sec:A.last_sec=int(L*10);B.set_panel(top=A.names[_E],topclk=fmt_clock(A.clock(_E)),botclk=fmt_clock(A.clock(_C)),bot=A.names[_C],move=A.game.moves[-1]if A.game and A.game.moves else'',m=F[:5],extra=A.status[:5]if A.status!=_K else'')
			B.redraw();INP.clear_edges();time.sleep(.02)
	finally:
		A.stream.close()
		if A.view:A.view.kill()

def my_games_screen():
	try:B=api_ndjson_list('/api/games/user/%s?max=30&moves=true&opening=true'%qe(MY_NAME))
	except ApiError as E:status_screen('Games error',str(E.code),2.5);return
	if not B:status_screen(_AL,'none found',2);return
	C=[]
	for A in B:F=A.get(_z,{}).get(_Q,{})or{};G=A.get(_z,{}).get(_W,{})or{};H=((F.get(_A0)or{}).get(_S)or _H)[:8];I=((G.get(_A0)or{}).get(_S)or _H)[:8];J=A.get(_AF);K={_Q:'1-0',_W:'0-1',_A:'1/2'}.get(J,'*');L=(A.get(_AM)or{}).get('eco','');C.append('%s-%s %s %s'%(H,I,K,L))
	D=menu_select(_AL,C,footer='I replay  J back')
	if D is _A:return
	replay_screen(B[D])
def replay_screen(g):
	K=g.get(_AZ)or STARTPOS;F=g.get(_e,'');C=F.split()if isinstance(F,str)else list(F);L=g.get(_z,{}).get(_Q,{})or{};M=g.get(_z,{}).get(_W,{})or{};I=(L.get(_A0)or{}).get(_S)or'White';N=(M.get(_A0)or{}).get(_S)or'Black';O=I.lower()==MY_NAME.lower();D=ChessGame(K);A=BoardView(D,_C if O else _E);A.mark_all();B=0;P=g.get(_AE,'')
	try:
		while _B:
			INP.update();check_back()
			if INP.rep(_Z):A.move_cursor(0,-1)
			elif INP.rep(_a):A.move_cursor(0,1)
			elif INP.rep('A'):A.move_cursor(-1,0)
			elif INP.rep('D'):A.move_cursor(1,0)
			elif INP.down(_P):
				if B<len(C):
					E=C[B]
					if D.push_uci(E):B+=1;A.start_anim(name_sq(E[0:2]),name_sq(E[2:4]),D.board[name_sq(E[2:4])]);SND.play(_G);A.sync_from_game()
			elif INP.down(_I):
				if B>0:B-=1;D.rebuild(C[:B]);A.sync_from_game();A.mark_all();SND.play(_N)
			elif INP.down(_F):
				G=[(_AH,lambda:explorer_screen(C[:B])),('Eval',lambda:eval_screen(D.fen())),(_AG,A.flip),(_AI,_A)];H=menu_select('Replay',[A[0]for A in G])
				if H is _A:continue
				if G[H][1]is _A:return
				try:G[H][1]()
				except Back:return
				except ApiError as J:status_screen(_A9%J.code,J.body[:60],2)
			A.set_panel(top=N[:5],topclk='%d/%d'%(B,len(C)),botclk='',bot=I[:5],move=C[B-1]if B else'',m=P[:5],extra=(g.get('speed')or'')[:5]);A.redraw();INP.clear_edges();time.sleep(.01)
	except Back:return
	finally:A.kill()
def perf_lines(me):
	A=me;B=[];D=A.get('title');H=A.get(_m,_H);B.append(('%s%s'%(D+_b if D else'',H))[:26]);I=A.get('perfs',{})
	for E in('bullet','blitz','rapid',_Ab,_AJ,'correspondence'):
		F=I.get(E)
		if F:B.append('%-12s %s'%(E,F.get(_AD,_H)))
	C=A.get('count',{})
	if C:B.append('W%s D%s L%s'%(C.get(_q,0),C.get(_s,0),C.get('loss',0)))
	G=A.get('playTime',{})
	if G:B.append('time %dh'%(G.get('total',0)//3600))
	return B
def profile_screen():
	try:A=api_get(_Ac)
	except ApiError as B:status_screen('Profile error',str(B.code),2.5);return
	global MY_NAME,MY_ID;MY_NAME=A.get(_m,MY_NAME);MY_ID=str(A.get(_J,'')).lower();info_screen('Profile',perf_lines(A))
def search_screen():
	D=text_entry('Search player:',charset=CHARSET[:62],maxlen=16)
	if not D or len(D)<3:return
	try:B=api_get('/api/player/autocomplete?term='+qe(D))
	except ApiError as E:status_screen('Search error',str(E.code),2.5);return
	A=[]
	if isinstance(B,dict):B=B.get('result')or B.get('results')or[]
	for C in B:
		if isinstance(C,dict):A.append(C.get(_S)or C.get(_J))
		else:A.append(C)
	A=[A for A in A if A][:12]
	if not A:status_screen('Search','no results',2);return
	F=menu_select('Players',A)
	if F is _A:return
	G=A[F]
	try:H=api_get('/api/user/'+qe(G))
	except ApiError as E:status_screen('User error',str(E.code),2.5);return
	I=perf_lines(H)
	if H.get('disabled'):I.append('(disabled)')
	info_screen(G[:13],I)
def openings_screen():
	B=text_entry('Moves (uci):',charset=CHARSET[:62],maxlen=30,initial='')
	if not B:return
	D=B.split();E=ChessGame(STARTPOS);A=[]
	for C in D:
		if E.push_uci(C.lower()):A.append(C.lower())
		else:break
	if not A:SND.play(_O);status_screen('Openings','illegal move',2);return
	explorer_screen(A)

def explorer_screen(moves):
	global HOST,LIVE
	K='uci';J='san';G=moves;F='draws'
	if not G:return
	I=','.join(G);C=['moves: '+_b.join(G)[-26:]]
	# Opening-Explorer liegt nicht mehr auf lichess.org (/api/masters -> 404),
	# sondern auf explorer.lichess.ovh (Let's-Encrypt-Zert -> ISRG Root X1 noetig)
	_H0=HOST;HOST='explorer.lichess.ovh';LIVE=_A
	try:
		B=api_get('/masters?play=%s&moves=8'%qe(I));D=B.get(_AM)or{}
		if D:C.append(_AC%(D.get('eco',''),(D.get(_S)or'')[:20]))
		L=B.get(_Q,0)+B.get(F,0)+B.get(_W,0);C.append('games %d'%L);C.append('W%s D%s B%s'%(B.get(_Q,0),B.get(F,0),B.get(_W,0)))
		for A in(B.get(_e)or[])[:8]:E=A.get(_Q,0)+A.get(F,0)+A.get(_W,0);H=100*A.get(_Q,0)//E if E else 0;C.append('%s %s%% w%d'%(A.get(J,A.get(K,_H)),H,E))
	except ApiError as M:C.append('masters err %s'%M.code)
	try:
		B=api_get('/lichess?play=%s&moves=8'%qe(I));D=B.get(_AM)or{}
		if D:C.append('L:'+(D.get(_S)or'')[:22])
		for A in(B.get(_e)or[])[:6]:E=A.get(_Q,0)+A.get(F,0)+A.get(_W,0);H=100*A.get(_Q,0)//E if E else 0;C.append('~%s %s%%'%(A.get(J,A.get(K,_H)),H))
	except ApiError:0
	finally:HOST=_H0
	info_screen(_AH,C)
def eval_screen(fen):
	try:I=api_get('/api/cloud-eval?fen=%s&multiPv=3'%qe(fen))
	except ApiError as B:status_screen('Eval','not cached'if B.code==404 else'err %s'%B.code,2);return
	C=[]
	for A in(I.get('pvs')or[])[:3]:
		if A.get(_t)is not _A:D='mate %s'%A[_t]
		else:D='%+.2f'%(A.get('cp',0)/1e2)
		E=(A.get(_e)or'').split();F=''
		if E:
			G=ChessGame(fen);H=parse_uci(G.st,E[0])
			if H:F=san_of(G.st,H)
		C.append(_AC%(D,F))
	info_screen('Cloud eval',C or['no eval'])
def game_end(G):
	L=G.legal()
	if not L:
		B,C=in_check(G.st)
		if B:return('Checkmate','%s wins'%('Black' if G.active==_C else 'White'))
		return('Draw','Stalemate')
	P=[p for p in G.board if p]
	if all(p in'Kk'for p in P):return('Draw','bare kings')
	if len(P)<=3 and all(p in'KkBbNn'for p in P):return('Draw','insufficient')
	return _A
def local_play_screen():
	TM=menu_select('Time control',['1 min','3 min','5 min','10 min','15 min','no clock'])
	if TM is _A:return
	MIN=[1,3,5,10,15,0][TM]
	G=ChessGame(STARTPOS);A=BoardView(G,_C);A.sync_from_game();A.mark_all()
	CL={_C:MIN*60000,_E:MIN*60000};LT=time.monotonic()
	try:
		while _B:
			INP.update();check_back()
			N0=time.monotonic()
			if MIN>0:
				CL[G.active]-=int((N0-LT)*1000)
				if CL[G.active]<=0:
					status_screen('Flag','%s wins'%('Black' if G.active==_C else 'White'),3);break
			LT=N0
			if INP.rep(_Z):A.move_cursor(0,-1)
			elif INP.rep(_a):A.move_cursor(0,1)
			elif INP.rep('A'):A.move_cursor(-1,0)
			elif INP.rep('D'):A.move_cursor(1,0)
			elif INP.down(_P):
				C=A.cursor;N=G.board[C];R=N and((N.isupper()and G.active==_C)or(N.islower()and G.active==_E))
				if A.sel<0:
					if R:A.select(C);SND.play(_M)
					else:SND.play(_O)
				elif C==A.sel:A.deselect()
				elif C in A.dots:
					I=_A
					for D in G.legal():
						if D[0]==A.sel and D[1]==C:
							if D[2]:
								O=promo_dialog(G.active)
								if O is _A:break
								for E2 in G.legal():
									if E2[0]==A.sel and E2[1]==C and E2[2]==O:I=E2;break
							else:I=D
							break
					if I is not _A and G.push_uci(uci_of(I)):
						P=uci_of(I);A.deselect();A.start_anim(name_sq(P[0:2]),name_sq(P[2:4]),G.board[name_sq(P[2:4])]);SND.play(_G);A.sync_from_game();A.flip();A.mark_all()
						E=game_end(G)
						if E:status_screen(E[0],E[1],3);break
					else:SND.play(_O)
				elif R:A.deselect();A.select(C);SND.play(_M)
				else:A.deselect()
			elif INP.down(_I):A.deselect()
			elif INP.down(_F):
				H=menu_select('Local 2P',['Cloud eval','Explorer','Flip','Quit'])
				if H==0:
					try:eval_screen(G.fen())
					except Exception as E:_dbg_exc(E);status_screen('Eval failed',(str(E)or type(E).__name__)[:20],2)
					A.mark_all()
				elif H==1:
					try:explorer_screen(G.moves)
					except Exception as E:_dbg_exc(E);status_screen('Explorer failed',(str(E)or type(E).__name__)[:20],2)
					A.mark_all()
				elif H==2:A.flip()
				elif H==3 or H is _A:return
			A.set_panel(top='Black'if G.active==_C else'White',topclk=fmt_clock(CL[_E if G.active==_C else _C])if MIN>0 else'',bot='White'if G.active==_C else'Black',botclk=fmt_clock(CL[G.active])if MIN>0 else'',move=G.moves[-1]if G.moves else'',m='WASD+I',extra='K menu')
			A.redraw();INP.clear_edges();time.sleep(.01)
	except Back:0
	finally:A.kill()

MAIN_MENU=['Play','Puzzles','Watch TV',_AL,'Profile','Player search','Openings','Local 2P','WiFi setup','Quit']
def _make_sslctx():
	# A bare SSLContext has NO CA certs -> every verify fails (-12288), and CP 10.3.2
	# has a read-only verify_mode, so we cannot switch verify off. We MUST verify.
	# Prefer a context with ONLY the small GTS Root R4 (lichess is behind Cloudflare/GTS);
	# create_default_context() would load the whole firmware bundle and fragment the heap.
	gc.collect()
	try:
		proto=getattr(ssl,'PROTOCOL_TLS_CLIENT',getattr(ssl,'PROTOCOL_TLS',0))
		ctx=ssl.SSLContext(proto)
		try:ctx.load_verify_locations(cadata=GTS_ROOT_R4+'\\n'+ISRG_ROOT_X1);print('ssl: GTS R4 + ISRG X1 roots')
		except Exception as E:print('ssl: CA load on ctx failed:',E)
		return ctx
	except Exception as E:print('ssl: SSLContext(proto) failed:',E)
	try:
		ctx=ssl.create_default_context()
		try:ctx.load_verify_locations(cadata=GTS_ROOT_R4+'\\n'+ISRG_ROOT_X1);print('ssl: bundled GTS R4 + ISRG X1 loaded')
		except Exception as E:print('ssl: bundled CA unavailable:',E)
		print('ssl: default context ready');return ctx
	except Exception as E:print('ssl: default context failed:',E)
	try:
		ctx=ssl.SSLContext()
		try:ctx.verify_mode=getattr(ssl,'CERT_NONE',0)
		except Exception:0
		print('ssl: bare context, no CA bundle (verify will fail)')
		return ctx
	except Exception as E:print('ssl: bare ctx failed:',E);return _A
def _gmtime(secs):
	# UTC struct_time aus Epoch-Sekunden (CircuitPython hat kein time.gmtime)
	d=secs//86400;rem=secs%86400
	z=d+719468
	era=(z if z>=0 else z-146096)//146097
	doe=z-era*146097
	yoe=(doe-doe//1460+doe//36524-doe//146096)//365
	y=yoe+era*400
	doy=doe-(365*yoe+yoe//4-yoe//100)
	mp=(5*doy+2)//153
	day=doy-(153*mp+2)//5+1
	m=mp+3 if mp<10 else mp-9
	if m<=2:y+=1
	return time.struct_time((y,m,day,rem//3600,rem%3600//60,rem%60,0,0,0))
_MON={'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}
def _epoch(y,m,d,H,M,S):
	# days-from-civil (Hinnant) -> UTC seconds since 1970-01-01
	y-=1 if m<=2 else 0
	era=(y if y>=0 else y-399)//400
	yoe=y-era*400
	doy=(153*(m-3 if m>2 else m+9)+2)//5+d-1
	doe=yoe*365+yoe//4-yoe//100+doy
	return(era*146097+doe-719468)*86400+H*3600+M*60+S
def _http_date_epoch(data):
	# parse the 'Date: Fri, 19 Dec 2026 13:45:20 GMT' header of a raw HTTP response
	try:
		i=data.lower().find(b'date:')
		if i<0:return _A
		j=data.find(b'\r\n',i)
		v=data[i+5:j if j>=0 else len(data)].strip()
		p=v.decode(_U,_i).replace(',',' ').split()
		d=int(p[1]);mo=_MON.get(p[2][:3],0);y=int(p[3]);H,M,S=[int(x)for x in p[4].split(':')]
		if not mo:return _A
		return _epoch(y,mo,d,H,M,S)
	except Exception:return _A
def _set_rtc():
	try:
		import rtc
		r=rtc.RTC()
		print('rtc before:',r.datetime)
		if r.datetime.tm_year>=2024:return
	except Exception as E:print('rtc read failed:',E)
	# 1) NTP over UDP/123, several servers, recvfrom + recv (some networks block UDP/123)
	for _ip in('216.239.35.0','216.239.35.4','162.159.200.1','129.6.15.28'):
		try:
			s=POOL.socket(POOL.AF_INET,POOL.SOCK_DGRAM);s.settimeout(4)
			pkt=bytearray(48);pkt[0]=0x1B
			s.sendto(bytes(pkt),(_ip,123))
			data=_A
			try:data=s.recvfrom(48)[0]
			except Exception:
				try:data=s.recv(48)
				except Exception:0
			try:s.close()
			except Exception:0
			if data and len(data)>=44:
				secs=int.from_bytes(data[40:44],'big')-2208988800
				r=rtc.RTC();r.datetime=_gmtime(secs)
				print('rtc set via NTP',_ip,':',r.datetime);return
			print('ntp: no answer from',_ip)
		except Exception as E:print('ntp',_ip,'failed:',E)
	# 2) HTTP Date header over plain TCP/80 (TCP works even when UDP/123 is blocked);
	#    without a correct clock TLS cert verification fails (cert not yet valid)
	for _ip in('1.1.1.1','8.8.8.8','216.239.35.0'):
		try:
			s=POOL.socket(POOL.AF_INET,POOL.SOCK_STREAM);s.settimeout(6)
			s.connect((_ip,80))
			_snd(s,('GET / HTTP/1.0\r\nHost: %s\r\n\r\n'%_ip).encode())
			data=b'';T=time.monotonic()
			while time.monotonic()-T<6 and len(data)<4096:
				try:c=_rcv(s,256)
				except Exception:break
				if not c:break
				data+=c
			try:s.close()
			except Exception:0
			e=_http_date_epoch(data)
			if e is not _A:
				r=rtc.RTC();r.datetime=_gmtime(e)
				print('rtc set via HTTP Date from',_ip,':',r.datetime);return
			print('http: no Date header from',_ip)
		except Exception as E:print('http time',_ip,'failed:',E)
	# 3) last resort: fixed date (better than 2000, but short-lived certs may be not-yet-valid)
	try:
		import rtc
		r=rtc.RTC();r.datetime=time.struct_time((2026,12,19,12,0,0,5,353,0))
		print('rtc set to fixed 2026-12-19:',r.datetime)
	except Exception as E:print('rtc fixed set failed:',E)
def main():
	global SND,INP,POOL,SSLCTX,MY_NAME,MY_ID,GTS_ROOT_R4,ISRG_ROOT_X1,TLSRES,_BF;_BF=_D
	try:os.remove('/bootflag');_BF=_B
	except Exception:pass
	gc.collect();init_display();SND=SilentSound();INP=Input();_scratch();gc.collect();_repin();splash();gc.collect();wifi_setup_and_connect();gc.collect()
	if not TOKEN or TOKEN.startswith('lip_YOUR'):
		print('TOKEN is placeholder - edit code.py')
		status_screen('Set TOKEN','edit code.py first',4)
	else:
		release_display_for_tls();gc.collect()
		if POOL is _A:POOL=socketpool.SocketPool(wifi.radio)
		_set_rtc();gc.collect()
		if SSLCTX is _A:SSLCTX=_make_sslctx()
		GTS_ROOT_R4='';ISRG_ROOT_X1='';gc.collect()
		gc.collect();gc.collect();gc.collect();print('free heap before login:',_memfree());login_error=_A
		try:
			if globals().get('MY_NAME',_A) is not _A:MY_NAME=globals()['MY_NAME'];MY_ID=globals().get('MY_ID','')
			else:C=api_get(_Ac);MY_NAME=C.get(_m,'me');MY_ID=str(C.get(_J,'')).lower()
		except Exception as B:login_error=B;_dbg_exc(B);print('account/me failed:',B)
		gc.collect();init_display();gc.collect()
		try:SND=Sound();gc.collect()
		except Exception as B:print('audio init deferred/failed:',B);SND=SilentSound()
		if login_error is not _A:
			status_screen('Login failed',(str(login_error)or type(login_error).__name__)[:20],3)
			if not _BF:
				print('login failed on this boot (%s) -> /bootflag + hard reset for fresh heap'%type(login_error).__name__)
				try:open('/bootflag','w').write('1')
				except Exception:pass
				_poweroff_radio()
				import microcontroller;microcontroller.reset()
	while _B:
		try:A=menu_select('SPRIG LICHESS',MAIN_MENU,footer=MY_NAME[:12]+' W/S I ok')
		except Back:break
		if A is _A:continue
		try:
			if A==0:play_menu()
			elif A==1:puzzle_menu()
			elif A==2:tv_screen()
			elif A==3:my_games_screen()
			elif A==4:profile_screen()
			elif A==5:search_screen()
			elif A==6:openings_screen()
			elif A==7:local_play_screen()
			elif A==8:wifi_setup_and_connect(force_setup=_B)
			elif A==9:break
		except Back:0
		except ApiError as B:print('api error:',B.code,B.body[:100]);SND.play(_O);status_screen(_A9%B.code,B.body[:60],3)
		except Exception as B:_dbg_exc(B);print('error:',B);SND.play(_O);status_screen('Error',(str(B)or type(B).__name__)[:60],3)
		gc.collect()
	fill_screen(C_PANEL);D=Txt(40,56,C_ACCENT,'Bye!');refresh();SND.play(_r);time.sleep(.8);D.kill()
if __name__=='__main__':
	try:main()
	except Exception as e:
		print('fatal:',e)
		try:fill_screen(C_PANEL);t=Txt(2,50,C_RED,'Fatal error');t2=Txt(2,64,C_TEXT,str(e)[:26]);refresh()
		except Exception:0
		time.sleep(3)
