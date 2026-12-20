# Chess-Sprig — MicroPython-Edition (Full Rewrite)

Kompletter Neuaufbau für **mainline MicroPython** auf dem Sprig (Pico W / RP2040).
Warum: CircuitPython belegt ~146 KB Heap, der mbedTLS-Handshake braucht aber einen
großen zusammenhängenden Block -> `MemoryError`. Mainline MicroPython hat nach Boot
~160–215 KB frei, die App braucht davon nur ~15 KB (4bpp-Framebuffer = 10 KB) —
damit bleibt genug Platz für TLS. Außerdem: kein `payload.a85`-Streaming nötig,
alle Dateien liegen normal im Flash.

## Dateien (alle nach `/` auf dem Pico kopieren)

| Datei | Zweck |
|---|---|
| `main.py` | Einstieg, fängt Fehler ab (roter BOOT-FAILED-Screen) |
| `app.py` | UI & Spielablauf (Menü, Seek, Live-Partie) |
| `chess.py` | Reiner Schach-Engine (Perft-getestet) |
| `net.py` | Mini-HTTPS-Client (socket + ssl, DNS-Cache in `/dnscache`) |
| `lichess.py` | Lichess Board API (`/api/board/...`, Token-Scope `board:play`) |
| `display.py` | ST7735R-Treiber (160x128, 4bpp-Framebuffer, 5x7-Font) |
| `buttons.py` | 8 Tasten (WASD + IJKL, aktiv-low) |
| `wifi_con.py` | WLAN verbinden/speichern (`/wifi.json`) |
| `font5x7.py` | 5x7-Font (generiert aus Adafruit glcdfont, MIT) |
| `config.py` | **dein Token + WLAN** — wird aus `config_template.py` erstellt, nicht committet |

## 1. MicroPython flashen (einmalig)

1. Sprig per USB anschließen, dabei **BOOTSEL** halten -> Laufwerk `RPI-RP2` erscheint.
2. UF2 kopieren: <https://micropython.org/download/RPI_PICO_W/>
   (z. B. `RPI_PICO_W-20260824-v1.29.0.uf2`) auf `RPI-RP2`. Der Pico bootet neu.
   > Hinweis: Mainline MicroPython hat **kein** USB-Laufwerk wie CIRCUITPY —
   > Dateien werden per REPL/Thonny/mpremote hochgeladen (siehe Schritt 2).
3. Fertig — jetzt läuft MicroPython (im seriellen Terminal erscheint
   `MicroPython v1.29.x on ...; Raspberry Pi Pico W with RP2040`).

## 2. Code hochladen

**Variante A — automatisch (empfohlen):**

```cmd
pip install pyserial
python tests\upload_mp.py COM8 D:
```
`D:` ist das alte CIRCUITPY-Laufwerk (nur zum Auslesen von Token/WLAN aus der
alten `code.py`/`wifi.json` — MicroPython braucht es nicht mehr). Der Uploader
schreibt `config.py` automatisch mit deinem alten Token.

**Variante B — Thonny:** Interpreter unten rechts auf *MicroPython (Raspberry Pi
Pico)* stellen, dann alle Dateien aus `micropython/` auf den Pico speichern und
`config_template.py` als `config.py` anlegen + Token/WLAN eintragen.

**Variante C — mpremote:**

```cmd
mpremote cp micropython/main.py :main.py   # usw. für alle Dateien
mpremote cp micropython/config_template.py :config.py   # dann editieren
mpremote reset
```

## 3. Token & WLAN

- Token: <https://lichess.org/account/oauth/token>, Scope **`board:play`**.
  In `config.py` eintragen: `TOKEN = 'lip_...'`, `WIFI_SSID`, `WIFI_PASSWORD`.
- **Wichtig:** Das Token, das im Chat gepostet wurde, solltest du dort widerrufen
  und ein neues erzeugen.

## 4. Hinweise zur Lichess Board API

- `POST /api/board/seek` antwortet `200` mit **leerem Body** — die gameId kommt
  danach über `GET /api/account/playing` (`nowPlaying[0].gameId`).
- `time` ist in **Minuten**; Board-Seeks brauchen `time*60 + 40*increment >= 480`
  (mindestens 8+0) — Blitz/Bullet gehen über diesen Endpoint nicht (dafür gäbe
  es `/api/challenge/{user}`).
- Der NDJSON-Stream wird mit **HTTP/1.0** angefragt, damit lichess nicht chunked
  antwortet (Chunk-Rahmen würden die JSON-Zeilen zerstören).
- TLS-Verbindungen bekommen von lichess ab und zu einen RST (Rate-Limit) —
  `net.tls_connect` retried deshalb mit Backoff, der Stream wird bei Verlust
  automatisch neu geöffnet.

## 5. Bedienung

- Menü: **W/S** wählen, **I** starten, **J** zurück
- Im Spiel: **W/A/S/D** = Cursor, **I** = Figur wählen / Zug bestätigen,
  **J** = Auswahl aufheben / zurück zum Menü, **K** = aufgeben (resign),
  **L** = Brett drehen
- Promotion: Zielfeld auf der letzten Reihe wählen -> **A/D** Figur wählen, **I** ok
- Live-Züge des Gegners kommen über den NDJSON-Stream (`/api/board/game/stream/...`)

## 6. Tests (auf dem PC, CPython)

```cmd
python -m unittest discover -s tests     # 57 Tests: Engine (Perft), net, …
python tests/sim_game.py                  # komplettes simuliertes Spiel headless
python tests/gen_font.py                  # font5x7.py neu generieren
```

## Hardware/Pins (Sprig)

Display ST7735R: SCK GP18, MOSI GP19, MISO GP16, CS GP20, DC GP22, RST GP26,
Backlight GP17 (aktiv high). Tasten (aktiv-low, Pull-up): W GP5, A GP6, S GP7,
D GP8, I GP12, J GP13, K GP14, L GP15.

Falls das Bild verdreht/gespiegelt ist: `MADCTL` oben in `display.py` auf den
anderen Landscape-Wert stellen (`0x60` <-> `0xA0`).

## RAM-Notizen

- TLS ohne CA-Prüfung (`CERT_NONE`) spart ~2 KB CA-Speicher und RAM — ok im Heimnetz.
- DNS-Cache `/dnscache` umgeht den flaky Router-DNS.
- `gc.collect()` nach jedem Request; Stream wird bei Verlust automatisch neu geöffnet.
