# net.py - minimal HTTPS client for MicroPython (socket + ssl, no CA verification to save RAM).
# DNS results are cached in /dnscache because the Sprig router's DNS is flaky.
import socket
import ssl
import json
import time
import gc

HOST = 'lichess.org'
PORT = 443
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


def resolve(host):
    """Return (ip, port); uses/refreshes /dnscache on failure."""
    try:
        ai = socket.getaddrinfo(host, PORT)
        ip = ai[0][-1][0]
        _dns_cache[host] = ip
        _save_dns_cache()
        return ip, PORT
    except Exception as e:
        print('net: dns failed for', host, e)
        if not _dns_cache:
            _load_dns_cache()
        ip = _dns_cache.get(host)
        if ip:
            print('net: using cached ip', ip)
            return ip, PORT
        raise


def tls_connect(host, timeout=20):
    """TCP connect first, then wrap with TLS (connect-then-wrap works reliably on rp2)."""
    ip, port = resolve(host)
    s = socket.socket()
    s.settimeout(timeout)
    s.connect((ip, port))
    try:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        try:
            ctx.verify_mode = ssl.CERT_NONE  # no CA storage -> saves RAM; home WiFi only
        except Exception:
            pass
        ss = ctx.wrap_socket(s, server_hostname=host)
    except Exception:
        ss = ssl.wrap_socket(s, server_hostname=host, cert_reqs=ssl.CERT_NONE)
    ss.settimeout(timeout)
    return ss


def _read_headers(ss):
    status = 0
    headers = {}
    line = ss.readline()
    if not line:
        raise OSError('empty response')
    try:
        status = int(line.split(b' ')[1])
    except Exception:
        pass
    while True:
        line = ss.readline()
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
            line = ss.readline()
            if not line:
                break
            try:
                n = int(line.strip().split(b';')[0], 16)
            except Exception:
                break
            if n == 0:
                ss.readline()
                break
            while n > 0:
                chunk = ss.read(min(n, 1024))
                if not chunk:
                    break
                out += chunk
                n -= len(chunk)
            ss.readline()
        return bytes(out)
    cl = headers.get('content-length')
    if cl:
        n = int(cl)
        out = bytearray()
        while len(out) < n:
            chunk = ss.read(min(n - len(out), 2048))
            if not chunk:
                break
            out += chunk
        return bytes(out)
    out = bytearray()
    while True:
        chunk = ss.read(2048)
        if not chunk:
            break
        out += chunk
    return bytes(out)


def request(method, path, body=None, token=None, accept='application/json',
            ctype='application/x-www-form-urlencoded', timeout=25, host=HOST):
    """One-shot HTTPS request. Returns (status, body_bytes). Closes the socket."""
    ss = tls_connect(host, timeout)
    try:
        if isinstance(body, str):
            body = body.encode()
        req = '%s %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: chess-sprig-mp/1.0\r\n' % (method, path, host)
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
        gc.collect()


def api_json(method, path, body=None, token=None, timeout=25):
    status, data = request(method, path, body=body, token=token, timeout=timeout)
    obj = None
    try:
        obj = json.loads(data.decode()) if data else None
    except Exception as e:
        print('net: bad json', e, data[:120])
    return status, obj


def open_stream(path, token=None, host=HOST, poll_timeout=0.5):
    """Open a long-lived NDJSON stream; socket timeout is short so the caller can poll buttons."""
    ss = tls_connect(host, 30)
    req = 'GET %s HTTP/1.1\r\nHost: %s\r\nUser-Agent: chess-sprig-mp/1.0\r\n' % (path, host)
    req += 'Accept: application/x-ndjson\r\n'
    if token:
        req += 'Authorization: Bearer %s\r\n' % token
    req += 'Connection: keep-alive\r\n\r\n'
    ss.write(req.encode())
    status, headers = _read_headers(ss)
    if status != 200:
        ss.close()
        raise OSError('stream status %d' % status)
    ss.settimeout(poll_timeout)
    return ss


def stream_line(ss):
    """One NDJSON line or None on timeout. Raises OSError on fatal errors."""
    try:
        line = ss.readline()
    except OSError as e:
        errno = e.args[0] if e.args else None
        if errno in (11, 110, -110):  # EAGAIN / ETIMEDOUT -> just no data yet
            return None
        raise
    if not line:
        raise OSError('stream closed')
    line = line.strip()
    if not line:
        return None
    return line
