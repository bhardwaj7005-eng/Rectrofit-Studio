/*
  RECTROFIT FACTORY  F1.3  —  naye board ka PEHLA firmware (Board 1: Waveshare ESP32-S3-POE-ETH-8DI-8DO)

  F1.3 (23-12-2026): USB LOCK FACTORY ME HI + POORI BOARD HEALTH
    - Portal (0.8) par Approve ke saath "🔒 Lock USB" tick (default tick). Approve jawab me "lock":1 aaye AUR board ke saare
      HARDWARE test OK hon -> board turant eFuse jalata hai (key save karne ke baad, universal OTA se PEHLE):
        DIS_DOWNLOAD_MODE (ROM download: USB + UART flash / read / erase band = Arduino IDE / esptool / Studio USB flash nahi)
        DIS_USB_JTAG + DIS_PAD_JTAG (JTAG debugger band).   DIS_USB_SERIAL_JTAG KABHI NAHI (Studio USB serial chalta rahe).
      Hardware FAIL = lock MANA (portal bhi nahi bhejta). Hamesha ke liye — wapas khol nahi sakte. Update sirf signed OTA.
      Beech me restart hua = agli boot par phir koshish (NVS "lockw", 3 baar tak). Haal portal ko hello me: "usblock" 0/1/2 + "lockerr".
    - Arduino OTA / web upload is firmware me hai hi nahi (universal U3.0+ me bhi nahi) — test "aota" me dikhta hai.
    - Naye test: nvs (setting memory likh / padh), PSRAM 64 KB pattern test, TCA9554 register R/W (sirf polarity register,
      wo bhi tab jab saare pin INPUT = DO OFF; output kabhi nahi chhuta), cpu (model / rev / core / MHz), heap (RAM), usb (lock haal).
      Kul 17 — portal 0.8 / Studio 3.5.2 har ek ka naam + FAIL par "kya karein" dikhate hain.

  F1.2 (22-12-2026): all serial / portal messages in English. Serial command MUTE (= CHUP). STATUS: 'state:' line, LAN OK|DOWN, OK|FAIL|WARN|INFO.

  F1.1 (22-12-2026):
    - Self-test me HARDWARE FAULT (flash / PSRAM / OTA jagah / file system / DO chip / RTC / LAN chip) = BUZZER (shuru me 3 lambi beep,
      phir har 30 s 2 chhoti jab tak approve na ho) + LED laal jhapakti. Portal par bhi laal patti + awaaz (portal 0.5).
      USB serial "CHUP" = buzzer is restart tak band.
    - Portal tak nahi pahuncha = LED JAMUNI (laal nahi — laal sirf hardware fault / reject).
    - Portal par naya signed FACTORY firmware (F1.2 ...) ho to approval se pehle board KHUD update (SHA-256 + signature; galat = mana,
      portal par "update FAIL" dikhata hai). Approve ke baad hamesha universal.
    - File system: pehle "ffat" (universal wala partition) — "spiffs not found" wali bekaar galti log me nahi.

  Kaam (ek baar, factory me):
    1. USB se ye firmware daalo (Studio -> USB Flash -> FACTORY_RECTROFIT.ino.merged.bin), LAN cable lagao.
    2. Board khud SELF-TEST karta hai: flash 16 MB, PSRAM, file system, OTA jagah, LAN, TCA9554 (DO chip), RTC, 8 DI, taapmaan.
    3. Board portal (company site) ko apna MAC + IP + test bhejta hai (har 10 s)  ->  portal par "🏭 Factory / naye board" me aata hai.
       DI ko COM se chhoo kar dekho: portal par 10 s me us DI ka ● jal jayega (haath se DI test).
    4. Super admin test dekh kar APPROVE dabata hai  ->  board ko SERIAL (RF26-...) + apni gupt key milti hai (sirf isi board ko: nonce).
       Portal se QR label (serial + MAC + IP) TSC printer par print karo, board par chipkao. Tracing = MAC se.
    5. Approve ke baad portal khud signed UNIVERSAL firmware (U2.7+) OTA karta hai  ->  board universal par aa jata hai,
       cloud pehle se juda (serial + key wahi), card "Naye board" me — ab machine assign karo.

  Board kabhi koi DO / relay ON nahi karta (TCA9554 sirf "hai ya nahi" dekha jata hai). Koi WiFi / hotspot nahi.
  LED:  neela = LAN ka intezaar · peela = approval baaki · hara = approve · aasmani = OTA download
        laal jhapakti = HARDWARE FAULT (buzzer bhi) · laal = reject · jamuni = portal tak nahi pahuncha
  USB serial (115200):  STATUS  |  URL http://<portal>:<port>  |  FRESH (approval again: forget serial/key)  |  MUTE or CHUP (buzzer off)  |  REBOOT
                        (USB lock ka koi serial command NAHI — sirf portal par super admin ke approve + tick se)

  ARDUINO IDE (Tools): ESP32S3 Dev Module · USB CDC On Boot: Enabled · USB Mode: Hardware CDC and JTAG
                       Flash 16MB · Partition: 16M Flash (3MB APP/9.9MB FATFS) · PSRAM: OPI · esp32 core 3.x
                       (partition wahi jo universal ka — warna portal OTA ke baad universal ki jagah nahi bachegi)
*/
#include <ETH.h>
#include <SPI.h>
#include <WiFi.h>
#include <NetworkClientSecure.h>
#include <HTTPClient.h>
#include <Update.h>
#include <LittleFS.h>
#include <Wire.h>
#include <Preferences.h>
#include "esp_system.h"
#include "esp_mac.h"
#include "esp_ota_ops.h"
#include "esp_partition.h"
#include "esp_random.h"
#include "esp_chip_info.h"
#include "esp_efuse.h"            // F1.3: USB lock (eFuse, hamesha ke liye) — universal U2.9 wala hi code
#include "esp_efuse_table.h"
#include "nvs.h"
#include "mbedtls/sha256.h"
#include "mbedtls/ecdsa.h"
#include "mbedtls/ecp.h"
#include "fw_pubkey.h"        // wahi public key jo universal me (cloud OTA sirf hamari key se sign hua .bin)

#define FW_VERSION "F1.3"
#define FW_MAJOR 1
#define FW_MINOR 3
__attribute__((used)) const char FW_TAG[] = "RFFW:" FW_VERSION ":RFFW";
#define PORTAL_DEFAULT "http://192.168.1.33:8800"     // company portal — badalna ho: USB serial "URL http://..." (yaad rehta hai)

// ==================== BOARD 1 PIN MAP (Waveshare, fixed — universal jaisa) ====================
const uint8_t DI_PINS[8] = {4, 5, 6, 7, 8, 9, 10, 11};
#define I2C_SDA_PIN    42
#define I2C_SCL_PIN    41
#define TCA9554_ADDR   0x20
#define PCF85063_ADDR  0x51
#define ADS1115_ADDR   0x48
#define ETH_INT_PIN    12
#define ETH_MOSI_PIN   13
#define ETH_MISO_PIN   14
#define ETH_SCLK_PIN   15
#define ETH_CS_PIN     16
#define ETH_RST_PIN    39
#define RGB_PIN        38
#define BUZZER_PIN     46
#define ENROLL_MS      10000UL
#define HELLO_MS       15000UL

extern const uint8_t x509_crt_bundle_start[] asm("_binary_x509_crt_bundle_start");   // ESP-IDF CA bundle (https portal: sahi server hi)
extern const uint8_t x509_crt_bundle_end[]   asm("_binary_x509_crt_bundle_end");

Preferences pfac, pcfg, pcnt;                       // rffac = factory ka haal · ucfg / counter = UNIVERSAL ke apne (wahi naam)
volatile bool ethUp = false;
String portal, nonce, serialNo, boardKey, ethMac, baseMac, lastMsg = "starting";
bool approved = false;                              // serial + key mil gayi -> hello mode (portal OTA ka intezaar)
uint8_t enrollSt = 0;                               // 0 = abhi nahi, 1 = approval baaki, 2 = reject, 3 = approve
bool rtcSetDone = false;
unsigned long lastEnroll = 0, lastHello = 0;
bool kick = true;
// cloud OTA (universal U2.7 jaisa)
uint32_t otaJob = 0, otaJobSize = 0, otaFailId = 0, otaBootJob = 0;
String otaJobUrl, otaJobSha, otaJobSig, otaJobVer, otaSt, otaErr;
uint8_t otaPct = 0;
bool otaDlOk = false;                               // portal ne "dl" dekh liya (status running) -> download
unsigned long otaRestartAt = 0;                     // sahi .bin likh di: portal ko "ok" batao, phir restart
// F1.1: factory firmware khud-update (approval se pehle) + fault buzzer
String fFailVer, fErr;                              // is version ka update fail hua (restart tak dobara nahi) · portal ko wajah
unsigned long fRetryAt = 0;                         // net ki galti: itne baad phir try
bool ethChipFail = false, buzzMute = false;
String lockErr;                                     // F1.3: USB lock nahi hua to wajah (portal ko)

// ==================== self-test ====================
struct Test { const char *n; uint8_t ok; char v[44]; };      // ok: 1 = sahi, 0 = FAIL, 2 = dhyan do, 3 = sirf jaankari
#define NTEST 24
Test T[NTEST]; uint8_t nT = 0;
void tSet(const char *n, uint8_t ok, const char *fmt, ...) {
  int i = 0; while (i < nT && strcmp(T[i].n, n)) i++;
  if (i == nT) { if (nT >= NTEST) return; nT++; T[i].n = n; }
  T[i].ok = ok;
  va_list a; va_start(a, fmt); vsnprintf(T[i].v, sizeof(T[i].v), fmt, a); va_end(a);
  for (char *p = T[i].v; *p; p++) if (*p == '"' || *p == '\\' || (uint8_t)*p < 0x20) *p = ' ';
}
uint8_t testFails() { uint8_t f = 0; for (int i = 0; i < nT; i++) if (T[i].ok == 0) f++; return f; }
bool tFail(const char *n) { for (int i = 0; i < nT; i++) if (!strcmp(T[i].n, n)) return T[i].ok == 0; return false; }
// HARDWARE fault (board kharab) — LAN cable / portal nahi = fault nahi (wo bahar ki baat); usb = lock ka haal (hardware test nahi)
// portal server.py HW_SKIP jaisa hi
bool hwSkip(const char *n) { static const char *S[] = {"eth", "portal", "usb", "di", "rst", "ads", "cpu", "aota"}; for (const char *x : S) if (!strcmp(n, x)) return true; return false; }
uint8_t hwFails() { uint8_t f = ethChipFail ? 1 : 0; for (int i = 0; i < nT; i++) if (T[i].ok == 0 && !hwSkip(T[i].n)) f++; return f; }
String hwFailList() { String s; if (ethChipFail) s = "LAN chip"; for (int i = 0; i < nT; i++) if (T[i].ok == 0 && !hwSkip(T[i].n)) { if (s.length()) s += ", "; s += T[i].n; } return s; }

// ==================== chhote helper ====================
void factoryUpdate(const String &fo);
int otaRun(String &why);
void setLed(uint8_t r, uint8_t g, uint8_t b) { rgbLedWrite(RGB_PIN, g, r, b); }   // is board par R/G ulta
void beep(unsigned ms) { tone(BUZZER_PIN, 2700, ms); }
void faultBeep(uint8_t n, unsigned ms) {           // F1.1: hardware fault ki awaaz (CHUP = band)
  if (buzzMute) return;
  for (uint8_t i = 0; i < n; i++) { beep(ms); delay(ms + 150); }
}
String hexStr(const uint8_t *b, size_t n) { static const char *H = "0123456789abcdef"; String s; s.reserve(n * 2); for (size_t i = 0; i < n; i++) { s += H[b[i] >> 4]; s += H[b[i] & 15]; } return s; }
String macStr(const uint8_t *m) { char b[18]; snprintf(b, sizeof(b), "%02X:%02X:%02X:%02X:%02X:%02X", m[0], m[1], m[2], m[3], m[4], m[5]); return String(b); }
String jEsc(const String &s) { String o; for (size_t i = 0; i < s.length(); i++) { char c = s[i]; if (c == '"' || c == '\\') { o += '\\'; o += c; } else if ((uint8_t)c >= 0x20) o += c; } return o; }
uint8_t diBits() { uint8_t b = 0; for (int i = 0; i < 8; i++) if (digitalRead(DI_PINS[i]) == LOW) b |= 1 << i; return b; }
static bool i2cAck(uint8_t a) { Wire.beginTransmission(a); return Wire.endTransmission() == 0; }
// portal ka JSON (Python: "key": value) — sirf jis hisse me dhoondhna ho; string ya number / true / null
static int jKey(const String &s, const char *k, int from = 0) {
  String p = "\""; p += k; p += "\"";
  for (int i = s.indexOf(p, from); i >= 0; i = s.indexOf(p, i + 1)) {
    int j = i + p.length(); while (j < (int)s.length() && (s[j] == ' ' || s[j] == '\n')) j++;
    if (j < (int)s.length() && s[j] == ':') { j++; while (j < (int)s.length() && (s[j] == ' ' || s[j] == '\n')) j++; return j; }
  }
  return -1;
}
static String jGet(const String &s, const char *k) {
  int i = jKey(s, k); if (i < 0 || i >= (int)s.length()) return "";
  if (s[i] == '"') { String o; for (int e = i + 1; e < (int)s.length() && s[e] != '"'; e++) { if (s[e] == '\\' && e + 1 < (int)s.length()) e++; o += s[e]; } return o; }
  int e = i; while (e < (int)s.length() && s[e] != ',' && s[e] != '}' && s[e] != ']') e++;
  String o = s.substring(i, e); o.trim(); return o;
}
static String jObj(const String &s, const char *k) {          // "ota": {...} -> poora {...} ("ota": null -> "")
  int i = jKey(s, k); if (i < 0 || i >= (int)s.length() || s[i] != '{') return "";
  int d = 0; bool q = false;
  for (int e = i; e < (int)s.length(); e++) {
    char c = s[e];
    if (q) { if (c == '\\') e++; else if (c == '"') q = false; continue; }
    if (c == '"') q = true; else if (c == '{') d++; else if (c == '}' && --d == 0) return s.substring(i, e + 1);
  }
  return "";
}
bool hexBytes(const String &h, uint8_t *out, size_t n) {
  if (h.length() != n * 2) return false;
  for (size_t i = 0; i < n; i++) { char t[3] = {h[2 * i], h[2 * i + 1], 0}; if (!isxdigit((unsigned char)t[0]) || !isxdigit((unsigned char)t[1])) return false; out[i] = (uint8_t)strtoul(t, nullptr, 16); }
  return true;
}
const char *rstWhy() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "power on"; case ESP_RST_SW: return "restart"; case ESP_RST_PANIC: return "CRASH";
    case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "watchdog"; case ESP_RST_BROWNOUT: return "low voltage";
    case ESP_RST_EXT: return "reset button"; default: return "unknown";
  }
}

// ==================== RTC (PCF85063) ====================
static uint8_t bcd(uint8_t v) { return (v / 10) << 4 | (v % 10); }
static uint8_t dec(uint8_t v) { return (v >> 4) * 10 + (v & 15); }
bool rtcWrite(time_t t) {                           // IST
  struct tm g; t += 19800; gmtime_r(&t, &g);
  Wire.beginTransmission(PCF85063_ADDR); Wire.write(0x04);
  Wire.write(bcd(g.tm_sec)); Wire.write(bcd(g.tm_min)); Wire.write(bcd(g.tm_hour)); Wire.write(bcd(g.tm_mday));
  Wire.write(g.tm_wday); Wire.write(bcd(g.tm_mon + 1)); Wire.write(bcd(g.tm_year % 100));
  return Wire.endTransmission() == 0;
}
bool rtcRead(uint8_t &h, uint8_t &mi, uint8_t &s, bool &stopped) {
  Wire.beginTransmission(PCF85063_ADDR); Wire.write(0x04);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom((uint8_t)PCF85063_ADDR, (uint8_t)3) != 3) return false;
  uint8_t sr = Wire.read(); mi = dec(Wire.read() & 0x7F); h = dec(Wire.read() & 0x3F);
  stopped = sr & 0x80; s = dec(sr & 0x7F);
  return mi < 60 && h < 24 && s < 60;
}
// portal ki ghadi aayi -> RTC me likho, 1.2 s baad padho: chal rahi = sahi (naya board: RTC kabhi set nahi hua tha, ye normal hai)
void rtcTest(time_t t) {
  if (rtcSetDone || t < 1700000000) return;
  rtcSetDone = true;
  if (!rtcWrite(t)) { tSet("rtc", 0, "cannot write PCF85063"); return; }
  uint8_t h1, m1, s1, h2, m2, s2; bool st1, st2;
  delay(50); bool a = rtcRead(h1, m1, s1, st1);
  delay(1200); bool b = rtcRead(h2, m2, s2, st2);
  int d = ((int)h2 * 3600 + m2 * 60 + s2) - ((int)h1 * 3600 + m1 * 60 + s1);
  if (a && b && !st2 && d >= 1 && d <= 2) tSet("rtc", 1, "clock set %02u:%02u:%02u, running", h2, m2, s2);
  else tSet("rtc", 0, "clock not running (d=%d)", d);
}

// ==================== F1.3: USB lock (eFuse) — universal U2.9 wala hi code ====================
// 0 = khula, 1 = poora lock, 2 = aadha (kuch hi fuse jale; dobara koshish se poora)
int usbLockState() {
  int n = (esp_efuse_read_field_bit(ESP_EFUSE_DIS_DOWNLOAD_MODE) ? 1 : 0) + (esp_efuse_read_field_bit(ESP_EFUSE_DIS_USB_JTAG) ? 1 : 0) +
          (esp_efuse_read_field_bit(ESP_EFUSE_DIS_PAD_JTAG) ? 1 : 0);
  return n == 3 ? 1 : (n ? 2 : 0);
}
// HAMESHA KE LIYE: ROM download mode (USB + UART) band = esptool / Arduino IDE se flash / erase / read nahi; JTAG band.
// App ka USB serial (Studio STATUS) aur signed OTA chalte rehte hain. DIS_USB_SERIAL_JTAG kabhi nahi.
String usbLockBurn() {
  if (usbLockState() == 1) return "";
  if (esp_efuse_batch_write_begin() != ESP_OK) return "eFuse busy";
  const esp_efuse_desc_t **F[] = {ESP_EFUSE_DIS_USB_JTAG, ESP_EFUSE_DIS_PAD_JTAG, ESP_EFUSE_DIS_DOWNLOAD_MODE};
  for (const esp_efuse_desc_t **f : F) {
    if (esp_efuse_read_field_bit(f)) continue;
    esp_err_t e = esp_efuse_write_field_bit(f);
    if (e != ESP_OK) { esp_efuse_batch_write_cancel(); return "write error " + String((int)e); }
  }
  esp_err_t e = esp_efuse_batch_write_commit();
  if (e != ESP_OK) return "burn error " + String((int)e);
  return usbLockState() == 1 ? "" : "read-back mismatch";
}
void usbTest() {
  int s = usbLockState();
  if (s == 1) tSet("usb", 1, "LOCKED - USB flash / read / erase blocked");
  else if (s == 2) tSet("usb", 2, "PARTIAL - %s", lockErr.length() ? lockErr.c_str() : "some eFuses burned");
  else if (lockErr.length()) tSet("usb", 2, "open - %s", lockErr.c_str());
  else tSet("usb", 3, "open (locked at approval if ticked)");
}
// portal ne approve ke saath "lock":1 bheja (super admin ka tick) -> sirf tab jalao jab saare HARDWARE test OK
void lockTry() {
  if (usbLockState() == 1) { pfac.remove("lockw"); pfac.remove("lockn"); lockErr = ""; usbTest(); return; }
  if (hwFails()) {
    lockErr = "refused: hardware FAIL (" + hwFailList() + ")";
    pfac.remove("lockw"); pfac.remove("lockn");
    Serial.printf("[USB LOCK] NOT burned - %s\n", lockErr.c_str()); usbTest(); return;
  }
  uint8_t n = pfac.getUChar("lockn", 0);
  if (n >= 3) { lockErr = "eFuse burn failed 3 times"; pfac.remove("lockw"); usbTest(); return; }
  pfac.putUChar("lockn", n + 1);
  Serial.println(F("[USB LOCK] all hardware tests OK - burning eFuse (USB download mode + JTAG off, for ever) ..."));
  String e = usbLockBurn();
  lockErr = e;
  if (!e.length()) {
    pfac.remove("lockw"); pfac.remove("lockn");
    Serial.println(F("[USB LOCK] DONE - USB flash / read / erase (Arduino IDE, esptool) is now blocked. Updates only by signed OTA."));
    for (int i = 0; i < 3; i++) { beep(60); delay(160); }
  } else Serial.printf("[USB LOCK] FAILED: %s (state %d)\n", e.c_str(), usbLockState());
  usbTest();
}

// ==================== F1.3: aur health test ====================
static bool tcaRd(uint8_t reg, uint8_t &v) {
  Wire.beginTransmission(TCA9554_ADDR); Wire.write(reg);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom((uint8_t)TCA9554_ADDR, (uint8_t)1) != 1) return false;
  v = Wire.read(); return true;
}
static bool tcaWr(uint8_t reg, uint8_t v) { Wire.beginTransmission(TCA9554_ADDR); Wire.write(reg); Wire.write(v); return Wire.endTransmission() == 0; }
// DO chip: sirf POLARITY register (0x02, sirf input padhne ka ulta-seedha) likh / padh — config (0x03) / output (0x01) KABHI nahi.
// Wo bhi tab jab config = 0xFF (saare pin INPUT = koi DO / relay ON nahi). Baad me purani value wapas.
void tcaTest() {
  if (!i2cAck(TCA9554_ADDR)) { tSet("tca", 0, "DO chip (0x20) NOT found"); return; }
  uint8_t cf = 0, p0 = 0, a = 0, b = 0;
  if (!tcaRd(0x03, cf) || !tcaRd(0x02, p0)) { tSet("tca", 0, "found, register read FAIL"); return; }
  if (cf != 0xFF) { tSet("tca", 2, "pins set as output (0x%02X), not touched", cf); return; }
  bool ok = tcaWr(0x02, 0x5A) && tcaRd(0x02, a) && a == 0x5A && tcaWr(0x02, 0xA5) && tcaRd(0x02, b) && b == 0xA5;
  tcaWr(0x02, p0);
  tSet("tca", ok ? 1 : 0, ok ? "found, registers R/W OK (DO all OFF)" : "register R/W FAIL (%02X/%02X)", a, b);
}
void psramTest() {
  uint32_t ps = ESP.getPsramSize();
  if (!ps) { tSet("psram", 0, "NOT found"); return; }
  const size_t N = 16384;                            // 64 KB, do pattern
  uint32_t *p = (uint32_t *)ps_malloc(N * 4); bool ok = p != nullptr;
  for (int pass = 0; ok && pass < 2; pass++) {
    for (size_t i = 0; i < N; i++) p[i] = (pass ? 0x5A5AA5A5u : 0xA5A55A5Au) ^ (uint32_t)(i * 2654435761u);
    for (size_t i = 0; i < N && ok; i++) ok = p[i] == ((pass ? 0x5A5AA5A5u : 0xA5A55A5Au) ^ (uint32_t)(i * 2654435761u));
  }
  if (p) free(p);
  tSet("psram", ps >= 7UL * 1024 * 1024 && ok ? 1 : 0, ok ? "%lu MB, memory test OK" : "%lu MB, memory test FAIL", (unsigned long)(ps >> 20));
}
void nvsTest() {
  uint32_t r = esp_random() | 1, g = 0;
  bool w = pfac.putUInt("tst", r) == 4; if (w) g = pfac.getUInt("tst", 0); pfac.remove("tst");
  nvs_stats_t st; size_t fr = nvs_get_stats(NULL, &st) == ESP_OK ? st.free_entries : 0;
  tSet("nvs", w && g == r ? 1 : 0, w && g == r ? "write / read OK, %u entries free" : "write / read FAIL", (unsigned)fr);
}
void liveTests() {                                   // har enroll / hello par taaza: RAM, taapmaan, DI
  uint32_t fh = ESP.getFreeHeap(), mh = ESP.getMinFreeHeap();
  tSet("heap", fh >= 100000 ? 1 : fh >= 40000 ? 2 : 0, "%lu KB free (lowest %lu KB)", (unsigned long)(fh >> 10), (unsigned long)(mh >> 10));
  float tc = temperatureRead();
  tSet("temp", tc < 85 ? 1 : 2, "%.1f C", tc);
}
void diTest();

void selfTest() {
  uint32_t fl = ESP.getFlashChipSize();
  tSet("flash", fl >= 16UL * 1024 * 1024 ? 1 : 0, "%lu MB", (unsigned long)(fl >> 20));
  psramTest();
  const esp_partition_t *nx = esp_ota_get_next_update_partition(nullptr);
  tSet("ota", nx && nx->size >= 0x300000 ? 1 : 0, nx ? "%s %lu KB" : "no OTA slot (wrong partition)", nx ? nx->label : "", nx ? (unsigned long)(nx->size >> 10) : 0UL);
  bool fs = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, "ffat") && LittleFS.begin(true, "/littlefs", 10, "ffat");   // universal wala partition
  if (!fs && esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, "spiffs")) fs = LittleFS.begin(true, "/littlefs", 10, "spiffs");
  if (fs) {
    File f = LittleFS.open("/rf_ftest.txt", "w"); bool w = f && f.print("RECTROFIT-" FW_VERSION) > 0; if (f) f.close();
    f = LittleFS.open("/rf_ftest.txt", "r"); String r = f ? f.readString() : ""; if (f) f.close();
    LittleFS.remove("/rf_ftest.txt");
    tSet("fs", (w && r == "RECTROFIT-" FW_VERSION) ? 1 : 0, "%lu KB free", (unsigned long)((LittleFS.totalBytes() - LittleFS.usedBytes()) >> 10));
  } else tSet("fs", 0, "mount failed");
  nvsTest();
  tcaTest();
  bool rtc = i2cAck(PCF85063_ADDR), ads = i2cAck(ADS1115_ADDR);
  tSet("rtc", rtc ? 2 : 0, "%s", rtc ? "found - waiting for portal time" : "RTC (0x51) NOT found");
  tSet("ads", 3, "%s", ads ? "ADS1115 found (pressure)" : "no ADS1115 (optional)");
  liveTests();
  esp_chip_info_t ci; esp_chip_info(&ci);
  tSet("cpu", ci.model == CHIP_ESP32S3 && ci.cores == 2 ? 1 : 2, "%s v%d.%d, %d cores, %lu MHz", ci.model == CHIP_ESP32S3 ? "ESP32-S3" : "not S3",
       ci.revision / 100, ci.revision % 100, ci.cores, (unsigned long)ESP.getCpuFreqMHz());
  tSet("eth", 2, "waiting for LAN");
  tSet("rst", 3, "%s", rstWhy());
  diTest();
  usbTest();
  tSet("aota", 1, "none - only signed portal OTA");    // ArduinoOTA / web /update is firmware me nahi (universal U3.0+ me bhi nahi)
}
void diTest() {
  uint8_t d = diBits();
  if (!d) { tSet("di", 1, "8 DI OFF (nothing connected)"); return; }
  char b[40] = ""; for (int i = 0; i < 8; i++) if (d & (1 << i)) { char x[6]; snprintf(x, sizeof(x), "%sDI%d", b[0] ? "," : "", i + 1); strlcat(b, x, sizeof(b)); }
  tSet("di", 2, "%s ON", b);
}

// ==================== network ====================
void onNet(arduino_event_id_t e) {
  if (e == ARDUINO_EVENT_ETH_GOT_IP) { ethUp = true; Serial.printf("[LAN] IP %s\n", ETH.localIP().toString().c_str()); kick = true; }
  else if (e == ARDUINO_EVENT_ETH_DISCONNECTED || e == ARDUINO_EVENT_ETH_STOP || e == ARDUINO_EVENT_ETH_LOST_IP) { if (ethUp) Serial.println(F("[LAN] down")); ethUp = false; }
}
int httpPost(const String &url, const String &body, String &resp, bool auth) {
  NetworkClientSecure tls; NetworkClient plain;
  HTTPClient h; h.setTimeout(10000); h.setConnectTimeout(6000); h.setReuse(false);
  bool https = url.startsWith("https://");
  if (https) { tls.setCACertBundle(x509_crt_bundle_start, x509_crt_bundle_end - x509_crt_bundle_start); tls.setHandshakeTimeout(15); }
  if (https ? !h.begin(tls, url) : !h.begin(plain, url)) return -1;
  h.addHeader("Content-Type", "application/json");
  if (auth) { h.addHeader("X-Serial", serialNo); h.addHeader("X-Key", boardKey); }
  int code = h.POST(body);
  resp = code > 0 ? h.getString() : String();
  h.end();
  return code;
}
String testsJson() {
  String j = "[";
  for (int i = 0; i < nT; i++) { if (i) j += ","; j += "{\"n\":\"" + String(T[i].n) + "\",\"ok\":" + String(T[i].ok) + ",\"v\":\"" + String(T[i].v) + "\"}"; }
  return j + "]";
}

// ==================== 1) approval maango ====================
void enroll() {
  diTest(); liveTests();
  String body = "{\"mac\":\"" + ethMac + "\",\"bmac\":\"" + baseMac + "\",\"nonce\":\"" + nonce + "\",\"fw\":\"" FW_VERSION "\",\"kind\":\"uni\",\"ip\":\"" +
                ETH.localIP().toString() + "\",\"di\":" + String(diBits()) + ",\"up\":" + String(millis() / 1000) + ",\"usblock\":" + String(usbLockState()) + ",\"tests\":" + testsJson();
  if (fErr.length()) body += ",\"ferr\":\"" + jEsc(fErr) + "\"";
  body += "}";
  String resp; int code = httpPost(portal + "/api/dev/enroll", body, resp, false);
  if (code != 200) {
    tSet("portal", 0, "HTTP %d", code);
    lastMsg = code < 0 ? "portal not reachable (" + portal + ")" : "portal HTTP " + String(code) + " " + jGet(resp, "err");
    Serial.printf("[PORTAL] %s\n", lastMsg.c_str());
    return;
  }
  tSet("portal", 1, "connected");
  rtcTest((time_t)strtoul(jGet(resp, "t").c_str(), nullptr, 10));
  String st = jGet(resp, "st"); lastMsg = jGet(resp, "msg");
  uint8_t old = enrollSt;
  if (st == "approved") {
    String ser = jGet(resp, "serial"), key = jGet(resp, "key");
    bool keyOk = key.length() == 32; for (size_t i = 0; keyOk && i < key.length(); i++) keyOk = isxdigit((unsigned char)key[i]) && !isupper((unsigned char)key[i]);
    if (ser.length() >= 6 && ser.length() <= 20 && keyOk) {
      // UNIVERSAL ke apne NVS naam: universal aate hi isi serial + key se portal se juda rahega
      pcfg.putBool("cldon", true); pcfg.putString("cldurl", portal); pcfg.putString("cldser", ser); pcfg.putString("cldkey", key);
      pfac.putBool("done", true); pfac.putString("ser", ser);
      serialNo = ser; boardKey = key; approved = true; enrollSt = 3; kick = true;
      Serial.printf("\n[APPROVED] serial %s received - portal will now OTA the universal firmware\n\n", ser.c_str());
      setLed(0, 60, 0); beep(120); delay(180); beep(120);
      // F1.3: super admin ne "🔒 Lock USB" tick kiya -> abhi (universal OTA se pehle) eFuse — sirf saare hardware test OK hon tab
      if (jGet(resp, "lock") == "1") { pfac.putBool("lockw", true); delay(300); lockTry(); }
      else Serial.println(F("[USB LOCK] not requested by the portal - USB stays open"));
      return;
    }
    lastMsg = "incomplete approve reply"; enrollSt = 1;
  } else if (st == "rejected") enrollSt = 2;
  else enrollSt = 1;
  if (enrollSt != old || (millis() / 1000) % 60 < 10) Serial.printf("[PORTAL] %s  %s\n", enrollSt == 2 ? "REJECTED" : "awaiting approval", lastMsg.c_str());
  if (enrollSt == 2 && old != 2) beep(600);
  int si = resp.indexOf("\"st\"");                    // "fota" jawab me "st" / "msg" se pehle aata hai
  factoryUpdate(jObj(si > 0 ? resp.substring(0, si) : resp, "fota"));
}
// F1.1: portal par naya signed FACTORY firmware -> approval se pehle khud update (wahi otaRun: SHA-256 + hamari key ka signature)
void factoryUpdate(const String &fo) {
  if (!fo.length() || (fRetryAt && (long)(millis() - fRetryAt) < 0)) return;
  String ver = jGet(fo, "ver"); int ma = 0, mi = 0;
  if (sscanf(ver.c_str(), "F%d.%d", &ma, &mi) != 2 || ma * 1000 + mi <= FW_MAJOR * 1000 + FW_MINOR || ver == fFailVer) return;   // purana / wahi / pehle fail = nahi
  otaJobUrl = jGet(fo, "url"); otaJobSha = jGet(fo, "sha"); otaJobSig = jGet(fo, "sig"); otaJobVer = ver;
  otaJobSize = strtoul(jGet(fo, "size").c_str(), nullptr, 10); otaPct = 0;
  if (!otaJobUrl.startsWith("/api/dev/ffw")) { fFailVer = ver; fErr = ver + ": bad url"; return; }
  Serial.printf("[FACTORY] new factory firmware %s on portal - self-update (%lu bytes)\n", ver.c_str(), (unsigned long)otaJobSize);
  setLed(0, 40, 50);
  String why; int r = otaRun(why);
  if (r == 0) {
    Serial.printf("[FACTORY] OK (SHA-256 + signature) - %s -> %s, restart\n", FW_VERSION, ver.c_str());
    beep(80); delay(300); ESP.restart();
  } else if (r == 1) { fRetryAt = millis() + 60000UL; Serial.printf("[FACTORY] retry in 1 min: %s\n", why.c_str()); }
  else { fFailVer = ver; fErr = ver + ": " + why; Serial.printf("[FACTORY] update FAIL: %s (reported to portal, no retry until restart)\n", why.c_str()); }
  otaJobUrl = ""; otaJobVer = ""; otaPct = 0;
}

// ==================== 2) approve ke baad: hello + portal OTA ====================
bool fwSigOk(const uint8_t hash[32], const uint8_t sig[64]) {
  mbedtls_ecp_group grp; mbedtls_ecp_point Q; mbedtls_mpi r, s;
  mbedtls_ecp_group_init(&grp); mbedtls_ecp_point_init(&Q); mbedtls_mpi_init(&r); mbedtls_mpi_init(&s);
  bool ok = mbedtls_ecp_group_load(&grp, MBEDTLS_ECP_DP_SECP256R1) == 0 &&
            mbedtls_ecp_point_read_binary(&grp, &Q, FW_PUBKEY, sizeof(FW_PUBKEY)) == 0 && mbedtls_ecp_check_pubkey(&grp, &Q) == 0 &&
            mbedtls_mpi_read_binary(&r, sig, 32) == 0 && mbedtls_mpi_read_binary(&s, sig + 32, 32) == 0 &&
            mbedtls_ecdsa_verify(&grp, hash, 32, &Q, &r, &s) == 0;
  mbedtls_mpi_free(&r); mbedtls_mpi_free(&s); mbedtls_ecp_point_free(&Q); mbedtls_ecp_group_free(&grp);
  return ok;
}
// 0 = laga (restart), 1 = baad me (net), 2 = FAIL (ye job chhodo)
int otaRun(String &why) {
  uint8_t wantSha[32], sig[64];
  if (!hexBytes(otaJobSha, wantSha, 32) || !hexBytes(otaJobSig, sig, 64)) { why = "bad SHA / signature from portal"; return 2; }
  if (otaJobSize < 65536 || otaJobSize > 0x300000) { why = "bad file size"; return 2; }
  if (!otaJobUrl.startsWith("/api/dev/fw?") && !otaJobUrl.startsWith("/api/dev/ffw?")) { why = "firmware only from own portal"; return 2; }
  String url = portal + otaJobUrl;
  NetworkClientSecure tls; NetworkClient plain;
  HTTPClient h; h.setTimeout(15000); h.setConnectTimeout(8000); h.setReuse(false);
  bool https = url.startsWith("https://");
  if (https) { tls.setCACertBundle(x509_crt_bundle_start, x509_crt_bundle_end - x509_crt_bundle_start); tls.setHandshakeTimeout(15); }
  if (https ? !h.begin(tls, url) : !h.begin(plain, url)) { why = "bad URL"; return 1; }
  h.addHeader("X-Serial", serialNo); h.addHeader("X-Key", boardKey);
  int code = h.GET();
  if (code != 200) { why = "download HTTP " + String(code); h.end(); return (code == 404 || code == 410) ? 2 : 1; }
  if (h.getSize() != (int)otaJobSize) { why = "size mismatch (" + String(h.getSize()) + ")"; h.end(); return 2; }
  if (Update.isRunning()) Update.abort();
  if (!Update.begin(otaJobSize, U_FLASH)) { why = String("Update.begin: ") + Update.errorString(); h.end(); return 2; }
  mbedtls_sha256_context sc; mbedtls_sha256_init(&sc); mbedtls_sha256_starts(&sc, 0);
  NetworkClient *st = h.getStreamPtr();
  uint8_t *buf = (uint8_t *)malloc(4096);
  size_t got = 0; unsigned long t0 = millis(), lastRx = millis(); int res = buf ? -1 : 1;
  if (!buf) why = "out of RAM";
  while (res < 0 && got < otaJobSize) {
    if (millis() - t0 > 300000UL) { why = "download not done in 5 min"; res = 1; break; }
    size_t av = st ? st->available() : 0;
    if (!av) {
      if (!st || !h.connected()) { why = "connection lost"; res = 1; break; }
      if (millis() - lastRx > 20000UL) { why = "no data for 20 s"; res = 1; break; }
      delay(5); continue;
    }
    size_t want = otaJobSize - got; if (want > 4096) want = 4096; if (want > av) want = av;
    size_t n = st->readBytes(buf, want);
    if (!n) continue;
    if (got == 0 && buf[0] != 0xE9) { why = "not an ESP32 app .bin"; res = 2; break; }
    mbedtls_sha256_update(&sc, buf, n);
    if (Update.write(buf, n) != n) { why = String("flash write failed: ") + Update.errorString(); res = 2; break; }
    got += n; lastRx = millis();
    uint8_t p = (uint8_t)(got * 100ULL / otaJobSize);
    if (p / 10 != otaPct / 10) Serial.printf("[OTA] %u%%\n", p);
    otaPct = p; setLed(0, (got / 8192) % 2 ? 40 : 10, 50);
  }
  if (buf) free(buf);
  h.end();
  uint8_t sha[32]; mbedtls_sha256_finish(&sc, sha); mbedtls_sha256_free(&sc);
  if (res < 0) {
    if (memcmp(sha, wantSha, 32)) { why = "SHA-256 mismatch (file corrupt / modified)"; res = 2; }
    else if (!fwSigOk(sha, sig)) { why = "SIGNATURE INVALID - not signed with our key"; res = 2; }
    else if (!Update.end(false)) { why = String("Update.end: ") + Update.errorString(); res = 2; }
    else res = 0;
  }
  if (res != 0 && Update.isRunning()) Update.abort();
  return res;
}
void hello() {
  diTest(); liveTests();
  time_t tn = time(nullptr); char ts[24] = "";
  if (tn > 1700000000) { tn += 19800; struct tm g; gmtime_r(&tn, &g); strftime(ts, sizeof(ts), "%d/%m/%y %H:%M:%S", &g); }
  uint8_t f = testFails();
  String body = "{\"fw\":\"" FW_VERSION "\",\"ip\":\"" + ETH.localIP().toString() + "\",\"mac\":\"" + ethMac + "\"";
  body += ",\"data\":{\"state\":\"FACTORY\",\"count\":0,\"today\":0,\"up\":" + String(millis() / 60000UL) + ",\"time\":\"" + String(ts) + "\",\"fw\":\"" FW_VERSION "\",\"test\":\"" +
          (f ? String(f) + " FAIL" : String("all OK")) + "\",\"di\":" + String(diBits()) + ",\"usblock\":" + String(usbLockState()) +
          (lockErr.length() ? ",\"lockerr\":\"" + jEsc(lockErr) + "\"" : String("")) + "}";
  body += ",\"applied\":[],\"safe\":1";
  if (otaJob) body += ",\"ota\":{\"id\":" + String(otaJob) + ",\"st\":\"" + otaSt + "\",\"pct\":" + String(otaPct) + ",\"err\":\"" + jEsc(otaErr) + "\"}";
  else if (otaBootJob) body += ",\"ota\":{\"id\":" + String(otaBootJob) + ",\"st\":\"boot\",\"pct\":100,\"err\":\"\"}";   // universal nahi chala -> wapas factory (rollback)
  body += "}";
  String resp; int code = httpPost(portal + "/api/dev/hello", body, resp, true);
  if (otaRestartAt) { Serial.println(F("[OTA] reported 'ok' to portal - restart")); delay(400); ESP.restart(); }   // jawab jo bhi
  static uint8_t bad401 = 0;
  if (code != 200) {
    lastMsg = code == 401 ? "board key rejected - approve again on portal" : "hello HTTP " + String(code);
    Serial.printf("[PORTAL] %s\n", lastMsg.c_str());
    if (code == 401 && !otaJob && ++bad401 >= 3) {     // portal ab is key ko nahi maanta -> wapas approval maango (wahi nonce)
      bad401 = 0; approved = false; enrollSt = 0; kick = true;
      pfac.remove("done"); pcfg.remove("cldkey"); pcfg.putBool("cldon", false); boardKey = "";
      Serial.println(F("[PORTAL] key rejected 3 times - asking portal for approval again"));
    }
    return;
  }
  bad401 = 0;
  if (otaBootJob) { otaBootJob = 0; pcnt.remove("otajob"); }
  rtcTest((time_t)strtoul(jGet(resp, "t").c_str(), nullptr, 10));
  if (otaJob && otaSt == "fail") { otaFailId = otaJob; otaJob = 0; otaSt = ""; otaErr = ""; }   // fail bata diya, job chhodo
  int ci = resp.indexOf("\"changes\"");
  String oj = jObj(ci > 0 ? resp.substring(0, ci) : resp, "ota");
  if (oj.length()) {
    uint32_t id = strtoul(jGet(oj, "id").c_str(), nullptr, 10);
    if (id && id != otaJob && id != otaFailId) {
      otaJob = id; otaJobUrl = jGet(oj, "url"); otaJobSha = jGet(oj, "sha"); otaJobSig = jGet(oj, "sig"); otaJobVer = jGet(oj, "ver");
      otaJobSize = strtoul(jGet(oj, "size").c_str(), nullptr, 10); otaPct = 0; otaSt = "dl"; otaErr = ""; otaDlOk = false;
      Serial.printf("[OTA] portal job %lu: %s (%lu byte)\n", (unsigned long)id, otaJobVer.c_str(), (unsigned long)otaJobSize);
      kick = true;                                    // pehle portal ko "dl" batao, phir download
      return;
    }
    if (id == otaJob && otaSt == "dl") otaDlOk = true;  // portal ne "dl" dekh liya -> ab download
  } else if (otaJob && otaSt == "dl") { Serial.println(F("[OTA] cancelled by portal")); otaJob = 0; otaSt = ""; }
  lastMsg = otaJob ? "OTA " + otaJobVer + " " + otaSt : "approved - waiting for universal firmware from portal";
}
// loop: portal ko "dl" bata diya -> download + SHA + signature -> "ok" -> restart (universal)
void otaStep() {
  if (!otaJob || otaSt != "dl" || !otaDlOk) return;
  otaDlOk = false;
  Serial.printf("[OTA] job %lu download start (%s)\n", (unsigned long)otaJob, otaJobVer.c_str());
  String w; int r = otaRun(w);
  if (r == 0) {
    otaSt = "ok"; otaErr = ""; otaPct = 100;
    pcnt.putUInt("otajob", otaJob);                   // universal pehli boot par portal ko "boot" batayega
    Serial.printf("[OTA] OK (SHA-256 + signature) - %s, reporting to portal then restart\n", otaJobVer.c_str());
    otaRestartAt = millis() | 1UL;
  } else if (r == 1) { otaErr = w; Serial.printf("[OTA] retry later: %s\n", w.c_str()); }   // "dl" hi rehta: agli hello ke baad phir
  else { otaSt = "fail"; otaErr = w; Serial.printf("[OTA] FAIL: %s\n", w.c_str()); }
  kick = true;
}

void status() {
  Serial.printf("\n=== RECTROFIT FACTORY %s ===\nLAN %s  IP %s  MAC %s  (base %s)\nportal %s\n", FW_VERSION, ethUp ? "OK" : "DOWN", ETH.localIP().toString().c_str(),
                ethMac.c_str(), baseMac.c_str(), portal.c_str());
  Serial.printf("state: %s%s  serial %s\n", approved ? "APPROVED" : enrollSt == 2 ? "REJECTED" : enrollSt == 1 ? "awaiting approval" : "waiting for portal",
                otaJob ? (" · OTA " + otaJobVer + " " + otaSt).c_str() : "", serialNo.length() ? serialNo.c_str() : "-");
  for (int i = 0; i < nT; i++) Serial.printf("  %-6s %s  %s\n", T[i].n, T[i].ok == 1 ? "OK  " : T[i].ok == 0 ? "FAIL" : T[i].ok == 2 ? "WARN" : "INFO", T[i].v);
  if (hwFails()) Serial.printf("  !!! HARDWARE FAULT: %s  (buzzer %s)\n", hwFailList().c_str(), buzzMute ? "MUTED" : "ON - send MUTE to silence");
  if (fErr.length()) Serial.printf("  factory update FAIL: %s\n", fErr.c_str());
  int ul = usbLockState();
  Serial.printf("  USB lock: %s%s%s\n", ul == 1 ? "LOCKED (eFuse)" : ul == 2 ? "PARTIAL" : pfac.getBool("lockw", false) ? "requested - burning" : "open",
                lockErr.length() ? " - " : "", lockErr.c_str());
  Serial.printf("  msg: %s\n\n", lastMsg.c_str());
}
void serialCmd() {
  static String in;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { if (in.length() < 160) in += c; continue; }
    in.trim(); String u = in; u.toUpperCase();
    if (u == "STATUS" || u == "PING") status();
    else if (u.startsWith("URL ")) {
      String v = in.substring(4); v.trim(); while (v.endsWith("/")) v.remove(v.length() - 1);
      if (v.startsWith("http://") || v.startsWith("https://")) { portal = v; pcfg.putString("cldurl", v); Serial.printf("portal = %s (saved)\n", v.c_str()); kick = true; }
      else Serial.println(F("type URL http://... or https://..."));
    } else if (u == "FRESH") {
      pfac.remove("done"); pfac.remove("ser"); pcfg.remove("cldser"); pcfg.remove("cldkey"); pcfg.remove("cldon");
      Serial.println(F("serial / key cleared - restart, approve again on portal")); delay(300); ESP.restart();
    } else if (u == "REBOOT") { Serial.println(F("restart...")); delay(200); ESP.restart(); }
    else if (u == "CHUP" || u == "MUTE") { buzzMute = true; noTone(BUZZER_PIN); Serial.println(F("buzzer muted (until restart) - fault still shown on LED / portal")); }
    else if (u.length()) Serial.println(F("STATUS | URL http://<portal> | FRESH | MUTE | REBOOT"));
    in = "";
  }
}

void setup() {
  Serial.begin(115200);
  unsigned long w = millis(); while (!Serial && millis() - w < 2500) delay(10);
  delay(200);
  Serial.printf("\n=== RECTROFIT FACTORY %s - new board: self-test + portal approval ===\n", FW_VERSION);
  Serial.printf("[FW] %s key %s\n", FW_TAG, FW_PUBKEY_ID);
  for (int i = 0; i < 8; i++) pinMode(DI_PINS[i], INPUT_PULLUP);
  pinMode(BUZZER_PIN, OUTPUT); digitalWrite(BUZZER_PIN, LOW);
  setLed(0, 0, 40);
  WiFi.mode(WIFI_OFF);                               // factory me koi hotspot / WiFi nahi
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN); Wire.setClock(100000);

  pfac.begin("rffac", false); pcfg.begin("ucfg", false); pcnt.begin("counter", false);
  nonce = pfac.getString("nonce", "");
  if (nonce.length() != 64) { uint8_t r[32]; esp_fill_random(r, sizeof(r)); nonce = hexStr(r, sizeof(r)); pfac.putString("nonce", nonce); }
  portal = pcfg.isKey("cldurl") ? pcfg.getString("cldurl", PORTAL_DEFAULT) : String(PORTAL_DEFAULT);
  if (portal.length() < 10) portal = PORTAL_DEFAULT;
  if (pfac.getBool("done", false) && pcfg.isKey("cldser") && pcfg.isKey("cldkey")) {
    serialNo = pcfg.getString("cldser", ""); boardKey = pcfg.getString("cldkey", "");
    approved = serialNo.length() && boardKey.length() == 32; if (approved) enrollSt = 3;
  }
  otaBootJob = pcnt.getUInt("otajob", 0);            // OTA hua tha par universal nahi chala -> wapas yahan (portal ko batao)

  uint8_t bm[6]; esp_efuse_mac_get_default(bm); baseMac = macStr(bm);
  selfTest();

  WiFi.onEvent(onNet);
  SPI.begin(ETH_SCLK_PIN, ETH_MISO_PIN, ETH_MOSI_PIN, -1);
  if (!ETH.begin(ETH_PHY_W5500, 1, ETH_CS_PIN, ETH_INT_PIN, ETH_RST_PIN, SPI)) { tSet("eth", 0, "W5500 init failed"); ethChipFail = true; }
  ethMac = ETH.macAddress(); ethMac.toUpperCase();
  if (approved && pfac.getBool("lockw", false)) lockTry();   // F1.3: approve par lock maanga tha, beech me restart hua -> ab poora karo
  if (hwFails() && !approved) {                      // F1.1: board kharab = turant pata chale (3 lambi beep + laal LED)
    Serial.printf("\n!!! HARDWARE FAULT: %s - buzzer every 30 s (USB serial MUTE = off)\n", hwFailList().c_str());
    setLed(70, 0, 0); faultBeep(3, 400);
  }
  for (int i = 0; i < 30 && !ethUp; i++) delay(500);
  Serial.printf("MAC %s (base %s)  portal %s  %s\n", ethMac.c_str(), baseMac.c_str(), portal.c_str(), approved ? ("serial " + serialNo).c_str() : "will ask for approval");
  status();
}

void loop() {
  serialCmd();
  unsigned long now = millis();
  static bool wasUp = false;
  if (ethUp != wasUp) { wasUp = ethUp; tSet("eth", ethUp ? 1 : 0, ethUp ? "IP %s" : "LAN down (cable / switch)", ETH.localIP().toString().c_str()); }
  // LED
  static unsigned long ledT = 0;
  if (now - ledT > 500) {
    ledT = now; bool on = (now / 500) % 2;
    uint8_t hf = approved ? 0 : hwFails();
    if (hf) setLed(on ? 80 : 0, 0, 0);                // HARDWARE FAULT: laal jhapakti (LAN ho ya na ho)
    else if (!ethUp) setLed(0, 0, on ? 50 : 5);
    else if (otaJob) setLed(0, 40, 50);
    else if (approved) setLed(0, 60, 0);
    else if (enrollSt == 2) setLed(60, 0, 0);        // reject: laal (sthir)
    else if (tFail("portal")) setLed(on ? 55 : 6, 0, on ? 55 : 6);   // portal tak nahi pahuncha: jamuni
    else setLed(on ? 60 : 8, on ? 45 : 6, 0);
  }
  // F1.1: hardware fault = har 30 s 2 chhoti beep (approve hone tak; CHUP = band)
  static unsigned long fbT = 0;
  if (!approved && hwFails() && now - fbT > 30000UL) { fbT = now; faultBeep(2, 150); }
  if (otaRestartAt && now - otaRestartAt > 15000UL) { Serial.println(F("[OTA] restart")); delay(200); ESP.restart(); }   // portal tak nahi pahuncha to bhi
  if (!ethUp) { delay(20); return; }
  if (!approved) {
    if (kick || now - lastEnroll >= (enrollSt == 2 ? 30000UL : ENROLL_MS)) { kick = false; lastEnroll = now; enroll(); }
  } else {
    if (kick || now - lastHello >= (otaJob ? 3000UL : HELLO_MS)) { kick = false; lastHello = now; hello(); }
    otaStep();
  }
  delay(20);
}
