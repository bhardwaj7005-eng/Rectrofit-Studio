/*
  RECTROFIT FACTORY  F1.9  —  naye board ka PEHLA firmware (Board 1: Waveshare ESP32-S3-POE-ETH-8DI-8DO)
  F1.9 (28-12-2026): portal = Render (https://rectrofit-cloud.onrender.com) — naya board power + internet milte hi
        khud company portal se judta hai (office PC ki zaroorat nahi). Purana LAN URL (192.168.1.33:8800) = apne aap Render.

  F1.8 (24-12-2026): LAN WATCHDOG (user: "network atakne par board khud theek ho")
    - Dikkat: W5500 kabhi atak jata hai — LAN link + IP theek, par board kuch receive nahi karta (portal "HTTP -1", PC se ping nahi).
      Pehle sirf restart se theek hota tha (RF26-000007 par F1.7 flash ke ~20 s baad, RF26-000006 par U3.1 LAN OTA ke beech).
    - Ab: 60 s tak LAN se koi jawab nahi -> board khud gateway ko ping + TCP, portal host ko TCP se poochhta hai.
      Jawab aaya = LAN theek (bas portal band) -> kuch nahi. Sab chup = Ethernet chip dobara chalu (ETH.end + begin, W5500 reset).
      60 s me phir chup = ek baar aur. Phir bhi = board restart. Is boot me kabhi jawab aaya hi nahi = watchdog chup (bina wajah reset nahi).
    - Self-test "eth" row: "LAN froze - Ethernet restarted (n)" / "IP ... - froze nx, Ethernet restarted" (portal par dikhta hai).
    - USB: NETPROBE (abhi jaancho) · NETRESET (Ethernet abhi dobara chalu) · NETSIM (jaanch: LAN ko chup maano -> poora watchdog, restart tak).

  F1.7 (24-12-2026): BOOT BLINK = AUTOMATIC I/O TEST (user: "code upload karte hi saare I/O LED 2 s blink")
    - Har boot par (sirf approval se PEHLE): DO1 -> DO8 ek-ek karke, har ek 0.25 s ON (kul ~2 s) -> DO ki LED chalti hui dikhti hai.
      Jig laga ho (DO1->DI1 ... DO8->DI8) to DI ki LED bhi saath jalti hai aur board har DI padhta hai = poora I/O test,
      nateeja (PASS / FAIL) portal ko agle enroll me ("boot":1 -> portal par "automatic at boot"). "Run I/O test" dabane ki zaroorat nahi.
    - Jig nahi (koi DI nahi aaya) = sirf LED blink: portal ko kuch nahi bhejte (pehle wala PASS mitta nahi), koi beep nahi.
    - Boot par koi DI pehle se ON (sensor laga = shayad machine par) = blink NAHI (koi DO ON nahi).
    - Approve ke baad kabhi nahi. Universal firmware kabhi blink nahi karta (machine par DO = valve / motor / START).
    - PASS = 2 chhoti beep + hara · FAIL = hardware fault (laal + buzzer, jaise F1.5).

  F1.6 (23-12-2026): naye board par DO chip (TCA9554) pehle wale firmware (Waveshare demo) ne OUTPUT par chhoda hota hai —
    USB flash sirf ESP ko reset karta hai, chip ko nahi (board ki power bani rehti hai). F1.5 isse "not all inputs" bol kar
    I/O test rok deta tha aur galat HARDWARE FAULT (buzzer) deta tha. Ab boot par: chip pins output mile = sab INPUT + output 0xFF
    (= saare DO OFF — universal bhi boot par yahi karta hai), "tca" test me likha jata hai. I/O test me bhi pehle yahi.
    Sirf I2C galti = asli fault.

  F1.5 (23-12-2026): I/O TEST (JIG) — 8 DO + 8 DI sach me chal rahe hain ya nahi
    - Jig (ek baar banao): DO1->DI1 ... DO8->DI8, DI COM -> 24 V +, DO ki ground -> 24 V -.
    - Sirf portal par super admin "▶ Run I/O test" (ya USB serial "IOTEST") — sirf approval se PEHLE (factory mode).
      (F1.5/F1.6: apne aap kabhi nahi · F1.7: boot blink bhi = apne aap, har boot par, upar dekho)
      Portal ki request 5 min me puraani = board nahi chalata.
    - Ek waqt me sirf EK DO, 0.15 s: TCA9554 config me sirf usi pin ko output, baaki sab input (= OFF), phir wapas sab input.
      Pehle LOW (universal: 8DO = LOW ON); us pin par DI na aaye aur polarity abhi pata na ho to HIGH bhi (polarity pakadne ko).
      2 round. Har DO par: sirf usi ka DI aaya = OK · koi DI nahi = "no DI" · saath me doosra DI bhi = short · doosra DI = galat taar ·
      DO band karne par bhi DI ON = "DI stays ON". Test se pehle koi DI ON = test nahi (sensor / galat jig).
    - Nateeja portal ko (agle enroll me) — portal par 8 khaane ka report. FAIL = hardware fault (buzzer + laal LED, USB lock mana).
      Portal: Approve / label sirf I/O PASS ke baad (warna super admin "Approve anyway" + wajah, us board par USB lock nahi).

  F1.4 (23-12-2026): HAR BOARD KA APNA PASSWORD
    - Portal (0.9) approve jawab me "bpw" (10 akshar, A-Z a-z 2-9) bhejta hai -> board ise universal ki setting me (NVS "ucfg" / "bpw")
      likhta hai. Universal pehli boot se hi isi password se LAN OTA + Studio badlav + USB "AUTH" maangta hai (sab boards ka ek
      default password nahi). Portal 🏷 Label -> "board label + password label" isey 2-across roll ke daayein label par chhaapta hai.
    - Password serial / STATUS par kabhi nahi chhapta (sirf "own" / "factory default"). FRESH = password bhi bhool jao.
    - Purana portal (bpw nahi bheja) = board factory default password rakhta hai (pehle jaisa).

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

  DO sirf I/O test me (upar dekho: ek ek, sirf approval se pehle): boot blink (F1.7, 0.25 s) + portal / USB hukm (0.15 s). Koi WiFi / hotspot nahi.
  LED:  neela = LAN ka intezaar · peela = approval baaki · hara = approve · aasmani = OTA download · gehra neela = I/O test / boot blink chal raha
        laal jhapakti = HARDWARE FAULT (buzzer bhi) · laal = reject · jamuni = portal tak nahi pahuncha
  USB serial (115200):  STATUS  |  URL http://<portal>:<port>  |  FRESH (approval again: forget serial/key)  |  MUTE or CHUP (buzzer off)  |  REBOOT
                        IOTEST (I/O jig test, sirf approval se pehle)  |  NETPROBE | NETRESET | NETSIM (F1.8 LAN watchdog jaanch)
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
#include "esp_timer.h"
#include "ping/ping_sock.h"       // F1.8: LAN watchdog (gateway ping)
#include <lwip/sockets.h>         // F1.8: TCP jawab jaanch
#include <fcntl.h>
#include <errno.h>
#include "mbedtls/sha256.h"
#include "mbedtls/ecdsa.h"
#include "mbedtls/ecp.h"
#include "fw_pubkey.h"        // wahi public key jo universal me (cloud OTA sirf hamari key se sign hua .bin)

#define FW_VERSION "F1.9"
#define FW_MAJOR 1
#define FW_MINOR 9
__attribute__((used)) const char FW_TAG[] = "RFFW:" FW_VERSION ":RFFW";
#define PORTAL_DEFAULT "https://rectrofit-cloud.onrender.com"   // F1.9: company portal (Render, internet) — badalna ho: USB serial "URL https://..." (yaad rehta hai)
#define PORTAL_LEGACY  "http://192.168.1.33:8800"                // F1.9: purana office LAN portal -> apne aap Render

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
uint32_t ioReqDone = 0;                             // F1.5: portal ki aakhri I/O test request (is boot me chal chuki)
String ioJson, ioCh;                                // F1.5: aakhri I/O test ka nateeja (portal ko har enroll me) · 8 khaane (STATUS)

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
// DO chip test: POLARITY register (0x02, sirf input padhne ka ulta-seedha) likh / padh, sirf jab config = 0xFF (saare pin INPUT =
// koi DO / relay ON nahi). Baad me purani value wapas.
// F1.6: config 0xFF na mile (pehle wale firmware ne pins OUTPUT chhode) = sab INPUT + output 0xFF = saare DO OFF (kabhi ON nahi).
static bool ioSafe();
void tcaTest() {
  if (!i2cAck(TCA9554_ADDR)) { tSet("tca", 0, "DO chip (0x20) NOT found"); return; }
  uint8_t cf = 0, p0 = 0, a = 0, b = 0, o = 0;
  if (!tcaRd(0x03, cf) || !tcaRd(0x02, p0)) { tSet("tca", 0, "found, register read FAIL"); return; }
  bool was = cf != 0xFF;
  if (was) {
    tcaRd(0x01, o);
    Serial.printf("[TCA] pins were outputs (config 0x%02X, output 0x%02X) - left by earlier firmware -> all inputs = all DO OFF\n", cf, o);
    if (!ioSafe()) { tSet("tca", 0, "pins were outputs, set OFF FAIL (I2C)"); return; }
  }
  bool ok = tcaWr(0x02, 0x5A) && tcaRd(0x02, a) && a == 0x5A && tcaWr(0x02, 0xA5) && tcaRd(0x02, b) && b == 0xA5;
  tcaWr(0x02, p0);
  if (!ok) tSet("tca", 0, "register R/W FAIL (%02X/%02X)", a, b);
  else if (was) tSet("tca", 1, "R/W OK - was output %02X/%02X, now all OFF", cf, o);
  else tSet("tca", 1, "found, registers R/W OK (DO all OFF)");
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
  tSet("io", 3, "not run - Run I/O test on the portal (jig)");   // F1.5: sirf hukm par (portal / USB IOTEST)
  usbTest();
  tSet("aota", 1, "none - only signed portal OTA");    // ArduinoOTA / web /update is firmware me nahi (universal U3.0+ me bhi nahi)
}
void diTest() {
  uint8_t d = diBits();
  if (!d) { tSet("di", 1, "8 DI OFF (nothing connected)"); return; }
  char b[40] = ""; for (int i = 0; i < 8; i++) if (d & (1 << i)) { char x[6]; snprintf(x, sizeof(x), "%sDI%d", b[0] ? "," : "", i + 1); strlcat(b, x, sizeof(b)); }
  tSet("di", 2, "%s ON", b);
}

// ==================== F1.5: I/O test (jig) — DO1->DI1 ... DO8->DI8 ====================
// Hamesha: pehle config = 0xFF (sab pin INPUT = DO OFF), tab output register badlo, tab sirf EK pin ko output.
// Koi I2C galti = turant sab INPUT. Khatam par: config 0xFF + output 0xFF (chip ka power-on haal — universal apna init khud karta hai).
static bool tcaCfg(uint8_t v) { for (int k = 0; k < 3; k++) { uint8_t r = 0; if (tcaWr(0x03, v) && tcaRd(0x03, r) && r == v) return true; delay(2); } return false; }
static bool ioSafe() { bool ok = false; for (int k = 0; k < 5 && !(ok = tcaCfg(0xFF)); k++) delay(5); tcaWr(0x01, 0xFF); return ok; }
// DI ka sthir haal: lagaatar 4 padhai (5 ms) ek jaisi + kam se kam minMs; maxMs tak sthir nahi = -1 (jhilmil)
static int diStable(unsigned minMs, unsigned maxMs) {
  unsigned long t0 = millis(); uint8_t last = diBits(), same = 0;
  for (;;) {
    delay(5); uint8_t d = diBits();
    if (d == last) { if (same < 250) same++; } else { same = 0; last = d; }
    unsigned long el = millis() - t0;
    if (el >= minMs && same >= 3) return last;
    if (el >= maxMs) return -1;
  }
}
// ek DO (i), ek level: ON ke dauran DI bits (-1 jhilmil, -2 I2C galti) · offBits = band karne ke baad DI (0 = sahi)
// onMin = kam se kam itni der ON (portal / USB test 150 ms; F1.7 boot blink 250 ms = LED saaf dikhe)
static int ioPulse(uint8_t i, bool high, int &offBits, unsigned onMin) {
  offBits = 0;
  if (!tcaCfg(0xFF) || !tcaWr(0x01, high ? 0xFF : 0x00) || !tcaCfg((uint8_t)~(1u << i))) { ioSafe(); return -2; }
  int on = diStable(onMin, onMin + 250);
  bool ok = tcaCfg(0xFF); tcaWr(0x01, 0xFF);
  if (!ok) { ioSafe(); return -2; }
  offBits = diStable(20, 300);
  return on;
}
static String diList(uint8_t m) { String s; for (int i = 0; i < 8; i++) if (m & (1 << i)) { if (s.length()) s += "+"; s += "DI" + String(i + 1); } return s; }
// req = portal request id (0 = USB IOTEST / boot). Nateeja: T "io" + ioJson (portal) + ioCh (STATUS)
// boot = F1.7 boot blink: 1 round, 0.25 s har DO; jig nahi / DI pehle se ON = portal ko kuch nahi, koi beep nahi
void ioRun(uint32_t req, bool boot) {
  char ch[9] = "--------"; uint8_t x[8] = {0}; char pol = 0; bool mixed = false;
  String st = "fail", v; unsigned long t0 = millis();
  uint8_t cf = 0xFF;
  const unsigned onMs = boot ? 250 : 150, onMs2 = boot ? 100 : 150; const int rounds = boot ? 1 : 2;
  if (approved) { st = "err"; v = "only before approval (factory mode)"; }
  else if (!i2cAck(TCA9554_ADDR) || !tcaRd(0x03, cf)) { st = "err"; v = "DO chip (0x20) not answering"; }
  else if (cf != 0xFF && !ioSafe()) { st = "err"; v = "DO chip write FAIL (I2C) - could not set OFF"; }   // F1.6: pehle sab OFF, phir test
  else {
    int d0 = diStable(30, 300);
    if (d0 != 0) { st = "dion"; v = d0 < 0 ? "DI flicker before test" : diList(d0) + " ON before test"; }
  }
  if (boot && st != "fail") {                          // F1.7: DI pehle se ON (sensor = shayad machine par) / chip galti = blink nahi
    Serial.printf("[IO] boot blink skipped: %s\n", v.c_str());
    tSet("io", 3, "boot blink skipped: %s", v.substring(0, 22).c_str());     // v[44] me fit
    return;
  }
  if (st == "fail") {
    if (boot) Serial.println(F("\n[IO] boot blink: DO1..DO8 one by one (0.25 s each) - with the jig (DO1->DI1 ... DO8->DI8) this is the I/O test"));
    else Serial.println(F("\n[IO] I/O test: DO1..DO8 one by one (0.15 s each, 2 rounds) - jig DO1->DI1 ... DO8->DI8"));
    setLed(0, 0, 70);
    bool err = false;
    for (int r = 0; r < rounds && !err; r++) {
      for (uint8_t i = 0; i < 8 && !err; i++) {
        uint8_t bit = 1 << i; int off = 0;
        bool hi = pol == 'H';
        int on = ioPulse(i, hi, off, onMs); char used = hi ? 'H' : 'L';
        if (on >= 0 && !(on & bit) && !pol) {          // polarity abhi pata nahi: doosra level bhi (sirf isi ek pin par)
          int off2 = 0, on2 = ioPulse(i, !hi, off2, onMs2);
          if (on2 >= 0 && (on2 & bit)) { on = on2; off = off2; used = hi ? 'L' : 'H'; }
          else if (on2 == -2) on = -2;
        }
        char c; uint8_t ex = 0;
        if (on == -2) { c = 'E'; err = true; }
        else if (on == -1) c = 'U';
        else if (off != 0) { c = 'K'; ex = off > 0 ? off : 0; }
        else if (on == bit) c = 'P';
        else if (on & bit) { c = 'S'; ex = on & ~bit; }
        else if (on) { c = 'W'; ex = on; }
        else c = 'N';
        if (c == 'P' || c == 'S') { if (!pol) pol = used; else if (pol != used) mixed = true; }
        if (r == 0 || ch[i] == 'P') { ch[i] = c; x[i] = ex; }     // dusra round sirf bura kar sakta hai
      }
      if (r == 0 && !strcmp(ch, "NNNNNNNN")) break;     // koi DI nahi aaya = jig / 24 V nahi
    }
    if (!ioSafe()) err = true;
    if (err) { st = "err"; v = "DO chip write FAIL (I2C) - all DO set OFF"; }
    else if (!strcmp(ch, "NNNNNNNN")) { st = "nojig"; v = "no DI came ON for any DO - jig / 24 V?"; }
    else if (!strcmp(ch, "PPPPPPPP") && pol == 'L' && !mixed) { st = "pass"; v = "8/8 OK (DO1-8 -> DI1-8)"; }
    else {
      st = "fail";
      if (mixed) v = "DO polarity mixed ";
      else if (!strcmp(ch, "PPPPPPPP") && pol == 'H') v = "DO ON = HIGH (universal expects LOW) ";
      static const char *W[] = {"", "no DI", "short", "wrong DI", "DI stays ON", "flicker"};
      for (int i = 0; i < 8; i++) {
        int k = ch[i] == 'N' ? 1 : ch[i] == 'S' ? 2 : ch[i] == 'W' ? 3 : ch[i] == 'K' ? 4 : ch[i] == 'U' ? 5 : 0;
        if (!k) continue;
        if (v.length() && !v.endsWith(" ")) v += ", ";
        v += "CH" + String(i + 1) + " " + W[k];
      }
    }
  }
  if (v.length() > 43) v = v.substring(0, 40) + "...";
  unsigned long ms = millis() - t0;
  if (boot && st == "nojig") {                         // F1.7: jig nahi = sirf LED blink tha; portal ka pichhla nateeja (PASS) mat mitao
    tSet("io", 3, "no jig at boot - DO LEDs blinked");
    Serial.printf("[IO] boot blink done (%lu ms) - no jig: no DI came ON, nothing sent to the portal\n", ms);
    setLed(0, 0, 40);
    return;
  }
  tSet("io", st == "pass" ? 1 : (st == "fail" || st == "err") ? 0 : 2, "%s", v.c_str());
  ioCh = ch;
  uint32_t rid = esp_random() | 1;
  ioJson = "{\"rid\":" + String(rid) + ",\"req\":" + String(req) + ",\"st\":\"" + st + "\",\"ch\":\"" + String(ch) + "\",\"x\":[";
  for (int i = 0; i < 8; i++) { if (i) ioJson += ","; ioJson += String(x[i]); }
  ioJson += "],\"pol\":\"" + String(pol ? pol : '-') + "\",\"v\":\"" + jEsc(v) + "\",\"ms\":" + String(ms) + (boot ? ",\"boot\":1" : "") + "}";
  Serial.printf("[IO] %s - %s (%lu ms)\n", st.c_str(), v.c_str(), ms);
  for (int i = 0; i < 8; i++) Serial.printf("  DO%d -> DI%d : %s%s%s\n", i + 1, i + 1,
      ch[i] == 'P' ? "OK" : ch[i] == 'N' ? "no DI" : ch[i] == 'S' ? "short, also " : ch[i] == 'W' ? "wrong DI: " : ch[i] == 'K' ? "DI stays ON after OFF: " :
      ch[i] == 'U' ? "flicker" : ch[i] == 'E' ? "DO chip error" : "not tested", x[i] ? diList(x[i]).c_str() : "", "");
  if (st == "pass") { setLed(0, 60, 0); beep(80); delay(160); beep(80); }
  else if (boot) setLed(70, 0, 0);                     // boot FAIL: buzzer setup() ka HARDWARE FAULT wala deta hai (do baar nahi)
  else if (st == "fail" || st == "err") { setLed(70, 0, 0); faultBeep(3, 400); }
  else beep(600);
}

// ==================== network ====================
void onNet(arduino_event_id_t e) {
  if (e == ARDUINO_EVENT_ETH_GOT_IP) { ethUp = true; Serial.printf("[LAN] IP %s\n", ETH.localIP().toString().c_str()); kick = true; }
  else if (e == ARDUINO_EVENT_ETH_DISCONNECTED || e == ARDUINO_EVENT_ETH_STOP || e == ARDUINO_EVENT_ETH_LOST_IP) { if (ethUp) Serial.println(F("[LAN] down")); ethUp = false; }
}

// ==================== F1.8: LAN WATCHDOG ====================
// W5500 kabhi kabhi atak jata hai: link + IP theek dikhte hain par board kuch RECEIVE nahi karta (portal "HTTP -1", PC se ping /
// ARP bhi nahi) — pehle sirf restart se theek hota tha (RF26-000006 U3.1 LAN OTA ke beech, RF26-000007 F1.7 flash ke ~20 s baad).
// Ab: LAN se 60 s koi jawab nahi (portal ka koi bhi HTTP jawab = zinda) -> gateway ko ping (3) + TCP port 80 + portal ko TCP.
//   Koi bhi jawab (SYN-ACK ya RST) = LAN zinda, bas portal band -> kuch nahi.
//   Sab chup = Ethernet chip dobara chalu (ETH.end + ETH.begin = W5500 reset). 60 s me phir bhi chup = ek baar aur. Phir bhi = board restart.
// Is boot me LAN se kabhi jawab aaya hi nahi (khaali LAN / portal band + gateway ping nahi deta) = watchdog kuch nahi karta.
#define NET_QUIET_MS 60000UL
volatile uint32_t netRxAt = 0;              // aakhri baar LAN se jawab (millis)
volatile bool netEver = false;              // is boot me LAN se kabhi jawab aaya
uint8_t netStage = 0;                       // 0 = theek · 1, 2 = Ethernet itni baar dobara chalu kiya (ab jawab ka intezaar)
uint16_t netResets = 0;                     // is boot me kitni baar Ethernet dobara chalu kiya
unsigned long netResetAt = 0;
bool netSim = false;                        // USB "NETSIM": jaanch — LAN ko "chup" maano, watchdog poora chal kar dikhaye (restart tak)
void netAlive() { if (netSim) return; netRxAt = millis(); netEver = true; }
static volatile int pingRx = 0; static volatile bool pingEnd = false;
static void pingOkCb(esp_ping_handle_t, void *) { pingRx = pingRx + 1; }
static void pingEndCb(esp_ping_handle_t, void *) { pingEnd = true; }
bool pingIp(const IPAddress &ip, int n) {   // ICMP echo; true = kam se kam ek jawab
  if (!(uint32_t)ip) return false;
  esp_ping_config_t c = ESP_PING_DEFAULT_CONFIG();
  c.count = n; c.interval_ms = 300; c.timeout_ms = 1000; c.data_size = 32; c.task_stack_size = 3072;
  IP_ADDR4(&c.target_addr, ip[0], ip[1], ip[2], ip[3]);
  esp_ping_callbacks_t cb = {}; cb.on_ping_success = pingOkCb; cb.on_ping_end = pingEndCb;
  esp_ping_handle_t h = nullptr; pingRx = 0; pingEnd = false;
  if (esp_ping_new_session(&c, &cb, &h) != ESP_OK) return false;
  esp_ping_start(h);
  unsigned long t = millis(); while (!pingEnd && millis() - t < (unsigned long)n * 1400UL + 600UL) delay(50);
  esp_ping_stop(h); esp_ping_delete_session(h);
  return pingRx > 0;
}
bool tcpAnswer(const IPAddress &ip, uint16_t port, int ms) {   // SYN-ACK ya RST aaya = LAN receive zinda (port band ho tab bhi)
  if (!(uint32_t)ip || !port) return false;
  int s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP); if (s < 0) return false;
  fcntl(s, F_SETFL, fcntl(s, F_GETFL, 0) | O_NONBLOCK);
  struct sockaddr_in a; memset(&a, 0, sizeof(a)); a.sin_family = AF_INET; a.sin_port = htons(port); a.sin_addr.s_addr = (uint32_t)ip;
  bool ok = false;
  if (connect(s, (struct sockaddr *)&a, sizeof(a)) == 0) ok = true;
  else if (errno == EINPROGRESS) {
    fd_set w; FD_ZERO(&w); FD_SET(s, &w); struct timeval tv; tv.tv_sec = ms / 1000; tv.tv_usec = (ms % 1000) * 1000;
    if (select(s + 1, nullptr, &w, nullptr, &tv) > 0) { int e = 0; socklen_t l = sizeof(e); getsockopt(s, SOL_SOCKET, SO_ERROR, &e, &l); ok = (e == 0 || e == ECONNREFUSED || e == ECONNRESET); }
  }
  close(s); return ok;
}
bool urlHostIp(const String &u, IPAddress &ip, uint16_t &port) {   // sirf IP wala URL (naam = DNS: atke LAN me waise bhi nahi chalega)
  int s = u.indexOf("://"); if (s < 0) return false; s += 3;
  int e = s; while (e < (int)u.length() && u[e] != '/' && u[e] != ':') e++;
  if (!ip.fromString(u.substring(s, e))) return false;
  port = u.startsWith("https") ? 443 : 80;
  if (e < (int)u.length() && u[e] == ':') { long p = u.substring(e + 1).toInt(); if (p > 0 && p < 65536) port = (uint16_t)p; }
  return true;
}
bool netProbe(String &how) {                // true = LAN se jawab aaya
  if (netSim) { how = "simulated silence (NETSIM)"; return false; }
  IPAddress gw = ETH.gatewayIP(), pip; uint16_t pp = 0;
  if (pingIp(gw, 3)) { how = "gateway " + gw.toString() + " answers ping"; return true; }
  if (tcpAnswer(gw, 80, 2000)) { how = "gateway " + gw.toString() + " answers TCP"; return true; }
  bool hp = urlHostIp(portal, pip, pp);
  if (hp && !(pip == gw) && tcpAnswer(pip, pp, 2000)) { how = "portal host answers TCP"; return true; }
  how = "no reply from gateway " + gw.toString() + (hp ? " or portal " + pip.toString() : String(""));
  return false;
}
static void netGuardCb(void *) { esp_restart(); }            // ETH.end / begin khud atak gaya (20 s) = restart
void ethRestart(const String &why) {
  netResets++; netStage++;
  Serial.printf("[NET] LAN silent %lu s - %s - restarting the Ethernet chip (%u this boot)\n", (unsigned long)((millis() - netRxAt) / 1000UL), why.c_str(), netResets);
  esp_timer_handle_t g = nullptr; esp_timer_create_args_t ga = {}; ga.callback = netGuardCb; ga.name = "netguard";
  if (esp_timer_create(&ga, &g) == ESP_OK) esp_timer_start_once(g, 20000000ULL);
  ethUp = false;
  ETH.end(); delay(300);
  bool ok = ETH.begin(ETH_PHY_W5500, 1, ETH_CS_PIN, ETH_INT_PIN, ETH_RST_PIN, SPI);
  if (g) { esp_timer_stop(g); esp_timer_delete(g); }
  netResetAt = millis();
  Serial.printf("[NET] Ethernet %s - waiting for LAN\n", ok ? "restarted" : "chip init FAILED");
  tSet("eth", 2, "LAN froze - Ethernet restarted (%u)", netResets);
}
// loop se (har 5 s jaanch). Portal ka koi bhi HTTP jawab = netAlive() (httpPost me).
void netWatch() {
  static unsigned long chk = 0; static bool saidOk = false;
  unsigned long now = millis();
  if (now - chk < 5000UL || otaRestartAt) return;
  chk = now;
  if (netStage && (long)(netRxAt - netResetAt) > 0) { netStage = 0; Serial.printf("[NET] LAN answering again after Ethernet restart (%u this boot)\n", netResets); }
  if (!netStage && (!ethUp || !netEver || now - netRxAt < NET_QUIET_MS)) { if (now - netRxAt < NET_QUIET_MS) saidOk = false; return; }
  if (netStage && now - netResetAt < NET_QUIET_MS) return;     // abhi dobara chalu kiya: 60 s jawab ka intezaar
  String how;
  if (ethUp && netProbe(how)) { netAlive(); if (!saidOk) Serial.printf("[NET] portal silent but LAN answers (%s) - LAN OK\n", how.c_str()); saidOk = true; return; }
  if (!ethUp) how = "LAN did not come back";
  if (netStage >= 2) { Serial.printf("[NET] Ethernet restarted twice, LAN still silent (%s) - restarting the board\n", how.c_str()); delay(300); ESP.restart(); }
  ethRestart(how);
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
  if (code > 0) netAlive();                         // F1.8: koi bhi HTTP jawab = LAN receive zinda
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
  if (ioJson.length()) body += ",\"io\":" + ioJson;   // F1.5: aakhri I/O test (portal "rid" se ek hi baar likhta hai)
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
      // F1.4: is board ka APNA password (LAN OTA + USB AUTH) — universal pehli boot par "ucfg" / "bpw" se padhta hai
      String pw = jGet(resp, "bpw"); bool pwOk = pw.length() >= 10 && pw.length() <= 32;
      for (size_t i = 0; pwOk && i < pw.length(); i++) pwOk = isalnum((unsigned char)pw[i]);
      if (pwOk) { pcfg.putString("bpw", pw); Serial.println(F("[APPROVED] own board password saved (LAN OTA + USB) - print the password label on the portal")); }
      else Serial.println(F("[APPROVED] the portal sent no own board password - the board keeps the factory default password"));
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
  // F1.5: super admin ne portal par "▶ Run I/O test" dabaya (portal sirf 5 min tak bhejta hai) -> abhi chalao, nateeja turant agle enroll me
  uint32_t iot = enrollSt == 1 ? strtoul(jGet(resp, "iot").c_str(), nullptr, 10) : 0;
  if (iot && iot != ioReqDone) { ioReqDone = iot; Serial.printf("[IO] portal request %lu\n", (unsigned long)iot); ioRun(iot, false); kick = true; return; }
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
  if (ioCh.length()) { Serial.print(F("  I/O jig:")); for (int i = 0; i < 8; i++) Serial.printf(" %d:%s", i + 1, ioCh[i] == 'P' ? "OK" : ioCh[i] == '-' ? "-" : "FAIL"); Serial.println(); }
  int ul = usbLockState();
  Serial.printf("  USB lock: %s%s%s\n", ul == 1 ? "LOCKED (eFuse)" : ul == 2 ? "PARTIAL" : pfac.getBool("lockw", false) ? "requested - burning" : "open",
                lockErr.length() ? " - " : "", lockErr.c_str());
  Serial.printf("  board password: %s\n", pcfg.isKey("bpw") ? "own (from the portal approval - never shown here)" : approved ? "factory default (portal sent none)" : "set on approval");
  Serial.printf("  LAN watchdog: %s, last LAN reply %s, Ethernet restarts this boot: %u%s\n", netStage ? "waiting after Ethernet restart" : "on",
                netEver ? (String((millis() - netRxAt) / 1000UL) + " s ago").c_str() : "never yet", netResets, netSim ? " (NETSIM test on)" : "");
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
      pfac.remove("done"); pfac.remove("ser"); pcfg.remove("cldser"); pcfg.remove("cldkey"); pcfg.remove("cldon"); pcfg.remove("bpw");
      Serial.println(F("serial / key cleared - restart, approve again on portal")); delay(300); ESP.restart();
    } else if (u == "REBOOT") { Serial.println(F("restart...")); delay(200); ESP.restart(); }
    else if (u == "CHUP" || u == "MUTE") { buzzMute = true; noTone(BUZZER_PIN); Serial.println(F("buzzer muted (until restart) - fault still shown on LED / portal")); }
    else if (u == "IOTEST") {                         // F1.5: jig test USB se (wahi niyam: sirf approval se pehle)
      if (approved) Serial.println(F("IOTEST only before approval (factory mode)"));
      else { ioRun(0, false); kick = true; }
    }
    else if (u == "NETRESET") { if (ethUp || netStage) ethRestart("USB NETRESET"); else Serial.println(F("LAN is down (cable / switch) - nothing to restart")); }   // F1.8: jaanch
    else if (u == "NETSIM") { netSim = true; Serial.println(F("NETSIM: LAN treated as silent - watchdog: Ethernet restart after ~60 s, again after ~2 min, board restart after ~3 min (REBOOT = off)")); }
    else if (u == "NETPROBE") { String how; bool ok = ethUp && netProbe(how); Serial.printf("NETPROBE: %s (%s)\n", ok ? "LAN answers" : "NO reply", ethUp ? how.c_str() : "LAN down"); }
    else if (u.length()) Serial.println(F("STATUS | URL http://<portal> | FRESH | MUTE | REBOOT | IOTEST | NETPROBE | NETRESET | NETSIM"));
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
  if (portal.length() < 10 || portal == PORTAL_LEGACY) { portal = PORTAL_DEFAULT; pcfg.putString("cldurl", portal); }   // F1.9: purana LAN portal = Render
  if (pfac.getBool("done", false) && pcfg.isKey("cldser") && pcfg.isKey("cldkey")) {
    serialNo = pcfg.getString("cldser", ""); boardKey = pcfg.getString("cldkey", "");
    approved = serialNo.length() && boardKey.length() == 32; if (approved) enrollSt = 3;
  }
  otaBootJob = pcnt.getUInt("otajob", 0);            // OTA hua tha par universal nahi chala -> wapas yahan (portal ko batao)

  uint8_t bm[6]; esp_efuse_mac_get_default(bm); baseMac = macStr(bm);
  selfTest();
  if (!approved) ioRun(0, true);                     // F1.7: boot blink DO1->DO8 (0.25 s each) = jig ho to I/O test bhi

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
  if (ethUp != wasUp) {
    wasUp = ethUp;
    if (!ethUp) { if (!netStage) tSet("eth", 0, "LAN down (cable / switch)"); }          // F1.8: watchdog ne khud band kiya = "LAN froze" hi rahe
    else if (netResets) tSet("eth", 1, "IP %s - froze %ux, Ethernet restarted", ETH.localIP().toString().c_str(), netResets);
    else tSet("eth", 1, "IP %s", ETH.localIP().toString().c_str());
  }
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
  netWatch();                                         // F1.8: LAN atka (W5500) = khud Ethernet dobara chalu
  if (!ethUp) { delay(20); return; }
  if (!approved) {
    if (kick || now - lastEnroll >= (enrollSt == 2 ? 30000UL : ENROLL_MS)) { kick = false; lastEnroll = now; enroll(); }
  } else {
    if (kick || now - lastHello >= (otaJob ? 3000UL : HELLO_MS)) { kick = false; lastHello = now; hello(); }
    otaStep();
  }
  delay(20);
}
