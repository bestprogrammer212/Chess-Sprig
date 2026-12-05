"""HTTP body / NDJSON / query-encoding tests (pure logic, fake sockets)."""
import unittest

import payload_loader


class FakeSock:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.sent = b''

    def recv(self, n):
        return self.chunks.pop(0) if self.chunks else b''

    def send(self, b):
        self.sent += b
        return len(b)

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


if __name__ == '__main__':
    unittest.main()
