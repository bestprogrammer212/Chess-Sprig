# Sprig Lichess Client

A single-file, standalone CircuitPython program that turns a [Hack Club Sprig](https://sprig.hackclub.com/) handheld
(Raspberry Pi Pico W, RP2040 + CYW43439) into a Lichess terminal: play live games, solve puzzles,
watch TV, replay your games, look up openings and cloud evals — all on the 160x128 display.

Everything lives in **`code.py`** (tiny streaming loader) + **`payload.a85`** (the packed program). No launcher, no `apps/` package, no SD card.

## Hardware

| Part | Pins |
|---|---|
| ST7735R 160x128 display (SPI0) | SCK GP18, MOSI GP19, MISO GP16, CS GP20, DC GP22, RST GP26, backlight GP17 (active high) |
| Buttons (active-low, pull-up) | W=GP5, A=GP6, S=GP7, D=GP8, I=GP12, J=GP13, K=GP14, L=GP15 |
| MAX98357A I2S audio (optional) | DATA GP9, BCLK GP10, LRCLK GP11 |

If the firmware exposes `board.DISPLAY`, it is used directly; otherwise the display is
initialized manually from the pins above.

## Setup

### 1. Install CircuitPython on the Pico W

Download the **Raspberry Pi Pico W** UF2 from <https://circuitpython.org/board/raspberry_pi_pico_w/>
(release 9.x or 10.x recommended; 8.x also works via a fallback). Put the Sprig into bootloader mode
(hold BOOTSEL while plugging in USB), then drag the UF2 onto the `RPI-RP2` drive. A `CIRCUITPY` drive appears.

### 2. Install the libraries

Only two external libraries are required (`adafruit_st7735r`, `adafruit_display_text`).
All other modules used are part of the firmware.

With [circup](https://github.com/adafruit/circup) (recommended, resolves dependencies automatically):

```cmd
pip install circup
circup install adafruit_st7735r adafruit_display_text
```

(run `circup` with the Sprig plugged in and `CIRCUITPY` mounted; it installs into `CIRCUITPY/lib`)

Manually, without circup: download the matching library bundle from
<https://circuitpython.org/libraries> (e.g. `adafruit-circuitpython-bundle-10.x-mpy.zip`) and copy these
files into `CIRCUITPY/lib/`:

```
adafruit_st7735r.mpy
adafruit_display_text.mpy
adafruit_bitmap_font.mpy   (dependency of display_text)
adafruit_bus_device.mpy    (dependency, harmless if unused)
```

### 3. Copy the program and set your token

```cmd
copy code.py and payload.a85 E:\   (or /Volumes/CIRCUITPY/ on macOS/Linux)
```

Open `code.py` in an editor and paste your **Lichess Personal Access Token** into the plain
`TOKEN = '...'` line near the top of the file:

```python
TOKEN = 'lip_...'   # create at https://lichess.org/account/oauth/token (scope: board:play)
```

> The program is *packed* into `payload.a85` (one zlib+a85 chunk per line) and streamed line by
> line by the small `code.py` loader, so the payload is never fully in RAM. To edit the
> program, use the unpack/repack one-liners in the header comment of `code.py` — do not edit
> `payload.a85` directly. The `zlib` module is included in standard Pico W CircuitPython builds.

`board:play` is required to play games; read-only features (puzzles, TV, profile, …) work with any token.
The token is never printed or logged.

### 4. Boot and configure WiFi

Reset the board. On first boot (no `/wifi.json` on the flash) a WiFi config screen appears:

- **A/D** = character -1/+1, **W/S** = -10/+10 (in the charset row)
- **I** = type character, **J** = delete, **K** = save field / write `/wifi.json`

Enter SSID, then password (empty = open network), and the credentials are stored in `/wifi.json`.
You can re-run this any time via **WiFi setup** in the main menu.

## Controls

| Input | Action |
|---|---|
| W/A/S/D | move cursor (auto-repeat when held) |
| I | select piece / place move / confirm |
| J | deselect / back / cancel |
| K | action menu (in game: resign, draw, takeback, claim victory, flip, opening, eval) |
| hold L 1 s | back / quit |

## Features

- **Play** — rapid/classical seeks (10+0, 10+5, 15+10, 30+0, 30+20), direct challenges, event lobby
  (accept/decline incoming challenges), ongoing games. Moves are validated locally before sending.
- **Puzzles** — daily puzzle and random next puzzle; attempts checked locally and reported to the API.
- **Watch TV** — live games per channel via the public game stream, auto-advances when a game ends.
- **My games** — last 30 games as a list, full board replay (I = next move, J = previous).
- **Profile / Player search** — ratings per speed, game counts; username autocomplete.
- **Openings** — masters + lichess opening explorer for any UCI move sequence.
- **Cloud eval** — `/api/cloud-eval` (multiPv=3) from any position in a game/replay.

Live games show both clocks (only the active clock ticks locally, red under 10 s), player names,
last move, chat/gone notifications, draw & takeback offers, and the result with a jingle.
Streams reconnect automatically with backoff (1 s → 30 s); non-stream requests are rate-limited
to 1 request/second.

## Chess engine

Built in, pure Python (~300 lines): FEN parse/serialize, full legal move generation (check, pins,
castling, en passant, promotion), UCI and SAN. Verified against standard perft suites
(startpos depth 4 = 197281, Kiwipete depth 3 = 97862, …).

## Development

`main_src.py` is the editable source; `payload.a85` is the packed program that `code.py` streams on
the device. After editing `main_src.py`, repack on your PC (never on the Sprig — it has no base64):

```sh
python3 tests/repack.py
```

A PC test suite lives in `tests/` (CPython only, never on the Sprig):

```sh
python3 -m unittest discover -s tests -v
```

It unpacks `payload.a85` exactly the way `code.py` does, checks that it matches `main_src.py`, and
covers the chess engine (perft, FEN/SAN/UCI/PGN, outcomes), the HTTP body reader (chunked /
Content-Length / until-close, including split `recv()` calls), NDJSON, query encoding, Lichess
`gameFull`/`gameState` handling, input, board rendering and the promotion dialog.

## Troubleshooting

- **`MemoryError` via `%Run` in the web editor** → use USB instead: copy `code.py` onto the
  `CIRCUITPY` drive and reset the board. `%Run -c $EDITOR_CONTENT` keeps the pasted source in RAM
  *twice* (paste buffer + compile), which does not fit next to the app on the Sprig's web-workflow
  firmware. Booting `code.py` from flash needs no paste buffer and works reliably.
  (Measured on the rp2040js CircuitPython emulator: a standard Pico build has **209344 bytes** free
  heap at the REPL; the packed `code.py` peaks at ~108 KB even with the paste buffer, and much less
  when autorun from flash.) Check your free RAM in the REPL with `import gc; print(gc.mem_free())`.
  The packed loader streams `payload.a85` line by line (one zlib+a85 chunk per line), so no single
  allocation is large. Runtime footprint is kept small via a 160x128 16-color bitmap and byte-packed
  sprites. Requires the `zlib` module (standard in Pico W builds).
- **`NOT ENOUGH RAM for the display bitmap`** → the 10 KB display bitmap and the 8 KB HTTP body
  buffer are both live at boot. `init_display()` first tries to keep the body buffer; if the
  bitmap allocation fails it drops the buffer, takes the bitmap, then rebuilds the buffer
  immediately while the heap is still compact. `main()` allocates the body buffer right after
  `init_display()` and before WiFi, because the WiFi/TLS handshake fragments the heap so badly
  that a fresh multi-KB allocation fails even with ~65 KB free. If it still happens, free RAM by
  booting from flash (see above).
- **`net: socket/TLS MemoryError`, login fails** → the TLS handshake needs a large contiguous
  block that a fragmented heap cannot provide. The body buffer is kept to 8 KB and allocated
  before WiFi so the handshake has room, and `_open_socket()` retries with `gc.collect()`.
  If it still fails, free RAM by booting from flash (see above).
- **"Check token!"** at boot → the token is missing/invalid or has no `board:play` scope.
- **WiFi fails** → press **K** on the failure screen to re-enter credentials.
- **Uploading files**: copy `code.py` + `payload.a85` with Explorer/`copy` (or PowerShell with
  `UTF8Encoding($false)`) — **never with a UTF-8 BOM** (`[System.Text.Encoding]::UTF8` in Windows
  PowerShell 5.1 adds one, and CircuitPython dies with `NameError: name '﻿'` on line 1).
  After saving files over USB, reset the board (the auto-reload soft reset can leave the WiFi radio
  in a state where the first connect attempt fails with "Unknown failure 1"; the retry loop with
  radio reset recovers it).
- **TLS `CERT_VERIFY_FAILED` on login** → the RTC was wrong (NTP over UDP/123 is often blocked;
  the code falls back to the HTTP `Date:` header over TCP/80). Certificates have a `notBefore`, so a
  stale clock breaks verification.
- Errors are shown on the display and printed to the REPL (`print()` over USB serial) — the program
  does not hard-crash.
- The SD card is intentionally unused (SPI0 is shared with the display).

---

## MicroPython edition (full rewrite)

If CircuitPython's RAM is still too tight (TLS `MemoryError`), use the **mainline
MicroPython** rewrite in [`micropython/`](micropython/README.md): flash the Pico W
UF2 from <https://micropython.org/download/RPI_PICO_W/>, upload the files with
`python tests/upload_mp.py COM8 D:` (or Thonny), put your token + WiFi into
`config.py`. MicroPython leaves ~160-215 KB heap free on the Pico W, so the TLS
handshake has room; the app itself uses ~15 KB (4bpp framebuffer). PC tests:
`python -m unittest discover -s tests` and a headless full-game simulation with
`python tests/sim_game.py`.
