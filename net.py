# net.py - minimal HTTPS client for MicroPython (socket + ssl, no CA verification to save RAM).
# DNS results are cached in /dnscache because the Sprig router's DNS is flaky.
import socket
import ssl
import json
import time
import gc

HOST = 'lichess.org'
PORT = 443
# last-resort hardcoded IPs (Cloudflare edges for lichess.org, Dec 2026)
FALLBACK_IPS = {'lichess.org': ['104.20.23.26', '172.66.163.69'],
                'explorer.lichess.org': ['104.20.23.26', '172.66.163.69']}
_dns_cache = {}


def _load_dns_cache():
    global _dns_cache
    try:
        _dns_cache = json.load(open('/dnscache'))
    except Exception:
        _dns_cache = {}


def _save_dns_cache():
    try:
        json.dump(_dns_cache, open('/dnscache', 'w'))
    except Exception:
        pass


def _dns_udp(host, server, timeout=3):
    """Minimal DNS A-record query over UDP (bypasses the flaky router DNS)."""
    q = b''
    for part in host.split('.'):
        q += bytes((len(part),)) + part.encode()
    q += b'\x00'
    pkt = b'\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00' + q + b'\x00\x01\x00\x01'
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(pkt, (server, 53))
        data, _ = s.recvfrom(512)
    finally:
        s.close()
    ancount = data[6] * 256 + data[7]
    i = 12
    while True:  # skip question name
        l = data[i]
        if l == 0:
            i += 1
            break
        if l & 0xC0:
            i += 2
            break
        i += l + 1
    i += 4  # qtype + qclass
    ips = []
    for _ in range(ancount):
        while True:  # skip answer name
            l = data[i]
            if l == 0:
                i += 1
                break
            if l & 0xC0:
                i += 2
                break
            i += l + 1
        rtype = data[i] * 256 + data[i + 1]
        rdlen = data[i + 8] * 256 + data[i + 9]
        i += 10
        if rtype == 1 and rdlen == 4:
            ips.append('%d.%d.%d.%d' % (data[i], data[i + 1], data[i + 2], data[i + 3]))
        i += rdlen
    return ips


def resolve(host):
    """Return a list of IPs: system DNS -> DNS-over-UDP (1.1.1.1/8.8.8.8/9.9.9.9) -> /dnscache."""
    try:
        ips = []
        for ai in socket.getaddrinfo(host, PORT):
            ip = ai[-1][0]
            if ip not in ips:
                ips.append(ip)
        if ips:
            _dns_cache[host] = ips
            _save_dns_cache()
            return ips
    except Exception as e:
        print('net: system dns failed for', host, e)
    for srv in ('1.1.1.1', '8.8.8.8', '9.9.9.9'):
        try:
            ips = _dns_udp(host, srv)
            if ips:
                print('net: dns via', srv, ips)
                _dns_cache[host] = ips
                _save_dns_cache()
                return ips
        except Exception as e:
            print('net: udp dns via', srv, 'failed', e)
    if not _dns_cache:
        _load_dns_cache()
    ips = _dns_cache.get(host) or []
    if isinstance(ips, str):
        ips = [ips]
    for ip in FALLBACK_IPS.get(host, []):
        if ip not in ips:
            ips.append(ip)
    if ips:
        print('net: using cached/fallback ips', ips)
        return ips
    raise OSError('dns failed for ' + host)


_tls_reserve = None
try:
    # Contiguous block for the TLS handshake (gc never compacts; main.py imports
    # net right after a gc.collect(), so this lands as one big chunk).
    _tls_reserve = bytearray(24576)
except Exception:
    _tls_reserve = None


def _release_reserve():
    global _tls_reserve
    r = _tls_reserve
    _tls_reserve = None
    del r
    gc.collect()


def _reacquire_reserve():
    global _tls_reserve
    if _tls_reserve is None:
        try:
            _tls_reserve = bytearray(24576)
        except Exception:
            _tls_reserve = None


def tls_connect(host, timeout=20, retries=5):
    """TCP connect first, then wrap with TLS (connect-then-wrap works on rp2).
    Retries with a fresh socket on transient errors (ECONNABORTED etc.).
    Returns (tls_socket, raw_socket) - settimeout exists only on the raw socket."""
    last = None
    ips = []
    for attempt in range(retries):
        try:  # re-resolve every attempt (router DNS is flaky) and merge with fallbacks
            fresh = resolve(host)
        except Exception as e:
            fresh = []
            last = e
        for ip in fresh:
            if ip not in ips:
                ips.append(ip)
        for ip in FALLBACK_IPS.get(host, []):
            if ip not in ips:
                ips.append(ip)
        for ip in ips:
            s = None
            try:
                s = socket.socket()
                s.settimeout(timeout)
                s.connect((ip, PORT))
                _release_reserve()
                try:
                    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    try:
                        ctx.verify_mode = ssl.CERT_NONE  # no CA storage -> saves RAM; home WiFi only
                    except Exception:
                        pass
                    ss = ctx.wrap_socket(s, server_hostname=host)
                except Exception:
                    ss = ssl.wrap_socket(s, server_hostname=host, cert_reqs=ssl.CERT_NONE)
                _reacquire_reserve()
                return ss, s
            except Exception as e:
                last = e
                print('net: tls_connect %s attempt %d failed: %r' % (ip, attempt, e))
                try:
                    if s:
                        s.close()
                except Exception:
                    pass
                gc.collect()
        if attempt < retries - 1:
            time.sleep(1.0 + attempt * 1.5)  # backoff: lichess sometimes RSTs (ECONNABORTED)
    raise last


_stream_bufs = {}


def _read(ss, n):
    """Read up to n bytes, draining our own line-buffer first (ss.read alone would
    miss bytes that _readline already consumed into _stream_bufs)."""
    key = id(ss)
    buf = _stream_bufs.get(key, b'')
    if buf:
        if len(buf) >= n:
            _stream_bufs[key] = buf[n:]
            return buf[:n]
        out = buf
        _stream_bufs[key] = b''
        chunk = ss.read(n - len(out))
        if chunk:
            out += chunk
        return out
    return ss.read(n)


def _readline(ss, timeout=30):
    """Read one line from a TLS socket via read() (SSLSocket has no readline on rp2)."""
    key = id(ss)
    t0 = time.time()
    while True:
        buf = _stream_bufs.get(key, b'')
        nl = buf.find(b'\n')
        if nl >= 0:
            line = buf[:nl + 1]
            _stream_bufs[key] = buf[nl + 1:]
            return line
        try:
            chunk = ss.read(256)
        except OSError as e:
            errno = e.args[0] if e.args else None
            if errno in (11, 110, -110) and time.time() - t0 < timeout:
                time.sleep(0.05)
                continue
            raise
        if not chunk:
            _stream_bufs.pop(key, None)
            return b''
        _stream_bufs[key] = buf + chunk
        if time.time() - t0 > timeout:
            raise OSError('readline timeout')


def _read_headers(ss):
    status = 0
    headers = {}
    line = _readline(ss)
    if not line:
        raise OSError('empty response')
    try:
        status = int(line.split(b' ')[1])
    except Exception:
        pass
    while True:
        line = _readline(ss)
        if not line or line in (b'\r\n', b'\n'):
            break
        try:
            k, v = line.decode().split(':', 1)
            headers[k.strip().lower()] = v.strip()
        except Exception:
            pass
    return status, headers


def _read_body(ss, headers):
    te = headers.get('transfer-encoding', '')
    if 'chunked' in te:
        out = bytearray()
        while True:
            line = _readline(ss)
            if not line:
                break
            try:
                n = int(line.strip().split(b';')[0], 16)
            except Exception:
                break
            if n == 0:
                _readline(ss)
                break
            while n > 0:
                chunk = _read(ss, min(n, 1024))
                if not chunk:
                    break
                out += chunk
                n -= len(chunk)
            _readline(ss)
        return bytes(out)
    cl = headers.get('content-length')
    if cl:
        n = int(cl)
        out = bytearray()
        while len(out) < n:
            chunk = _read(ss, min(n - len(out), 2048))
            if not chunk:
                break
            out += chunk
        return bytes(out)
    out = bytearray()
    while True:
        chunk = _read(ss, 2048)
        if not chunk:
            break
        out += chunk
    return bytes(out)


def request(method, path, body=None, token=None, accept='application/json',
            ctype='application/x-www-form-urlencoded', timeout=25, host=HOST):
    """One-shot HTTPS request. Returns (status, body_bytes). Closes the socket."""
    ss, raw = tls_connect(host, timeout)
    try:
        if isinstance(body, str):
            body = body.encode()
        req = '%s %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: chess-sprig-mp/1.0\r\n' % (method, path, host)
        req += 'Accept: %s\r\n' % accept
        if token:
            req += 'Authorization: Bearer %s\r\n' % token
        if body is not None:
            req += 'Content-Type: %s\r\nContent-Length: %d\r\n' % (ctype, len(body))
        req += 'Connection: close\r\n\r\n'
        ss.write(req.encode())
        if body is not None:
            ss.write(body)
        status, headers = _read_headers(ss)
        data = _read_body(ss, headers)
        return status, data
    finally:
        try:
            ss.close()
        except Exception:
            pass
        try:
            raw.close()
        except Exception:
            pass
        gc.collect()


def api_json(method, path, body=None, token=None, timeout=25, host=HOST):
    status, data = request(method, path, body=body, token=token, timeout=timeout, host=host)
    obj = None
    try:
        obj = json.loads(data.decode()) if data else None
    except Exception as e:
        print('net: bad json', e, data[:120])
    return status, obj


def open_stream(path, token=None, host=HOST, poll_timeout=0.1):
    """Open a long-lived NDJSON stream; raw socket timeout is short so the caller
    can poll buttons between events. Returns (tls_socket, raw_socket)."""
    ss, raw = tls_connect(host, 30)
    req = 'GET %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: chess-sprig-mp/1.0\r\n' % (path, host)
    req += 'Accept: application/x-ndjson\r\n'
    if token:
        req += 'Authorization: Bearer %s\r\n' % token
    req += '\r\n'  # HTTP/1.0: response is never chunked -> clean NDJSON lines
    # (no "Connection: close" header: with it, lichess stalls the stream body)
    ss.write(req.encode())
    status, headers = _read_headers(ss)
    if status != 200:
        _stream_bufs.pop(id(ss), None)  # Socket wird geschlossen -> Puffer freigeben
        try:
            ss.close()
            raw.close()
        except Exception:
            pass
        raise OSError('stream status %d' % status)
    raw.settimeout(poll_timeout)
    return ss, raw


def stream_line(ss):
    """One NDJSON line or None on timeout. Raises OSError on fatal errors."""
    try:
        line = _readline(ss, timeout=0.05)
    except OSError as e:
        errno = e.args[0] if e.args else None
        if errno in (11, 110, -110, 'readline timeout') or str(e) == 'readline timeout':
            return None
        # fataler Fehler: Puffer freigeben, BEVOR die Exception geworfen wird,
        # sonst Leak + id-Reuse-Kollision (korruptes JSON) nach Reconnect
        _stream_bufs.pop(id(ss), None)
        raise
    if not line:
        _stream_bufs.pop(id(ss), None)
        raise OSError('stream closed')
    line = line.strip()
    return line if line else None


def close_stream(ss, raw=None):
    """Close a stream opened by open_stream and free its line buffer."""
    _stream_bufs.pop(id(ss), None)
    try:
        ss.close()
    except Exception:
        pass
    if raw is not None:
        try:
            raw.close()
        except Exception:
            pass
