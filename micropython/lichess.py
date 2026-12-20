# lichess.py - Lichess Board API wrappers (token scope: board:play).
# Docs: https://lichess.org/api#tag/Boards
import net
import json

HOST = 'lichess.org'


def account(token):
    """-> (status, user dict). GET /api/account"""
    return net.api_json('GET', '/api/account', token=token)


def seek(token, color='random', time=10, increment=0, rated=False):
    """POST /api/board/seek -> (status, body). Success = 200 with EMPTY body;
    the gameId arrives later via my_game(). time is in MINUTES; board seeks need
    time*60 + 40*increment >= 480s (min 8+0)."""
    body = 'rated=%s&color=%s&time=%d&increment=%d' % (
        'true' if rated else 'false', color, time, increment)
    return net.api_json('POST', '/api/board/seek', body=body, token=token)


def my_game(token):
    """GET /api/account/playing -> gameId of the current game or None."""
    st, obj = net.api_json('GET', '/api/account/playing', token=token)
    if st == 200 and obj:
        np = obj.get('nowPlaying') or []
        if np:
            return np[0].get('gameId')
    return None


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


def seek_cancel(token):
    """POST /api/board/seek/cancel -> status. Cancels a running lobby seek."""
    status, _ = net.request('POST', '/api/board/seek/cancel',
                            body=b'', token=token, ctype='text/plain')
    return status


def draw_offer(token, game_id):
    """POST /api/board/game/{id}/draw/yes -> status. Offers a draw; if the opponent
    already offered, this accepts it."""
    status, _ = net.request('POST', '/api/board/game/%s/draw/yes' % game_id,
                            body=b'', token=token, ctype='text/plain')
    return status


def chat(token, game_id, text, room='player'):
    """POST /api/board/game/{id}/chat -> status."""
    body = 'room=%s&text=%s' % (room, text)
    status, _ = net.request('POST', '/api/board/game/%s/chat' % game_id,
                            body=body, token=token)
    return status
