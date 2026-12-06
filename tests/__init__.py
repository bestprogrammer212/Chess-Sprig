# PC test suite — run on the development machine, never on the Sprig.
#
#   cd /home/user/Chess-Sprig
#   python3 -m unittest discover -s tests -v
#
# The suite unpacks payload.a85 exactly like code.py streams it on the device
# (zlib + a85 per line) and runs it against mock_hardware.py stand-ins for the
# CircuitPython board/display/audio/socket modules. It also verifies that
# payload.a85 and main_src.py are in sync.
#
# What is covered
#   test_chess_engine.py : perft suites, FEN round-trip, SAN/UCI, PGN parsing,
#                          game outcomes. (Differential fuzzing against
#                          python-chess — legal moves, SAN, FEN, outcomes, PGN —
#                          was done during development; those randomised tests
#                          are not committed because they need a third-party
#                          dependency and a long runtime.)
#   test_net.py          : HTTP body reader (chunked / Content-Length / until
#                          close, split across recv() calls), NDJSON polling,
#                          query-string encoding, clock formatting.
#   test_app.py          : payload↔main_src sync + every chunk compiles;
#                          Lichess gameFull/gameState event handling; input
#                          edges; board rendering; local-game promotion opens
#                          the promo dialog exactly once (regression test).
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
