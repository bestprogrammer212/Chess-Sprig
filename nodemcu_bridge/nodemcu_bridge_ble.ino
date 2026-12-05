/*
 * NodeMCU (ESP32, Joy-It) BLE bridge for the Hack Club Sprig Lichess client.
 * NO CABLES: the Sprig (Pico W) connects over Bluetooth (BLE) to this ESP32.
 * The ESP32 does WiFi + TLS and ferries raw HTTP between lichess.org and
 * the Sprig over a Nordic-UART-Service (NUS) BLE characteristic.
 *
 * Protocol (identical to the UART version, transported via NUS):
 *   Sprig -> ESP32:  WIFI <ssid> <password>\n     ESP32 -> Sprig: OK\n | ERR <msg>\n
 *   Sprig -> ESP32:  REQ <len>\n <raw HTTP request bytes>
 *       ESP32 -> Sprig: RES <len>\n <raw HTTP response bytes>  |  ERR <msg>\n
 *   Sprig -> ESP32:  STREAM <len>\n <raw HTTP request bytes>
 *       ESP32 -> Sprig: OK\n then D <len>\n <bytes> chunks, finished by END\n
 *
 * Arduino IDE: Board "NodeMCU-32S" (or your ESP32), install "ESP32 BLE Arduino"
 * (bundled with the ESP32 board package). Upload, open Serial Monitor @115200.
 * The Sprig scans for the BLE name "SprigBridge".
 */

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>

#define BLE_NAME     "SprigBridge"
#define SERVICE_UUID "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"  // Nordic UART Service
#define CHAR_RX_UUID "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"  // Sprig writes here
#define CHAR_TX_UUID "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"  // ESP32 notifies here
#define HOST "lichess.org"
#define PORT 443

BLEServer *server;
BLECharacteristic *txChar;
bool bleConnected = false;
WiFiClientSecure client;
String rxBuf;

static void txSend(const uint8_t *data, size_t n) {
  // BLE notify payload is limited by MTU; send in <=200 byte chunks
  while (n > 0) {
    size_t c = n > 200 ? 200 : n;
    txChar->setValue((uint8_t *)data, c);
    txChar->notify();
    data += c; n -= c;
    delay(10);
  }
}
static void txLine(const String &s) { txSend((const uint8_t *)s.c_str(), s.length()); txSend((const uint8_t *)"\n", 1); }

class RxCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    String v = String(c->getValue().c_str());
    rxBuf += v.c_str();
    int nl;
    while ((nl = rxBuf.indexOf('\n')) >= 0) {
      String line = rxBuf.substring(0, nl);
      rxBuf.remove(0, nl + 1);
      handleLine(line);
    }
  }
};

class ServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer *s) override { bleConnected = true; Serial.println("BLE client connected"); }
  void onDisconnect(BLEServer *s) override {
    bleConnected = false; client.stop();
    Serial.println("BLE client disconnected");
    BLEDevice::startAdvertising();
  }
};

static bool readExact(size_t n, uint8_t *buf) {
  size_t got = 0;
  unsigned long t0 = millis();
  while (got < n && millis() - t0 < 30000) {
    while (rxBuf.length() == 0 && millis() - t0 < 30000) delay(5);
    while (got < n && rxBuf.length() > 0) { buf[got++] = rxBuf[0]; rxBuf.remove(0, 1); }
  }
  return got == n;
}

static bool connectHost() {
  client.stop();
  client.setInsecure();
  client.setTimeout(30);
  if (!client.connect(HOST, PORT)) { Serial.println("connect FAIL"); return false; }
  Serial.println("tls OK");
  return true;
}

static void handleLine(const String &line) {
  Serial.println("<< " + line);
  if (line.startsWith("WIFI ")) {
    int sp = line.indexOf(' ', 5);
    String ssid = line.substring(5, sp), pass = line.substring(sp + 1);
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid.c_str(), pass.c_str());
    unsigned long t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 30000) delay(250);
    if (WiFi.status() == WL_CONNECTED) { Serial.println("wifi OK " + WiFi.localIP().toString()); txLine("OK " + WiFi.localIP().toString()); }
    else { Serial.println("wifi FAIL"); txLine("ERR wifi"); }
    return;
  }

  bool stream = line.startsWith("STREAM ");
  if (!stream && !line.startsWith("REQ ")) { txLine("ERR bad cmd"); return; }
  long len = line.substring(line.indexOf(' ') + 1).toInt();
  if (len <= 0 || len > 65536) { txLine("ERR bad len"); return; }
  uint8_t *req = (uint8_t *)malloc(len);
  if (!req) { txLine("ERR mem"); return; }
  if (!readExact(len, req)) { free(req); txLine("ERR short req"); return; }
  if (!connectHost()) { free(req); txLine("ERR connect"); return; }
  client.write(req, len);
  free(req);

  if (!stream) {
    size_t cap = 8192, n = 0;
    uint8_t *resp = (uint8_t *)malloc(cap);
    unsigned long last = millis();
    while (millis() - last < 30000) {
      if (client.available()) {
        if (n + 512 > cap) { cap *= 2; resp = (uint8_t *)realloc(resp, cap); }
        int r = client.read(resp + n, 512);
        if (r > 0) { n += r; last = millis(); }
      } else if (client.connected()) delay(5);
      else break;
    }
    client.stop();
    txLine("RES " + String(n));
    txSend(resp, n);
    free(resp);
    Serial.println(">> RES " + String(n));
  } else {
    txLine("OK");
    unsigned long last = millis();
    uint8_t buf[512];
    while (millis() - last < 45000) {
      if (client.available()) {
        int r = client.read(buf, sizeof(buf));
        if (r > 0) { txLine("D " + String(r)); txSend(buf, r); last = millis(); }
      } else if (client.connected()) delay(5);
      else break;
    }
    client.stop();
    txLine("END");
    Serial.println(">> END");
  }
}

void setup() {
  Serial.begin(115200);
  BLEDevice::init(BLE_NAME);
  BLEDevice::setMTU(517);
  server = BLEDevice::createServer();
  server->setCallbacks(new ServerCallbacks());
  BLEService *svc = server->createService(SERVICE_UUID);
  BLECharacteristic *rxChar = svc->createCharacteristic(CHAR_RX_UUID, BLECharacteristic::PROPERTY_WRITE);
  rxChar->setCallbacks(new RxCallbacks());
  txChar = svc->createCharacteristic(CHAR_TX_UUID, BLECharacteristic::PROPERTY_NOTIFY);
  txChar->addDescriptor(new BLE2902());
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
  Serial.println("BLE SprigBridge advertising - waiting for Sprig");
}

void loop() { delay(100); }
