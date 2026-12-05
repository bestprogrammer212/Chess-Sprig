# Raspberry Pi Pico (RP2040, ohne WLAN) + NodeMCU (ESP32) BLE-Bridge

Auf einem **plain Pico** (kein CYW43-WLAN) läuft die App automatisch im
**BLE-Bridge-Modus**: Der ESP32 (NodeMCU) macht WLAN + TLS, der Pico redet
per Bluetooth mit ihm (Nordic UART Service, BLE-Name `SprigBridge`).

## Ablauf

1. **NodeMCU flashen**: `nodemcu_bridge/nodemcu_bridge_ble.ino`
   (Arduino IDE, Board „ESP32 Dev Module"/„NodeMCU-32S", Partition Scheme
   „Huge APP (3MB)" oder „No OTA (2MB)"). Flashen z. B. per
   `nodemcu_bridge/flash_esp32.bat` (esptool, BOOT-Taste halten).
   Serial Monitor @115200 -> `BLE SprigBridge advertising - waiting for Sprig`
2. **Pico**: CircuitPython (10.x) flashen, Libs per circup:
   `adafruit_st7735r adafruit_display_text adafruit_ble`
3. Von `main` auf den Pico kopieren (USB-Boot, sicher auswerfen, RESET):
   `code.py`, `payload.a85`, `boot.py`, `wifi.json`
   (`{"ssid": "...", "password": "...", "bridge": true}` — WLAN-Daten für den ESP32)
4. TOKEN in `code.py` eintragen (Zeile `TOKEN = '...'`).

## Log (seriell)

```
ble: scanning for SprigBridge...
ble: connected to SprigBridge
bridge wifi: OK 192.168.x.x
net: bridge mode (NodeMCU over BLE)
account/me -> 200 OK -> Hauptmenü
```

Kein Kabel zwischen Pico und NodeMCU nötig — nur Bluetooth-Kopplung.
