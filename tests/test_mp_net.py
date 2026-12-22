"""Tests for net.py on CPython with stubbed socket/ssl modules."""
import importlib.util
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))


class FakeSock:
    def __init__(self, response=b''):
        self.response = bytearray(response)
        self.written = bytearray()
        self.timeout = None
        self.closed = False

    def settimeout(self, t):
        self.timeout = t

    def connect(self, addr):
        self.addr = addr

    def write(self, b):
        self.written += b

    def _line(self):
        i = self.response.find(b'\n')
        if i < 0:
            if not self.response:
                return b''
            out = bytes(self.response)
            self.response.clear()
            return out
        out = bytes(self.response[:i + 1])
        del self.response[:i + 1]
        return out

    def readline(self):
        return self._line()

    def read(self, n=-1):
        if n is None or n < 0 or n > len(self.response):
            n = len(self.response)
        out = bytes(self.response[:n])
        del self.response[:n]
        return out

    def close(self):
        self.closed = True


def load_net(sock_factory):
    """Import net.py fresh with stub socket/ssl; returns (net, last_sock)."""
    fake_socket = types.ModuleType('socket')
    fake_socket.getaddrinfo = lambda h, p: [(2, 1, 0, '', ('93.184.216.34', p))]
    holder = {}

    def _socket():
        s = sock_factory()
        holder['sock'] = s
        return s

    fake_socket.socket = _socket
    fake_ssl = types.ModuleType('ssl')
    fake_ssl.CERT_NONE = 0
    fake_ssl.PROTOCOL_TLS_CLIENT = 3

    class Ctx:
        def __init__(self, proto):
            self.verify_mode = None

        def wrap_socket(self, s, server_hostname=None):
            s.sni = server_hostname
            return s

    fake_ssl.SSLContext = Ctx
    fake_ssl.wrap_socket = lambda s, **kw: s
    old = {k: sys.modules.get(k) for k in ('socket', 'ssl')}
    sys.modules['socket'] = fake_socket
    sys.modules['ssl'] = fake_ssl
    try:
        spec = importlib.util.spec_from_file_location('mp_net', os.path.join(ROOT, 'net.py'))
        net = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(net)
    finally:
        for k, v in old.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return net, holder


class MpNetTests(unittest.TestCase):
    def test_request_content_length(self):
        resp = b'HTTP/1.0 200 OK\r\nContent-Length: 15\r\nContent-Type: application/json\r\n\r\n{"ok":true}xxxx'
        net, holder = load_net(lambda: FakeSock(resp))
        status, body = net.request('GET', '/api/account', token='lip_TEST')
        self.assertEqual(status, 200)
        self.assertEqual(body, b'{"ok":true}xxxx')
        req = bytes(holder['sock'].written).decode()
        self.assertIn('GET /api/account HTTP/1.0', req)
        self.assertIn('Authorization: Bearer lip_TEST', req)
        self.assertIn('Host: lichess.org', req)
        self.assertIn('Connection: close', req)
        self.assertEqual(holder['sock'].sni, 'lichess.org')

    def test_request_post_body(self):
        resp = b'HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\n{}'
        net, holder = load_net(lambda: FakeSock(resp))
        status, _ = net.request('POST', '/api/board/seek', body='color=white&time=3&increment=2', token='T')
        self.assertEqual(status, 200)
        req = bytes(holder['sock'].written).decode()
        self.assertIn('POST /api/board/seek HTTP/1.0', req)
        self.assertIn('Content-Length: 30', req)
        self.assertTrue(req.endswith('color=white&time=3&increment=2'))

    def test_chunked_body(self):
        resp = (b'HTTP/1.0 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
                b'5\r\nhello\r\n6\r\n world\r\n0\r\n\r\n')
        net, holder = load_net(lambda: FakeSock(resp))
        status, body = net.request('GET', '/x')
        self.assertEqual(status, 200)
        self.assertEqual(body, b'hello world')

    def test_stream_line_timeout_and_close(self):
        class TimeoutSock(FakeSock):
            def read(self, n=-1):
                raise OSError(110)

        net, _ = load_net(lambda: TimeoutSock())
        self.assertIsNone(net.stream_line(TimeoutSock()))
        with self.assertRaises(OSError):
            net.stream_line(FakeSock(b''))

    def test_api_json(self):
        resp = b'HTTP/1.0 200 OK\r\nContent-Length: 15\r\n\r\n{"gameId":"x1"}'
        net, _ = load_net(lambda: FakeSock(resp))
        status, obj = net.api_json('POST', '/api/board/seek', body='', token='T')
        self.assertEqual(status, 200)
        self.assertEqual(obj, {'gameId': 'x1'})

    def test_stream_line_fatal_oserror_clears_buffer(self):
        class ResetSock(FakeSock):
            def read(self, n=-1):
                raise OSError(104)  # ECONNRESET: fatal, kein Timeout/EAGAIN

        net, _ = load_net(lambda: ResetSock())
        ss = ResetSock()
        # halbe Zeile liegt schon im Puffer (aus frueherem read)
        net._stream_bufs[id(ss)] = b'{"type":"gameStart","id":"ab'
        with self.assertRaises(OSError):
            net.stream_line(ss)
        # Puffer muss geleert sein: kein Leak, keine id-Reuse-Kollision nach Reconnect
        self.assertNotIn(id(ss), net._stream_bufs)
        self.assertEqual(net._stream_bufs, {})

    def test_api_json_custom_host(self):
        resp = b'HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\n{}'
        net, holder = load_net(lambda: FakeSock(resp))
        status, obj = net.api_json('GET', '/masters?moves=8', host='explorer.lichess.org')
        self.assertEqual(status, 200)
        self.assertEqual(obj, {})
        req = bytes(holder['sock'].written).decode()
        self.assertIn('Host: explorer.lichess.org', req)

    def test_close_stream_clears_buffer(self):
        net, _ = load_net(lambda: FakeSock(b''))
        ss = FakeSock(b'')
        raw = FakeSock(b'')
        net._stream_bufs[id(ss)] = b'{"type":"gameStart"'
        net.close_stream(ss, raw)
        self.assertNotIn(id(ss), net._stream_bufs)
        self.assertTrue(ss.closed)
        self.assertTrue(raw.closed)


if __name__ == '__main__':
    unittest.main()
