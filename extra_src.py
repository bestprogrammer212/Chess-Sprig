# Optional screens, lazy-loaded from /extra.a85 on the Sprig (see _load_extra).
# Keep main_src.py small: the Pico W heap is ~169KB and the TLS handshake
# needs a large contiguous block, so these load only when the menu item runs.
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

