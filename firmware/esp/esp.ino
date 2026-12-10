// esp.ino -- ESP32-S3 lam cau noi may chu <-> mach MKS DLC32 (FluidNC 4.1.1)  (goi 6, scripts/P01-esp32-s3-cau-noi-27-11.md)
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
// HAI LOI (29/11): mang (Wi-Fi + WebSocket TLS) chay tac vu rieng o loi 0 (netTask); loop() o loi 1 chi lo MKS
// (doc, day kho, hoi `?`, tu `!`). Ly do: thu vien WebSocket noi lai kieu CHAN (bat tay TLS ~10 s tren 4G) -> truoc day
// ESP dung im, khong day lenh, net ve se khung. Du lieu chung giua 2 loi giu bang khoa `lk`; tin len may chu di qua hang `upq`.
// Thu tren chip that 29/11: xem README.md muc "Thu lan dau".
// Can: loi Arduino "esp32" (Espressif) 3.x; thu vien "WebSockets" (Markus Sattler, Links2004) 2.x; "ArduinoJson" 7.x.
// Bang chon: ESP32S3 Dev Module, PSRAM = "OPI PSRAM" (ban N16R8), Flash 16MB, USB CDC On Boot = Enabled.

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiMulti.h>
#include <Preferences.h>
#include <WebServer.h>
#include <esp_system.h>
#include <stdarg.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include "bi_mat.h"            // chep tu bi_mat.example.h; khong len Git
#include "chung_chi.h"         // chung chi goc CONG KHAI de xac minh may chu (sinh boi build.ps1 -Certs)

// ---------------- Thong so (doi o day, ghi ly do) ----------------
#define FW_VERSION       "0.5-2026-12-10"
#define MKS_TX_PIN       17      // ESP TX -> MKS IO19 (RX cua MKS). P01 muc 2.2: kiem so do bo ESP truoc khi han
#define MKS_RX_PIN       18      // ESP RX <- MKS IO23 (TX cua MKS, do 3,3 V ngay 28/11)
#define MKS_BAUD         115200  // khop `uart1: baud` trong cau hinh MKS
#define MKS_RX_BYTES     80      // 04/12: giam 128 -> 80 (chua bien 48 byte; log 04/12 bf_rx tut con 23-36 va co 10 lan error UART1)
#define STORE_LINES      5000    // kho dong tac vu (P01 "Chot": >= 5000 dong); can PSRAM
#define STORE_LINE_MAX         200     // = MAX_LINE_LEN cua backend/app/services/job.py
#define PREFILL_LINES    2000    // nap truoc chung nay dong (hoac ca bai neu ngan hon) roi moi bat dau ve
#define PREFILL_WAIT_MS  300     // ... hoac 300 ms khong co goi moi thi coi nhu da nhan het
#define POLL_MS          100     // hoi `?` 10 lan/giay (nhu machine.POLL_S)
#define POLL_ACTIVE_MS   3000    // ... chi khi may chu gui tin trong 3 s gan nhat (dang Ket noi kieu esp) hoac dang ve
#define ACK_MS           50      // bao `ack` len may chu toi da 20 lan/giay
#define SERVER_LOST_MS   6000    // mat tin may chu 6 s khi dang chay -> `!`. 29/11: 2 s -> 6 s (chu du an duyet): 4G lang ~2-3 s
#define HB_PING_MS       10000   // ping WebSocket moi 10 s ...
#define HB_PONG_MS       8000    // ... cho pong 8 s (phai < HB_PING_MS, WebSockets.cpp:742-760); 2 lan truot -> ngat (~16 s lang)
#define UPQ_LEN          1024    // 10/12: tang 64 -> 1024 trong PSRAM (khong PSRAM lui ve 64) tranh tran khi MKS xa $CD / $LocalFS/Show
#define UPQ_BURST        16      // so tin toi da gui moi luot netTask de van kip xu ly ws.loop() (!, Ctrl-X, ping)
#define INFLIGHT_MAX     64      // so dong toi da dang nam trong bo dem MKS
#define PORTAL_AFTER_MS  60000   // khong vao duoc Wi-Fi nao 60 s thi phat Wi-Fi cai dat (can PORTAL_PASS trong bi_mat.h)
#define EV_MAX           20      // nho 20 su kien cuoi (roi mang, mat may chu...) de gui len may chu khi noi lai

// ---------------- Kho dong (vong tron) ----------------
enum Kind : uint8_t { K_JOB = 1, K_DIRECT = 2 };
struct Slot { uint32_t n; uint8_t kind; char text[STORE_LINE_MAX + 2]; };
static Slot *store = nullptr;
static uint32_t storeCap = 0, storeHead = 0, storeCount = 0;   // head = dong cu nhat
static uint32_t jobInStore = 0;

struct Flight { uint32_t n; uint8_t kind; uint16_t bytes; };
static Flight inflight[INFLIGHT_MAX];
static uint32_t flHead = 0, flCount = 0, flBytes = 0;

static uint32_t jobDone = 0;          // dong tac vu MKS da `ok` (tinh tu `begin`)
static bool jobStreaming = false;     // da qua buoc nap truoc
static bool jobEndSeen = false;
static uint32_t lastChunkMs = 0, lastPollMs = 0, lastAckMs = 0;
static volatile uint32_t lastServerMs = 0;
static volatile bool ackDirty = false, heldForLoss = false, wsUp = false;
static volatile uint32_t cntIn = 0, cntOut = 0, cntMks = 0, cntDrop = 0;   // dem tin (log 5 s/lan)

// Khoa chung 2 loi: giu khi doc / ghi kho, inflight, jobDone, co tac vu. Giu NGAN (khong goi mang khi dang giu).
static SemaphoreHandle_t lk;
#define LOCK()   xSemaphoreTake(lk, portMAX_DELAY)
#define UNLOCK() xSemaphoreGive(lk)

// Tin len may chu tu loi 1 (dong MKS, bao loi dong tac vu). Loi 0 dung JSON roi gui.
// 10/12: dat vong tron trong PSRAM (UPQ_LEN) thay xQueueCreate trong RAM thuong de chiu duoc dot xa $CD / $LocalFS/Show.
enum UpKind : uint8_t { U_RX = 1, U_ERR = 2 };
struct UpMsg { uint8_t kind; uint32_t n; char s[256]; };
static UpMsg *upBuf = nullptr;
static uint32_t upCap = 0, upHead = 0, upCount = 0;
static SemaphoreHandle_t upLk;
// Nhat ky su kien (29/11): ESP chay o truong khong co cap USB de doc log -> nho trong RAM roi gui `log` len may chu,
// may chu ghi vao data\server-loi.txt. Ghi tu ca 2 loi: bao ve bang portMUX.
struct Ev { uint32_t ms; char s[96]; };
static Ev evs[EV_MAX];
static uint8_t evCount = 0;
static portMUX_TYPE evMux = portMUX_INITIALIZER_UNLOCKED;
static void evLog(const char *fmt, ...) {
  char b[96];
  va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a);
  portENTER_CRITICAL(&evMux);
  if (evCount >= EV_MAX) { memmove(evs, evs + 1, sizeof(Ev) * (EV_MAX - 1)); evCount = EV_MAX - 1; }
  evs[evCount].ms = millis(); strlcpy(evs[evCount].s, b, sizeof evs[0].s); evCount++;
  portEXIT_CRITICAL(&evMux);
  Serial.printf("[ev] %s\n", b);
}
static const char *resetName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON: return "poweron"; case ESP_RST_SW: return "sw"; case ESP_RST_PANIC: return "panic";
    case ESP_RST_INT_WDT: return "int_wdt"; case ESP_RST_TASK_WDT: return "task_wdt"; case ESP_RST_WDT: return "wdt";
    case ESP_RST_BROWNOUT: return "brownout"; case ESP_RST_EXT: return "ext"; default: return "other";
  }
}
static uint32_t maxGapMs = 0;   // khoang lang dai nhat giua 2 tin may chu trong 5 s (may chu ping 0,5 s/lan khi da Ket noi)

HardwareSerial MKS(1);
WebSocketsClient ws;
WiFiMulti wifiMulti;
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
static bool sendJson(JsonDocument &doc) {
  if (!wsUp) return false;
  String out;
  serializeJson(doc, out);
  if (ws.sendTXT(out)) { cntOut++; return true; }
  return false;
}

static bool sendRx(const char *line) {   // CHI loi 0
  JsonDocument d; d["t"] = "rx"; d["s"] = line; return sendJson(d);
}

static void sendAck() {                   // CHI loi 0
  JsonDocument d;
  ackDirty = false;
  LOCK();
  d["t"] = "ack"; d["done"] = jobDone; d["queued"] = jobInStore; d["free"] = storeCap - storeCount;
  UNLOCK();
  sendJson(d);
  lastAckMs = millis();
}

// Loi 1 goi: dua tin vao hang, KHONG cho (mang ket thi bo, dem cntDrop). Chua noi may chu thi khoi xep.
static void queueUp(uint8_t kind, uint32_t n, const char *line) {
  if (!wsUp || !upBuf) return;
  if (xSemaphoreTake(upLk, portMAX_DELAY) != pdTRUE) return;
  if (upCount >= upCap) {
    cntDrop++;
    xSemaphoreGive(upLk);
    return;
  }
  UpMsg &m = upBuf[(upHead + upCount) % upCap];
  m.kind = kind;
  m.n = n;
  strlcpy(m.s, line, sizeof(m.s));
  upCount++;
  xSemaphoreGive(upLk);
}

static bool upPop(UpMsg &out) {
  if (!upBuf) return false;
  if (xSemaphoreTake(upLk, portMAX_DELAY) != pdTRUE) return false;
  bool ok = upCount > 0;
  if (ok) {
    out = upBuf[upHead];
    upHead = (upHead + 1) % upCap;
    upCount--;
  }
  xSemaphoreGive(upLk);
  return ok;
}

static void upClear() {
  if (!upBuf) return;
  if (xSemaphoreTake(upLk, portMAX_DELAY) != pdTRUE) return;
  upHead = 0;
  upCount = 0;
  xSemaphoreGive(upLk);
}

// CHI loi 0: gui cac su kien da nho len may chu (xoa khoi hang khi gui duoc).
static void sendEvents() {
  if (!wsUp) return;
  Ev tmp[EV_MAX]; uint8_t n;
  portENTER_CRITICAL(&evMux); n = evCount; memcpy(tmp, evs, sizeof(Ev) * n); portEXIT_CRITICAL(&evMux);
  if (!n) return;
  JsonDocument d; d["t"] = "log"; d["up"] = millis();
  JsonArray a = d["ev"].to<JsonArray>();
  for (uint8_t i = 0; i < n; i++) { JsonObject o = a.add<JsonObject>(); o["ms"] = tmp[i].ms; o["e"] = tmp[i].s; }
  String out; serializeJson(d, out);
  if (ws.sendTXT(out)) {
    cntOut++;
    portENTER_CRITICAL(&evMux);
    if (evCount > n) { memmove(evs, evs + n, sizeof(Ev) * (evCount - n)); evCount -= n; } else evCount = 0;
    portEXIT_CRITICAL(&evMux);
  }
}

// ---------------- Kho ----------------
static bool storePush(uint8_t kind, uint32_t n, const char *text) {
  if (storeCount >= storeCap) return false;
  Slot &s = store[(storeHead + storeCount) % storeCap];
  s.kind = kind; s.n = n;
  strncpy(s.text, text, STORE_LINE_MAX); s.text[STORE_LINE_MAX] = 0;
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
  jobDone = 0; jobStreaming = false; jobEndSeen = false;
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
    // 05/12: dong dai hon MKS_RX_BYTES van gui khi khong con dong nao dang cho `ok` (cach Grbl), tranh ket kho
    if (flCount > 0 && flBytes + bytes > MKS_RX_BYTES) return;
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
static void onMksLine(const char *line) {   // loi 1
  bool isOk = strcmp(line, "ok") == 0;
  bool isErr = strncmp(line, "error:", 6) == 0;
  if (isOk || isErr) {
    Flight f;
    LOCK();
    bool job = popFlight(f) && f.kind == K_JOB;
    if (job && isOk) jobDone = f.n;
    if (job && isErr) dropJobLines();   // dong tac vu bi tu choi: ngung, bao may chu dong nao
    UNLOCK();
    if (!job) queueUp(U_RX, 0, line);   // tra loi lenh le: chuyen nguyen van
    else if (isOk) ackDirty = true;
    else queueUp(U_ERR, f.n, line);
    return;
  }
  if (strncmp(line, "ALARM:", 6) == 0) { LOCK(); dropJobLines(); UNLOCK(); }   // may dung han: khong day them
  queueUp(U_RX, 0, line);               // `<...>` trang thai, [MSG:], [GC:], ALARM, loi chao
}

static void readMks() {
  while (MKS.available()) {
    char c = (char)MKS.read();
    if (c == '\r') continue;
    if (c == '\n') {
      mksLine[mksLen] = 0;
      if (mksLen) { cntMks++; onMksLine(mksLine); }
      mksLen = 0;
    } else if (mksLen < sizeof(mksLine) - 1) {
      // 30/11: byte rac (>= 0x80, dieu khien) tu MKS -> '?'. Truoc do chui vao khung JSON, may chu bao "Invalid UTF-8" va ngat WebSocket (code 1007).
      mksLine[mksLen++] = ((uint8_t)c >= 0x80 || ((uint8_t)c < 0x20 && c != '\t')) ? '?' : c;
    }
  }
}

// ---------------- Tin tu may chu ----------------
static void onServer(const uint8_t *payload, size_t len) {
  uint32_t gap = millis() - lastServerMs;
  if (gap > maxGapMs) maxGapMs = gap;
  lastServerMs = millis();
  heldForLoss = false;
  cntIn++;
  JsonDocument d;
  if (deserializeJson(d, payload, len)) return;          // tin hong: bo qua
  const char *t = d["t"] | "";
  if (!strcmp(t, "job")) {
    uint32_t n = d["first"] | 1;
    bool overflow = false;
    LOCK();
    for (JsonVariant v : d["lines"].as<JsonArray>()) {
      if (!storePush(K_JOB, n++, v.as<const char *>())) { overflow = true; break; }  // may chu vuot cua so (khong nen xay ra)
    }
    lastChunkMs = millis();
    UNLOCK();
    if (overflow) sendRx("[MSG:ESP: store overflow, line dropped]");
  } else if (!strcmp(t, "line")) {
    LOCK(); storePush(K_DIRECT, 0, d["s"] | ""); UNLOCK();
  } else if (!strcmp(t, "rt")) {
    uint8_t c = d["c"] | 0;
    if (c == 0x18) { LOCK(); clearAll(); UNLOCK(); }
    if (c) MKS.write(c);                                  // chuyen ngay, khong qua kho (UART cua loi Arduino co khoa rieng)
  } else if (!strcmp(t, "begin")) {
    LOCK(); dropJobLines(); jobDone = 0; UNLOCK(); ackDirty = true;
  } else if (!strcmp(t, "abort")) {
    LOCK(); dropJobLines(); jobDone = 0; UNLOCK(); ackDirty = true;   // jobDone = 0: ack kế không mang số của tác vụ cũ
  } else if (!strcmp(t, "end")) {
    LOCK(); jobEndSeen = true; UNLOCK();
  } else if (!strcmp(t, "ping")) {
    // Tra loi de may chu biet ESP con song ngay ca khi chua noi MKS (khong co dong `<...>` nao di len).
    JsonDocument p; p["t"] = "pong"; sendJson(p);
  }
  // "welcome": chi cap nhat lastServerMs
}

static void onWs(WStype_t type, uint8_t *payload, size_t len) {
  switch (type) {
    case WStype_CONNECTED: {
      wsUp = true; lastServerMs = millis();
      JsonDocument d;
      d["t"] = "hello"; d["id"] = DEVICE_ID; d["key"] = DEVICE_KEY; d["ver"] = FW_VERSION; d["store"] = storeCap;
      sendJson(d);
      Serial.println("[ws] connected");
      evLog("ws connected");
      break;
    }
    case WStype_DISCONNECTED:
      wsUp = false;
      upClear();
      // Ly do (WebSocketsClient.cpp:554-607): "Connection lost" = TCP dut; rong = het han heartbeat hoac may chu dong.
      // silent = ms tu tin may chu cuoi (lon ~6 s+ la mang lang lau).
      Serial.printf("[ws] disconnected reason='%.*s' silent=%lums\n", (int)len, payload ? (const char *)payload : "",
                    (unsigned long)(millis() - lastServerMs));
      evLog("ws disconnected reason='%.*s' silent=%lums rssi=%d", (int)(len < 24 ? len : 24), payload ? (const char *)payload : "",
            (unsigned long)(millis() - lastServerMs), (int)WiFi.RSSI());
      break;
    case WStype_TEXT:
      onServer(payload, len);
      break;
    case WStype_ERROR:                                    // them 29/11: biet ly do roi ket noi (log chi co "disconnected")
      Serial.printf("[ws] error %.*s\n", (int)len, payload ? (const char *)payload : "");
      break;
    default:
      break;
  }
}

// ---------------- Cai Wi-Fi qua cong rieng (portal), them 29/11 ----------------
// Khong vao duoc Wi-Fi nao qua PORTAL_AFTER_MS thi ESP phat Wi-Fi rieng (ten = DEVICE_ID, mat khau = PORTAL_PASS trong bi_mat.h);
// dien thoai noi vao, mo http://192.168.4.1, nhap ten + mat khau Wi-Fi moi; ESP luu vao NVS (toi da 3 mang) roi khoi dong lai.
// Khong khai PORTAL_PASS thi tinh nang tat (khong co cong mo).
#ifdef PORTAL_PASS
static_assert(sizeof(PORTAL_PASS) >= 9, "PORTAL_PASS phai tu 8 ky tu (WPA2)");
static Preferences prefs;
static WebServer portal(80);
static bool portalOn = false;
static uint32_t restartAt = 0;

static String htmlEsc(const String &s) {
  String o;
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '<') o += "&lt;"; else if (c == '>') o += "&gt;"; else if (c == '&') o += "&amp;";
    else if (c == '"') o += "&quot;"; else if (c == '\'') o += "&#39;"; else o += c;
  }
  return o;
}

static String savedKey(char kind, int i) { return String(kind) + String(i); }

static void loadSavedNetworks() {                          // goi 1 lan luc khoi dong (loi 0)
  for (int i = 0; i < 3; i++) {
    String s = prefs.getString(savedKey('s', i).c_str(), "");
    if (s.length()) {
      String p = prefs.getString(savedKey('p', i).c_str(), "");
      wifiMulti.addAP(s.c_str(), p.c_str());
    }
  }
}

static void portalRoot() {
  String h = F("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
               "<title>ESP Wi-Fi</title></head><body style='font-family:sans-serif;max-width:28em;margin:1em auto;padding:0 1em'>"
               "<h2>Cài Wi-Fi cho ESP</h2><p>Nhập mạng Wi-Fi 2,4 GHz mà ESP sẽ dùng. Lưu xong ESP tự khởi động lại.</p>"
               "<form method=post action=/save>Tên Wi-Fi<br><input name=ssid maxlength=32 style='width:100%;font-size:1.1em'><br>"
               "Mật khẩu (để trống nếu mạng không có)<br><input name=pass type=password maxlength=63 style='width:100%;font-size:1.1em'>"
               "<p><button style='font-size:1.1em;padding:.4em 1em'>Lưu</button></p></form><h3>Đã lưu qua trang này</h3><ul>");
  int n = 0;
  for (int i = 0; i < 3; i++) {
    String s = prefs.getString(savedKey('s', i).c_str(), "");
    if (s.length()) { h += "<li>" + htmlEsc(s) + "</li>"; n++; }
  }
  if (!n) h += F("<li>(chưa có)</li>");
  // Mang khai san trong ma (bi_mat.h): chi hien TEN, khong hien mat khau. Hay bi nham la "da luu" nen liet ke rieng (29/11).
  h += F("</ul><h3>Khai sẵn trong mã (bi_mat.h)</h3><ul>");
  h += "<li>" + htmlEsc(String(WIFI_SSID)) + "</li>";
#ifdef WIFI_SSID2
  h += "<li>" + htmlEsc(String(WIFI_SSID2)) + "</li>";
#endif
#ifdef WIFI_SSID3
  h += "<li>" + htmlEsc(String(WIFI_SSID3)) + "</li>";
#endif
  h += F("</ul><p>Các mạng khai sẵn luôn được thử, không xóa được ở đây. Trang này chỉ thêm / xóa mạng \"Đã lưu qua trang này\".</p>"
         "<form method=post action=/clear><button>Xóa mạng đã lưu qua trang này</button></form></body></html>");
  portal.send(200, "text/html; charset=utf-8", h);
}

static void portalSave() {
  String ssid = portal.arg("ssid"), pass = portal.arg("pass");
  if (ssid.length() < 1 || ssid.length() > 32 || (pass.length() && (pass.length() < 8 || pass.length() > 63))) {
    portal.send(400, "text/html; charset=utf-8",
                F("<meta charset=utf-8><p>Tên Wi-Fi 1-32 ký tự; mật khẩu để trống hoặc 8-63 ký tự.</p><p><a href=/>Quay lại</a></p>"));
    return;
  }
  int slot = -1;
  for (int i = 0; i < 3; i++) if (prefs.getString(savedKey('s', i).c_str(), "") == ssid) slot = i;
  if (slot < 0) { slot = prefs.getUChar("next", 0) % 3; prefs.putUChar("next", (slot + 1) % 3); }
  prefs.putString(savedKey('s', slot).c_str(), ssid);
  prefs.putString(savedKey('p', slot).c_str(), pass);
  evLog("wifi saved via portal slot=%d", slot);
  portal.send(200, "text/html; charset=utf-8", F("<meta charset=utf-8><p>Đã lưu. ESP đang khởi động lại, vài giây nữa sẽ thử vào mạng mới.</p>"));
  restartAt = millis() + 1500;
}

static void portalClear() {
  prefs.clear();
  evLog("wifi saved list cleared via portal");
  portal.send(200, "text/html; charset=utf-8", F("<meta charset=utf-8><p>Đã xóa. ESP đang khởi động lại.</p>"));
  restartAt = millis() + 1500;
}

static void portalStart() {
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(DEVICE_ID, PORTAL_PASS);
  portal.begin();
  portalOn = true;
  evLog("portal on ssid=%s ip=%s", DEVICE_ID, WiFi.softAPIP().toString().c_str());
}

static void portalStop() {
  portal.stop();
  WiFi.softAPdisconnect(true);
  portalOn = false;
  evLog("portal off");
}
#endif

// ---------------- Loi 0: mang ----------------
static void netTask(void *) {
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                                   // khong tiet kiem dien: tre thap (nhu $WiFi/PsMode=None)
  // Nhieu mang (29/11): WiFiMulti quet roi vao mang SONG MANH NHAT trong danh sach; mat mang thi quet lai.
  wifiMulti.addAP(WIFI_SSID, WIFI_PASS);
#ifdef WIFI_SSID2
  wifiMulti.addAP(WIFI_SSID2, WIFI_PASS2);
#endif
#ifdef WIFI_SSID3
  wifiMulti.addAP(WIFI_SSID3, WIFI_PASS3);
#endif
#ifdef PORTAL_PASS
  prefs.begin("wifi", false);                             // them cac mang da luu qua portal (toi da 3)
  loadSavedNetworks();
  portal.on("/", HTTP_GET, portalRoot);
  portal.on("/save", HTTP_POST, portalSave);
  portal.on("/clear", HTTP_POST, portalClear);
  portal.onNotFound(portalRoot);
#else
  Serial.println("[esp] portal cai Wi-Fi TAT (chua khai PORTAL_PASS trong bi_mat.h)");
#endif

  // TLS CO xac minh may chu: chuoi chung chi cua SERVER_HOST phai dan ve mot goc trong chung_chi.h, va ten mien phai khop.
  // (beginSSL khong CA thi thu vien goi setInsecure(): khong kiem gi, WebSocketsClient.cpp:295-300.)
  // Loi chung chi -> log "[ws] disconnected" lap lai, khong noi duoc: xem README muc "Chung chi".
  // Khong so ngay het han: loi Arduino 2.0.17 tat CONFIG_MBEDTLS_HAVE_TIME_DATE, nen khong can lay gio qua mang.
  ws.beginSslWithCA(SERVER_HOST, SERVER_PORT, "/api/device/ws", SERVER_CA);
  ws.onEvent(onWs);
  ws.setReconnectInterval(2000);
  ws.enableHeartbeat(HB_PING_MS, HB_PONG_MS, 2);          // ping WebSocket: phat hien ket noi chet

  int lastWifi = -1, lastColor = -1;
  bool lastConn = false;
  uint32_t lastWifiTry = 0, downSince = 0, upSince = 0, lastEvSend = 0;
  for (;;) {
    uint32_t now = millis();
    bool conn = WiFi.status() == WL_CONNECTED;
    if (conn != lastConn) {                               // doi trang thai Wi-Fi (khong tinh cac ma 1 / 6 nhay qua lai luc quet)
      lastConn = conn;
      if (conn) {
        upSince = now;
        evLog("wifi up ssid=%s rssi=%d", WiFi.SSID().c_str(), (int)WiFi.RSSI());
      } else {
        downSince = now;
        evLog("wifi down");
      }
    }
    if (conn) {
      ws.loop();                                          // co the CHAN vai giay khi noi lai: chi loi nay dung, loi 1 van ve
    } else {
      // Mat Wi-Fi: khong goi ws.loop() (no thu noi + tra DNS lien tuc, chan loi mang va cong portal)
      if (wsUp) ws.disconnect();
      bool apBusy = false;
#ifdef PORTAL_PASS
      apBusy = portalOn && WiFi.softAPgetStationNum() > 0;   // co nguoi dang cai Wi-Fi: dung quet (quet lam AP chap chon)
#endif
      uint32_t every = 3000;
#ifdef PORTAL_PASS
      if (portalOn) every = 15000;
#endif
      if (!apBusy && (lastWifiTry == 0 || now - lastWifiTry > every)) {
        wifiMulti.run(8000);                              // quet + noi, chan toi 8 s (chi loi 0)
        lastWifiTry = millis();
      }
    }
#ifdef PORTAL_PASS
    if (!conn && !portalOn && now - downSince > PORTAL_AFTER_MS) portalStart();
    if (conn && portalOn && now - upSince > 15000) portalStop();
    if (portalOn) portal.handleClient();
    if (restartAt && (int32_t)(now - restartAt) > 0) ESP.restart();
#endif

    UpMsg m;
    for (int i = 0; i < UPQ_BURST && upPop(m); i++) {
      bool ok;
      if (m.kind == U_ERR) {
        JsonDocument d; d["t"] = "err"; d["n"] = m.n; d["s"] = m.s; ok = sendJson(d);
      } else {
        ok = sendRx(m.s);
      }
      if (!ok && wsUp) cntDrop++;
    }
    if (ackDirty && now - lastAckMs >= ACK_MS) sendAck();
    if (wsUp && now - lastEvSend >= 3000) { sendEvents(); lastEvSend = now; }

    // Log Wi-Fi khi doi trang thai. Ma: 1 = khong thay ten Wi-Fi (sai ten / chi 5 GHz), 3 = da vao, 4 = sai mat khau, 6 = dang thu / mat.
    int wifi = WiFi.status();
    if (wifi != lastWifi) {
      lastWifi = wifi;
      if (wifi == WL_CONNECTED)
        Serial.printf("[wifi] connected ssid=%s ip=%s rssi=%d dns=%s\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str(),
                      (int)WiFi.RSSI(), WiFi.dnsIP().toString().c_str());
      else
        Serial.printf("[wifi] status %d\n", wifi);
    }
    // Den: do = vua bat; cam = chua / mat may chu; xanh = da noi; tim = da tu tam dung vi mat may chu; xanh duong = dang phat Wi-Fi cai dat
    bool portalLed = false;
#ifdef PORTAL_PASS
    portalLed = portalOn && !conn;
#endif
    int color = heldForLoss ? 3 : portalLed ? 4 : wsUp ? 2 : 1;
    if (color != lastColor) {
      lastColor = color;
      if (color == 3) led(40, 0, 40); else if (color == 4) led(0, 20, 50); else if (color == 2) led(0, 40, 0); else led(40, 20, 0);
    }
    vTaskDelay(1);
  }
}

// ---------------- setup / loop (loi 1: MKS) ----------------
void setup() {
  Serial.begin(115200);
  led(40, 0, 0);
  lk = xSemaphoreCreateMutex();
  upLk = xSemaphoreCreateMutex();
  upCap = UPQ_LEN;
  upBuf = psramFound() ? (UpMsg *)ps_malloc(sizeof(UpMsg) * upCap) : nullptr;
  if (!upBuf) {
    upCap = 64;
    upBuf = (UpMsg *)malloc(sizeof(UpMsg) * upCap);
  }
  storeCap = STORE_LINES;
  store = psramFound() ? (Slot *)ps_malloc(sizeof(Slot) * storeCap) : nullptr;
  if (!store) {                                           // khong co PSRAM (chon sai bang?): kho nho trong RAM thuong
    storeCap = 200;
    store = (Slot *)malloc(sizeof(Slot) * storeCap);
  }
  Serial.printf("[esp] fw %s, store %u lines, upq %u, PSRAM %s\n", FW_VERSION, (unsigned)storeCap, (unsigned)upCap, psramFound() ? "yes" : "NO");
  evLog("boot fw=%s reset=%s", FW_VERSION, resetName(esp_reset_reason()));   // brownout = nguon yeu (XL4005 / day nguon)

  MKS.setRxBufferSize(2048);
  MKS.begin(MKS_BAUD, SERIAL_8N1, MKS_RX_PIN, MKS_TX_PIN);

  // Loi 0 (cung loi voi Wi-Fi cua he thong), ngan xep 20 KB (TLS + JSON + trang cai Wi-Fi), uu tien 1.
  xTaskCreatePinnedToCore(netTask, "net", 20480, nullptr, 1, nullptr, 0);
}

void loop() {
  readMks();
  LOCK(); pump(); UNLOCK();

  uint32_t now = millis();
  static uint32_t lastStatMs = 0, lastMksStat = 0;
  if (now - lastStatMs >= 5000) {   // in: tin tu may chu (ping 2/s khi web da bam Ket noi) · out: tin gui len · mks: dong MKS tra
    lastStatMs = now;
    uint32_t mks5 = cntMks - lastMksStat; lastMksStat = cntMks;   // dong MKS tra trong 5 s qua: 0 trong khi dang hoi = day / UART / MKS
    // rssi (dBm): -30..-60 tot, -60..-70 tam, < -75 yeu (29/11: nghi ang-ten; bo co o IPEX)
    Serial.printf("[esp] alive ws=%d in=%u out=%u mks=%u mks5=%u drop=%u gap=%ums rssi=%d\n", wsUp, cntIn, cntOut, cntMks, mks5,
                  cntDrop, maxGapMs, (int)WiFi.RSSI());
    maxGapMs = 0;
  }
  LOCK();
  bool busy = jobInStore > 0 || flCount > 0;
  UNLOCK();
  // Tuoi tin may chu cuoi. lastServerMs do loi 0 ghi, co the moi hon `now` vai ms -> hieu am, ep ve 0
  // (truoc 29/11 phep tru khong dau tran thanh so rat lon -> co the tu `!` nham).
  int32_t serverAge = (int32_t)(now - lastServerMs);
  if (serverAge < 0) serverAge = 0;

  // Chi hoi `?` khi may chu DANG DUNG ESP (co tin trong POLL_ACTIVE_MS: ping 2 lan/s sau khi bam Ket noi) hoac kho co bai.
  // Dung USB / telnet thi ESP im, khong lam ban MKS (29/11, chu du an duyet).
  bool active = (wsUp && serverAge < POLL_ACTIVE_MS) || busy;
  static uint32_t pollsWin = 0, mksWinStart = 0, winStartMs = 0;
  static uint8_t silentWins = 0;
  static bool mksSilent = false;
  if (active && now - lastPollMs >= POLL_MS) { MKS.write('?'); lastPollMs = now; pollsWin++; }

  // MKS im lang (29/11): da hoi >= 20 lan trong 5 s ma khong dong nao ve, 2 lan lien tiep (10 s) -> ghi su kien MKS silent
  // (day 17 / 18, thieu uart_channel1, MKS treo / mat nguon). Khong phan biet duoc nguyen nhan, chi biet "day ESP-MKS khong thong".
  if (now - winStartMs >= 5000) {
    uint32_t got = cntMks - mksWinStart;
    if (pollsWin >= 20) {
      if (got == 0) {
        if (++silentWins == 2 && !mksSilent) { mksSilent = true; evLog("MKS silent 10s after %u polls (check wires 17/18, uart_channel1, MKS power)", (unsigned)pollsWin); }
      } else {
        silentWins = 0;
        if (mksSilent) { mksSilent = false; evLog("MKS answering again"); }
      }
    } else {
      silentWins = 0;                                         // khong hoi (USB / telnet dang dung): khong ket luan gi
    }
    pollsWin = 0; mksWinStart = cntMks; winStartMs = now;
  }

  if (busy && !heldForLoss && serverAge > SERVER_LOST_MS) {
    MKS.write('!');                                       // mat may chu khi dang ve: tam dung, giu kho
    heldForLoss = true;
    Serial.println("[esp] server lost -> feed hold");
    evLog("server lost -> feed hold age=%dms", (int)serverAge);
  }
  vTaskDelay(1);                                          // nhuong CPU (1 ms); UART co bo dem 2048 byte nen khong mat ky tu
}
