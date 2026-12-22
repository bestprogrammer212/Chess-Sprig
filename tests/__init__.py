# PC test suite - run on the development machine, never on the Pico W.
#
#   python3 -m unittest discover -s tests -v
#
# The suite runs the MicroPython sources in the repo root on CPython with
# stubbed machine/network modules (sim_game.py installs the stubs).
#
# What is covered
#   test_mp_chess.py : perft suites, FEN round-trip, SAN/UCI/PGN, outcomes.
#   test_mp_net.py   : HTTP client (Content-Length / chunked), TLS stub, stream
#                      line timeout and buffer cleanup, api_json.
#   test_mp_app.py   : App.game() clock baseline (first poll must not debit the
#                      boot uptime).
#   test_snap.py     : snap-in cursor (_snap_target) and menu scroll window.
#   test_mp_features.py : text entry, openings explorer, cloud eval, player
#                      search, daily/next puzzles, lobby/challenge/ongoing flows.
#
# Headless simulations (run directly, not via unittest):
#   sim_game.py, sim_local.py, sim_miss.py, sim_rematch.py
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
