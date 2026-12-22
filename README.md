# Sprig Lichess Client (MicroPython)

A standalone **MicroPython** program that turns a [Hack Club Sprig](https://sprig.hackclub.com/)
handheld (Raspberry Pi Pico W, RP2040 + CYW43439) into a Lichess terminal: play live games,
solve puzzles, watch TV, replay your games, look up openings, cloud evals and players — all on
the 160x128 display.

All code runs from plain `.py` files on the Pico flash. No external libraries, no packed
payload and no USB drive are needed.

## Hardware

| Part | Pins |
|---|---|
| ST7735R 160x128 display (SPI0) | SCK GP18, MOSI GP19, MISO GP16, CS GP20, DC GP22, RST GP26, backlight GP17 (active high) |
| Buttons (active-low, pull-up) | W=GP5, A=GP6, S=GP7, D=GP8, I=GP12, J=GP13, K=GP14, L=GP15 |

## Files

Copy these files to the root of the Pico W:

| File | Purpose |
|---|---|
| `main.py` | Entry point; shows a red error screen on a fatal error |
| `app.py` | UI and game flow (menu, seek, live game, local play, puzzles, TV, games, profile, search, openings, eval, challenges) |
| `chess.py` | Pure-Python chess engine (legal moves, FEN, SAN/UCI, PGN, outcomes) |
| `net.py` | Small HTTPS client (socket + ssl, DNS cache in `/dnscache`, TLS retry) |
| `lichess.py` | Lichess Board API helpers (`/api/board/...`, token scope `board:play`) |
| `display.py` | ST7735R driver (160x128, 4bpp framebuffer, 5x7 font, render thread) |
| `buttons.py` | 8 buttons (WASD + IJKL, active-low, IRQ edges) |
| `wifi_con.py` | WiFi connect (credentials from `config.py` or `/wifi.json`) |
| `font5x7.py` | 5x7 font (generated from Adafruit GFX glcdfont, MIT) |
| `tutil.py` | Time helpers (`monotonic` via `ticks_ms`) |
| `config.py` | **Your token + WiFi** — create it from `config_template.py`, not committed |

## Setup

### 1. Flash MicroPython (once)

1. Connect the Sprig by USB while holding **BOOTSEL** → a drive named `RPI-RP2` appears.
2. Copy the **Raspberry Pi Pico W** UF2 from <https://micropython.org/download/RPI_PICO_W/>
   to `RPI-R2P`. The Pico reboots into MicroPython.

> Mainline MicroPython has no USB drive. You upload files over the serial REPL with the
> script below, Thonny or mpremote.

### 2. Upload the code

**Option A — script (recommended):**

```cmd
pip install pyserial
set MP_TOKEN=lip_...
set MP_WIFI_SSID=YourWiFiSSID
set MP_WIFI_PW=YourWiFiPassword
python tests\upload_mp.py COM8
```

The uploader writes `config.py` with your token and WiFi data, uploads all files to the Pico,
checks the SHA-256 hash of every file on the device and resets the board. Set all three
variables before you run it; missing values stay as placeholders in `config.py`.
(Use `export` instead of `set` on macOS/Linux.)

**Option B — Thonny:** set the interpreter (bottom right) to *MicroPython (Raspberry Pi Pico)*,
save all files listed above to the Pico, then create `config.py` from `config_template.py`
and fill in your values.

**Option C — mpremote:**

```cmd
mpremote cp main.py app.py chess.py net.py lichess.py display.py buttons.py wifi_con.py font5x7.py tutil.py :
mpremote cp config_template.py :config.py
mpremote edit :config.py
mpremote reset
```

If `mpremote edit` does not open an editor, set the `EDITOR` environment variable or edit
`config.py` with Thonny.

### 3. Token and WiFi

- Create a token at <https://lichess.org/account/oauth/token> with scope **`board:play`**.
- Put `TOKEN`, `WIFI_SSID` and `WIFI_PASSWORD` into `config.py`:
  ```python
  TOKEN = 'lip_...'
  WIFI_SSID = 'YourWiFiSSID'
  WIFI_PASSWORD = 'YourWiFiPassword'
  ```
  Alternatively, store only the token in `/token.txt`.
- `config.py` is git-ignored. Never commit your token.

## Controls

| Input | Action |
|---|---|
| W / S | Menu: choose item; info screen: scroll |
| I | Menu: select; info screen: close; board: select piece / place move / confirm |
| J | Deselect / back / cancel / leave game; info screen: close |
| K | In game: options (resign / abort, draw offer, back); local game and replay: options (cloud eval, opening explorer, flip); text entry: ok |
| L | Flip board; text entry: cancel |
| W A S D | Move cursor (auto-repeat when held; snaps from piece to piece / legal target) |
| A / D (or W / S) | Promotion picker: choose piece |
| A / D | VS BOT menu: change Stockfish level (1–8) |
| A / D, S | Replay: previous move, next move, play to end |
| A / D, W / S | Text entry: move character cursor -1/+1, -10/+10 |
| I, J, K, L | Text entry: type character, delete, ok, cancel |

## Features

- **Local 2P** — two players on one Sprig, with promotion picker and flip. `K` opens cloud eval,
  opening explorer and flip.
- **Online** — Bullet/Blitz (1+0, 3+0, 3+2, 5+0) against the Stockfish bot (level 1–8, rematch
  with `I` on the result screen); Rapid/Classical (10+0, 15+10, 30+0) as lobby seeks against
  humans. Cancel a seek with `J`. Moves are validated locally before sending.
- **Challenge player** — challenge a Lichess user to 10+0; `J` cancels. **Lobby (events)**
  accepts or declines incoming challenges. **Ongoing games** resumes a running game.
- **Training** — solve the daily puzzle or the next Lichess puzzle; the rest of the solution
  plays out automatically.
- **TV** — watch live games per channel (`best`, `blitz`, `bullet`, `rapid`, `classical`,
  `computer`, `bot`) via PGN polling.
- **My games** — last 15 games as a list, full board replay (`A` back, `D` forward, `S` to end;
  `K` opens cloud eval, opening explorer and flip).
- **Profile** — ratings and game counts for your account.
- **Search player** — username autocomplete and a profile with ratings, W/D/L and play time.
- **Openings** — masters and Lichess opening explorer for a UCI move sequence (also available
  in local games and replays via `K`).
- **Cloud eval** — `/api/cloud-eval` (multiPv=3) from local games and replays via `K`.
- **Live game** — board, clocks (active clock ticks locally), player names, last-move
  highlight, check marker, legal-move dots, promotion picker, draw offer, resign/abort,
  leave confirmation.
- **WiFi** — automatic reconnect in menu and game loop.
- **Performance** — 250 MHz overclock, display flush on core 1 (`_thread`), `framebuf` C
  drawing, `@micropython.viper` 4bpp→RGB565 conversion, IRQ button edges, native move
  generation, DNS-over-UDP fallback with cache, TLS retry with backoff.

## Development

`main.py` is the entry point. Big modules can be compiled to `.mpy` with
[`mpy-cross`](https://pypi.org/project/mpy-cross/) to keep the heap compact:

```sh
pip install mpy-cross==1.29.0.post2   # 1.29.x must match the firmware version
python3 tests/build_mpy.py
```

To upload the compiled modules instead of the `.py` sources, pass the file list to the uploader:

```cmd
set MP_FILES=main.py,app.mpy,chess.mpy,net.mpy,lichess.mpy,display.py,buttons.mpy,wifi_con.mpy,font5x7.mpy,tutil.mpy,config.py
python tests\upload_mp.py COM8
```

Remove old `.py` copies of compiled modules from the Pico so the firmware loads the version
you expect.

PC tests run on CPython (never on the Pico):

```sh
python3 -m unittest discover -s tests -v   # engine, net, app clock, snap cursor, features
python3 tests/sim_game.py                  # headless full online game
python3 tests/sim_local.py                 # headless local 2P game
python3 tests/sim_miss.py                  # game-over after 3 missing polls
python3 tests/sim_rematch.py               # bot game rematch flow
python3 tests/gen_font.py                  # regenerate font5x7.py
```

The test suite imports the MicroPython modules from the repo root with stubbed
`machine`/`network` modules (`tests/sim_game.py`) and stubbed `socket`/`ssl` modules.

## Notes on the Lichess Board API

- `POST /api/board/seek` returns `200` with an **empty body**. The game id is read afterwards
  from `GET /api/account/playing` (`nowPlaying[0].gameId`).
- `time` is in **minutes**. Board seeks need `time*60 + 40*increment >= 480` (minimum 8+0), so
  faster time controls are played against the bot via `/api/challenge/ai`.
- The long-lived NDJSON game stream often stalls on the Pico, so online games poll
  `GET /api/account/playing` every 1.5 s (opponent's turn) or 8 s (own turn).
- Puzzles: `GET /api/puzzle/daily` and `GET /api/puzzle/next`. The old `/api/puzzle/attempt`
  endpoint is not in the current API, so puzzles are checked locally.
- Openings: the explorer runs on `explorer.lichess.org` (`/masters`, `/lichess`) and takes a
  comma-separated `play` list of UCI moves.
- Challenges: `POST /api/challenge/{username}` returns the challenge id. Once accepted, the
  game id is the same. Unaccepted realtime challenges expire after 20 s. Incoming challenges
  arrive on the event stream (`GET /api/stream/event`).
- Lichess occasionally resets TLS connections (rate limit), so `net.tls_connect` retries with
  backoff.

## Troubleshooting

- **Red `BOOT FAILED` / `FATAL` screen** — read the serial output (115200 baud, e.g. Thonny or
  `mpremote repl`) for the traceback.
- **`NO WIFI`** — check `WIFI_SSID` / `WIFI_PASSWORD` in `config.py`.
- **`LOGIN FAIL`** — check the token and that it has the `board:play` scope.
- **TLS `MemoryError` / `ENOMEM`** — compile the big modules with `tests/build_mpy.py` and
  upload the `.mpy` files; free heap is shown in the menu footer.
- **`LOBBY FAIL` / `LOBBY ERR`** — the event stream could not be opened or was closed. Use
  **Challenge player**, **Ongoing games** or a normal seek instead.
- **Display rotated or mirrored** — switch `MADCTL` in `display.py` between `0x60` and `0xA0`.
- **`Upload failed/hash mismatch`** — close Thonny (it holds the serial port) and retry.
