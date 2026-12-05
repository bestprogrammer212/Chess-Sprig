/*
 * NodeMCU (ESP32, Joy-It) bridge for the Hack Club Sprig Lichess client.
 *
 * The Sprig (RP2040 Pico W) has only 264KB RAM and its CircuitPython TLS
 * stack fragments the heap. This ESP32 does WiFi + TLS and simply ferries
 * raw HTTP between lichess.org and the Sprig over UART.
 *
 * Wiring (115200 baud, 3.3V logic):
 *   Sprig GP0 (TX)  ->  ESP32 RX2 (GPIO16)
 *   Sprig GP1 (RX)  ->  ESP32 TX2 (GPIO17)
 *   Sprig GND       ->  ESP32 GND
 *
 * Protocol (all lines end with \n, binary payloads are length-prefixed):
 *   Sprig -> ESP32:  WIFI <ssid> <password>\n     ESP32 -> Sprig: OK\n | ERR <msg>\n
 *   Sprig -> ESP32:  REQ <len>\n <raw HTTP request bytes>
 *       ESP32 connects to lichess.org:443 (TLS), sends the request, reads the
 *       whole response until close/timeout, then answers:
 *       RES <len>\n <raw HTTP response bytes>   or   ERR <msg>\n
 *   Sprig -> ESP32:  STREAM <len>\n <raw HTTP request bytes>   (NDJSON streams)
 *       ESP32 answers OK\n, then forwards socket data as D <len>\n <bytes> chunks,
 *       and finishes with END\n (or ERR <msg>\n).
 *
 * Flash with the Arduino IDE: Board "NodeMCU-32S" (or your ESP32 board),
 * upload, open Serial Monitor at 115200 to watch the debug output.
 */

#include <WiFi.h>
#include <WiFiClientSecure.h>

#define SPRIG_SERIAL Serial1   // to the Sprig: RX2=GPIO16, TX2=GPIO17
#define SPRIG_BAUD   115200
#define HOST         "lichess.org"
#define PORT         443

WiFiClientSecure client;

static String readLine() {
  String s;
  unsigned long t0 = millis();
  while (millis() - t0 < 30000) {
    while (SPRIG_SERIAL.available()) {
      char c = (char)SPRIG_SERIAL.read();
      if (c == '\n') return s;
      if (c != '\r') s += c;
    }
  }
  return s;
}

static bool readExact(uint8_t *buf, size_t n) {
  size_t got = 0;
  unsigned long t0 = millis();
  while (got < n && millis() - t0 < 30000) {
    if (SPRIG_SERIAL.available()) {
      buf[got++] = (uint8_t)SPRIG_SERIAL.read();
    }
  }
  return got == n;
}

static void sendLine(const String &s) { SPRIG_SERIAL.print(s); SPRIG_SERIAL.print('\n'); }

static bool connectHost() {
  client.stop();
  client.setInsecure();  // ESP32 has plenty of RAM; skip cert verify to keep it simple
  client.setTimeout(30);
  Serial.print("connecting " HOST ":443 ... ");
  if (!client.connect(HOST, PORT)) { Serial.println("FAIL"); return false; }
  Serial.println("OK");
  return true;
}

void setup() {
  Serial.begin(115200);          // USB debug
  SPRIG_SERIAL.begin(SPRIG_BAUD, SERIAL_8N1, 16, 17);  // RX2, TX2
  Serial.println("nodemcu-bridge ready");
  sendLine("READY");
}

void loop() {
  String line = readLine();
  if (line.length() == 0) return;
  Serial.println("<< " + line);

  if (line == "PING") { sendLine("PONG"); return; }
  if (line.startsWith("WIFI ")) {
    int sp = line.indexOf(' ', 5);
    String ssid = line.substring(5, sp);
    String pass = line.substring(sp + 1);
    Serial.println("wifi connect to '" + ssid + "'");
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid.c_str(), pass.c_str());
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 30000) delay(250);
    if (WiFi.status() == WL_CONNECTED) {
      Serial.println("wifi OK, ip=" + WiFi.localIP().toString());
      sendLine("OK " + WiFi.localIP().toString());
    } else {
      Serial.println("wifi FAIL");
      sendLine("ERR wifi");
    }
    return;
  }

  bool stream = line.startsWith("STREAM ");
  if (!stream && !line.startsWith("REQ ")) { sendLine("ERR bad cmd"); return; }
  long len = line.substring(line.indexOf(' ') + 1).toInt();
  if (len <= 0 || len > 65536) { sendLine("ERR bad len"); return; }

  uint8_t *req = (uint8_t *)malloc(len);
  if (!req) { sendLine("ERR mem"); return; }
  if (!readExact(req, len)) { free(req); sendLine("ERR short req"); return; }

  if (!connectHost()) { free(req); sendLine("ERR connect"); return; }

  client.write(req, len);
  free(req);

  if (!stream) {
    // read whole response until close/timeout, then RES <n> + bytes
    size_t cap = 8192, n = 0;
    uint8_t *resp = (uint8_t *)malloc(cap);
    unsigned long last = millis();
    while (millis() - last < 30000) {
      if (client.available()) {
        if (n + 512 > cap) { cap *= 2; resp = (uint8_t *)realloc(resp, cap); }
        int r = client.read(resp + n, 512);
        if (r > 0) { n += r; last = millis(); }
      } else if (client.connected()) {
        delay(5);
      } else break;
    }
    client.stop();
    sendLine("RES " + String(n));
    SPRIG_SERIAL.write(resp, n);
    free(resp);
    Serial.println(">> RES " + String(n) + " bytes");
  } else {
    // stream: OK, then D <n> chunks, END at the end
    sendLine("OK");
    unsigned long last = millis();
    uint8_t buf[1024];
    while (millis() - last < 45000) {
      if (client.available()) {
        int r = client.read(buf, sizeof(buf));
        if (r > 0) {
          sendLine("D " + String(r));
          SPRIG_SERIAL.write(buf, r);
          last = millis();
        }
      } else if (client.connected()) {
        delay(5);
      } else break;
    }
    client.stop();
    sendLine("END");
    Serial.println(">> stream END");
  }
}
