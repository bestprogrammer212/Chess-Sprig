"""HTTP body / NDJSON / query-encoding tests (pure logic, fake sockets)."""
import time
import unittest

import payload_loader


class FakeSock:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.sent = b''
        self.timeout = None

    def recv(self, n):
        # behave like a real socket: never return more than n bytes
        if not self.chunks:
            return b''
        c = self.chunks[0]
        if len(c) <= n:
            self.chunks.pop(0)
            return c
        self.chunks[0] = c[n:]
        return c[:n]

    def send(self, b):
        self.sent += b
        return len(b)

    def settimeout(self, t):
        self.timeout = t

    def close(self):
        pass


class SlowSock:
    """Delivers the response in tiny pieces to exercise the fill loop."""

    def __init__(self, data, step=3):
        self.data = data
        self.pos = 0
        self.step = step

    def recv(self, n):
        if self.pos >= len(self.data):
            return b''
        chunk = self.data[self.pos:self.pos + self.step]
        self.pos += self.step
        return chunk

    def send(self, b):
        return len(b)

    def close(self):
        pass


def chunked(data, size=7):
    out = b''
    for i in range(0, len(data), size):
        part = data[i:i + size]
        out += ('%x\r\n' % len(part)).encode() + part + b'\r\n'
    return out + b'0\r\n\r\n'


class NetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = payload_loader.load_payload()
        cls.m['TOKEN'] = 'lip_TEST'   # request() reads the global TOKEN

    def _body(self, resp, slow=False):
        sock = SlowSock(resp) if slow else FakeSock([resp])
        r = self.m['Reader'](sock)
        r.line()
        headers = {}
        while True:
            line = r.line()
            if line == '':
                break
            k, _, v = line.partition(':')
            headers[k.strip().lower()] = v.strip()
        return bytes(r.body(headers, 5))

    def test_content_length(self):
        resp = b'HTTP/1.1 200 OK\r\nContent-Length: 11\r\n\r\nhello world'
        self.assertEqual(self._body(resp), b'hello world')

    def test_chunked(self):
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
                b'5\r\nhello\r\n6\r\n world\r\n0\r\n\r\n')
        self.assertEqual(self._body(resp), b'hello world')

    def test_chunked_split_across_reads(self):
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
                b'5\r\nhello\r\n6\r\n world\r\n0\r\n\r\n')
        self.assertEqual(self._body(resp, slow=True), b'hello world')

    def test_chunked_with_trailers(self):
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
                b'5\r\nhello\r\n0\r\nX-Trailer: 1\r\n\r\n')
        self.assertEqual(self._body(resp), b'hello')

    def test_chunked_json(self):
        payload = b'{"username":"alice","id":"a1"}'
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
                + chunked(payload, 5))
        self.assertEqual(self._body(resp), payload)

    def test_read_all_no_length(self):
        resp = b'HTTP/1.1 200 OK\r\n\r\nhello world'
        self.assertEqual(self._body(resp), b'hello world')

    def test_ndjson_plain(self):
        nd = self.m['Ndjson'](FakeSock([b'{"a":1}\n{"b":2}\n']), {})
        self.assertEqual(nd.poll(), '{"a":1}')
        self.assertEqual(nd.poll(), '{"b":2}')
        with self.assertRaises(EOFError):
            nd.poll()

    def test_ndjson_chunked(self):
        raw = chunked(b'{"a":1}\n{"b":2}\n', 5)
        nd = self.m['Ndjson'](FakeSock([raw]), {'transfer-encoding': 'chunked'})
        self.assertEqual(nd.poll(), '{"a":1}')
        self.assertEqual(nd.poll(), '{"b":2}')
        with self.assertRaises(EOFError):
            nd.poll()

    def test_ndjson_chunked_split(self):
        raw = chunked(b'{"a":1}\n{"b":2}\n', 5)
        nd = self.m['Ndjson'](SlowSock(raw, 4), {'transfer-encoding': 'chunked'})
        self.assertEqual(nd.poll(), '{"a":1}')
        self.assertEqual(nd.poll(), '{"b":2}')

    def test_qe(self):
        qe = self.m['qe']
        self.assertEqual(qe('abcXYZ019'), 'abcXYZ019')
        self.assertEqual(qe('a-b_c.d~e'), 'a-b_c.d~e')
        self.assertEqual(qe('a b'), 'a%20b')
        self.assertEqual(qe('?&='), '%3F%26%3D')
        # non-ASCII must be percent-encoded as UTF-8, not passed through raw
        self.assertEqual(qe('é'), '%C3%A9')
        self.assertEqual(qe('Üser name'), '%C3%9Cser%20name')

    def test_fmt_clock(self):
        f = self.m['fmt_clock']
        self.assertEqual(f(0), '0.0')
        self.assertEqual(f(1500), '1.5')
        self.assertEqual(f(10000), '10.0')
        self.assertEqual(f(60000), '1:00')
        self.assertEqual(f(61500), '1:01')
        self.assertEqual(f(-5), '0.0')

    # --- memory-safety regression tests -------------------------------------
    # The TLS handshake fragments the heap so badly that a fresh multi-KB
    # allocation for the response body fails even with ~65KB free (this is
    # what crashed /api/account/me on the device).  The Reader must therefore
    # reuse the preallocated SCRATCH buffer and never copy a big body into a
    # new block.  SCRATCH is only 8KB: large enough for the real ~7.9KB
    # account response, small enough to leave room for the handshake.

    def test_scratch_allocated_lazily(self):
        m = self.m
        m['SCRATCH'] = None
        self.assertIsNone(m['SCRATCH'])   # nothing allocated at exec time
        m['_scratch']()                   # allocated on first network use
        self.assertIsInstance(m['SCRATCH'], bytearray)
        self.assertEqual(len(m['SCRATCH']), 0)
        r = m['Reader'](FakeSock([b'']))
        self.assertIs(r.buf, m['SCRATCH'])
        # growing the buffer must not replace the preallocated object
        r.buf += b'x' * 8000
        self.assertIs(r.buf, m['SCRATCH'])
        self.assertEqual(len(m['SCRATCH']), 8000)

    def test_scratch_allocation_is_non_fatal(self):
        # a failed body-buffer allocation must degrade to a small bytearray,
        # never raise out of request()
        m = self.m
        m['SCRATCH'] = None
        real = bytearray
        def oom(*a, **k):
            raise MemoryError('oom')
        m['bytearray'] = oom
        try:
            m['_scratch']()
        finally:
            m['bytearray'] = real
        self.assertIsNone(m['SCRATCH'])
        m['_scratch']()
        self.assertIsInstance(m['SCRATCH'], bytearray)

    def _read_headers(self, resp):
        r = self.m['Reader'](FakeSock([resp]))
        r.line()
        headers = {}
        while True:
            line = r.line()
            if line == '':
                break
            k, _, v = line.partition(':')
            headers[k.strip().lower()] = v.strip()
        return r, headers

    def test_content_length_hands_over_scratch_without_copy(self):
        payload = b'{"username":"alice","id":"a1"}'
        resp = (b'HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n' % len(payload)) + payload
        r, headers = self._read_headers(resp)
        body = r.body(headers, 5)
        self.assertEqual(bytes(body), payload)
        self.assertIs(body, self.m['SCRATCH'])  # no second big block

    def test_large_content_length_body(self):
        payload = b'{"x":"' + b'a' * 9000 + b'"}'
        resp = (b'HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n' % len(payload)) + payload
        self.assertEqual(self._body(resp), payload)

    def test_large_chunked_body(self):
        payload = b'{"x":"' + b'a' * 9000 + b'"}'
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n' + chunked(payload, 512))
        self.assertEqual(self._body(resp), payload)

    def test_chunked_body_with_embedded_newlines(self):
        # NDJSON: the decoded body contains '\n' separators
        rows = [b'{"i":%d,"s":"%s"}' % (i, b'x' * 40) for i in range(200)]
        payload = b'\n'.join(rows) + b'\n'
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n' + chunked(payload, 300))
        self.assertEqual(self._body(resp), payload)

    def test_api_get_large_account_body(self):
        # >8KB, so it exercises the grow path; the real /api/account/me
        # response measured on the device is ~7.9KB and fits SCRATCH directly
        payload = (b'{"id":"a1","username":"alice","perfs":{'
                   + b','.join(b'"p%d":{"games":%d,"rating":%d}' % (i, i, 1500 + i)
                               for i in range(260)) + b'}}')
        self.assertGreater(len(payload), 8192)
        resp = (b'HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n' % len(payload)) + payload
        self.m['_open_socket'] = lambda timeout: FakeSock([resp])
        out = self.m['api_get']('/api/account/me')
        self.assertEqual(out['username'], 'alice')
        self.assertEqual(out['id'], 'a1')

    def test_api_ndjson_list_streams_large_response(self):
        # a 30-game list is ~20KB: it must be streamed, not buffered in SCRATCH
        rows = [b'{"id":"g%05d","moves":"%s","opening":{"eco":"C44","name":"Ponziani","ply":4}}'
                % (i, b'e4 e5 Nf3 Nc6 ' * 20) for i in range(60)]
        body = b'\n'.join(rows) + b'\n'
        self.assertGreater(len(body), 16384)
        resp = (b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n' + chunked(body, 512))
        self.m['_open_socket'] = lambda timeout: FakeSock([resp])
        out = self.m['api_ndjson_list']('/api/games/user/x', timeout=30)
        self.assertEqual(len(out), 60)
        self.assertEqual(out[0]['id'], 'g00000')
        self.assertEqual(out[-1]['id'], 'g00059')

    def test_api_ndjson_list_content_length_last_line(self):
        # non-chunked NDJSON without a trailing newline: the last row must not be lost
        rows = [b'{"i":%d}' % i for i in range(50)]
        body = b'\n'.join(rows)
        resp = (b'HTTP/1.1 200 OK\r\nContent-Type: application/x-ndjson\r\nContent-Length: %d\r\n\r\n'
                % len(body)) + body
        self.m['_open_socket'] = lambda timeout: FakeSock([resp])
        out = self.m['api_ndjson_list']('/x', timeout=30)
        self.assertEqual(len(out), 50)
        self.assertEqual(out[-1]['i'], 49)

    def test_stream_first_event_not_lost(self):
        # the Reader reads headers with 512-byte fills, so the first event can
        # already be sitting in its buffer; Ndjson must be seeded with it
        ev1 = b'{"type":"gameFull","id":"g1"}'
        ev2 = b'{"type":"gameState","moves":"e2e4"}'
        raw = b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
        body = (b'%x\r\n' % (len(ev1) + 1 + len(ev2) + 1)) + ev1 + b'\n' + ev2 + b'\n' + b'0\r\n\r\n'
        self.m['_open_socket'] = lambda timeout: FakeSock([raw + body])
        st = self.m['Stream']('/api/board/game/stream/g1')
        self.assertEqual(st.nd.poll(), ev1.decode())

    def test_request_drops_scratch_to_fit_tls(self):
        # if the handshake is out of memory the body buffer is dropped for the
        # retry and rebuilt afterwards, so the body still gets a buffer
        m = self.m
        m['_scratch']()
        calls = {'n': 0}
        resp = b'HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nhello'
        def flaky(timeout):
            calls['n'] += 1
            if calls['n'] == 1:
                raise MemoryError('oom')
            return FakeSock([resp])
        m['_open_socket'] = flaky
        st, h, body = m['request']('GET', '/x')
        self.assertEqual(calls['n'], 2)
        self.assertEqual(st, 200)
        self.assertEqual(bytes(body), b'hello')
        self.assertIsInstance(m['SCRATCH'], bytearray)

    def test_repeated_requests_reuse_scratch(self):
        for i in range(4):
            payload = b'{"i":%d}' % i
            resp = (b'HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n' % len(payload)) + payload
            self.assertEqual(self._body(resp), payload)
            self.assertEqual(bytes(self.m['SCRATCH']), payload)


class TlsReserveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = payload_loader.load_payload()

    def test_open_socket_frees_and_repins_tls_reserve(self):
        # anti-fragmentation reserve: _open_socket must free the pinned block
        # before the handshake and re-pin a block afterwards
        m = self.m

        class Sock:
            def settimeout(self, t): pass
            def connect(self, addr): pass
            def close(self): pass

        class FakeSSL:
            def wrap_socket(self, s, server_hostname=None):
                return s

        class FakePool:
            AF_INET = 2
            SOCK_STREAM = 1
            def getaddrinfo(self, *a):
                return [(0, 0, 0, 0, ('1.2.3.4', 443))]
            def socket(self, *a):
                return Sock()

        m['POOL'] = FakePool()
        m['SSLCTX'] = FakeSSL()
        m['TLSRES'] = bytearray(32768)
        s = m['_open_socket'](5)
        self.assertIsInstance(m['TLSRES'], bytearray)   # re-pinned after handshake
        self.assertGreater(len(m['TLSRES']), 0)
        s.close()

    def test_repin_sizes(self):
        m = self.m
        m['TLSRES'] = None
        m['_repin']()
        self.assertIsInstance(m['TLSRES'], bytearray)
        self.assertGreaterEqual(len(m['TLSRES']), 8192)


class HttpDateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = payload_loader.load_payload()

    def test_http_date_epoch(self):
        import calendar
        m = self.m
        resp = (b'HTTP/1.1 404 Not Found\r\n'
                b'Date: Fri, 19 Dec 2026 13:45:20 GMT\r\n'
                b'Content-Length: 0\r\n\r\n')
        want = calendar.timegm((2026, 12, 19, 13, 45, 20, 0, 0, 0))
        self.assertEqual(m['_http_date_epoch'](resp), want)
        # lowercase header name, no trailing CRLF
        resp2 = b'HTTP/1.0 200 OK\r\ndate: Mon, 01 Jan 2024 00:00:01 GMT'
        self.assertEqual(m['_http_date_epoch'](resp2), calendar.timegm((2024, 1, 1, 0, 0, 1, 0, 0, 0)))
        # no Date header -> None
        self.assertIsNone(m['_http_date_epoch'](b'HTTP/1.1 200 OK\r\n\r\n'))

    def test_gmtime(self):
        # CircuitPython hat kein time.gmtime - eigener Helfer, gegen calendar vergleichen
        import calendar
        m = self.m
        for epoch in (0, 1767225600, 1789999999, 951782400):  # 1970, 2026-01-01, 2026-12-19 ~, 2000-02-29
            st = m['_gmtime'](epoch)
            want = time.gmtime(epoch)
            self.assertEqual((st.tm_year, st.tm_mon, st.tm_mday, st.tm_hour, st.tm_min, st.tm_sec),
                             (want.tm_year, want.tm_mon, want.tm_mday, want.tm_hour, want.tm_min, want.tm_sec),
                             epoch)

    def test_epoch(self):
        import calendar
        m = self.m
        self.assertEqual(m['_epoch'](1970, 1, 1, 0, 0, 0), 0)
        self.assertEqual(m['_epoch'](2026, 12, 19, 13, 45, 20),
                         calendar.timegm((2026, 12, 19, 13, 45, 20, 0, 0, 0)))
        self.assertEqual(m['_epoch'](2000, 2, 29, 12, 0, 0),
                         calendar.timegm((2000, 2, 29, 12, 0, 0, 0, 0, 0)))


if __name__ == '__main__':
    unittest.main()
