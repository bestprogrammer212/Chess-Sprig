# Device self-test for Chess-Sprig. Runs ON the Sprig, via the REPL:
#   exec(open('/selftest.py').read())
# Prints one line per check: "SELFTEST <name> OK" / "SELFTEST <name> FAIL <err>"
# and a final "SELFTEST DONE ok=<n> fail=<n>". Copy to the CIRCUITPY drive as
# selftest.py (see tests/run_device_tests.py which does this automatically).
import gc, time, json

RESULTS = []

def check(name, fn):
    try:
        fn()
        RESULTS.append((name, 'OK', ''))
        print('SELFTEST %s OK' % name)
    except Exception as e:
        RESULTS.append((name, 'FAIL', repr(e)))
        print('SELFTEST %s FAIL %r' % (name, e))

# --- 1) heap sanity -----------------------------------------------------------
def t_heap():
    import gc
    free = gc.mem_free()
    print('SELFTEST heap free=%d' % free)
    assert free > 20000, 'heap too low: %d' % free
check('heap', t_heap)

# --- 2) wifi ------------------------------------------------------------------
def t_wifi():
    import wifi
    c = json.load(open('/wifi.json'))
    if not wifi.radio.enabled:
        wifi.radio.enabled = True
        time.sleep(6)
    if not wifi.radio.ipv4_address:
        wifi.radio.connect(c['ssid'], c['password'], timeout=30)
    ip = wifi.radio.ipv4_address
    assert ip, 'no ip'
    print('SELFTEST wifi ip=%s' % ip)
check('wifi', t_wifi)

# --- 3) load payload into a namespace (main() must NOT autorun) ---------------
NS = {'__name__': 'selftest_payload'}
def t_payload():
    import zlib
    src = open('/code.py').read()
    pre = src.split('def _wifi_preconnect')[0]
    exec(pre, NS)  # gives NS DEC85 + TOKEN
    f = open('/payload.a85')
    n = 0
    for l in f:
        l = l.strip()
        if l:
            exec(zlib.decompress(NS['DEC85'](l)), NS)
            n += 1
    f.close()
    gc.collect()
    print('SELFTEST payload chunks=%d free=%d' % (n, gc.mem_free()))
    assert n > 0, 'no chunks'
    assert 'api_get' in NS and 'parse_fen' in NS, 'core funcs missing'
check('payload_load', t_payload)

# --- 4) TLS + login against lichess ------------------------------------------
def t_api():
    import socketpool, wifi
    NS['POOL'] = socketpool.SocketPool(wifi.radio)
    NS['SSLCTX'] = NS['_make_sslctx']()
    gc.collect()
    print('SELFTEST free before api=%d' % gc.mem_free())
    r = NS['api_get']('/api/account')
    user = r.get('username')
    assert user, 'no username in /api/account'
    print('SELFTEST account user=%s' % user)
    r2 = NS['api_get']('/api/account/playing')   # keep-alive reuse on same socket
    print('SELFTEST playing=%r' % (r2,))
check('api_login', t_api)

# --- 5) chess engine sanity ----------------------------------------------------
def t_chess():
    st = NS['parse_fen']('startpos')
    moves = NS['pseudo_moves'](st)
    assert len(moves) == 20, 'startpos should have 20 moves, got %d' % len(moves)
    mv = [m for m in moves if (m[0] if isinstance(m, tuple) else m).startswith('e2e4')][0]
    st2 = NS['apply_move'](st, mv)
    assert st2, 'apply_move failed'
    print('SELFTEST chess ok')
check('chess', t_chess)

# --- 6) extra.a85 lazy load ----------------------------------------------------
def t_extra():
    ok = NS['_load_extra']()
    assert ok, 'extra load failed'
    assert 'puzzle_screen' in NS, 'extra funcs missing'
    print('SELFTEST extra ok, free=%d' % gc.mem_free())
check('extra_load', t_extra)

ok = sum(1 for r in RESULTS if r[1] == 'OK')
fail = len(RESULTS) - ok
print('SELFTEST DONE ok=%d fail=%d' % (ok, fail))
