// esp.ino -- ESP32-S3 lam cau noi may chu <-> mach MKS DLC32 (FluidNC 4.1.1)  (goi 6, scripts/P01-esp32-s3-cau-noi.md)
//
//   may chu --WebSocket TLS (wss://SERVER_HOST/api/device/ws, qua Cloudflare)--> ESP32-S3 --UART1 115200--> MKS IO19/IO23
//
// Viec cua ESP (phia may chu: backend/app/links/esp_link.py, cung giao thuc):
//  1. Giu KHO dong tac vu trong PSRAM (STORE_LINES dong); may chu gui tung goi, ESP tu day xuong MKS.
//  2. Day xuong MKS theo DEM KY TU: tong byte da gui ma chua co `ok` <= MKS_RX_BYTES (bo dem nhan cua MKS).
//  3. Tu hoi `?` 10 lan/giay tai cho, chuyen dong `<...>` len may chu (may chu khong gui `?` qua mang).
//  4. Ky tu tuc thoi (! ~ Ctrl-X) may chu gui thi chuyen NGAY, khong xep sau kho. Ctrl-X: xoa kho.
//  5. Mat tin may chu qua SERVER_LOST_MS khi dang chay: tu gui `!` (tam dung) xuong MKS.
//
// CHUA BIEN DICH, CHUA THU tren chip that (viet 28/11/2026, ESP32-S3 N16R8 ve ~29/11). Cach bien dich, nap, thu: README.md.
// Can: loi Arduino "esp32" (Espressif) 3.x; thu vien "WebSockets" (Markus Sattler, Links2004) 2.x; "ArduinoJson" 7.x.
// Bang chon: ESP32S3 Dev Module, PSRAM = "OPI PSRAM" (ban N16R8), Flash 16MB, USB CDC On Boot = Enabled.

#include <Arduino.h>
#include <WiFi.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include "bi_mat.h"            // chep tu bi_mat.example.h; khong len Git
#include "chung_chi.h"         // chung chi goc CONG KHAI de xac minh may chu (sinh boi build.ps1 -Certs)

// ---------------- Thong so (doi o day, ghi ly do) ----------------
#define FW_VERSION       "0.1-2026-11-28"
#define MKS_TX_PIN       17      // ESP TX -> MKS IO19 (RX cua MKS). P01 muc 2.2: kiem so do bo ESP truoc khi han
#define MKS_RX_PIN       18      // ESP RX <- MKS IO23 (TX cua MKS, do 3,3 V ngay 28/11)
#define MKS_BAUD         115200  // khop `uart1: baud` trong cau hinh MKS
#define MKS_RX_BYTES     128     // bo dem nhan kenh UART phu cua MKS: CHUA KIEM, chon nho cho an toan (P01 muc 3)
#define STORE_LINES      5000    // kho dong tac vu (P01 "Chot": >= 5000 dong); can PSRAM
#define LINE_MAX         200     // = MAX_LINE_LEN cua backend/app/services/job.py
#define PREFILL_LINES    2000    // nap truoc chung nay dong (hoac ca bai neu ngan hon) roi moi bat dau ve
#define PREFILL_WAIT_MS  300     // ... hoac 300 ms khong co goi moi thi coi nhu da nhan het
#define POLL_MS          100     // hoi `?` 10 lan/giay (nhu machine.POLL_S)
#define ACK_MS           50      // bao `ack` len may chu toi da 20 lan/giay
#define SERVER_LOST_MS   2000    // mat tin may chu 2 s khi dang chay -> `!` (P01: N de xuat 2 s, chua chot)
#define INFLIGHT_MAX     64      // so dong toi da dang nam trong bo dem MKS

// ---------------- Kho dong (vong tron) ----------------
enum Kind : uint8_t { K_JOB = 1, K_DIRECT = 2 };
struct Slot { uint32_t n; uint8_t kind; char text[LINE_MAX + 2]; };
static Slot *store = nullptr;
static uint32_t storeCap = 0, storeHead = 0, storeCount = 0;   // head = dong cu nhat
static uint32_t jobInStore = 0;

struct Flight { uint32_t n; uint8_t kind; uint16_t bytes; };
static Flight inflight[INFLIGHT_MAX];
static uint32_t flHead = 0, flCount = 0, flBytes = 0;

static uint32_t jobDone = 0;          // dong tac vu MKS da `ok` (tinh tu `begin`)
static bool jobStreaming = false;     // da qua buoc nap truoc
static bool jobEndSeen = false;
static uint32_t lastChunkMs = 0, lastServerMs = 0, lastPollMs = 0, lastAckMs = 0;
static bool ackDirty = false, heldForLoss = false, wsUp = false;

HardwareSerial MKS(1);
WebSocketsClient ws;
static char mksLine[256];
static size_t mksLen = 0;

// ---------------- Den bao (RGB tren bo DevKitC; khong co thi bo qua) ----------------
static void led(uint8_t r, uint8_t g, uint8_t b) {
#ifdef RGB_BUILTIN
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  rgbLedWrite(RGB_BUILTIN, r, g, b);
#else
  neopixelWrite(RGB_BUILTIN, r, g, b);
#endif
#endif
}

// ---------------- Gui len may chu ----------------
static void sendJson(JsonDocument &doc) {
  if (!wsUp) return;
  String out;
  serializeJson(doc, out);
  ws.sendTXT(out);
}

static void sendRx(const char *line) {
  JsonDocument d; d["t"] = "rx"; d["s"] = line; sendJson(d);
}

static void sendAck() {
  JsonDocument d;
  d["t"] = "ack"; d["done"] = jobDone; d["queued"] = jobInStore; d["free"] = storeCap - storeCount;
  sendJson(d);
  ackDirty = false; lastAckMs = millis();
}

// ---------------- Kho ----------------
static bool storePush(uint8_t kind, uint32_t n, const char *text) {
  if (storeCount >= storeCap) return false;
  Slot &s = store[(storeHead + storeCount) % storeCap];
  s.kind = kind; s.n = n;
  strncpy(s.text, text, LINE_MAX); s.text[LINE_MAX] = 0;
  storeCount++;
  if (kind == K_JOB) jobInStore++;
  return true;
}

static void dropJobLines() {            // giu lenh le, bo dong tac vu chua gui
  uint32_t keep = 0;
  for (uint32_t i = 0; i < storeCount; i++) {
    Slot &s = store[(storeHead + i) % storeCap];
    if (s.kind != K_JOB) {
      if (keep != i) store[(storeHead + keep) % storeCap] = s;
      keep++;
    }
  }
  storeCount = keep; jobInStore = 0; jobStreaming = false; jobEndSeen = false;
}

static void clearAll() {                // sau Ctrl-X: MKS bo bo dem cua no, khong con `ok` nao toi
  storeCount = 0; jobInStore = 0; flCount = 0; flBytes = 0;
  jobStreaming = false; jobEndSeen = false;
}

// ---------------- Day xuong MKS (dem ky tu) ----------------
static void pump() {
  while (storeCount > 0 && flCount < INFLIGHT_MAX) {
    Slot &s = store[storeHead];
    if (s.kind == K_JOB && !jobStreaming) {
      bool full = jobInStore >= PREFILL_LINES || jobInStore >= storeCap - 1;
      bool quiet = millis() - lastChunkMs > PREFILL_WAIT_MS;
      if (!(full || quiet || jobEndSeen)) return;
      jobStreaming = true;
    }
    uint16_t bytes = strlen(s.text) + 1;
    if (flBytes + bytes > MKS_RX_BYTES) return;
    MKS.print(s.text); MKS.print('\n');
    Flight &f = inflight[(flHead + flCount) % INFLIGHT_MAX];
    f.n = s.n; f.kind = s.kind; f.bytes = bytes;
    flCount++; flBytes += bytes;
    if (s.kind == K_JOB) jobInStore--;
    storeHead = (storeHead + 1) % storeCap; storeCount--;
  }
}

static bool popFlight(Flight &out) {
  if (flCount == 0) return false;
  out = inflight[flHead];
  flHead = (flHead + 1) % INFLIGHT_MAX; flCount--; flBytes -= out.bytes;
  return true;
}

// ---------------- Dong MKS tra ve ----------------
static void onMksLine(const char *line) {
  bool isOk = strcmp(line, "ok") == 0;
  bool isErr = strncmp(line, "error:", 6) == 0;
  if (isOk || isErr) {
    Flight f;
    if (!popFlight(f) || f.kind == K_DIRECT) { sendRx(line); return; }   // tra loi lenh le: chuyen nguyen van
    if (isOk) { jobDone = f.n; ackDirty = true; return; }
    dropJobLines();                     // dong tac vu bi tu choi: ngung, bao may chu dong nao
    JsonDocument d; d["t"] = "err"; d["n"] = f.n; d["s"] = line; sendJson(d);
    return;
  }
  if (strncmp(line, "ALARM:", 6) == 0) dropJobLines();   // may dung han: khong day them
  sendRx(line);                         // `<...>` trang thai, [MSG:], [GC:], ALARM, loi chao
}

static void readMks() {
  while (MKS.available()) {
    char c = (char)MKS.read();
    if (c == '\r') continue;
    if (c == '\n') {
      mksLine[mksLen] = 0;
      if (mksLen) onMksLine(mksLine);
      mksLen = 0;
    } else if (mksLen < sizeof(mksLine) - 1) {
      mksLine[mksLen++] = c;
    }
  }
}

// ---------------- Tin tu may chu ----------------
static void onServer(const uint8_t *payload, size_t len) {
  lastServerMs = millis();
  heldForLoss = false;
  JsonDocument d;
  if (deserializeJson(d, payload, len)) return;          // tin hong: bo qua
  const char *t = d["t"] | "";
  if (!strcmp(t, "job")) {
    uint32_t n = d["first"] | 1;
    for (JsonVariant v : d["lines"].as<JsonArray>()) {
      if (!storePush(K_JOB, n++, v.as<const char *>())) {  // tran kho: may chu da vuot cua so (khong nen xay ra)
        sendRx("[MSG:ESP: store overflow, line dropped]");
        break;
      }
    }
    lastChunkMs = millis();
  } else if (!strcmp(t, "line")) {
    storePush(K_DIRECT, 0, d["s"] | "");
  } else if (!strcmp(t, "rt")) {
    uint8_t c = d["c"] | 0;
    if (c == 0x18) clearAll();
    if (c) MKS.write(c);                                  // chuyen ngay, khong qua kho
  } else if (!strcmp(t, "begin")) {
    dropJobLines(); jobDone = 0; ackDirty = true;
  } else if (!strcmp(t, "abort")) {
    dropJobLines(); ackDirty = true;
  } else if (!strcmp(t, "end")) {
    jobEndSeen = true;
  } else if (!strcmp(t, "ping")) {
    // Tra loi de may chu biet ESP con song ngay ca khi chua noi MKS (khong co dong `<...>` nao di len).
    JsonDocument p; p["t"] = "pong"; sendJson(p);
  }
  // "welcome": chi cap nhat lastServerMs
}

static void onWs(WStype_t type, uint8_t *payload, size_t len) {
  switch (type) {
    case WStype_CONNECTED: {
      wsUp = true; lastServerMs = millis(); led(0, 40, 0);
      JsonDocument d;
      d["t"] = "hello"; d["id"] = DEVICE_ID; d["key"] = DEVICE_KEY; d["ver"] = FW_VERSION; d["store"] = storeCap;
      sendJson(d);
      Serial.println("[ws] connected");
      break;
    }
    case WStype_DISCONNECTED:
      wsUp = false; led(40, 20, 0);
      Serial.println("[ws] disconnected");
      break;
    case WStype_TEXT:
      onServer(payload, len);
      break;
    default:
      break;
  }
}

// ---------------- setup / loop ----------------
void setup() {
  Serial.begin(115200);
  led(40, 0, 0);
  storeCap = STORE_LINES;
  store = psramFound() ? (Slot *)ps_malloc(sizeof(Slot) * storeCap) : nullptr;
  if (!store) {                                           // khong co PSRAM (chon sai bang?): kho nho trong RAM thuong
    storeCap = 200;
    store = (Slot *)malloc(sizeof(Slot) * storeCap);
  }
  Serial.printf("[esp] store %u lines, PSRAM %s\n", (unsigned)storeCap, psramFound() ? "yes" : "NO");

  MKS.setRxBufferSize(2048);
  MKS.begin(MKS_BAUD, SERIAL_8N1, MKS_RX_PIN, MKS_TX_PIN);

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                                   // khong tiet kiem dien: tre thap (nhu $WiFi/PsMode=None)
  WiFi.begin(WIFI_SSID, WIFI_PASS);

  // TLS CO xac minh may chu: chuoi chung chi cua SERVER_HOST phai dan ve mot goc trong chung_chi.h, va ten mien phai khop.
  // (beginSSL khong CA thi thu vien goi setInsecure(): khong kiem gi, WebSocketsClient.cpp:295-300.)
  // Loi chung chi -> log "[ws] disconnected" lap lai, khong noi duoc: xem README muc "Chung chi".
  // Khong so ngay het han: loi Arduino 2.0.17 tat CONFIG_MBEDTLS_HAVE_TIME_DATE, nen khong can lay gio qua mang.
  ws.beginSslWithCA(SERVER_HOST, SERVER_PORT, "/api/device/ws", SERVER_CA);
  ws.onEvent(onWs);
  ws.setReconnectInterval(2000);
  ws.enableHeartbeat(5000, 3000, 2);                      // ping WebSocket: phat hien ket noi chet
}

void loop() {
  ws.loop();
  readMks();
  pump();

  uint32_t now = millis();
  if (now - lastPollMs >= POLL_MS) { MKS.write('?'); lastPollMs = now; }
  if (ackDirty && now - lastAckMs >= ACK_MS) sendAck();

  bool busy = jobInStore > 0 || flCount > 0;
  if (busy && !heldForLoss && now - lastServerMs > SERVER_LOST_MS) {
    MKS.write('!');                                       // mat may chu khi dang ve: tam dung, giu kho
    heldForLoss = true;
    led(40, 0, 40);
    Serial.println("[esp] server lost -> feed hold");
  }
}
