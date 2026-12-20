# lichess.py - Lichess Board API wrappers (token scope: board:play).
# Docs: https://lichess.org/api#tag/Boards
import net
import json

HOST = 'lichess.org'


def account(token):
    """-> (status, user dict). GET /api/account"""
    return net.api_json('GET', '/api/account', token=token)


def seek(token, color='random', time=3, increment=2, rated=False):
    """POST /api/board/game/seek -> (status, {'gameId': ...})"""
    body = 'rated=%s&color=%s&time=%d&increment=%d' % (
        'true' if rated else 'false', color, time, increment)
    return net.api_json('POST', '/api/board/game/seek', body=body, token=token)


def game_stream(token, game_id):
    """GET /api/board/game/stream/{id} -> NDJSON socket (poll with net.stream_line)."""
    return net.open_stream('/api/board/game/stream/%s' % game_id, token=token)


def move(token, game_id, uci):
    """POST /api/board/game/{id}/move/{uci} -> status (200 ok, 400 illegal)"""
    status, _ = net.request('POST', '/api/board/game/%s/move/%s' % (game_id, uci),
                            body=b'', token=token, ctype='text/plain')
    return status


def resign(token, game_id):
    status, _ = net.request('POST', '/api/board/game/%s/resign' % game_id,
                            body=b'', token=token, ctype='text/plain')
    return status


def abort(token, game_id):
    status, _ = net.request('POST', '/api/board/game/%s/abort' % game_id,
                            body=b'', token=token, ctype='text/plain')
    return status
