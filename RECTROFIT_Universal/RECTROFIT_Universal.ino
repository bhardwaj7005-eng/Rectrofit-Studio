/*
  RECTROFIT UNIVERSAL  —  ITSYBIZZ          (ek firmware = sab machines)
  =====================================================================
  Board   : Waveshare ESP32-S3-ETH-8DI-8DO / 8DI-8RO  (ESP32-S3-WROOM-1U-N16R8)
  Network : W5500 Ethernet (LAN) + WiFi AP + WiFi STA

  Is firmware me koi machine ka naam / pin / logic code me nahi likha. Sab kuch board par
  save hota hai (Preferences) aur RECTROFIT Studio -> "Machine Setup" se set hota hai:
    * Machine naam, ID, site, type, Ethernet IP, WiFi, Cloud API
    * Sensors DI1..DI8: naam, 24 V / 0 V active, debounce, role (COUNT / E-STOP / POWER)
    * COUNT LOGIC = steps ka sequence. Har step = sensors ka pattern (ON / OFF / koi bhi)
        + min time (isse jaldi agla step aaya = REJECTED) + max time (isse der = cycle cancel)
        Production +1 sirf tab jab saare steps sahi order me pure hon.
        Ek akele sensor ka signal kabhi count nahi badhata.
        Example (3 proximity):  1 Entry  : S1 ON,  S2 OFF, S3 OFF
                                2 Process: S1 ON,  S2 ON,  S3 OFF   (3 min tak)
                                3 Exit   : S1 OFF, S2 ON,  S3 ON   -> COUNT +1
    * STATUS (RUNNING / IDLE / STOPPED): local server URL se (JSON key + values ki list),
        URL offline ho to fallback (sensors / IDLE / STOPPED / jaisa tha).  E-STOP / POWER DI sabse upar.
    * U2.0 (bina code, sab Studio se):
        RULES (16): AGAR <condition> [AND/OR/AND NAHI <condition>] itni der -> TO <action> (DO ON / pulse / blink /
          OFF / saare OFF / alarm / count roko / batch reset / reject / beep / reason / latch) + off-delay
        DI ke kaam: batch reset · count reset (3 s dabao) · reject +1 · operator call · downtime reason · Line B sensor
        Target (shift) · Batch (N piece) · Reject / Good · OEE (ideal cycle) · cycle time avg/min/max
    * U2.3: ghante-wise production (target vs actual, CSV) · Part / recipe (10) · Maintenance / tool life (4)
    * U2.4: Phone par alert - Telegram + Email: machine band X min, alarm, target peeche, shift report, rule action 21
            Board dhoondho: Studio UDP 48321 par "RECTROFIT?" -> board naam / ID / IP / MAC / fw bata deta hai (IP likhna nahi)
    * U2.5: PLC LINK - PLC se data PADHNA (likhna kabhi nahi): Modbus TCP (LAN, PLC IP) ya Modbus RTU (RS485 TX17/RX18,
            Board 1 par RTS 21; RS232 = RS232<->RS485 converter). 16 tag (coil / DI / holding / input reg, bit / U16 / S16 /
            U32 / S32 / FLOAT, scale, unit, neeche / upar seema) -> dashboard, Studio Live, cloud, rules (tag ON / OFF /
            seema paar / PLC link toota), status (PLC tag se RUNNING / IDLE / STOPPED), alarm "PLC se data nahi".
            IP takraav: PLC IP = board IP / gateway ho to PLC nahi padhta (warning); /api/ipcheck = ARP se IP kiske paas hai
    * U2.6: RECTROFIT CLOUD (portal) - Studio pehli baar register karta hai -> SERIAL + board key board me (cldser / cldkey).
            Har 15 s "hello": live data portal ko; super admin ke APPROVE kiye badlav board par (cfgSet) + jawab; portal ne maangi
            to poori setting (secret kabhi nahi). Warranty / subscription: portal ka lock ya ghadi se khatam -> alarm +
            START PERMIT DO (clddo): chalti machine beech me NAHI rukti, RUNNING khatam hote hi agla START band. 30 / 7 / 1 din
            pehle phone par chetavni. Renew hote hi (agli hello) START chalu. Lock ke dauran permit DO / ulta / serial nahi badalte.
    * U2.7: CLOUD STUDIO + CLOUD OTA. Portal par Studio jaisa Live: koi dekh raha ho to har 2 s hello + poora /api/data
            (10 min tak, phir 15 s). Cloud OTA: portal (super admin / approve kiya) naya firmware bataye -> board SIRF tab
            download kare jab machine RUNNING nahi aur cycle beech me nahi (60 s se) - download ke beech machine chali to ruk
            kar baad me. .bin ka SHA-256 + ECDSA P-256 signature (fw_pubkey.h, gupt key sirf super admin ke PC par) sahi ho
            tabhi lagta hai - portal hack ho to bhi galat code nahi. Naya code 2 min tak bina restart na chale = bootloader
            purane code par wapas (rollback). Web OTA par bhi yahi rollback suraksha.
    * U2.8: all user-visible text (Serial, web pages, API replies, phone alerts, alarms, errors) in English only.
    * U2.9: USB PASSWORD. USB commands that CHANGE something (CFGSET / CFGSAVE / count RESET / REBOOT / PLC / ETHCFG /
            SHIFTS / MNT RESET / APIQ CLR / ALERT TEST|CLR) need "AUTH <board password>" first -> USB open 10 min (each
            change extends it; LOCK = close now). Reading (JSON / LIVE / CFGGET / dashboard) stays open, like LAN.
            5 wrong = 60 s lock (same counter as LAN). Forgot the password: (1) hold the board BOOT button 10 s while
            running -> 3 beeps, USB open 10 min; (2) super admin portal "USB unlock code" (6 digits, HMAC of the board
            key, this + previous UTC hour, one use) -> "AUTH <code>"; (3) full erase + reflash (settings lost).
            Password alone does NOT stop esptool / Arduino IDE flashing. For that: "EFUSE LOCK <last 6 hex of MAC>"
            (USB only, after AUTH, own board password required) burns DIS_DOWNLOAD_MODE + DIS_USB_JTAG + DIS_PAD_JTAG
            = FOREVER: no USB flash / erase / read / JTAG; the app's USB serial (Studio) and signed OTA keep working.
            DIS_USB_SERIAL_JTAG is never burned (it would kill the Studio USB serial). JSON "usblock": 0 open, 1 locked, 2 partial.
    * U3.0: SIGNED LAN OTA. Web OTA (POST /update - Studio LAN OTA, Fleet server, the board's /update page) now needs the
            .rfsig too: ?pw=<board pw>&sha=<sha256 hex>&sig=<128 hex>. The board hashes the upload itself and installs it only
            if the ECDSA signature (same fw_pubkey.h as cloud OTA) is valid - knowing the board password is no longer enough
            to put foreign code on the board. Also refused over LAN: non-Universal (FACTORY) firmware and anything older
            than U3.0 (an old U2.x would accept unsigned code again) - an older version only via the portal (super admin).
            ArduinoOTA (Arduino IDE "network port" upload, UDP 3232) is REMOVED - it cannot check a signature.
    * U3.1: API PUSH STATUS. No connection to the API server at all (HTTP -1..-11: server off, other network - e.g. the
            EKC server on the plant LAN while the board is tested in the office, wrong IP) is no longer a red "FAIL":
            "SERVER NOT REACHABLE - N saved on board" (JSON "apiSt" 2 = amber). Records stay queued and go out by themselves,
            oldest first. Retry 30 s -> 60 -> 120 -> 240 -> max 300 s (each try can block the API task 8 s), at once again
            when the network / IP changes (board moved to the plant LAN). "FAIL #n HTTP code" now only = the server answered
            with an error (apiSt 3). Dashboard: "Portal" and the API push (its label, e.g. "EKC API") shown separately -
            no more "Cloud: FAIL" for the EKC push. JSON: apiSt 0 off, 1 OK, 2 not reachable, 3 server error,
            4 waiting for network, 5 queue full; apiNext = s to the next try.
    * U3.2: LAN WATCHDOG. The W5500 sometimes freezes: link + IP look fine but the board receives nothing (portal / API "-1",
            no ping, dashboard does not open) - before only a restart / cable re-plug fixed it. Now a separate task (netTask):
            no reply from the LAN for 60 s -> asks the gateway (ping + TCP 80) and the portal / status URL hosts (TCP). Any reply
            = LAN OK. All silent = restarts the Ethernet chip itself (ETH.end + begin, same static IP) - counting / DO / rules
            never stop. Still silent after 60 s = once more. Still = board restart ONLY when the machine is not RUNNING and no
            cycle is open (cloud OTA rule, counts saved first). Never acts if the LAN never answered this boot (empty LAN /
            gateway without ping) or the cable is out. Log + portal hello "nrst" = how often this boot. ETH IP / MAC are read
            from a cache (only the ETH event writes it), so no task touches the old netif during the restart.
            USB: NET (state) | NET RESET, NET SIM (AUTH; test).
        Alarms: sensor atka · sensor mara · cycle lamba · lagatar adhoore · operator call · rule alarm
        LINE B: ek board par doosra sequence + alag count
    * U3.3: ALWAYS LINKED TO THE PORTAL. A registered board (serial + key) stays connected to the company portal whatever
            happens locally: cloud on is forced, the link settings (cldon / cldurl / cldser / cldkey / START permit DO) and the
            board password cannot be changed from Studio / USB / the board page, and any other local settings change is NOT
            applied but sent to the portal as a change request - it is applied only after approval (Approvals tab). Web / LAN
            firmware upload is refused - new firmware only through portal OTA (approval + our signature). Empty or old office
            LAN portal URL (192.168.1.33:8800) = https://rectrofit-cloud.onrender.com. Network / secret settings (LAN IP, WiFi,
            API key, Telegram / mail) stay local (the portal never sends them). If the portal answers 'invalid board key' 3x
            in a row (board unknown there), local link settings open again so Studio can register it once more.
    * U2.1 (PLC jaisa rules table):
        24 rules · memory bit M0..M15 · counter C0..C7 (power cut ke baad bhi) · DI edge (dabte / chhodte hi) · DO ka haal ·
          pehla scan · DO / M toggle.  Timer = "itni der" (TON) / off-delay (TOF) / pulse (TP) -> M bit me bhi.
        Scan: saare rules scan ki shuruaat wali M / C value dekhte hain, badlav scan ke ant me. RESET hamesha SET se upar.
        RUN / STOP (STOP = rules band + saare DO OFF, production count chalta rehta) · Force DI / DO (RAM, reboot par khatam)
        Download = saare rules ek saath badalte hain (aadha purana / aadha naya kabhi nahi), chalta count cycle nahi tootta

  API
    GET  /api/config              -> poora config (JSON)
    POST /api/config  pw=CHANGE_ME&key=value&...   -> save + turant lagu (kuch keys reboot ke baad)
    GET  /api/data                -> live data (dashboard / Studio / Fleet)
    POST /update?pw=..&sha=..&sig=..  -> web OTA (*.ino.bin, U3.0: only signed, from its .rfsig)
    POST /api/plc  pw=CHANGE_ME&cmd=run | stop | force di3 1 | force do2 0 | force di3 x | force clr | m 5 1 | c 2 0
    GET  /api/cloud [?cmd=hello]  -> U2.6 cloud portal link ka haal (serial, warranty, lock)
  USB serial (115200):  JSON | CFGGET | CFGSET key=value | CFGSAVE | PLC <cmd> | CLOUD | CLOUD HELLO | REBOOT | PING ...

  ARDUINO IDE (Tools):  ESP32S3 Dev Module · USB CDC On Boot: Enabled · USB Mode: Hardware CDC and JTAG
                        Flash 16MB · Partition: 16M Flash (3MB APP/9.9MB FATFS) · PSRAM: OPI · esp32 core 3.x
  Dashboard page badalna ho: dashboard.html edit karo -> python tools/make_dashboard_h.py -> compile
*/

#include <ETH.h>
#include <SPI.h>
#include "soc/usb_serial_jtag_reg.h"
#include "soc/rtc_cntl_reg.h"
#include "lwip/dns.h"
#include <WiFi.h>
#include <NetworkClientSecure.h>
#include "esp_random.h"            // U3.3: change-request id
#include <HTTPClient.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <Update.h>
#include <time.h>
#include <sys/time.h>
#include <LittleFS.h>
#include <Wire.h>
#include <Preferences.h>
#include <nvs.h>
#include "mbedtls/base64.h"
#include "esp_system.h"
#include "esp_netif.h"
#include "lwip/etharp.h"
#include "lwip/netif.h"
#include "mbedtls/sha256.h"
#include "mbedtls/md.h"           // U2.9: HMAC (portal USB unlock code)
#include "esp_efuse.h"            // U2.9: USB lock (eFuse, hamesha ke liye)
#include "esp_efuse_table.h"
#include "mbedtls/ecdsa.h"
#include "mbedtls/ecp.h"
#include "esp_ota_ops.h"
#include "esp_timer.h"
#include "ping/ping_sock.h"       // U3.2: LAN watchdog (gateway ping)
#include <lwip/sockets.h>         // U3.2: TCP jawab jaanch
#include <fcntl.h>
#include <errno.h>
#include "dashboard_gz.h"
#include "fw_pubkey.h"        // U2.7: cloud OTA signature ki public key (tools/fwsign.py keygen)
#if !defined(ARDUINO_USB_CDC_ON_BOOT) || (ARDUINO_USB_CDC_ON_BOOT == 0)
#warning "Tools -> USB CDC On Boot: set to Enabled, otherwise Serial Monitor shows nothing"
#endif

#define FW_VERSION "U3.3"
// U3.3: hamesha portal se juda. Registered board (serial + key) ka link board par nahi badalta; local badlav = portal approval.
#define CLD_DEFAULT_URL "https://rectrofit-cloud.onrender.com"   // company portal (Render)
#define CLD_LEGACY_URL  "http://192.168.1.33:8800"                // purana office LAN portal -> apne aap Render
// sign tool (fwsign.py) .bin me ye tag dhoondh kar version padhta hai - bina tag ke .bin sign nahi hoti
__attribute__((used)) const char FW_TAG[] = "RFFW:" FW_VERSION ":RFFW";
// U3.3: portal-link nishaan — portal / Studio sirf wahi firmware lete hain jisme ye ho (link code hataya = upload mana)
__attribute__((used)) const char RF_LINK_TAG[] = "RFLINK:" FW_VERSION ":" CLD_DEFAULT_URL ":RFLINK";

// ==================== BOARD PIN MAP (Waveshare, fixed) ====================
#define DI1_PIN   4
#define DI2_PIN   5
#define DI3_PIN   6
#define DI4_PIN   7
#define DI5_PIN   8
#define DI6_PIN   9
#define DI7_PIN   10
#define DI8_PIN   11
#define I2C_SDA_PIN     42
#define I2C_SCL_PIN     41
#define TCA9554_ADDR    0x20
#define PCF85063_ADDR   0x51
#define ADS1115_ADDR    0x48
#define ADS1115_CHANNEL 0
#define ETH_INT_PIN     12
#define ETH_MOSI_PIN    13
#define ETH_MISO_PIN    14
#define ETH_SCLK_PIN    15
#define ETH_CS_PIN      16
#define RGB_PIN         38
#define BUZZER_PIN      46
#define RS485_TX_PIN    17                     // U2.5: dono board
#define RS485_RX_PIN    18
#define RS485_RTS_PIN   21                     // sirf Board 1 (8DI-8DO) - RS485 direction
#define BOOT_BTN_PIN    0

// ==================== FIXED SETTINGS ====================
#define AP_PASS                 "CHANGE_ME"
#define OTA_PASSWORD            "CHANGE_ME"     // web OTA + /api/config likhne ka password
#define USB_NO_REBOOT_ON_MONITOR 1             // Serial Monitor khulne/band hone par reboot nahi (upload ke liye BOOT dabao)
#define BUZZER_ENABLE           1
#define POWER_STABLE_MS         2000           // POWER DI itni der stable -> power state change
#define API_TIMEOUT_MS          8000
#define WIFI_OFF_IF_SAME_LAN    1
#define MAX_LOGS                50
#define ETH_GW_DEFAULT          "192.168.2.4"
#define ETH_MASK_DEFAULT        "255.255.255.0"
#define REASON_DEFAULT_LIST     "No material|No operator|Tool change|Setup / Job change|Breakdown|Maintenance|Quality issue|Lunch / Tea break|Power cut|Other"
#define NSEN   8
#define NSTEP  8
#define NRULE  24                              // alarm mask 32 bit: 8 built-in + 24 rules
#define NMEM   16                              // M0..M15
#define NCTR   8                               // C0..C7
#define NLINE  2                               // Line A + Line B
#define NPART  10                              // U2.3: part / recipe
#define NMNT   4                               // U2.3: maintenance / tool life
#define NALQ   10                              // U2.4: phone alert queue (RAM)
#define NALT   4                               // U2.4: 0..2 = Telegram chat 1..3, 3 = Email
#define NTAG   16                              // U2.5: PLC tag (Modbus)

// DI ka extra kaam (cfg.fn[i]); 0 = normal (COUNT / E-STOP / POWER / unused)
enum DiFn : uint8_t { FN_NONE = 0, FN_BATCHRST = 1, FN_CNTRST = 2, FN_REJECT = 3, FN_CALL = 4, FN_REASON = 5, FN_LINEB = 6, FN_PART = 7, FN_MAX = 7 };
// rule conditions  (E = event: sirf us pal true)
enum RuleCond : uint8_t {
  C_NONE = 0, C_DION = 1, C_DIOFF = 2, C_RUN = 3, C_IDLE = 4, C_STOP = 5, C_NOTRUN = 6, C_STEP = 7, C_CYCLE = 8,
  C_EVERYN = 9 /*E*/, C_COUNT = 10 /*E*/, C_REJECT = 11 /*E*/, C_INC = 12 /*E*/, C_TARGET = 13, C_BATCHDONE = 14 /*E*/,
  C_BATCHFULL = 15, C_ANYALM = 16, C_ALSTUCK = 17, C_ALDEAD = 18, C_ALCYC = 19, C_ALINC = 20, C_CALL = 21,
  C_ESTOP = 22, C_POWERCUT = 23, C_REASON = 24, C_SHIFT = 25 /*E*/, C_ALWAYS = 26,
  C_MON = 27, C_MOFF = 28, C_DOON = 29, C_DOOFF = 30, C_CGE = 31 /* counter*10000 + N */, C_DIUP = 32 /*E*/, C_DIDN = 33 /*E*/, C_FIRST = 34 /*E*/,
  C_TAGON = 35, C_TAGOFF = 36, C_TAGHI = 37, C_TAGLO = 38 /* a = PLC tag 1..16 */, C_PLCERR = 39, C_MAX = 39 };   // U2.5
// rule actions
enum RuleAct : uint8_t {
  A_NONE = 0, A_ON = 1, A_PULSE = 2, A_BLINK = 3, A_OFF = 4, A_ALLOFF = 5, A_ALARM = 6, A_BLOCK = 7,
  A_BATCHRST = 8, A_REJECT = 9, A_BEEP = 10, A_REASON = 11, A_SET = 12, A_RESET = 13,
  A_MON = 14, A_MSET = 15, A_MRST = 16, A_MTOG = 17, A_CINC = 18, A_CRST = 19, A_TOG = 20, A_PHONE = 21, A_MAX = 21 };
// macro hi rakho: yahan function likha to Arduino prototypes structs se pehle daal deta hai (compile fail)
#define actIsDo(a)  (((a) >= A_ON && (a) <= A_OFF) || (a) == A_SET || (a) == A_RESET || (a) == A_TOG)
#define actIsMem(a) ((a) >= A_MON && (a) <= A_MTOG)
#define actIsCtr(a) ((a) == A_CINC || (a) == A_CRST)
// built-in alarm bits (rule alarms = bit 8 + rule no.)
#define AL_STUCK  (1UL << 0)
#define AL_DEAD   (1UL << 1)
#define AL_CYCLE  (1UL << 2)
#define AL_INC    (1UL << 3)
#define AL_CALL   (1UL << 4)
#define AL_MAINT  (1UL << 5)                   // U2.3: service / tool life poori
#define AL_PLC    (1UL << 6)                   // U2.5: PLC se data nahi aa raha
#define AL_LOCK   (1UL << 7)                   // U2.6: warranty / subscription khatam -> agla START band
// event flags (ek loop ke liye)
#define EV_COUNT  (1 << 0)
#define EV_REJECT (1 << 1)
#define EV_INC    (1 << 2)
#define EV_BATCH  (1 << 3)
#define EV_SHIFT  (1 << 4)

const uint8_t DI_PINS[NSEN] = {DI1_PIN, DI2_PIN, DI3_PIN, DI4_PIN, DI5_PIN, DI6_PIN, DI7_PIN, DI8_PIN};

// ==================== TYPES ====================
enum SysState : uint8_t { ST_STOPPED = 0, ST_IDLE = 1, ST_RUNNING = 2 };

struct LogEntry { char timestamp[24]; char event[64]; };

struct StepCfg {
  String   name;
  String   pat;        // 8 chars, DI1..DI8:  '1' = ON chahiye, '0' = OFF chahiye, '-' = koi bhi
  uint16_t minS;       // is step me kam se kam itne sec (jaldi agla step = REJECTED). 0 = off
  uint16_t maxS;       // is step se agla step itne sec me nahi aaya = cycle cancel (incomplete). 0 = off
};

struct RuleCfg {        // AGAR c1 [op c2] dly sec tak -> TO act (out / tm) ; hold = condition hatne ke baad itne sec aur
  bool     en;
  uint8_t  c1, op, c2;  // op: 0 = sirf c1, 1 = AND, 2 = OR, 3 = AND NAHI
  uint32_t a1, a2;      // condition ka number (DI no. / step no. / N / M no. / counter*10000 + N)
  uint16_t dly, hold;   // sec
  uint8_t  act, out;    // out = DO 1..8  |  M: 1..16 = M0..M15  |  C: 1..8 = C0..C7
  uint16_t tm;          // pulse sec / blink 0.1 s / beep kitni baar
  String   name;        // alarm / reason text
};

// U2.3: part / recipe (khaali naam = part nahi) ; 0 = Machine Setup (card 6) wali value
struct PartCfg { String name; uint16_t idealDs; uint32_t target; uint16_t batch; uint16_t hrTgt; };
// U2.3: maintenance: type 0 = off, 1 = pieces, 2 = RUNNING ghante ; lim = itne par "Service due"
struct MntCfg  { String name; uint8_t type; uint32_t lim; };
// U2.4: phone alert. loop() queue me daalta hai, alertTask (core 0) bhejta hai
struct AlertMsg { uint32_t id; uint8_t pend; uint8_t tries[NALT]; unsigned long nextAt[NALT]; unsigned long born; char subj[96]; char txt[440]; };
struct AlertSt  { uint32_t ok, fail; char st[80]; };
// U2.5: PLC tag. area 0 = off, 1 = coil (0x), 2 = DI (1x), 3 = holding reg (4x), 4 = input reg (3x)
// type 1 = bit (ON / OFF), 2 = U16, 3 = S16, 4 = U32, 5 = S32, 6 = FLOAT ; bit = register ka bit 0..15 (255 = poora register)
// swap = 32 bit me pehle neeche wala word (CDAB) ; value = raw x mul ; lo / hi = neeche / upar seema (rules / rang)
struct MbTag { String name, unit; uint8_t area, type, bit; bool swap; uint16_t addr; double mul; bool hasLo, hasHi; double lo, hi; };
struct MbVal { double v; uint8_t q, err; unsigned long okMs; };          // q: 0 = abhi nahi padha, 1 = OK, 2 = galti
struct MbLink { uint32_t okN, failN, cyc; uint16_t rtMs; bool conn; unsigned long lastOkMs, cycMs; char err[72]; };
struct MbJob { uint8_t area, type, bit; bool swap; uint16_t addr; double mul; };

struct UCfg {
  // machine
  String   id, name, type, site;
  uint8_t  board;      // 1 = 8DI-8DO (transistor DO), 0 = 8DI-8RO (relay)
  bool     wifiEn;
  uint8_t  outCh;      // 0 = off, 1..8 = ye output RUNNING me ON
  // sensors
  uint8_t  senEn;      // bit i = DI(i+1) COUNT sensor hai
  uint8_t  senInv;     // bit i = 1 -> 0 V par active (normal 24 V)
  uint16_t deb[NSEN];  // debounce ms
  String   sn[NSEN];   // naam
  int8_t   estopDi;    // -1 = nahi, 0..7
  int8_t   powerDi;    // -1 = nahi, 0..7 (active = power OK)
  // count logic
  uint8_t  nStep;
  StepCfg  st[NSTEP];
  uint16_t gapMs;      // ek count ke baad itne ms agla count nahi
  uint16_t cycMinS;    // poora cycle isse chhota = glitch (count nahi)
  uint16_t rstOffS;    // cycle ke beech sab COUNT sensors OFF itne sec = cycle cancel (0 = off)
  bool     restart;    // cycle ke beech Step 1 dobara (2 s stable) = naya cycle
  // status
  uint8_t  stSrc;      // 0 = URL, 1 = sensors
  String   stUrl, stKey, stRun, stIdle, stStop;
  uint16_t stPollMs, stStaleS, stStabS;
  uint8_t  stFb;       // URL offline: 0 = jaisa tha, 1 = IDLE, 2 = STOPPED, 3 = sensors se
  uint16_t runHoldS;   // sensors mode: aakhri activity ke baad itne sec RUNNING
  uint16_t offStopS;   // sensors mode: sab COUNT sensors OFF itne sec = STOPPED (0 = off)
  // cloud
  bool     apiOn;
  String   apiUrl, apiKey, apiLabel;
  uint8_t  apiFmt;     // 1 = ITSYBIZZ, 2 = EKC
  uint16_t apiSec;
  bool     apiQ;       // U2.2: net / cloud band -> record board par jama, net aate hi purane pehle
  String   bpw;        // U2.2: board password (network se badlav; USB par nahi chahiye)
  // ---- U2.0 ----
  uint8_t  fn[NSEN];   // DiFn
  bool     bOn;        // Line B (doosra sequence) chalu
  String   aName, bName;
  uint8_t  nStepB;
  StepCfg  stB[NSTEP];
  uint32_t target;     // shift target (0 = off)
  uint16_t batch;      // batch size (0 = off)
  bool     bAuto;      // batch poora -> apne aap naya batch (false = reset ka wait)
  uint16_t idealDs;    // ideal cycle time 0.1 s (OEE performance), 0 = off
  uint16_t alStuckS, alDeadM, alCycS, alInc;   // alarm limits (0 = off)
  bool     alBz;       // naya alarm -> buzzer
  bool     estopOff;   // E-STOP -> saare DO OFF
  RuleCfg  rule[NRULE];
  // ---- U2.3 ----
  uint16_t hrTgt;      // ghante ka target (0 = shift target / shift ke ghante)
  PartCfg  part[NPART];
  MntCfg   mnt[NMNT];
  // ---- U2.4: phone alert ----
  bool     tgOn, mlOn, phAlm, phSh;
  String   tgTok, tgChat;          // Telegram: bot token (secret, bahar kabhi nahi), chat id (3 tak, comma)
  String   mlHost, mlUser, mlPass, mlTo;   // Email (SMTP): pass = secret (Gmail: App password), to = 3 tak
  uint16_t mlPort;               // 465 = SSL, 587 = STARTTLS
  uint16_t phStop;               // machine itne min band -> alert (0 = off)
  uint8_t  phTgt;                // ghante ki ginti target ke is % se kam -> alert (0 = off)
  // ---- U2.5: PLC link (Modbus) - sirf padhna ----
  uint8_t  mbMode;               // 0 = off, 1 = Modbus TCP (LAN), 2 = Modbus RTU (RS485 / RS232 converter)
  String   mbIp;                 // PLC IP (TCP)
  uint16_t mbPort, mbPoll, mbTmo;  // port 502 ; poll ms ; jawab ka wait ms
  uint8_t  mbUid, mbFmt;         // slave / unit ID ; RTU: 0 = 8N1, 1 = 8E1, 2 = 8O1, 3 = 8N2
  uint32_t mbBaud;
  bool     mbApi, mbAlm;         // cloud ko bhejo ; "PLC se data nahi" alarm
  uint8_t  stTag;                // status source 2 (PLC): is tag ki value -> RUN / IDLE / STOP list
  MbTag    tag[NTAG];
  // ---- U2.6: RECTROFIT Cloud (portal) ----
  bool     cldOn;
  String   cldUrl;               // portal, jaise http://192.168.1.33:8800  (https = CA bundle se jaanch)
  String   cldSer;               // serial (RF26-000001) - Studio register karta hai
  String   cldKey;               // board key - secret, bahar kabhi nahi
  uint8_t  cldDo;                // START permit DO 1..8 (0 = nahi)
  bool     cldInv;               // false: DO ON = START chalu (board band = START band) ; true: DO ON = START band
};

struct UrlSt {
  int      http;
  char     val[24];
  int8_t   mapped;     // -1 = pata nahi, warna SysState
  unsigned long lastOkMs, okN, failN;
  bool     everOk;
};

struct ShiftStat { unsigned long count, rej, run, idle, stop, mrej, cntB; };   // mrej = button / rule se reject (count me se), cntB = Line B

// ek count sequence (Line A / Line B)
struct SeqLine {
  uint8_t  care[NSTEP], want[NSTEP], mask, n;
  StepCfg *st;
  uint8_t  stage;                     // 0 = Step 1 ka wait, k = k steps pure
  unsigned long stageMs, cycleStartMs, lastActMs, lastCountMs, allOffSince, m0Since;
  bool     prevM0, sawRun;
  unsigned long done, inc, rej, lastCycleS, streak;   // streak = lagatar adhoore / reject
  unsigned long cycSum, cycN, cycMin, cycMax;   // aaj ke cycle time (sec)
  char     loaded[12];
};

struct RuleRt { unsigned long trueSince, holdUntil, pulseUntil, pendAt, seenMs; uint16_t n; bool active; };   // pendAt = event + on-delay, n = kitni baar chala, seenMs = aakhri baar (Online)
struct Oee { float a, p, q, o; unsigned long total, good, bad, run, idle; };               // -1 = pata nahi

// ==================== GLOBALS ====================
WebServer   server(80);
Preferences preferences;            // "counter": operator, WiFi, Ethernet IP, reasons, shifts, counts
Preferences pcfg;                   // "ucfg"   : machine config (Studio)
UCfg        cfg;
SemaphoreHandle_t cfgMux = nullptr; // apiTask (core 0) aur loop ke beech config Strings
String      hostStr = "rectrofit", apStr = "RECTROFIT";
static bool eth_connected = false;
// U3.2: LAN ki jaankari ka cache — sirf ETH event (GOT_IP / STOP) likhta hai. Baaki code (loop, handlers, tasks) yahi padhta hai,
// ETH object nahi: LAN watchdog Ethernet chip dobara chalu kare (ETH.end + begin) tab koi doosra task purana netif na chhuye.
IPAddress ethIpC, ethGwC, ethMaskC;
String    ethMacC;

String operatorName = "Guest";
String wifiSsid = "", wifiPass = "";
bool   wifiWasConnected = false, mdnsStarted = false, wifiHeldOff = false;
unsigned long lastWifiRetry = 0;

volatile unsigned long productionCount = 0;
unsigned long todayProd = 0;              // aaj ka production (har count, state se independent)
unsigned long lastSavedCount = 0, lastSavedToday = 0;
volatile bool relayState = false;
unsigned long lastCountTime = 0;

LogEntry logs[MAX_LOGS];
int logHead = 0, logCount = 0;
char lastOnTime[24]  = "--/--/-- --:--:--";
char lastOffTime[24] = "--/--/-- --:--:--";
unsigned long sessionStartCount = 0, sessionStartMillis = 0, lastSessionCount = 0, lastSessionDuration = 0;

SysState      sysState = ST_IDLE;
char          stoppedSince[24] = "--/--/-- --:--:--";
char          idleSince[24]    = "--/--/-- --:--:--";
char          stateWhy[48]     = "boot";
unsigned long todayRunSec = 0, todayIdleSec = 0, todayStoppedSec = 0;
unsigned int  todaySessions = 0, todayIdles = 0;
unsigned long todayCount = 0;              // completed RUNNING sessions ka count (history ke liye)
unsigned long phaseStartMillis = 0;

// downtime reason
String        downReason = "", downNote = "";
bool          reasonGiven = false, reasonLock = false;
unsigned long downSinceMillis = 0;
uint16_t      reasonAfterSec = 0;
String        reasonList = REASON_DEFAULT_LIST;

// sensors
bool          senRaw[NSEN], senStable[NSEN];
unsigned long senSince[NSEN];
uint8_t       senMaskNow = 0;             // debounced active mask (sab 8)
bool          estopActive = false;
// live monitor (Studio "Live" tab): har debounced DI change ek event — /api/live?since=N ya USB "LIVE N"
#define LIVE_EVN 96
struct LiveEv { uint32_t id; unsigned long ms; uint8_t i; uint8_t on; };
LiveEv        liveEv[LIVE_EVN];
uint32_t      liveEvId = 0;               // aakhri event ka id (1, 2, 3 ...)
uint32_t      senOnCnt[NSEN];             // boot se kitni baar ON hua
unsigned long senLastChg[NSEN];           // aakhri change (millis)
uint32_t      seqEvId = 0;                // har [SEQ] event par +1
unsigned long seqEvMs = 0;

// sequence engine: ln[0] = Line A (productionCount), ln[1] = Line B (countB)
SeqLine       ln[NLINE];
uint8_t       countMask = 0;              // dono lines ke steps me jo sensors use hote hain
char          seqLastEvent[64] = "";      // aakhri [SEQ] event (dono lines) — Live tab
volatile unsigned long countB = 0;        // Line B production
unsigned long todayB = 0, lastSavedB = 0, lastSavedTodayB = 0;

// U2.0: batch / reject / alarms / rules / outputs
unsigned long batchCnt = 0, batchNo = 0, lastSavedBatch = 0;
bool          batchFull = false;
unsigned long mRejToday = 0;              // haath / sensor reject (aaj)
unsigned long incStreak = 0;              // lagatar adhoore / reject cycle
bool          callActive = false;         // operator call
bool          countBlocked = false;       // rule "count roko" active
char          countBlockBy[24] = "";
uint8_t       evAcc[3] = {0, 0, 0};       // events jama ho rahe: [0] Line A, [1] Line B, [2] machine (batch / shift)
uint8_t       evCur[3] = {0, 0, 0};       // rules is loop me yeh dekhte hain
uint8_t       manualOut = 0;              // Studio / dashboard se haath wale DO
uint8_t       bzLeft = 0;                 // buzzer: itni beep baaki (non-blocking)
unsigned long bzNextMs = 0;
unsigned long lastSavedMRej = 0;
bool          relayWritten = false;       // pehli baar TCA par likha?
uint32_t      almMask = 0;                // abhi ke alarms
int8_t        almStuckDi = -1;
RuleRt        rrt[NRULE];
uint32_t      ruleActive = 0;             // abhi active rules (Online)
uint32_t      ruleC1 = 0, ruleC2 = 0;     // condition 1 / 2 abhi sach (Online)
RuleCfg       ruleNew[NRULE];             // download ho rahe rules; cfgAfterChange() sab ek saath lagata hai
uint32_t      ruleStaged = 0;
// U2.1: PLC memory
bool          plcRun = true;              // false = STOP: rules band, saare DO OFF (count chalta rehta)
bool          plcFirst = true;            // C_FIRST: RUN / boot ke baad pehla scan
uint16_t      mLatch = 0, mCoil = 0;      // M SET / toggle   |   M ON (jab tak rule sach)
uint16_t      mSnap = 0;                  // is scan ki shuruaat me M
uint16_t      cVal[NCTR] = {0}, cSnap[NCTR] = {0}, cSaved[NCTR] = {0};
uint16_t      mUse = 0; uint8_t cUse = 0; // rules me kaam aane wale M / C (Online)
uint8_t       diUp = 0, diDn = 0;         // is scan me DI edge
uint8_t       forceDi = 0, forceDiVal = 0, forceDo = 0, forceDoVal = 0;   // Force (sirf RAM)
uint8_t       ruleOutMask = 0;            // rules jin DO ko chalate hain
uint8_t       latchMask = 0;              // A_SET se ON (A_RESET tak)
bool          targetLogged = false;
unsigned long cntRstHeld[NSEN];           // count reset button kab se dabaa hai

// status from URL
UrlSt         urlSt = {0, "", -1, 0, 0, 0, false};
portMUX_TYPE  urlMux = portMUX_INITIALIZER_UNLOCKED;
volatile bool stUrlChanged = true;
SysState      stCand = ST_IDLE;
unsigned long stCandSince = 0;
const char   *stUsing = "boot";

// power
bool          powerOk = true, powerLastRaw = true, powerInitDone = false;
unsigned long powerRawSince = 0;
char          powerCutStartTime[24] = "--/--/-- --:--:--";
unsigned long powerCutStartMillis = 0;
unsigned int  todayPowerCuts = 0;
unsigned long todayPowerCutSec = 0;
char          powerDay[9] = "";

// cloud
volatile bool apiForcePush = false;
char          apiStatus[48] = "waiting for network";
unsigned long apiOkCount = 0, apiFailCount = 0, apiLastPushMillis = 0;
int           apiLastHttp = 0;
char          apiLastTime[24] = "--:--:--";
// U2.2: cloud offline queue (files sirf apiTask chhuta hai)
#define APIQ_FILE "/apiq.txt"
#define APIQ_POS  "/apiq.pos"
#define APIQ_SOFT (3UL * 1024UL * 1024UL)     // isse upar: sirf event wale + har 15 min ek record
#define APIQ_HARD (4UL * 1024UL * 1024UL)     // isse upar kuch nahi (history CSV ki jagah bachi rahe)
#define API_OK(c)     ((c) >= 200 && (c) < 300)
#define API_REJECT(c) ((c) >= 400 && (c) < 500 && (c) != 408 && (c) != 429)   // server ne mana kiya: dobara bhejna bekaar
volatile uint32_t apiQN = 0, apiQLost = 0, apiQSent = 0;
volatile bool     apiQClrReq = false;
uint32_t          apiQPos = 0, apiQSize = 0;
unsigned long     apiQFailAt = 0, apiQWait = 0, apiLastBuildMs = 0;   // fail ke baad apiQWait ms ruko (millis wrap-safe)
volatile uint8_t  apiState = 4;   // U3.1: 0 off, 1 OK, 2 server not reachable (no connection), 3 server error, 4 waiting for network, 5 queue full
// U2.2: password (5 galat = 60 s lock), count save
uint8_t           pwBad = 0;
unsigned long     pwLockUntil = 0;        // 0 = lock nahi; warna lock shuru hone ka millis()
unsigned long     usbAuthUntil = 0;       // U2.9: USB badlav khule hain is millis() tak; 0 = band
String            usbCodeUsed;            // U2.9: portal code ek hi baar
#define USB_AUTH_MS   600000UL            // U2.9: 10 min
bool              pwChanged = false;
unsigned long     lastCountSaveMs = 0;
// U2.3: ghante-wise production / part / maintenance
uint16_t          hrCnt[24] = {0}, hrSaved[24] = {0};   // aaj har ghante ki ginti (Line A + B)
uint16_t          hrTg[24] = {0}, hrRun[24] = {0};      // us ghante ka target / RUNNING sec
uint16_t          hrTgS[24] = {0}, hrRunS[24] = {0};    // flash me jo hai
int8_t            hrCur = -1;                           // abhi ka ghanta (ghadi nahi = -1)
char              hrDay[9] = "";                        // hrCnt kis din ke (dd/mm/yy)
bool              hrLoaded = false;
uint8_t           partSel = 0;                          // 0 = koi part nahi, 1..NPART
unsigned long     partCnt = 0, lastSavedPartCnt = 0;    // part chuna tab se ginti
uint32_t          mntUsed[NMNT] = {0}, mntSaved[NMNT] = {0};   // pieces ya RUNNING sec
uint8_t           mntDue = 0, mntWarn = 0;              // bit i: limit poori / 90%
// U2.4: phone alert
AlertMsg          alQ[NALQ];
AlertSt           alS[2];                               // 0 = Telegram, 1 = Email
SemaphoreHandle_t alMux = nullptr;
uint32_t          alNextId = 1, alLost = 0, alQueued = 0;
char              alLogMsg[72] = "";                    // alertTask -> loop: board log
char              alLast[64] = "";                      // aakhri alert
volatile bool     alClrReq = false;
uint16_t          alHourN = 0, alDropN = 0; unsigned long alHourAt = 0, alTestAt = 0;
// U2.5: PLC link (Modbus). mbTask (core 0) likhta hai; loop() har scan ki shuruaat me mbS[] me copy leta hai
MbVal             mbVal[NTAG], mbS[NTAG];
MbLink            mbLink = {};
portMUX_TYPE      mbMux = portMUX_INITIALIZER_UNLOCKED;
volatile bool     mbKick = false;                       // config badla / Studio "abhi padho" -> turant naya cycle
unsigned long     mbDownSince = 0;
HardwareSerial   &mbSer = Serial1;                      // RS485 (TX 17 / RX 18)
char              ipcIp[16] = "";                       // IP check (mbTask karta hai): ipcSt 0 khali, 1 maanga, 2 chal raha, 3 taiyaar
uint16_t          ipcPort = 0;
volatile uint8_t  ipcSt = 0;
uint8_t           ipcFrom = 0;                          // 1 = USB ne maanga (loop jawab chhapega)
char              ipcRes[560] = "";
unsigned long     ipcDoneMs = 0;
// U2.6: cloud portal. cldTask (core 0) hello bhejta hai; loop lock / permit / badlav lagata hai
volatile bool     cldLk = false;                        // portal ne lock bola (NVS "cldlk")
volatile uint32_t cldWEnd = 0;                          // warranty khatam (epoch UTC, NVS "cldwe"); 0 = abhi shuru nahi
volatile int32_t  cldDaysSrv = -99999;                  // portal ne bataye baaki din (ghadi na ho to)
volatile bool     cldNvsDirty = false, cldWarnReset = false;
volatile bool     cldKick = false;                      // abhi hello bhejo
volatile uint8_t  cldCfgSt = 0;                         // 1 = portal ne poori setting maangi (loop banaye), 2 = taiyaar (task bheje)
bool              cldLockNow = false;                   // lock chahiye (portal ya ghadi)
bool              cldBlocked = false;                   // agla START band (permit OFF)
uint8_t           cldWarned = 0;                        // bit 0/1/2 = 30/7/1 din ki chetavni bheji (NVS "cldwn")
String            cldChgIn, cldAck, cldCfgTxt;          // task <-> loop (cfgMux ke andar)
char              cldSt[80] = "off";                   // haal (cldTask likhta hai)
char              cldMid[24] = "", cldMname[44] = "", cldLastT[12] = "--:--:--";
volatile uint32_t cldOkN = 0, cldFailN = 0, cldChgN = 0;
volatile int      cldHttp = 0;
// U3.3: local (Studio LAN / USB / board page) badlav jab board portal se juda hai -> portal approval ke liye (cfgMux ke andar)
String            cldReqKv;                              // JSON object ka andar: "k":"v","k2":"v2"
volatile uint32_t cldReqId = 0;                          // 0 = kuch nahi bhejna; portal ka "req_ok" isi id se saaf karta hai
volatile uint8_t  cld401Run = 0;                         // lagatar "invalid board key" (portal board ko nahi pehchanta)
bool cldLinked();                                        // U3.3 (neeche, cldDeny ke paas)
volatile unsigned long cldLastOkMs = 0;
portMUX_TYPE      cldMux = portMUX_INITIALIZER_UNLOCKED; // cldSt / cldMid / cldMname
// U2.7: cloud Studio (live) + cloud OTA
volatile unsigned long cldLiveUntil = 0;                // millis tak live: har 2 s hello + poora /api/data
volatile uint8_t  cldLiveSt = 0;                        // 1 = task ne maanga (loop banaye), 2 = taiyaar
String            cldLiveTxt;                           // buildDataJson (cfgMux ke andar)
volatile bool     cldOtaSafe = false;                   // loop: RUNNING nahi + cycle beech me nahi, 60 s se
volatile bool     otaCldBusy = false;                   // cloud OTA download chal raha (web OTA mana)
volatile bool     otaRestartReq = false;                // task: sab sahi -> loop count save + restart
volatile bool     otaBootClr = false;                   // task: "naya code chal gaya" portal ko bata diya -> loop NVS saaf
uint32_t          otaJob = 0, otaJobSize = 0, otaFailId = 0, otaBootJob = 0;   // task ke (otaBootJob: setup NVS "otajob")
String            otaJobUrl, otaJobSha, otaJobSig, otaJobVer;                   // task ke
char              otaSt[10] = "", otaErr[72] = "";      // wait / dl / ok / fail  (cldMux)
volatile uint8_t  otaPct = 0;
bool              otaValidDone = false;                 // rollback: naya code pakka kiya

// outputs / led
uint8_t       relayShadow = 0x00;
bool          relayExpanderOk = false;
unsigned long ledOverrideUntil = 0;

// pressure (ADS1115, optional — boot par auto-detect)
bool     adsFound = false;
float    pressMa = 0, pressVolt = 0, pressBar = 0, pressMinBar = 1e9, pressMaxBar = -1e9;
uint8_t  pressFault = 0;
float    pressRange = 600.0f, pressShunt = 150.0f, pressDiv = 3.0f;
uint8_t  pressMode = 0;
unsigned long pressLastMs = 0;

// shifts
ShiftStat shiftStat[3];
int   shiftStartMin[3] = {6 * 60, 14 * 60, 22 * 60};
char  shiftStartStr[3][6] = {"06:00", "14:00", "22:00"};
int   curShift = -1;
unsigned long shiftTickMs = 0, shiftSaveMs = 0;

// OTA
static bool otaAuthOk = false, otaBegun = false;
// U3.0: web OTA sirf signed (.rfsig) — upload ka SHA-256 board khud banata hai, signature fw_pubkey.h se
static mbedtls_sha256_context otaWebSc; static bool otaWebShaOn = false, otaWebHasSha = false;
static uint8_t otaWebSig[64], otaWebWant[32];
static String otaWebErr;                       // khali = theek; warna "UPDATE FAILED: ..." me yahi
static char otaWebVer[16];                     // upload ke andar mila version tag (U3.0 ...)
static uint8_t otaTagRing[32]; static uint8_t otaTagPos = 0;

// forward declarations
void addLog(const char *event);
bool alertPush(uint8_t kind, const String &title, const String &body, bool force);
void alertAlarm(int b, bool on, const String &t);
void alertRule(int r);
void alertHour(int h);
void alertShift(int s);
void getCurrentTime(char *buffer);
void setSystemState(SysState newState, const char *reason);
void cfgCompile();
String buildDataJson();
String cfgJson();
bool reasonNeeded();
void outputsLoop();
void resetAllCounts(const char *who);
void batchReset(const char *who);
void manualReject(const char *who);
void setDownReason(const String &r, const String &note, const char *who);
void beep(unsigned int freq, unsigned long ms);

// ==================== SMALL HELPERS ====================
String jsonEscape(const String &s) {
  String o; o.reserve(s.length() + 8);
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '"' || c == '\\') { o += '\\'; o += c; }
    else if (c == '\n') o += "\\n";
    else if (c == '\r') o += "\\r";
    else if ((uint8_t)c < 0x20) continue;
    else o += c;
  }
  return o;
}
static String cleanTxt(String v, unsigned int maxLen) {
  String o;
  for (size_t i = 0; i < v.length(); i++) { char c = v[i]; if (c == '"' || c == '\\' || (uint8_t)c < 0x20) continue; o += c; }
  o.trim();
  if (o.length() > maxLen) {                      // U2.5: UTF-8 akshar beech me mat kaato (Hindi naam), phir trim
    unsigned int n = maxLen; while (n > 0 && ((uint8_t)o[n] & 0xC0) == 0x80) n--;
    o = o.substring(0, n); o.trim();
  }
  return o;
}
static String cleanId(String v) {
  String o;
  for (size_t i = 0; i < v.length() && o.length() < 16; i++) { char c = v[i]; if (isalnum((unsigned char)c) || c == '_' || c == '-') o += c; }
  return o;
}
static String cleanPat(const String &v) {
  String o;
  for (int i = 0; i < NSEN; i++) { char c = i < (int)v.length() ? v[i] : '-'; o += (c == '1' || c == '0') ? c : '-'; }
  return o;
}
static uint16_t clampU(const String &v, long lo, long hi) { long x = v.toInt(); if (x < lo) x = lo; if (x > hi) x = hi; return (uint16_t)x; }
static int idxKey(const String &k, const char *pre) {          // "sn3" -> 3
  size_t n = strlen(pre);
  if (!k.startsWith(pre) || k.length() != n + 1) return -1;
  char c = k[n]; if (c < '0' || c > '7') return -1;
  return c - '0';
}
static int idxKeyN(const String &k, const char *pre, int n) {  // "pt9" -> 9 (0..n-1)
  size_t p = strlen(pre);
  if (!k.startsWith(pre) || k.length() != p + 1) return -1;
  char c = k[p]; if (c < '0' || c > '9') return -1;
  return (c - '0') < n ? c - '0' : -1;
}
static int ruleIdx(const String &k) {                          // "r0".."r23" -> 0..23
  if (k.length() < 2 || k.length() > 3 || k[0] != 'r') return -1;
  for (size_t i = 1; i < k.length(); i++) if (!isdigit((unsigned char)k[i])) return -1;
  int n = k.substring(1).toInt();
  return (n >= 0 && n < NRULE) ? n : -1;
}
// rule <-> text:  en,c1,a1,op,c2,a2,dly,hold,act,out,tm,naam
String ruleStr(const RuleCfg &r) {
  char b[64];
  snprintf(b, sizeof(b), "%d,%u,%lu,%u,%u,%lu,%u,%u,%u,%u,%u,", r.en ? 1 : 0, r.c1, (unsigned long)r.a1, r.op, r.c2, (unsigned long)r.a2, r.dly, r.hold, r.act, r.out, r.tm);
  return String(b) + r.name;
}
void ruleParse(RuleCfg &r, const String &s) {
  long v[11] = {0}; int f = 0, st = 0;
  while (f < 11) {
    int c = s.indexOf(',', st);
    if (c < 0) { if (st < (int)s.length()) v[f++] = s.substring(st).toInt(); st = s.length(); break; }
    v[f++] = s.substring(st, c).toInt(); st = c + 1;
  }
  String nm = (f == 11 && st < (int)s.length()) ? s.substring(st) : String("");
  auto cl = [](long x, long lo, long hi) { return x < lo ? lo : (x > hi ? hi : x); };
  r.en = v[0] != 0;
  r.c1 = (v[1] >= 0 && v[1] <= C_MAX) ? v[1] : (long)C_NONE; r.a1 = cl(v[2], 0, 99999); r.op = cl(v[3], 0, 3); r.c2 = (v[4] >= 0 && v[4] <= C_MAX) ? v[4] : (long)C_NONE; r.a2 = cl(v[5], 0, 99999);
  r.dly = cl(v[6], 0, 36000); r.hold = cl(v[7], 0, 36000); r.act = (v[8] >= 0 && v[8] <= A_MAX) ? v[8] : (long)A_NONE; r.out = cl(v[9], 0, actIsMem(r.act) ? NMEM : 8); r.tm = cl(v[10], 0, 36000);
  if (v[1] < 0 || v[1] > C_MAX || v[4] < 0 || v[4] > C_MAX || v[8] < 0 || v[8] > A_MAX) r.en = false;   // naye Studio ka rule, purana firmware: galat kaam karne se band behtar
  nm.replace(",", " ");
  r.name = cleanTxt(nm, 24);
}
static int idxKey2(const String &k, const char *pre, int n) {   // "mbt15" -> 15 (0..n-1), 1-2 ank
  size_t p = strlen(pre);
  if (!k.startsWith(pre) || k.length() < p + 1 || k.length() > p + 2) return -1;
  int v = 0;
  for (size_t i = p; i < k.length(); i++) { char c = k[i]; if (c < '0' || c > '9') return -1; v = v * 10 + (c - '0'); }
  if (k.length() == p + 2 && k[p] == '0') return -1;            // "mbt05" nahi
  return v < n ? v : -1;
}
static bool condIsEvent(uint8_t c) { return c == C_EVERYN || c == C_COUNT || c == C_REJECT || c == C_INC || c == C_BATCHDONE || c == C_SHIFT || c == C_DIUP || c == C_DIDN || c == C_FIRST; }
static String slugify(const String &s) {
  String o; bool dash = false;
  for (size_t i = 0; i < s.length() && o.length() < 30; i++) {
    char c = tolower((unsigned char)s[i]);
    if (isalnum((unsigned char)c)) { o += c; dash = false; }
    else if (!dash && o.length()) { o += '-'; dash = true; }
  }
  while (o.endsWith("-")) o.remove(o.length() - 1);
  return o.length() ? o : String("rectrofit");
}
const char *stateName(SysState s) { return s == ST_RUNNING ? "RUNNING" : (s == ST_IDLE ? "IDLE" : "STOPPED"); }
const char *stateLower(SysState s) { return s == ST_RUNNING ? "running" : (s == ST_IDLE ? "idle" : "stopped"); }

// tiny JSON helpers (ArduinoJson ke bina)
static int jsonFindKey(const String &b, const char *key, int from) {
  String k = "\""; k += key; k += "\"";
  int i = b.indexOf(k, from); if (i < 0) return -1;
  i = b.indexOf(':', i + k.length()); if (i < 0) return -1;
  i++; while (i < (int)b.length() && (b[i] == ' ' || b[i] == '\n' || b[i] == '\r' || b[i] == '\t')) i++;
  return i;
}
// "a.b.c" path -> value text (string bina quotes, number/bool jaisa hai)
static String jsonPath(const String &b, const String &path) {
  int from = 0, start = 0;
  while (true) {
    int dot = path.indexOf('.', start);
    String k = dot < 0 ? path.substring(start) : path.substring(start, dot);
    k.trim();
    int i = jsonFindKey(b, k.c_str(), from);
    if (i < 0) return "";
    if (dot < 0) {
      if (b[i] == '"') { int e = b.indexOf('"', i + 1); return e > 0 ? b.substring(i + 1, e) : String(""); }
      int e = i; while (e < (int)b.length() && b[e] != ',' && b[e] != '}' && b[e] != ']') e++;
      String r = b.substring(i, e); r.trim(); return r;
    }
    from = i; start = dot + 1;
  }
}
static bool inList(const String &v, const String &list) {
  int s = 0, n = list.length();
  while (s <= n) {
    int c = list.indexOf(',', s); if (c < 0) c = n;
    String t = list.substring(s, c); t.trim(); t.toLowerCase();
    if (t.length() && t == v) return true;
    s = c + 1;
  }
  return false;
}
static int8_t mapStatus(String v, const String &run, const String &idle, const String &stop) {
  v.trim(); v.toLowerCase();
  if (!v.length()) return -1;
  if (inList(v, run))  return ST_RUNNING;
  if (inList(v, stop)) return ST_STOPPED;
  if (inList(v, idle)) return ST_IDLE;
  return -1;
}

// ==================== CONFIG (Preferences "ucfg") ====================
void cfgDefaults() {
  cfg.id = "NEW01"; cfg.name = "NEW MACHINE"; cfg.type = "cnc"; cfg.site = "EKC";
  cfg.board = 1; cfg.wifiEn = true; cfg.outCh = 1;
  cfg.senEn = 0x07; cfg.senInv = 0;
  for (int i = 0; i < NSEN; i++) { cfg.deb[i] = 30; cfg.sn[i] = "S" + String(i + 1); }
  cfg.estopDi = -1; cfg.powerDi = -1;
  cfg.nStep = 3;
  cfg.st[0] = {"Entry",   "100-----", 0, 300};    // S1 ON  S2 OFF S3 OFF   (5 min me process shuru na ho = cancel)
  cfg.st[1] = {"Process", "110-----", 0, 900};    // S1 ON  S2 ON  S3 OFF   (~3 min; 15 min se zyada = cancel)
  cfg.st[2] = {"Exit",    "011-----", 0, 0};      // S1 OFF S2 ON  S3 ON    -> COUNT +1
  for (int s = 3; s < NSTEP; s++) cfg.st[s] = {"Step " + String(s + 1), "--------", 0, 0};
  cfg.gapMs = 1000; cfg.cycMinS = 0; cfg.rstOffS = 0; cfg.restart = true;
  cfg.stSrc = 0; cfg.stUrl = ""; cfg.stKey = "status";
  cfg.stRun = "running,run,1,true,on"; cfg.stIdle = "idle,0,false,wait,ready";
  cfg.stStop = "stopped,stop,off,poweroff,power_off,down,fault,error";
  cfg.stPollMs = 2000; cfg.stStaleS = 15; cfg.stStabS = 5; cfg.stFb = 3; cfg.runHoldS = 60; cfg.offStopS = 0;
  cfg.apiOn = false; cfg.apiUrl = "http://192.168.2.10:5000/api/v1/ingest"; cfg.apiKey = "ekcpasspass@321";
  cfg.apiLabel = "EKC API"; cfg.apiFmt = 2; cfg.apiSec = 30; cfg.apiQ = true; cfg.bpw = OTA_PASSWORD;
  for (int i = 0; i < NSEN; i++) cfg.fn[i] = FN_NONE;
  cfg.bOn = false; cfg.aName = "Line A"; cfg.bName = "Line B"; cfg.nStepB = 2;
  for (int s = 0; s < NSTEP; s++) cfg.stB[s] = {"Step " + String(s + 1), "--------", 0, 0};
  cfg.target = 0; cfg.batch = 0; cfg.bAuto = true; cfg.idealDs = 0;
  cfg.alStuckS = 0; cfg.alDeadM = 0; cfg.alCycS = 0; cfg.alInc = 0; cfg.alBz = true; cfg.estopOff = true;
  for (int r = 0; r < NRULE; r++) cfg.rule[r] = {false, C_NONE, 0, C_NONE, 0, 0, 0, 0, A_NONE, 0, 0, ""};
  cfg.hrTgt = 0;
  for (int i = 0; i < NPART; i++) cfg.part[i] = {"", 0, 0, 0, 0};
  for (int i = 0; i < NMNT; i++) cfg.mnt[i] = {"", 0, 0};
  cfg.tgOn = false; cfg.tgTok = ""; cfg.tgChat = "";
  cfg.mlOn = false; cfg.mlHost = "smtp.gmail.com"; cfg.mlPort = 465; cfg.mlUser = ""; cfg.mlPass = ""; cfg.mlTo = "";
  cfg.phStop = 15; cfg.phAlm = true; cfg.phTgt = 80; cfg.phSh = true;
  cfg.mbMode = 0; cfg.mbIp = ""; cfg.mbPort = 502; cfg.mbUid = 1; cfg.mbBaud = 9600; cfg.mbFmt = 0;   // U2.5
  cfg.mbPoll = 1000; cfg.mbTmo = 1000; cfg.mbApi = false; cfg.mbAlm = true; cfg.stTag = 0;
  for (int i = 0; i < NTAG; i++) tagParse(cfg.tag[i], "");
  cfg.cldOn = false; cfg.cldUrl = ""; cfg.cldSer = ""; cfg.cldKey = ""; cfg.cldDo = 0; cfg.cldInv = false;   // U2.6
}

// U2.3: part = "naam,ideal (0.1 s),shift target,batch,ghanta target"   maintenance = "naam,type,limit"
static int csvSplit(const String &s, String *f, int nmax) {
  int n = 0, a = 0;
  while (n < nmax) { int b = s.indexOf(',', a); if (b < 0) { f[n++] = s.substring(a); break; } f[n++] = s.substring(a, b); a = b + 1; }
  return n;
}
static String txtField(String v) { v.replace(",", " "); return cleanTxt(v, 20); }
void partParse(PartCfg &p, const String &s) {
  String f[5]; int n = csvSplit(s, f, 5);
  p.name = n > 0 ? txtField(f[0]) : String();
  if (!p.name.length()) { p.idealDs = 0; p.target = 0; p.batch = 0; p.hrTgt = 0; return; }
  p.idealDs = n > 1 ? clampU(f[1], 0, 60000) : 0;
  long t = n > 2 ? f[2].toInt() : 0; p.target = t < 0 ? 0 : (t > 10000000 ? 10000000 : t);
  p.batch = n > 3 ? clampU(f[3], 0, 60000) : 0;
  p.hrTgt = n > 4 ? clampU(f[4], 0, 60000) : 0;
}
String partStr(const PartCfg &p) { return p.name + "," + String(p.idealDs) + "," + String(p.target) + "," + String(p.batch) + "," + String(p.hrTgt); }
void mntParse(MntCfg &m, const String &s) {
  String f[3]; int n = csvSplit(s, f, 3);
  m.name = n > 0 ? txtField(f[0]) : String();
  int t = n > 1 ? f[1].toInt() : 0; m.type = (t >= 0 && t <= 2) ? t : 0;
  long l = n > 2 ? f[2].toInt() : 0; m.lim = l < 0 ? 0 : (l > 10000000 ? 10000000 : l);
  if (m.type == 2 && m.lim > 100000) m.lim = 100000;
  if (!m.name.length()) { m.type = 0; m.lim = 0; }
}
String mntStr(const MntCfg &m) { return m.name + "," + String(m.type) + "," + String(m.lim); }

// U2.5: PLC tag = "naam,area,address[.bit],type,swap,scale,unit,neeche,upar"   (jaise "Temp,3,100,3,0,0.1,C,,80")
String dblStr(double v) {                         // 6 dashamlav tak, peeche ke 0 hatao (Studio bhi aise hi likhta hai)
  if (isnan(v) || isinf(v)) return String("0");
  char b[40]; snprintf(b, sizeof(b), "%.6f", v);
  char *p = b + strlen(b) - 1;
  while (p > b && *p == '0') *p-- = 0;
  if (*p == '.') *p = 0;
  if (!strcmp(b, "-0")) return String("0");
  return String(b);
}
static double numClamp(double v, double lim) { if (isnan(v) || isinf(v)) return 0; return v > lim ? lim : (v < -lim ? -lim : v); }
void tagParse(MbTag &t, const String &s) {
  String f[9]; int n = csvSplit(s, f, 9);
  for (int i = 0; i < n; i++) f[i].trim();
  int a = n > 1 ? f[1].toInt() : 0;
  t.area = (a >= 1 && a <= 4) ? a : 0;
  t.name = ""; t.unit = ""; t.addr = 0; t.bit = 255; t.type = 2; t.swap = false; t.mul = 1; t.hasLo = t.hasHi = false; t.lo = t.hi = 0;
  if (!t.area) return;                            // area off = khaali tag
  t.name = n > 0 ? cleanTxt(f[0], 16) : String(); t.name.replace(",", " ");
  String ad = n > 2 ? f[2] : String(); int dot = ad.indexOf('.');
  long av = (dot >= 0 ? ad.substring(0, dot) : ad).toInt(); t.addr = av < 0 ? 0 : (av > 65535 ? 65535 : av);
  if (dot >= 0 && (int)ad.length() > dot + 1) { int b = ad.substring(dot + 1).toInt(); if (b >= 0 && b <= 15) t.bit = b; }
  int ty = n > 3 ? f[3].toInt() : 0; t.type = (ty >= 1 && ty <= 6) ? ty : 2;
  t.swap = n > 4 && f[4].toInt() != 0;
  double m = (n > 5 && f[5].length()) ? atof(f[5].c_str()) : 1.0;
  t.mul = (fabs(m) >= 0.000001 && fabs(m) <= 1000000.0) ? m : 1.0;
  t.unit = n > 6 ? cleanTxt(f[6], 8) : String(); t.unit.replace(",", " ");
  t.hasLo = n > 7 && f[7].length(); t.lo = t.hasLo ? numClamp(atof(f[7].c_str()), 1e9) : 0;
  t.hasHi = n > 8 && f[8].length(); t.hi = t.hasHi ? numClamp(atof(f[8].c_str()), 1e9) : 0;
  if (t.area <= 2) { t.type = 1; t.bit = 255; }   // coil / DI = sirf ON / OFF
  if (t.type != 1) t.bit = 255;
  if (t.type == 1) t.mul = 1;
  if (t.type < 4) t.swap = false;
}
String tagStr(const MbTag &t) {
  if (!t.area) return ",0,0,2,0,1,,,";
  String a = String(t.addr); if (t.type == 1 && t.bit <= 15) a += "." + String(t.bit);
  return t.name + "," + String(t.area) + "," + a + "," + String(t.type) + "," + String(t.swap ? 1 : 0) + "," + dblStr(t.mul) + "," + t.unit + "," +
         (t.hasLo ? dblStr(t.lo) : String()) + "," + (t.hasHi ? dblStr(t.hi) : String());
}

// U2.4: "a, b; c" -> "a,b,c" (n tak)
static int listSplit(const String &s, String *out, int nmax) {
  int n = 0; String cur;
  for (size_t i = 0; i <= s.length() && n < nmax; i++) {
    char c = i < s.length() ? s[i] : ',';
    if (c == ',' || c == ';' || c == ' ') { cur.trim(); if (cur.length()) out[n++] = cur; cur = ""; }
    else cur += c;
  }
  return n;
}
static String cleanList(const String &v, unsigned int maxLen) {
  String a[3]; int n = listSplit(v, a, 3); String o;
  for (int i = 0; i < n; i++) { String t = cleanTxt(a[i], maxLen); if (!t.length()) continue; if (o.length()) o += ","; o += t; }
  return o;
}
static bool tgTokValid(const String &v) {          // 123456789:AAH...  (BotFather)
  if (v.length() < 30 || v.length() > 64 || v.indexOf(':') < 5) return false;
  for (size_t i = 0; i < v.length(); i++) { char c = v[i]; if (!isalnum((unsigned char)c) && c != ':' && c != '_' && c != '-') return false; }
  return true;
}
static String pGetS(Preferences &p, const char *k, const String &d) { return p.isKey(k) ? p.getString(k, d) : d; }
static void pPutS(Preferences &p, const char *k, const String &v) { if (p.isKey(k) ? p.getString(k, "") != v : v.length() > 0) p.putString(k, v); }
void cfgLoad() {
  cfgDefaults();
  Preferences &p = pcfg;
  cfg.id    = p.getString("id", cfg.id);       cfg.name = p.getString("name", cfg.name);
  cfg.type  = p.getString("type", cfg.type);   cfg.site = p.getString("site", cfg.site);
  cfg.board = p.getUChar("board", cfg.board);  cfg.wifiEn = p.getBool("wifi", cfg.wifiEn);
  cfg.outCh = p.getUChar("outch", cfg.outCh);
  cfg.senEn = p.getUChar("sen", cfg.senEn);    cfg.senInv = p.getUChar("seninv", cfg.senInv);
  for (int i = 0; i < NSEN; i++) {
    char k[8];
    snprintf(k, sizeof(k), "deb%d", i); cfg.deb[i] = p.getUShort(k, cfg.deb[i]);
    snprintf(k, sizeof(k), "sn%d", i);  cfg.sn[i]  = p.getString(k, cfg.sn[i]);
  }
  cfg.estopDi = p.getChar("estop", cfg.estopDi); cfg.powerDi = p.getChar("power", cfg.powerDi);
  cfg.nStep = p.getUChar("nstep", cfg.nStep);
  for (int s = 0; s < NSTEP; s++) {
    char k[8];
    snprintf(k, sizeof(k), "sx%d", s);  cfg.st[s].name = p.getString(k, cfg.st[s].name);
    snprintf(k, sizeof(k), "sp%d", s);  cfg.st[s].pat  = p.getString(k, cfg.st[s].pat);
    snprintf(k, sizeof(k), "smn%d", s); cfg.st[s].minS = p.getUShort(k, cfg.st[s].minS);
    snprintf(k, sizeof(k), "smx%d", s); cfg.st[s].maxS = p.getUShort(k, cfg.st[s].maxS);
  }
  cfg.gapMs = p.getUShort("gap", cfg.gapMs);   cfg.cycMinS = p.getUShort("cycmin", cfg.cycMinS);
  cfg.rstOffS = p.getUShort("rstoff", cfg.rstOffS); cfg.restart = p.getBool("restart", cfg.restart);
  cfg.stSrc = p.getUChar("stsrc", cfg.stSrc);  cfg.stUrl = p.getString("sturl", cfg.stUrl);
  cfg.stKey = p.getString("stkey", cfg.stKey); cfg.stRun = p.getString("strun", cfg.stRun);
  cfg.stIdle = p.getString("stidle", cfg.stIdle); cfg.stStop = p.getString("ststop", cfg.stStop);
  cfg.stPollMs = p.getUShort("stpoll", cfg.stPollMs); cfg.stStaleS = p.getUShort("ststale", cfg.stStaleS);
  cfg.stStabS = p.getUShort("ststab", cfg.stStabS);   cfg.stFb = p.getUChar("stfb", cfg.stFb);
  cfg.runHoldS = p.getUShort("runhold", cfg.runHoldS); cfg.offStopS = p.getUShort("offstop", cfg.offStopS);
  cfg.apiOn = p.getBool("api", cfg.apiOn);     cfg.apiUrl = p.getString("apiurl", cfg.apiUrl);
  cfg.apiKey = p.getString("apikey", cfg.apiKey); cfg.apiLabel = p.getString("apilabel", cfg.apiLabel);
  cfg.apiFmt = p.getUChar("apifmt", cfg.apiFmt); cfg.apiSec = p.getUShort("apisec", cfg.apiSec);
  cfg.apiQ = p.getBool("apiq", cfg.apiQ); cfg.bpw = p.getString("bpw", cfg.bpw); if (!pwValid(cfg.bpw)) cfg.bpw = OTA_PASSWORD;
  // U2.0
  for (int i = 0; i < NSEN; i++) { char k[8]; snprintf(k, sizeof(k), "fn%d", i); cfg.fn[i] = p.getUChar(k, cfg.fn[i]); if (cfg.fn[i] > FN_MAX) cfg.fn[i] = FN_NONE; }
  cfg.bOn = p.getBool("bon", cfg.bOn); cfg.aName = p.getString("aname", cfg.aName); cfg.bName = p.getString("bname", cfg.bName);
  cfg.nStepB = p.getUChar("bnstep", cfg.nStepB);
  for (int s = 0; s < NSTEP; s++) {
    char k[8];
    snprintf(k, sizeof(k), "bsx%d", s);  cfg.stB[s].name = p.getString(k, cfg.stB[s].name);
    snprintf(k, sizeof(k), "bsp%d", s);  cfg.stB[s].pat  = cleanPat(p.getString(k, cfg.stB[s].pat));
    snprintf(k, sizeof(k), "bsmn%d", s); cfg.stB[s].minS = p.getUShort(k, cfg.stB[s].minS);
    snprintf(k, sizeof(k), "bsmx%d", s); cfg.stB[s].maxS = p.getUShort(k, cfg.stB[s].maxS);
  }
  if (cfg.nStepB < 1 || cfg.nStepB > NSTEP) cfg.nStepB = 2;
  cfg.target = p.getUInt("target", cfg.target); cfg.batch = p.getUShort("batch", cfg.batch); cfg.bAuto = p.getBool("bauto", cfg.bAuto);
  cfg.idealDs = p.getUShort("ideal", cfg.idealDs);
  cfg.alStuckS = p.getUShort("alstuck", cfg.alStuckS); cfg.alDeadM = p.getUShort("aldead", cfg.alDeadM);
  cfg.alCycS = p.getUShort("alcyc", cfg.alCycS); cfg.alInc = p.getUShort("alinc", cfg.alInc);
  cfg.alBz = p.getBool("albz", cfg.alBz); cfg.estopOff = p.getBool("estopoff", cfg.estopOff);
  for (int r = 0; r < NRULE; r++) { char k[6]; snprintf(k, sizeof(k), "r%d", r); String s = p.getString(k, ""); if (s.length()) ruleParse(cfg.rule[r], s); }
  // U2.3
  cfg.hrTgt = p.getUShort("hrtgt", cfg.hrTgt);
  for (int i = 0; i < NPART; i++) { char k[6]; snprintf(k, sizeof(k), "pt%d", i); if (p.isKey(k)) partParse(cfg.part[i], p.getString(k, "")); }
  for (int i = 0; i < NMNT; i++)  { char k[6]; snprintf(k, sizeof(k), "mt%d", i); if (p.isKey(k)) mntParse(cfg.mnt[i], p.getString(k, "")); }
  // U2.4
  cfg.tgOn = p.getBool("tgon", cfg.tgOn); cfg.tgTok = pGetS(p, "tgtok", cfg.tgTok); cfg.tgChat = pGetS(p, "tgchat", cfg.tgChat);
  cfg.mlOn = p.getBool("mlon", cfg.mlOn); cfg.mlHost = pGetS(p, "mlhost", cfg.mlHost); cfg.mlPort = p.getUShort("mlport", cfg.mlPort);
  cfg.mlUser = pGetS(p, "mluser", cfg.mlUser); cfg.mlPass = pGetS(p, "mlpass", cfg.mlPass); cfg.mlTo = pGetS(p, "mlto", cfg.mlTo);
  cfg.phStop = p.getUShort("phstop", cfg.phStop); cfg.phAlm = p.getBool("phalm", cfg.phAlm); cfg.phTgt = p.getUChar("phtgt", cfg.phTgt); cfg.phSh = p.getBool("phsh", cfg.phSh);
  if (!cfg.mlPort) cfg.mlPort = 465;
  if (cfg.phTgt > 100) cfg.phTgt = 100;
  // U2.5
  cfg.mbMode = p.getUChar("mbmode", cfg.mbMode); cfg.mbIp = pGetS(p, "mbip", cfg.mbIp); cfg.mbPort = p.getUShort("mbport", cfg.mbPort);
  cfg.mbUid = p.getUChar("mbuid", cfg.mbUid); cfg.mbBaud = p.getUInt("mbbaud", cfg.mbBaud); cfg.mbFmt = p.getUChar("mbfmt", cfg.mbFmt);
  cfg.mbPoll = p.getUShort("mbpoll", cfg.mbPoll); cfg.mbTmo = p.getUShort("mbtmo", cfg.mbTmo);
  cfg.mbApi = p.getBool("mbapi", cfg.mbApi); cfg.mbAlm = p.getBool("mbalm", cfg.mbAlm); cfg.stTag = p.getUChar("sttag", cfg.stTag);
  for (int i = 0; i < NTAG; i++) { char k[8]; snprintf(k, sizeof(k), "mbt%d", i); if (p.isKey(k)) tagParse(cfg.tag[i], p.getString(k, "")); }
  if (cfg.mbMode > 2) cfg.mbMode = 0;
  if (cfg.mbFmt > 3) cfg.mbFmt = 0;
  if (cfg.mbBaud < 1200 || cfg.mbBaud > 115200) cfg.mbBaud = 9600;
  if (cfg.mbPoll < 100) cfg.mbPoll = 100;
  if (cfg.mbTmo < 50 || cfg.mbTmo > 5000) cfg.mbTmo = 1000;
  if (!cfg.mbPort) cfg.mbPort = 502;
  if (cfg.stTag > NTAG) cfg.stTag = 0;
  if (cfg.stSrc > 2) cfg.stSrc = 0;
  // U2.6
  cfg.cldOn = p.getBool("cldon", cfg.cldOn); cfg.cldUrl = pGetS(p, "cldurl", cfg.cldUrl); cfg.cldSer = pGetS(p, "cldser", cfg.cldSer);
  cfg.cldKey = pGetS(p, "cldkey", cfg.cldKey); cfg.cldDo = p.getUChar("clddo", cfg.cldDo); cfg.cldInv = p.getBool("cldinv", cfg.cldInv);
  if (cfg.cldDo > 8) cfg.cldDo = 0;
  // U3.3: registered = hamesha portal se juda; khaali / purana office LAN URL = Render
  if (cfg.cldUrl == CLD_LEGACY_URL) cfg.cldUrl = CLD_DEFAULT_URL;
  if (cfg.cldSer.length() && cfg.cldKey.length()) { cfg.cldOn = true; if (cfg.cldUrl.length() < 10) cfg.cldUrl = CLD_DEFAULT_URL; }
  // sanity
  if (cfg.nStep < 1 || cfg.nStep > NSTEP) cfg.nStep = 3;
  for (int s = 0; s < NSTEP; s++) cfg.st[s].pat = cleanPat(cfg.st[s].pat);
  if (cfg.outCh > 8) cfg.outCh = 0;
  if (cfg.estopDi < -1 || cfg.estopDi > 7) cfg.estopDi = -1;
  if (cfg.powerDi < -1 || cfg.powerDi > 7) cfg.powerDi = -1;
  if (cfg.stPollMs < 500) cfg.stPollMs = 500;
  if (cfg.apiSec < 5) cfg.apiSec = 5;
  if (cfg.apiFmt != 1 && cfg.apiFmt != 2) cfg.apiFmt = 2;
  if (cfg.id.length() == 0) cfg.id = "NEW01";
  if (cfg.name.length() == 0) cfg.name = cfg.id;
}

void cfgSaveAll() {
  Preferences &p = pcfg;
  p.putString("id", cfg.id); p.putString("name", cfg.name); p.putString("type", cfg.type); p.putString("site", cfg.site);
  p.putUChar("board", cfg.board); p.putBool("wifi", cfg.wifiEn); p.putUChar("outch", cfg.outCh);
  p.putUChar("sen", cfg.senEn); p.putUChar("seninv", cfg.senInv);
  for (int i = 0; i < NSEN; i++) {
    char k[8];
    snprintf(k, sizeof(k), "deb%d", i); p.putUShort(k, cfg.deb[i]);
    snprintf(k, sizeof(k), "sn%d", i);  p.putString(k, cfg.sn[i]);
  }
  p.putChar("estop", cfg.estopDi); p.putChar("power", cfg.powerDi);
  p.putUChar("nstep", cfg.nStep);
  for (int s = 0; s < NSTEP; s++) {
    char k[8];
    snprintf(k, sizeof(k), "sx%d", s);  p.putString(k, cfg.st[s].name);
    snprintf(k, sizeof(k), "sp%d", s);  p.putString(k, cfg.st[s].pat);
    snprintf(k, sizeof(k), "smn%d", s); p.putUShort(k, cfg.st[s].minS);
    snprintf(k, sizeof(k), "smx%d", s); p.putUShort(k, cfg.st[s].maxS);
  }
  p.putUShort("gap", cfg.gapMs); p.putUShort("cycmin", cfg.cycMinS); p.putUShort("rstoff", cfg.rstOffS); p.putBool("restart", cfg.restart);
  p.putUChar("stsrc", cfg.stSrc); p.putString("sturl", cfg.stUrl); p.putString("stkey", cfg.stKey);
  p.putString("strun", cfg.stRun); p.putString("stidle", cfg.stIdle); p.putString("ststop", cfg.stStop);
  p.putUShort("stpoll", cfg.stPollMs); p.putUShort("ststale", cfg.stStaleS); p.putUShort("ststab", cfg.stStabS);
  p.putUChar("stfb", cfg.stFb); p.putUShort("runhold", cfg.runHoldS); p.putUShort("offstop", cfg.offStopS);
  p.putBool("api", cfg.apiOn); p.putString("apiurl", cfg.apiUrl); p.putString("apikey", cfg.apiKey);
  p.putString("apilabel", cfg.apiLabel); p.putUChar("apifmt", cfg.apiFmt); p.putUShort("apisec", cfg.apiSec);
  p.putBool("apiq", cfg.apiQ); if (p.getString("bpw", "") != cfg.bpw) p.putString("bpw", cfg.bpw);
  // U2.0
  for (int i = 0; i < NSEN; i++) { char k[8]; snprintf(k, sizeof(k), "fn%d", i); p.putUChar(k, cfg.fn[i]); }
  p.putBool("bon", cfg.bOn); p.putString("aname", cfg.aName); p.putString("bname", cfg.bName); p.putUChar("bnstep", cfg.nStepB);
  for (int s = 0; s < NSTEP; s++) {
    char k[8];
    snprintf(k, sizeof(k), "bsx%d", s);  p.putString(k, cfg.stB[s].name);
    snprintf(k, sizeof(k), "bsp%d", s);  p.putString(k, cfg.stB[s].pat);
    snprintf(k, sizeof(k), "bsmn%d", s); p.putUShort(k, cfg.stB[s].minS);
    snprintf(k, sizeof(k), "bsmx%d", s); p.putUShort(k, cfg.stB[s].maxS);
  }
  p.putUInt("target", cfg.target); p.putUShort("batch", cfg.batch); p.putBool("bauto", cfg.bAuto); p.putUShort("ideal", cfg.idealDs);
  p.putUShort("alstuck", cfg.alStuckS); p.putUShort("aldead", cfg.alDeadM); p.putUShort("alcyc", cfg.alCycS); p.putUShort("alinc", cfg.alInc);
  p.putBool("albz", cfg.alBz); p.putBool("estopoff", cfg.estopOff);
  for (int r = 0; r < NRULE; r++) {
    char k[6]; snprintf(k, sizeof(k), "r%d", r);
    const RuleCfg &R = cfg.rule[r];
    if (!R.en && R.c1 == C_NONE && R.act == A_NONE && !R.name.length()) { if (p.isKey(k)) p.remove(k); }   // khaali rule = flash me jagah nahi
    else p.putString(k, ruleStr(R));
  }
  // U2.3 (khaali = flash me jagah nahi)
  p.putUShort("hrtgt", cfg.hrTgt);
  for (int i = 0; i < NPART; i++) {
    char k[6]; snprintf(k, sizeof(k), "pt%d", i);
    if (!cfg.part[i].name.length()) { if (p.isKey(k)) p.remove(k); }
    else { String v = partStr(cfg.part[i]); if (!p.isKey(k) || p.getString(k, "") != v) p.putString(k, v); }
  }
  for (int i = 0; i < NMNT; i++) {
    char k[6]; snprintf(k, sizeof(k), "mt%d", i);
    if (!cfg.mnt[i].name.length() && !cfg.mnt[i].type) { if (p.isKey(k)) p.remove(k); }
    else { String v = mntStr(cfg.mnt[i]); if (!p.isKey(k) || p.getString(k, "") != v) p.putString(k, v); }
  }
  // U2.4 (string sirf badla ho to)
  p.putBool("tgon", cfg.tgOn); p.putBool("mlon", cfg.mlOn); p.putUShort("mlport", cfg.mlPort);
  p.putUShort("phstop", cfg.phStop); p.putBool("phalm", cfg.phAlm); p.putUChar("phtgt", cfg.phTgt); p.putBool("phsh", cfg.phSh);
  pPutS(p, "tgtok", cfg.tgTok); pPutS(p, "tgchat", cfg.tgChat); pPutS(p, "mlhost", cfg.mlHost);
  pPutS(p, "mluser", cfg.mlUser); pPutS(p, "mlpass", cfg.mlPass); pPutS(p, "mlto", cfg.mlTo);
  // U2.5 (khaali tag = flash me jagah nahi)
  p.putUChar("mbmode", cfg.mbMode); pPutS(p, "mbip", cfg.mbIp); p.putUShort("mbport", cfg.mbPort); p.putUChar("mbuid", cfg.mbUid);
  p.putUInt("mbbaud", cfg.mbBaud); p.putUChar("mbfmt", cfg.mbFmt); p.putUShort("mbpoll", cfg.mbPoll); p.putUShort("mbtmo", cfg.mbTmo);
  p.putBool("mbapi", cfg.mbApi); p.putBool("mbalm", cfg.mbAlm); p.putUChar("sttag", cfg.stTag);
  for (int i = 0; i < NTAG; i++) {
    char k[8]; snprintf(k, sizeof(k), "mbt%d", i);
    if (!cfg.tag[i].area) { if (p.isKey(k)) p.remove(k); }
    else { String v = tagStr(cfg.tag[i]); if (!p.isKey(k) || p.getString(k, "") != v) p.putString(k, v); }
  }
  // U2.6 (string sirf badla ho to)
  if (p.getBool("cldon", false) != cfg.cldOn) p.putBool("cldon", cfg.cldOn);
  pPutS(p, "cldurl", cfg.cldUrl); pPutS(p, "cldser", cfg.cldSer); pPutS(p, "cldkey", cfg.cldKey);
  if (p.getUChar("clddo", 0) != cfg.cldDo) p.putUChar("clddo", cfg.cldDo);
  if (p.getBool("cldinv", false) != cfg.cldInv) p.putBool("cldinv", cfg.cldInv);
}

// Steps ke pattern se bit-masks (estop / power DI count logic me kabhi nahi)
// Line A = COUNT sensors (fn != LINEB), Line B = sirf "Line B" wale sensors
void cfgCompile() {
  countMask = 0;
  ln[0].st = cfg.st;  ln[0].n = cfg.nStep;
  ln[1].st = cfg.stB; ln[1].n = cfg.bOn ? cfg.nStepB : 0;
  for (int L = 0; L < NLINE; L++) {
    SeqLine &q = ln[L]; q.mask = 0;
    for (int s = 0; s < NSTEP; s++) {
      uint8_t c = 0, w = 0;
      const String &pt = q.st[s].pat;
      for (int i = 0; i < NSEN && i < (int)pt.length(); i++) {
        if (!(cfg.senEn & (1 << i))) continue;
        if (i == cfg.estopDi || i == cfg.powerDi) continue;
        if ((cfg.fn[i] == FN_LINEB) != (L == 1)) continue;
        if (pt[i] == '1') { c |= (1 << i); w |= (1 << i); }
        else if (pt[i] == '0') c |= (1 << i);
      }
      q.care[s] = c; q.want[s] = w;
      if (s < q.n) q.mask |= c;
    }
    countMask |= q.mask;
  }
  // rules jin DO ko chalate hain (in par manual / api ON-OFF nahi)
  ruleOutMask = 0; mUse = 0; cUse = 0;
  uint8_t latchUse = 0; uint16_t mLatchUse = 0;
  for (int r = 0; r < NRULE; r++) {
    const RuleCfg &R = cfg.rule[r];
    if (!R.en) continue;
    if (R.out >= 1 && actIsDo(R.act)) { ruleOutMask |= (1 << (R.out - 1)); if (R.act == A_SET || R.act == A_TOG) latchUse |= (1 << (R.out - 1)); }
    if (R.out >= 1 && actIsMem(R.act)) { mUse |= (1 << (R.out - 1)); if (R.act == A_MSET || R.act == A_MTOG) mLatchUse |= (1 << (R.out - 1)); }
    if (R.out >= 1 && actIsCtr(R.act)) cUse |= (1 << (R.out - 1));
    for (int k = 0; k < 2; k++) {
      uint8_t c = k ? (R.op ? R.c2 : (uint8_t)C_NONE) : R.c1; uint32_t a = k ? R.a2 : R.a1;
      if ((c == C_MON || c == C_MOFF) && a < NMEM) mUse |= (1 << a);
      if (c == C_CGE && a / 10000 < NCTR) cUse |= (1 << (a / 10000));
    }
  }
  latchMask &= latchUse; mLatch &= mLatchUse;      // jis latch ko ab koi rule SET nahi karta woh OFF (warna hamesha ON reh jata)
  hostStr = slugify(cfg.name);
  apStr = cfg.name.length() ? cfg.name.substring(0, 32) : String("RECTROFIT");
}

void shiftApplyTimes();
bool shiftSetTimes(const String &a, const String &b, const String &c);
void relayWrite(uint8_t ch, bool on);

// key=value ek setting. return 0 = unknown, 1 = ok, 2 = ok (reboot ke baad lagu)
bool cfgWifiChanged = false, cfgShiftChanged = false;
uint8_t cfgLastInv = 0;         // aakhri lagi hui senInv (badli to count cycle reset)
bool cfgDirty = false;          // setting RAM me badli par flash me save nahi (Live: ⇅ ulta) -> restart par purani
// U2.2: board password 6..32, bina space, sirf normal ASCII
bool pwValid(const String &v) {
  if (v.length() < 6 || v.length() > 32) return false;
  for (size_t i = 0; i < v.length(); i++) { char c = v[i]; if (c < 33 || c > 126) return false; }
  return true;
}
// 1 = sahi, 0 = galat, -1 = lock (5 galat ke baad 60 s)
int pwCheck(const String &p) {
  unsigned long now = millis();
  if (pwLockUntil) { if (now - pwLockUntil < 60000UL) return -1; pwLockUntil = 0; }   // 60 s lock (wrap-safe)
  const String &b = cfg.bpw;
  uint8_t d = (p.length() != b.length()) ? 1 : 0;
  for (size_t i = 0; i < p.length(); i++) d |= (uint8_t)(p[i] ^ b[i % b.length()]);
  if (!d) { pwBad = 0; pwLockUntil = 0; return 1; }
  if (++pwBad >= 5) { pwBad = 0; pwLockUntil = now | 1; addLog("Wrong password 5 times - 60 s lock"); Serial.println(F("[PW] 5 wrong -> 60 s lock")); }
  return 0;
}
// network handler: sahi password nahi to 401 / 429 bhej ke false
bool needPw() {
  int r = pwCheck(server.arg("pw"));
  if (r == 1) return true;
  if (r < 0) server.send(429, "application/json", "{\"ok\":false,\"auth\":1,\"err\":\"5 wrong passwords - wait 1 min\"}");
  else server.send(401, "application/json", "{\"ok\":false,\"auth\":1,\"err\":\"wrong password\"}");
  return false;
}
// ==================== U2.9: USB password ====================
bool usbAuthOk() { return usbAuthUntil && (long)(usbAuthUntil - millis()) > 0; }
void usbAuthOpen(const char *why) {
  usbAuthUntil = (millis() + USB_AUTH_MS) | 1UL;
  char m[64]; snprintf(m, sizeof(m), "USB unlocked (%s, 10 min)", why); addLog(m);
}
// USB par badlav wale command (padhna khula rehta hai, LAN jaisa)
bool usbNeedsAuth(const String &up) {
  static const char *const W[] = {"CFGSET ", "CFGSAVE", "SHIFTS ", "SHIFTRESET", "ETHCFG", "RESET", "PLC ", "REBOOT",
                                  "MNT RESET", "APIQ CLR", "ALERT TEST", "ALERT CLR", "EFUSE LOCK", "NET RESET", "NET SIM"};
  for (const char *w : W) if (up.startsWith(w)) return true;
  return false;
}
// portal super admin ka USB code: HMAC-SHA256(key = sha256hex(board key), "RFUSB|<serial>|<UTC hour>") -> 6 ank
String usbCodeFor(uint32_t hr) {
  if (cfg.cldKey.length() != 32 || !cfg.cldSer.length()) return "";
  uint8_t h[32];
  if (mbedtls_sha256((const unsigned char *)cfg.cldKey.c_str(), cfg.cldKey.length(), h, 0) != 0) return "";
  char kh[65]; for (int i = 0; i < 32; i++) snprintf(kh + 2 * i, 3, "%02x", h[i]);
  String msg = "RFUSB|" + cfg.cldSer + "|" + String((unsigned long)hr);
  uint8_t mac[32];
  if (mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), (const unsigned char *)kh, 64,
                      (const unsigned char *)msg.c_str(), msg.length(), mac) != 0) return "";
  uint32_t v = (((uint32_t)mac[0] << 24) | ((uint32_t)mac[1] << 16) | ((uint32_t)mac[2] << 8) | mac[3]) % 1000000UL;
  char o[8]; snprintf(o, sizeof(o), "%06lu", (unsigned long)v); return String(o);
}
bool usbCodeOk(const String &c) {
  if (c.length() != 6 || c == usbCodeUsed) return false;
  for (size_t i = 0; i < 6; i++) if (!isDigit((unsigned char)c[i])) return false;
  time_t t = time(nullptr); if (t < 1700000000) return false;          // ghadi nahi = code nahi jaanch sakte
  uint32_t hr = (uint32_t)(t / 3600);
  String a = usbCodeFor(hr), b = usbCodeFor(hr - 1);
  return a.length() && (c == a || c == b);
}
// U2.9: USB lock (eFuse) — 0 = khula, 1 = poora lock, 2 = aadha (kuch hi fuse jale; dobara LOCK se poora)
int usbLockState() {
  int n = (esp_efuse_read_field_bit(ESP_EFUSE_DIS_DOWNLOAD_MODE) ? 1 : 0) + (esp_efuse_read_field_bit(ESP_EFUSE_DIS_USB_JTAG) ? 1 : 0) +
          (esp_efuse_read_field_bit(ESP_EFUSE_DIS_PAD_JTAG) ? 1 : 0);
  return n == 3 ? 1 : (n ? 2 : 0);
}
// HAMESHA KE LIYE: ROM download mode (USB + UART) band = esptool / Arduino IDE se flash / erase / read nahi; JTAG band.
// App ka USB serial (Studio, U2.9 password ke saath) aur signed OTA chalte rehte hain. DIS_USB_SERIAL_JTAG kabhi nahi.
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
// U2.6: lock chahiye? portal ne bola, ya board ki ghadi ke hisaab se warranty khatam (offline board bhi rukta hai)
bool cldLockWant() {
  if (cldLk) return true;
  uint32_t we = cldWEnd; time_t t = time(nullptr);
  return we && t > 1700000000 && (uint32_t)t > we;
}
int cfgSet(String k, String v) {
  k.trim(); k.toLowerCase(); v.trim();
  int i;
  if (k == "pw") return 1;
  if (k == "bpw")   { if (!pwValid(v)) return 3; if (v != cfg.bpw) { cfg.bpw = v; pwChanged = true; } return 1; }   // 3 = galat value
  if (k == "apiq")  { cfg.apiQ = v.toInt() != 0; return 1; }
  if (k == "id")    { v = cleanId(v); if (v.length()) cfg.id = v; return 2; }
  if (k == "name")  { v = cleanTxt(v, 32); if (v.length()) cfg.name = v; return 2; }
  if (k == "type")  { cfg.type = cleanTxt(v, 16); return 1; }
  if (k == "site")  { cfg.site = cleanTxt(v, 16); return 1; }
  if (k == "board") { cfg.board = v.toInt() ? 1 : 0; return 2; }
  if (k == "wifi")  { cfg.wifiEn = v.toInt() != 0; return 2; }
  if (k == "outch") { int c = v.toInt(); if (c < 0 || c > 8) c = 0; cfg.outCh = c; return 1; }   // outputsLoop() khud lagata hai
  if (k == "sen")    { cfg.senEn = (uint8_t)v.toInt(); return 1; }
  if (k == "seninv") { cfg.senInv = (uint8_t)v.toInt(); return 1; }
  if ((i = idxKey(k, "deb")) >= 0) { cfg.deb[i] = clampU(v, 2, 5000); return 1; }
  if ((i = idxKey(k, "sn")) >= 0)  { cfg.sn[i] = cleanTxt(v, 16); if (!cfg.sn[i].length()) cfg.sn[i] = "S" + String(i + 1); return 1; }
  if (k == "estop") { int d = v.toInt(); cfg.estopDi = (d >= 1 && d <= 8) ? d - 1 : -1; return 1; }
  if (k == "power") { int d = v.toInt(); cfg.powerDi = (d >= 1 && d <= 8) ? d - 1 : -1; return 1; }
  if (k == "nstep") { cfg.nStep = (uint8_t)clampU(v, 1, NSTEP); return 1; }
  if ((i = idxKey(k, "sx")) >= 0)  { cfg.st[i].name = cleanTxt(v, 20); return 1; }
  if ((i = idxKey(k, "sp")) >= 0)  { cfg.st[i].pat = cleanPat(v); return 1; }
  if ((i = idxKey(k, "smn")) >= 0) { cfg.st[i].minS = clampU(v, 0, 36000); return 1; }
  if ((i = idxKey(k, "smx")) >= 0) { cfg.st[i].maxS = clampU(v, 0, 36000); return 1; }
  if (k == "gap")     { cfg.gapMs = clampU(v, 0, 60000); return 1; }
  if (k == "cycmin")  { cfg.cycMinS = clampU(v, 0, 36000); return 1; }
  if (k == "rstoff")  { cfg.rstOffS = clampU(v, 0, 36000); return 1; }
  if (k == "restart") { cfg.restart = v.toInt() != 0; return 1; }
  if (k == "stsrc")   { cfg.stSrc = (v == "sensors" || v == "1") ? 1 : (v == "plc" || v == "2") ? 2 : 0; return 1; }
  if (k == "sturl")   { v = cleanTxt(v, 120); if (v.length() && !v.startsWith("http")) v = "http://" + v; cfg.stUrl = v; stUrlChanged = true; return 1; }
  if (k == "stkey")   { cfg.stKey = cleanTxt(v, 48); return 1; }
  if (k == "strun")   { cfg.stRun = cleanTxt(v, 96); return 1; }
  if (k == "stidle")  { cfg.stIdle = cleanTxt(v, 96); return 1; }
  if (k == "ststop")  { cfg.stStop = cleanTxt(v, 96); return 1; }
  if (k == "stpoll")  { cfg.stPollMs = clampU(v, 500, 60000); return 1; }
  if (k == "ststale") { cfg.stStaleS = clampU(v, 3, 3600); return 1; }
  if (k == "ststab")  { cfg.stStabS = clampU(v, 0, 600); return 1; }
  if (k == "stfb")    { cfg.stFb = (uint8_t)clampU(v, 0, 3); return 1; }
  if (k == "runhold") { cfg.runHoldS = clampU(v, 1, 36000); return 1; }
  if (k == "offstop") { cfg.offStopS = clampU(v, 0, 36000); return 1; }
  if (k == "api")      { cfg.apiOn = v.toInt() != 0; return 1; }
  if (k == "apiurl")   { cfg.apiUrl = cleanTxt(v, 120); return 1; }
  if (k == "apikey")   { cfg.apiKey = cleanTxt(v, 64); return 1; }
  if (k == "apilabel") { cfg.apiLabel = cleanTxt(v, 40); return 1; }
  if (k == "apifmt")   { cfg.apiFmt = v.toInt() == 1 ? 1 : 2; return 1; }
  if (k == "apisec")   { cfg.apiSec = clampU(v, 5, 3600); return 1; }
  // ---- U2.0 ----
  if ((i = idxKey(k, "fn")) >= 0)   { int f = v.toInt(); cfg.fn[i] = (f >= 0 && f <= FN_MAX) ? f : FN_NONE; return 1; }
  if (k == "bon")     { cfg.bOn = v.toInt() != 0; return 1; }
  if (k == "aname")   { cfg.aName = cleanTxt(v, 16); if (!cfg.aName.length()) cfg.aName = "Line A"; return 1; }
  if (k == "bname")   { cfg.bName = cleanTxt(v, 16); if (!cfg.bName.length()) cfg.bName = "Line B"; return 1; }
  if (k == "bnstep")  { cfg.nStepB = (uint8_t)clampU(v, 1, NSTEP); return 1; }
  if ((i = idxKey(k, "bsx")) >= 0)  { cfg.stB[i].name = cleanTxt(v, 20); return 1; }
  if ((i = idxKey(k, "bsp")) >= 0)  { cfg.stB[i].pat = cleanPat(v); return 1; }
  if ((i = idxKey(k, "bsmn")) >= 0) { cfg.stB[i].minS = clampU(v, 0, 36000); return 1; }
  if ((i = idxKey(k, "bsmx")) >= 0) { cfg.stB[i].maxS = clampU(v, 0, 36000); return 1; }
  if (k == "target")  { long t = v.toInt(); cfg.target = t < 0 ? 0 : (t > 10000000 ? 10000000 : t); return 1; }
  if (k == "batch")   { cfg.batch = clampU(v, 0, 60000); return 1; }
  if (k == "bauto")   { cfg.bAuto = v.toInt() != 0; return 1; }
  if (k == "ideal")   { cfg.idealDs = clampU(v, 0, 60000); return 1; }
  if (k == "alstuck") { cfg.alStuckS = clampU(v, 0, 36000); return 1; }
  if (k == "aldead")  { cfg.alDeadM = clampU(v, 0, 1440); return 1; }
  if (k == "alcyc")   { cfg.alCycS = clampU(v, 0, 36000); return 1; }
  if (k == "alinc")   { cfg.alInc = clampU(v, 0, 1000); return 1; }
  if (k == "albz")    { cfg.alBz = v.toInt() != 0; return 1; }
  if (k == "estopoff"){ cfg.estopOff = v.toInt() != 0; return 1; }
  // ---- U2.3 ----
  if (k == "hrtgt")   { cfg.hrTgt = clampU(v, 0, 60000); return 1; }
  if ((i = idxKeyN(k, "pt", NPART)) >= 0) {
    partParse(cfg.part[i], v);
    if (partSel == i + 1 && !cfg.part[i].name.length()) { partSel = 0; preferences.putUChar("partSel", 0); }   // chalu part hata diya
    return 1;
  }
  if ((i = idxKeyN(k, "mt", NMNT)) >= 0)  { uint8_t ot = cfg.mnt[i].type; mntParse(cfg.mnt[i], v); if (ot != cfg.mnt[i].type) mntUsed[i] = 0; return 1; }   // type badla = ginti nayi
  // ---- U2.4: phone alert ----  secret (tgtok / mlpass): khaali = jaisa hai, "-" = hatao
  if (k == "tgon")    { cfg.tgOn = v.toInt() != 0; return 1; }
  if (k == "tgtok")   { if (!v.length()) return 1; if (v == "-") { cfg.tgTok = ""; return 1; } v.replace(" ", ""); if (!tgTokValid(v)) return 3; cfg.tgTok = v; return 1; }
  if (k == "tgchat")  { cfg.tgChat = cleanList(v, 40); return 1; }
  if (k == "mlon")    { cfg.mlOn = v.toInt() != 0; return 1; }
  if (k == "mlhost")  { v = cleanTxt(v, 64); v.replace(" ", ""); cfg.mlHost = v.length() ? v : String("smtp.gmail.com"); return 1; }
  if (k == "mlport")  { cfg.mlPort = clampU(v, 1, 65535); return 1; }
  if (k == "mluser")  { v = cleanTxt(v, 64); v.replace(" ", ""); cfg.mlUser = v; return 1; }
  if (k == "mlpass")  { if (!v.length()) return 1; if (v == "-") { cfg.mlPass = ""; return 1; } v = cleanTxt(v, 64); if (!v.length()) return 3; cfg.mlPass = v; return 1; }
  if (k == "mlto")    { cfg.mlTo = cleanList(v, 64); return 1; }
  if (k == "phstop")  { cfg.phStop = clampU(v, 0, 600); return 1; }
  if (k == "phalm")   { cfg.phAlm = v.toInt() != 0; return 1; }
  if (k == "phtgt")   { cfg.phTgt = (uint8_t)clampU(v, 0, 100); return 1; }
  if (k == "phsh")    { cfg.phSh = v.toInt() != 0; return 1; }
  // ---- U2.5: PLC link (Modbus) ----
  if (k == "mbmode")  { int m = v.toInt(); if (m < 0 || m > 2) return 3; cfg.mbMode = m; return 1; }
  if (k == "mbip")    { v.replace(" ", ""); if (!v.length()) { cfg.mbIp = ""; return 1; } IPAddress t; if (!t.fromString(v) || (uint32_t)t == 0 || (uint32_t)t == 0xFFFFFFFFUL) return 3;
                        if (t.toString() == preferences.getString("ethIp", "") || (eth_connected && t == ethIpC)) return 3;   // PLC IP = board IP: takraav
                        cfg.mbIp = t.toString(); return 1; }
  if (k == "mbport")  { long p = v.toInt(); if (p < 1 || p > 65535) return 3; cfg.mbPort = p; return 1; }
  if (k == "mbuid")   { long u = v.toInt(); if (u < 0 || u > 255) return 3; cfg.mbUid = u; return 1; }
  if (k == "mbbaud")  { long b = v.toInt(); const long ok[] = {1200, 2400, 4800, 9600, 14400, 19200, 38400, 57600, 115200}; for (long x : ok) if (b == x) { cfg.mbBaud = b; return 1; } return 3; }
  if (k == "mbfmt")   { int f = v.toInt(); if (f < 0 || f > 3) return 3; cfg.mbFmt = f; return 1; }
  if (k == "mbpoll")  { cfg.mbPoll = clampU(v, 100, 60000); return 1; }
  if (k == "mbtmo")   { cfg.mbTmo = clampU(v, 50, 5000); return 1; }
  if (k == "mbapi")   { cfg.mbApi = v.toInt() != 0; return 1; }
  if (k == "mbalm")   { cfg.mbAlm = v.toInt() != 0; return 1; }
  if (k == "sttag")   { cfg.stTag = (uint8_t)clampU(v, 0, NTAG); return 1; }
  if ((i = idxKey2(k, "mbt", NTAG)) >= 0) {
    String old = tagStr(cfg.tag[i]); tagParse(cfg.tag[i], v);
    if (tagStr(cfg.tag[i]) != old) { portENTER_CRITICAL(&mbMux); mbVal[i].q = 0; mbVal[i].err = 0; portEXIT_CRITICAL(&mbMux); }   // naya address = purani value nahi
    return 1;
  }
  if ((i = ruleIdx(k)) >= 0)      { ruleParse(ruleNew[i], v); ruleStaged |= (1UL << i); return 1; }   // cfgAfterChange() lagayega
  // ---- U2.6: cloud portal ----  lock ke dauran permit DO / ulta nahi badalte, aur serial doosra nahi ho sakta (lock todna nahi).
  //      Key badal sakti hai (dobara register = wahi serial, nayi key) - lock sirf portal ki "lock 0" hello se khulta hai.
  if (k == "cldon")   { bool o = v.toInt() != 0; if (o != cfg.cldOn) { cfg.cldOn = o; cldKick = true; } return 1; }
  if (k == "cldurl")  { v.replace(" ", ""); v = cleanTxt(v, 120); while (v.endsWith("/")) v.remove(v.length() - 1);
                        if (v.length() && !v.startsWith("http://") && !v.startsWith("https://")) { if (v.indexOf("://") >= 0) return 3; v = "http://" + v; }
                        if (v != cfg.cldUrl) { cfg.cldUrl = v; cldKick = true; } return 1; }
  if (k == "cldser")  { v.toUpperCase(); String o; for (size_t q = 0; q < v.length(); q++) { char c = v[q]; if (isalnum((unsigned char)c) || c == '-') o += c; else if (c != ' ') return 3; }
                        if (o.length() > 24 || (o.length() && o.length() < 4)) return 3;
                        if (o == cfg.cldSer) return 1;
                        if (cldLockWant() && cfg.cldSer.length()) return 3;
                        cfg.cldSer = o; cldKick = true; return 1; }
  if (k == "cldkey")  { if (!v.length()) return 1;                 // khaali = jaisa hai (secret: bahar kabhi nahi aata)
                        if (v == "-") { cfg.cldKey = ""; return 1; }
                        if (v.length() < 16 || v.length() > 64) return 3;
                        for (size_t q = 0; q < v.length(); q++) if (!isxdigit((unsigned char)v[q])) return 3;
                        v.toLowerCase(); cfg.cldKey = v; cldKick = true; return 1; }
  if (k == "clddo")   { long d = v.toInt(); if (d < 0 || d > 8) return 3; if (d != cfg.cldDo && cldLockWant()) return 3; cfg.cldDo = d; return 1; }
  if (k == "cldinv")  { bool o = v.toInt() != 0; if (o != cfg.cldInv && cldLockWant()) return 3; cfg.cldInv = o; return 1; }
  // Ethernet / WiFi / reasons / shifts / operator ("counter" namespace, purane endpoints jaise)
  if (k == "ethip")   { IPAddress t; if (v.length() == 0 || v.equalsIgnoreCase("dhcp")) preferences.putString("ethIp", "dhcp"); else if (t.fromString(v)) { if (cfg.mbIp.length() && t.toString() == cfg.mbIp) return 3; preferences.putString("ethIp", v); } else return 0; return 2; }   // U2.5: board IP = PLC IP nahi
  if (k == "ethgw")   { IPAddress t; if (t.fromString(v)) { preferences.putString("ethGw", v); return 2; } return v.length() ? 0 : 1; }
  if (k == "ethmask") { IPAddress t; if (t.fromString(v)) { preferences.putString("ethMask", v); return 2; } return v.length() ? 0 : 1; }
  if (k == "wssid")   { wifiSsid = v; preferences.putString("wifi_ssid", v); cfgWifiChanged = true; return 1; }
  if (k == "wpass")   { wifiPass = v; preferences.putString("wifi_pass", v); cfgWifiChanged = true; return 1; }
  if (k == "rsnsec")  { reasonAfterSec = clampU(v, 0, 7200); preferences.putUShort("rsnSec", reasonAfterSec); return 1; }
  if (k == "rsnlist") { v.replace(",", ";"); if (v.length() > 400) v = v.substring(0, 400); if (v.length() > 1) { reasonList = v; preferences.putString("rsnList", v); } return 1; }
  if ((i = idxKey(k, "sh")) >= 1 && i <= 3) { if (v.length() >= 4) { strncpy(shiftStartStr[i - 1], v.c_str(), 5); shiftStartStr[i - 1][5] = 0; cfgShiftChanged = true; } return 1; }
  if (k == "op")      { operatorName = cleanTxt(v, 24); if (!operatorName.length()) operatorName = "Guest"; preferences.putString("opName", operatorName); return 1; }
  return 0;
}

// config badalne ke baad: masks, cycle reset, WiFi / shift apply
void cfgAfterChange() {
  if (ruleStaged) {                       // saare naye rules ek hi scan me
    int nc = 0;
    for (int r = 0; r < NRULE; r++) {
      if (!(ruleStaged & (1UL << r))) continue;
      if (ruleStr(cfg.rule[r]) != ruleStr(ruleNew[r])) { cfg.rule[r] = ruleNew[r]; rrt[r] = RuleRt(); nc++; }
      ruleNew[r].name = String();
    }
    ruleStaged = 0;
    if (nc) { char m[48]; snprintf(m, sizeof(m), "PLC download: %d rules changed", nc); addLog(m); Serial.println(m); }
  }
  // count cycle sirf tab reset jab count logic sach me badla (rules download chalta cycle nahi todta)
  bool diff = cfgLastInv != cfg.senInv; cfgLastInv = cfg.senInv;
  uint8_t oc[NLINE][NSTEP], ow[NLINE][NSTEP], on[NLINE];
  for (int L = 0; L < NLINE; L++) { memcpy(oc[L], ln[L].care, NSTEP); memcpy(ow[L], ln[L].want, NSTEP); on[L] = ln[L].n; }
  cfgCompile();
  for (int L = 0; L < NLINE; L++) if (on[L] != ln[L].n || memcmp(oc[L], ln[L].care, NSTEP) || memcmp(ow[L], ln[L].want, NSTEP)) diff = true;
  if (diff) for (int L = 0; L < NLINE; L++) { ln[L].stage = 0; ln[L].prevM0 = true; ln[L].allOffSince = 0; }
  if (cfgShiftChanged) {
    cfgShiftChanged = false;
    for (int i = 0; i < 3; i++) { char kk[6]; snprintf(kk, 6, "sh%d", i); preferences.putString(kk, shiftStartStr[i]); }
    shiftApplyTimes(); curShift = -1;
  }
  if (cfgWifiChanged && cfg.wifiEn) {
    cfgWifiChanged = false;
    WiFi.disconnect(false, true); delay(100);
    if (wifiSsid.length()) { WiFi.begin(wifiSsid.c_str(), wifiPass.c_str()); lastWifiRetry = millis(); }
    wifiWasConnected = false;
  }
  if (pwChanged) { pwChanged = false; pwBad = 0; pwLockUntil = 0; addLog("Board password changed"); }
  mbKick = true;                          // U2.5: nayi PLC setting turant padho
}

String cfgJson() {
  String j; j.reserve(8800);
  j = "{\"fw\":\"" FW_VERSION "\"";
  j += ",\"id\":\"" + jsonEscape(cfg.id) + "\",\"name\":\"" + jsonEscape(cfg.name) + "\",\"type\":\"" + jsonEscape(cfg.type) + "\",\"site\":\"" + jsonEscape(cfg.site) + "\"";
  j += ",\"board\":" + String(cfg.board) + ",\"wifi\":" + String(cfg.wifiEn ? 1 : 0) + ",\"outch\":" + String(cfg.outCh);
  j += ",\"sen\":" + String(cfg.senEn) + ",\"seninv\":" + String(cfg.senInv);
  j += ",\"deb\":["; for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += String(cfg.deb[i]); } j += "]";
  j += ",\"sn\":[";  for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += "\"" + jsonEscape(cfg.sn[i]) + "\""; } j += "]";
  j += ",\"estop\":" + String(cfg.estopDi + 1) + ",\"power\":" + String(cfg.powerDi + 1);
  j += ",\"nstep\":" + String(cfg.nStep) + ",\"steps\":[";
  for (int s = 0; s < NSTEP; s++) {
    if (s) j += ",";
    j += "{\"n\":\"" + jsonEscape(cfg.st[s].name) + "\",\"p\":\"" + cfg.st[s].pat + "\",\"min\":" + String(cfg.st[s].minS) + ",\"max\":" + String(cfg.st[s].maxS) + "}";
  }
  j += "],\"gap\":" + String(cfg.gapMs) + ",\"cycmin\":" + String(cfg.cycMinS) + ",\"rstoff\":" + String(cfg.rstOffS) + ",\"restart\":" + String(cfg.restart ? 1 : 0);
  // U2.0
  j += ",\"fn\":[";  for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += String(cfg.fn[i]); } j += "]";
  j += ",\"bon\":" + String(cfg.bOn ? 1 : 0) + ",\"aname\":\"" + jsonEscape(cfg.aName) + "\",\"bname\":\"" + jsonEscape(cfg.bName) + "\",\"bnstep\":" + String(cfg.nStepB) + ",\"bsteps\":[";
  for (int s = 0; s < NSTEP; s++) {
    if (s) j += ",";
    j += "{\"n\":\"" + jsonEscape(cfg.stB[s].name) + "\",\"p\":\"" + cfg.stB[s].pat + "\",\"min\":" + String(cfg.stB[s].minS) + ",\"max\":" + String(cfg.stB[s].maxS) + "}";
  }
  j += "],\"target\":" + String(cfg.target) + ",\"batch\":" + String(cfg.batch) + ",\"bauto\":" + String(cfg.bAuto ? 1 : 0) + ",\"ideal\":" + String(cfg.idealDs);
  j += ",\"alstuck\":" + String(cfg.alStuckS) + ",\"aldead\":" + String(cfg.alDeadM) + ",\"alcyc\":" + String(cfg.alCycS) + ",\"alinc\":" + String(cfg.alInc);
  j += ",\"albz\":" + String(cfg.alBz ? 1 : 0) + ",\"estopoff\":" + String(cfg.estopOff ? 1 : 0) + ",\"rules\":[";
  for (int r = 0; r < NRULE; r++) { if (r) j += ","; j += "\"" + jsonEscape(ruleStr(cfg.rule[r])) + "\""; }
  j += "]";
  j += ",\"hrtgt\":" + String(cfg.hrTgt) + ",\"parts\":[";   // U2.3
  for (int i = 0; i < NPART; i++) { if (i) j += ","; j += "\"" + jsonEscape(partStr(cfg.part[i])) + "\""; }
  j += "],\"mnt\":[";
  for (int i = 0; i < NMNT; i++) { if (i) j += ","; j += "\"" + jsonEscape(mntStr(cfg.mnt[i])) + "\""; }
  j += "]";
  // U2.4: token / password kabhi bahar nahi - sirf "set hai ya nahi"
  j += ",\"tgon\":" + String(cfg.tgOn ? 1 : 0) + ",\"tgset\":" + String(cfg.tgTok.length() ? 1 : 0) + ",\"tgchat\":\"" + jsonEscape(cfg.tgChat) + "\"";
  j += ",\"mlon\":" + String(cfg.mlOn ? 1 : 0) + ",\"mlhost\":\"" + jsonEscape(cfg.mlHost) + "\",\"mlport\":" + String(cfg.mlPort) + ",\"mluser\":\"" + jsonEscape(cfg.mlUser) + "\"";
  j += ",\"mlset\":" + String(cfg.mlPass.length() ? 1 : 0) + ",\"mlto\":\"" + jsonEscape(cfg.mlTo) + "\"";
  j += ",\"phstop\":" + String(cfg.phStop) + ",\"phalm\":" + String(cfg.phAlm ? 1 : 0) + ",\"phtgt\":" + String(cfg.phTgt) + ",\"phsh\":" + String(cfg.phSh ? 1 : 0);
  // U2.5: PLC link
  j += ",\"mbmode\":" + String(cfg.mbMode) + ",\"mbip\":\"" + cfg.mbIp + "\",\"mbport\":" + String(cfg.mbPort) + ",\"mbuid\":" + String(cfg.mbUid);
  j += ",\"mbbaud\":" + String(cfg.mbBaud) + ",\"mbfmt\":" + String(cfg.mbFmt) + ",\"mbpoll\":" + String(cfg.mbPoll) + ",\"mbtmo\":" + String(cfg.mbTmo);
  j += ",\"mbapi\":" + String(cfg.mbApi ? 1 : 0) + ",\"mbalm\":" + String(cfg.mbAlm ? 1 : 0) + ",\"sttag\":" + String(cfg.stTag) + ",\"mbrts\":" + String(cfg.board == 1 ? 1 : 0) + ",\"mbt\":[";
  for (int i = 0; i < NTAG; i++) { if (i) j += ","; j += "\"" + jsonEscape(tagStr(cfg.tag[i])) + "\""; }
  j += "],\"emac\":\"" + ethMacC + "\"";
  // U2.6: cloud portal (board key kabhi bahar nahi - sirf "set hai ya nahi")
  j += ",\"cldon\":" + String(cfg.cldOn ? 1 : 0) + ",\"cldurl\":\"" + jsonEscape(cfg.cldUrl) + "\",\"cldser\":\"" + jsonEscape(cfg.cldSer) + "\",\"cldset\":" + String(cfg.cldKey.length() ? 1 : 0) + ",\"cldlink\":" + String(cldLinked() ? 1 : 0);   // U3.3
  j += ",\"clddo\":" + String(cfg.cldDo) + ",\"cldinv\":" + String(cfg.cldInv ? 1 : 0);
  j += ",\"stsrc\":" + String(cfg.stSrc) + ",\"sturl\":\"" + jsonEscape(cfg.stUrl) + "\",\"stkey\":\"" + jsonEscape(cfg.stKey) + "\"";
  j += ",\"strun\":\"" + jsonEscape(cfg.stRun) + "\",\"stidle\":\"" + jsonEscape(cfg.stIdle) + "\",\"ststop\":\"" + jsonEscape(cfg.stStop) + "\"";
  j += ",\"stpoll\":" + String(cfg.stPollMs) + ",\"ststale\":" + String(cfg.stStaleS) + ",\"ststab\":" + String(cfg.stStabS) + ",\"stfb\":" + String(cfg.stFb);
  j += ",\"runhold\":" + String(cfg.runHoldS) + ",\"offstop\":" + String(cfg.offStopS);
  j += ",\"api\":" + String(cfg.apiOn ? 1 : 0) + ",\"apiurl\":\"" + jsonEscape(cfg.apiUrl) + "\",\"apikey\":\"" + jsonEscape(cfg.apiKey) + "\",\"apilabel\":\"" + jsonEscape(cfg.apiLabel) + "\"";
  j += ",\"apifmt\":" + String(cfg.apiFmt) + ",\"apisec\":" + String(cfg.apiSec);
  j += ",\"apiq\":" + String(cfg.apiQ ? 1 : 0) + ",\"bpwdef\":" + String(cfg.bpw == OTA_PASSWORD ? 1 : 0);   // password khud kabhi nahi
  { String eip = preferences.getString("ethIp", ""); if (eip.equalsIgnoreCase("dhcp")) eip = "";
    j += ",\"ethip\":\"" + eip + "\",\"ethgw\":\"" + preferences.getString("ethGw", ETH_GW_DEFAULT) + "\",\"ethmask\":\"" + preferences.getString("ethMask", ETH_MASK_DEFAULT) + "\""; }
  j += ",\"wssid\":\"" + jsonEscape(wifiSsid) + "\"";
  j += ",\"rsnsec\":" + String(reasonAfterSec) + ",\"rsnlist\":\"" + jsonEscape(reasonList) + "\"";
  j += ",\"sh1\":\"" + String(shiftStartStr[0]) + "\",\"sh2\":\"" + String(shiftStartStr[1]) + "\",\"sh3\":\"" + String(shiftStartStr[2]) + "\"";
  j += ",\"op\":\"" + jsonEscape(operatorName) + "\"}";
  return j;
}

// ==================== OUTPUT EXPANDER (TCA9554) ====================
#define TCA_REG_OUTPUT  0x01
#define TCA_REG_CONFIG  0x03
bool tcaWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(TCA9554_ADDR); Wire.write(reg); Wire.write(val);
  return Wire.endTransmission() == 0;
}
static inline uint8_t outByte(uint8_t shadow) { return cfg.board ? (uint8_t)~shadow : shadow; }   // 8DO: LOW = ON
bool relayInit() {
  relayShadow = 0x00;
  bool ok = tcaWrite(TCA_REG_OUTPUT, outByte(0x00));
  ok = tcaWrite(TCA_REG_CONFIG, 0x00) && ok;
  relayExpanderOk = ok;
  return ok;
}
void relayWrite(uint8_t ch, bool on) {
  if (ch < 1 || ch > 8) return;
  if (on) relayShadow |= (1 << (ch - 1)); else relayShadow &= ~(1 << (ch - 1));
  if (!tcaWrite(TCA_REG_OUTPUT, outByte(relayShadow))) Serial.println(F("WARNING: TCA9554 write failed"));
}

// ==================== LED / BUZZER ====================
void setLed(uint8_t r, uint8_t g, uint8_t b) { rgbLedWrite(RGB_PIN, g, r, b); }   // is board par R/G swap
void updateStatusLed() {
  if (millis() < ledOverrideUntil) return;
  if (sysState == ST_STOPPED)      setLed(60, 0, 0);
  else if (sysState == ST_RUNNING) setLed(0, 50, 0);
  else                             setLed(45, 35, 0);
}
void flashLed(uint8_t r, uint8_t g, uint8_t b, unsigned long ms) { setLed(r, g, b); ledOverrideUntil = millis() + ms; }
void beep(unsigned int freq, unsigned long ms) {
#if BUZZER_ENABLE
  tone(BUZZER_PIN, freq, ms);
#endif
}

// ==================== RTC (PCF85063) ====================
uint8_t bcd2dec(uint8_t val) { return ((val / 16 * 10) + (val % 16)); }
uint8_t dec2bcd(uint8_t val) { return ((val / 10 * 16) + (val % 10)); }
bool readRTC(uint8_t &y, uint8_t &m, uint8_t &d, uint8_t &h, uint8_t &min, uint8_t &s) {
  Wire.beginTransmission(PCF85063_ADDR); Wire.write(0x04);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((uint8_t)PCF85063_ADDR, (uint8_t)7) != 7) return false;
  uint8_t secReg = Wire.read();
  min = bcd2dec(Wire.read() & 0x7F); h = bcd2dec(Wire.read() & 0x3F); d = bcd2dec(Wire.read() & 0x3F);
  Wire.read(); m = bcd2dec(Wire.read() & 0x1F); y = bcd2dec(Wire.read());
  if (secReg & 0x80) return false;
  s = bcd2dec(secReg & 0x7F);
  if (m == 0 || m > 12 || d == 0 || d > 31 || h > 23 || min > 59 || s > 59) return false;
  return true;
}
void writeRTC(uint8_t y, uint8_t m, uint8_t d, uint8_t h, uint8_t min, uint8_t s) {
  Wire.beginTransmission(PCF85063_ADDR); Wire.write(0x04);
  Wire.write(dec2bcd(s) & 0x7F); Wire.write(dec2bcd(min)); Wire.write(dec2bcd(h)); Wire.write(dec2bcd(d));
  Wire.write(0); Wire.write(dec2bcd(m)); Wire.write(dec2bcd(y));
  Wire.endTransmission();
}
void getCurrentTime(char *buffer) {
  uint8_t y, m, d, h, min, s;
  if (readRTC(y, m, d, h, min, s)) { sprintf(buffer, "%02d/%02d/%02d %02d:%02d:%02d", d, m, y, h, min, s); return; }
  time_t now = time(nullptr); struct tm *ti = localtime(&now);
  if (ti->tm_year < 120) strcpy(buffer, "Waiting for Time ");
  else sprintf(buffer, "%02d/%02d/%02d %02d:%02d:%02d", ti->tm_mday, ti->tm_mon + 1, ti->tm_year % 100, ti->tm_hour, ti->tm_min, ti->tm_sec);
}
float readTemp() { float t = temperatureRead(); if (isnan(t) || t < -40 || t > 125) return -99.9; return t; }

void addLog(const char *event) {
  char ts[24]; getCurrentTime(ts);
  strncpy(logs[logHead].timestamp, ts, sizeof(logs[logHead].timestamp) - 1); logs[logHead].timestamp[sizeof(logs[logHead].timestamp) - 1] = '\0';
  strncpy(logs[logHead].event, event, sizeof(logs[logHead].event) - 1);      logs[logHead].event[sizeof(logs[logHead].event) - 1] = '\0';
  logHead = (logHead + 1) % MAX_LOGS; if (logCount < MAX_LOGS) logCount++;
}

void startMDNS() {
  if (mdnsStarted) MDNS.end();
  if (MDNS.begin(hostStr.c_str())) { MDNS.addService("http", "tcp", 80); mdnsStarted = true; Serial.printf("mDNS: http://%s.local\n", hostStr.c_str()); }
}

// ==================== PRESSURE (ADS1115, optional) ====================
bool adsInit() { Wire.beginTransmission(ADS1115_ADDR); adsFound = (Wire.endTransmission() == 0); return adsFound; }
float adsReadVolt(uint8_t ch) {
  uint16_t c = 0x8000 | (0x4000 | ((uint16_t)(ch & 3) << 12)) | 0x0200 | 0x0100 | 0x0080 | 0x0003;
  Wire.beginTransmission(ADS1115_ADDR); Wire.write(0x01); Wire.write(c >> 8); Wire.write(c & 0xFF);
  if (Wire.endTransmission() != 0) return NAN;
  delay(10);
  Wire.beginTransmission(ADS1115_ADDR); Wire.write(0x00);
  if (Wire.endTransmission() != 0) return NAN;
  if (Wire.requestFrom((uint8_t)ADS1115_ADDR, (uint8_t)2) != 2) return NAN;
  int16_t raw = (int16_t)((Wire.read() << 8) | Wire.read());
  return raw * 4.096f / 32768.0f;
}
void pressureLoop() {
  if (!adsFound) return;
  unsigned long now = millis(); if (now - pressLastMs < 1000) return; pressLastMs = now;
  float sum = 0; int n = 0;
  for (int i = 0; i < 8; i++) { float v = adsReadVolt(ADS1115_CHANNEL); if (!isnan(v)) { sum += v; n++; } }
  if (n == 0) { adsFound = adsInit(); return; }
  pressVolt = sum / n;
  if (pressMode == 0) { pressMa = pressVolt / pressShunt * 1000.0f; pressFault = pressMa < 3.5f ? 1 : (pressMa > 21.0f ? 2 : 0); float b = (pressMa - 4.0f) / 16.0f * pressRange; pressBar = b < 0 ? 0 : b; }
  else { float vin = pressVolt * pressDiv; pressMa = vin; pressFault = vin > 10.5f ? 2 : 0; pressBar = vin / 10.0f * pressRange; if (pressBar < 0) pressBar = 0; }
  if (!pressFault) { if (pressBar < pressMinBar) pressMinBar = pressBar; if (pressBar > pressMaxBar) pressMaxBar = pressBar; }
}
String pressureJson() {
  String j = "\"press\":{\"ok\":" + String(adsFound ? 1 : 0);
  if (adsFound) {
    j += ",\"bar\":" + String(pressBar, 2) + ",\"ma\":" + String(pressMa, 2) + ",\"volt\":" + String(pressVolt, 3);
    j += ",\"range\":" + String(pressRange, 1) + ",\"shunt\":" + String(pressShunt, 0) + ",\"mode\":" + String(pressMode) + ",\"runBar\":0,\"fault\":" + String(pressFault);
    j += ",\"min\":" + String(pressMinBar > 1e8 ? 0 : pressMinBar, 1) + ",\"max\":" + String(pressMaxBar < -1e8 ? 0 : pressMaxBar, 1);
  }
  j += "},";
  return j;
}

// ==================== SHIFTS (3 x 8 h) ====================
const char *shiftName(int i) { return i == 0 ? "A" : i == 1 ? "B" : i == 2 ? "C" : "-"; }
int parseHHMM(const char *t) { int h = 0, m = 0; if (sscanf(t, "%d:%d", &h, &m) < 1) return -1; if (h < 0 || h > 23 || m < 0 || m > 59) return -1; return h * 60 + m; }
void shiftApplyTimes() { for (int i = 0; i < 3; i++) { int v = parseHHMM(shiftStartStr[i]); if (v >= 0) shiftStartMin[i] = v; } }
int shiftIndexForMin(int nowMin) {
  for (int i = 0; i < 3; i++) {
    int a = shiftStartMin[i], b = shiftStartMin[(i + 1) % 3];
    if (a <= b ? (nowMin >= a && nowMin < b) : (nowMin >= a || nowMin < b)) return i;
  }
  return 0;
}
void shiftSave() {                      // U2.2: sirf badla hua value flash me
  static ShiftStat sv[3]; static bool have = false; static int svCur = -99;
  for (int i = 0; i < 3; i++) {
    char k[8]; const ShiftStat &a = shiftStat[i], &o = sv[i];
    if (!have || a.count != o.count) { snprintf(k, 8, "sc%d", i); preferences.putULong(k, a.count); }
    if (!have || a.rej != o.rej)     { snprintf(k, 8, "sj%d", i); preferences.putULong(k, a.rej); }
    if (!have || a.run != o.run)     { snprintf(k, 8, "sr%d", i); preferences.putULong(k, a.run); }
    if (!have || a.idle != o.idle)   { snprintf(k, 8, "si%d", i); preferences.putULong(k, a.idle); }
    if (!have || a.stop != o.stop)   { snprintf(k, 8, "ss%d", i); preferences.putULong(k, a.stop); }
    if (!have || a.mrej != o.mrej)   { snprintf(k, 8, "sm%d", i); preferences.putULong(k, a.mrej); }
    if (!have || a.cntB != o.cntB)   { snprintf(k, 8, "sb%d", i); preferences.putULong(k, a.cntB); }
  }
  memcpy(sv, shiftStat, sizeof(sv)); have = true;
  if (curShift != svCur) { preferences.putInt("shCur", curShift); svCur = curShift; }
}
void shiftLoad() {
  for (int i = 0; i < 3; i++) {
    char k[8];
    snprintf(k, 8, "sc%d", i); shiftStat[i].count = preferences.getULong(k, 0);
    snprintf(k, 8, "sj%d", i); shiftStat[i].rej   = preferences.getULong(k, 0);
    snprintf(k, 8, "sr%d", i); shiftStat[i].run   = preferences.getULong(k, 0);
    snprintf(k, 8, "si%d", i); shiftStat[i].idle  = preferences.getULong(k, 0);
    snprintf(k, 8, "ss%d", i); shiftStat[i].stop  = preferences.getULong(k, 0);
    snprintf(k, 8, "sm%d", i); shiftStat[i].mrej  = preferences.getULong(k, 0);
    snprintf(k, 8, "sb%d", i); shiftStat[i].cntB  = preferences.getULong(k, 0);
  }
  curShift = preferences.getInt("shCur", -1);
  for (int i = 0; i < 3; i++) { char kk[6]; snprintf(kk, 6, "sh%d", i); String t = preferences.getString(kk, shiftStartStr[i]); strncpy(shiftStartStr[i], t.c_str(), 5); shiftStartStr[i][5] = 0; }
  shiftApplyTimes();
}
void shiftReset() { for (int i = 0; i < 3; i++) shiftStat[i] = ShiftStat(); targetLogged = false; }
void shiftCount(bool rejected) { if (curShift >= 0) { if (rejected) shiftStat[curShift].rej++; else shiftStat[curShift].count++; } }
unsigned long shiftTotal() { return curShift >= 0 ? shiftStat[curShift].count + shiftStat[curShift].cntB : todayProd + todayB; }
void shiftTick() {
  unsigned long ms = millis();
  if (ms - shiftTickMs < 1000) return;
  shiftTickMs = ms;
  mntTick(ms);                          // U2.3: chalne ke ghante (ghadi ke bina bhi)
  time_t now = time(nullptr);
  if (now < 1700000000) return;
  struct tm *lt = localtime(&now);
  int idx = shiftIndexForMin(lt->tm_hour * 60 + lt->tm_min);
  if (idx != curShift) {
    if (curShift != -1 && cfg.phSh) alertShift(curShift);   // U2.4: purani shift ki report (reset se pehle)
    if (idx == 0 && curShift != -1) { shiftReset(); addLog("Shift A started -> shift counters reset"); }
    else if (curShift != -1) { char m[48]; snprintf(m, 48, "Shift %s started", shiftName(idx)); addLog(m); }
    if (curShift != -1) evAcc[2] |= EV_SHIFT;
    curShift = idx; targetLogged = false; shiftSave();
  }
  hourTick(now, lt->tm_hour);           // U2.3: ghante-wise
  if      (sysState == ST_RUNNING) shiftStat[idx].run++;
  else if (sysState == ST_IDLE)    shiftStat[idx].idle++;
  else                             shiftStat[idx].stop++;
  if (ms - shiftSaveMs > 60000) { shiftSaveMs = ms; shiftSave(); hourSave(true); }
}
String shiftJson() {
  String j = "\"shift\":{\"cur\":" + String(curShift) + ",\"name\":\"" + shiftName(curShift) + "\",\"list\":[";
  for (int i = 0; i < 3; i++) {
    if (i) j += ",";
    j += "{\"n\":\"" + String(shiftName(i)) + "\",\"s\":\"" + shiftStartStr[i] + "\",\"e\":\"" + shiftStartStr[(i + 1) % 3] + "\",\"count\":" + String(shiftStat[i].count) + ",\"rej\":" + String(shiftStat[i].rej) + ",\"run\":" + String(shiftStat[i].run) + ",\"idle\":" + String(shiftStat[i].idle) + ",\"stop\":" + String(shiftStat[i].stop) + ",\"mrej\":" + String(shiftStat[i].mrej) + ",\"cntB\":" + String(shiftStat[i].cntB) + "}";
  }
  j += "]},";
  return j;
}
bool shiftSetTimes(const String &a, const String &b, const String &c) {
  if (parseHHMM(a.c_str()) < 0 || parseHHMM(b.c_str()) < 0 || parseHHMM(c.c_str()) < 0) return false;
  strncpy(shiftStartStr[0], a.c_str(), 5); strncpy(shiftStartStr[1], b.c_str(), 5); strncpy(shiftStartStr[2], c.c_str(), 5);
  for (int i = 0; i < 3; i++) { shiftStartStr[i][5] = 0; char kk[6]; snprintf(kk, 6, "sh%d", i); preferences.putString(kk, shiftStartStr[i]); }
  shiftApplyTimes(); curShift = -1;
  char m[64]; snprintf(m, 64, "Shift times set: A %s  B %s  C %s", shiftStartStr[0], shiftStartStr[1], shiftStartStr[2]); addLog(m);
  return true;
}

// ==================== DATA STORAGE (LittleFS CSV) ====================
void dayFile(char *fn, const char *prefix, const char *ts) {
  if (strlen(ts) >= 8 && ts[2] == '/') sprintf(fn, "/%s_%c%c_%c%c_%c%c.csv", prefix, ts[0], ts[1], ts[3], ts[4], ts[6], ts[7]);
  else sprintf(fn, "/%s_unknown.csv", prefix);
}
void saveSession(const char *startTime, const char *endTime, unsigned long count, unsigned long durationSec) {
  char fn[40]; dayFile(fn, "data", startTime);
  bool isNew = !LittleFS.exists(fn);
  File f = LittleFS.open(fn, "a"); if (!f) return;
  if (isNew) f.println("date,start_time,end_time,count,duration_sec");
  char date[9]; strncpy(date, startTime, 8); date[8] = '\0';
  const char *sT = (strlen(startTime) > 9) ? startTime + 9 : "00:00:00";
  const char *eT = (strlen(endTime) > 9) ? endTime + 9 : "00:00:00";
  f.printf("%s,%s,%s,%lu,%lu\n", date, sT, eT, count, durationSec);
  f.close();
}
void savePowerCut(const char *startTime, const char *endTime, unsigned long durationSec) {
  char fn[40]; dayFile(fn, "power", startTime);
  bool isNew = !LittleFS.exists(fn);
  File f = LittleFS.open(fn, "a"); if (!f) return;
  if (isNew) f.println("date,cut_start,restored,duration_sec");
  char date[9]; strncpy(date, startTime, 8); date[8] = '\0';
  const char *sT = (strlen(startTime) > 9) ? startTime + 9 : "00:00:00";
  const char *eT = (strlen(endTime) > 9) ? endTime + 9 : "00:00:00";
  f.printf("%s,%s,%s,%lu\n", date, sT, eT, durationSec);
  f.close();
}
void saveIdle(const char *startTime, const char *endTime, unsigned long durationSec, const char *reason) {
  char fn[40]; dayFile(fn, "idle", startTime);
  bool isNew = !LittleFS.exists(fn);
  File f = LittleFS.open(fn, "a"); if (!f) return;
  if (isNew) f.println("date,idle_start,idle_end,duration_sec,reason");
  char date[9]; strncpy(date, startTime, 8); date[8] = '\0';
  const char *sT = (strlen(startTime) > 9) ? startTime + 9 : "00:00:00";
  const char *eT = (strlen(endTime) > 9) ? endTime + 9 : "00:00:00";
  f.printf("%s,%s,%s,%lu,%s\n", date, sT, eT, durationSec, reason);
  f.close();
}
// din badla -> aaj ke counters reset
void syncPowerDay(const char *ts) {
  if (strlen(ts) < 8 || ts[2] != '/') return;
  if (strncmp(powerDay, ts, 8) != 0) {
    bool first = (powerDay[0] == 0);
    strncpy(powerDay, ts, 8); powerDay[8] = '\0';
    todayPowerCuts = 0; todayPowerCutSec = 0;
    todayRunSec = todayIdleSec = todayStoppedSec = 0;
    todayCount = 0; todaySessions = 0; todayIdles = 0;
    for (int L = 0; L < NLINE; L++) { SeqLine &q = ln[L]; q.done = q.inc = q.rej = q.streak = 0; q.cycSum = q.cycN = q.cycMin = q.cycMax = 0; }
    if (!first) {
      todayProd = 0; todayB = 0; mRejToday = 0;
      preferences.putString("tpDay", powerDay); preferences.putULong("tpCnt", 0); preferences.putULong("tpCntB", 0); preferences.putULong("tpRej", 0);
    }
  }
}
unsigned long sumCsvColumn(const char *filename, int col, unsigned int *rows) {
  unsigned long total = 0; if (rows) *rows = 0;
  if (!LittleFS.exists(filename)) return 0;
  File f = LittleFS.open(filename, "r"); if (!f) return 0;
  f.readStringUntil('\n');
  while (f.available()) {
    String line = f.readStringUntil('\n'); line.trim();
    if (line.length() < 5) continue;
    int start = 0;
    for (int c = 0; c < col; c++) { start = line.indexOf(',', start); if (start < 0) break; start++; }
    if (start < 0) continue;
    int end = line.indexOf(',', start); if (end < 0) end = line.length();
    total += strtoul(line.substring(start, end).c_str(), nullptr, 10);
    if (rows) (*rows)++;
  }
  f.close();
  return total;
}
void loadTodayTotals() {
  char ts[24]; getCurrentTime(ts);
  if (strlen(ts) < 8 || ts[2] != '/') return;
  syncPowerDay(ts);
  char fn[40];
  dayFile(fn, "data", ts);  todayCount = sumCsvColumn(fn, 3, &todaySessions); todayRunSec = sumCsvColumn(fn, 4, nullptr);
  dayFile(fn, "idle", ts);  todayIdleSec = sumCsvColumn(fn, 3, &todayIdles);
  dayFile(fn, "power", ts); todayPowerCutSec = sumCsvColumn(fn, 3, &todayPowerCuts);
  todayStoppedSec = todayPowerCutSec;
  String d = preferences.getString("tpDay", "");
  unsigned long saved = (d == String(powerDay)) ? preferences.getULong("tpCnt", 0) : 0;
  todayProd = saved > todayCount ? saved : todayCount;
  bool sameDay = (d == String(powerDay));
  todayB = sameDay ? preferences.getULong("tpCntB", 0) : 0; lastSavedTodayB = todayB;
  mRejToday = sameDay ? preferences.getULong("tpRej", 0) : 0;
  preferences.putString("tpDay", powerDay);
  Serial.printf("Today restored: %lu items (%u sessions), run %lus, idle %lus, cuts %u\n", todayProd, todaySessions, todayRunSec, todayIdleSec, todayPowerCuts);
}

// ==================== SENSORS ====================
// Opto input: terminal par 24 V = GPIO LOW. senInv bit = 1 -> 0 V par active.
void readSensors(bool seed) {
  unsigned long now = millis();
  uint8_t m = 0;
  for (int i = 0; i < NSEN; i++) {
    bool a = (digitalRead(DI_PINS[i]) == LOW);
    if (cfg.senInv & (1 << i)) a = !a;
    if (seed) { senRaw[i] = senStable[i] = a; senSince[i] = now; senLastChg[i] = now; senOnCnt[i] = 0; }
    else if (a != senRaw[i]) { senRaw[i] = a; senSince[i] = now; }
    else if (a != senStable[i] && now - senSince[i] >= cfg.deb[i]) {
      senStable[i] = a;
      senLastChg[i] = now; if (a) senOnCnt[i]++;
      uint32_t id = ++liveEvId; LiveEv &e = liveEv[id % LIVE_EVN];
      e.id = id; e.ms = now; e.i = (uint8_t)i; e.on = a ? 1 : 0;
      Serial.printf("[DI] DI%d %-10s %s\n", i + 1, cfg.sn[i].c_str(), a ? "ON" : "off");
    }
    if (senStable[i]) m |= (1 << i);
  }
  senMaskNow = m;
}
bool stepMatchL(const SeqLine &q, int s) { return s < q.n && q.care[s] && ((senMaskNow ^ q.want[s]) & q.care[s]) == 0; }
static const char *linePre(int L) { return (L == 1) ? "B: " : ""; }

// ==================== COUNT SEQUENCE ENGINE (Line A + Line B) ====================
void seqEvent(const char *m, bool log) {
  strncpy(seqLastEvent, m, sizeof(seqLastEvent) - 1); seqLastEvent[sizeof(seqLastEvent) - 1] = 0;
  seqEvId++; seqEvMs = millis();
  Serial.printf("[SEQ] %s\n", m);
  if (log) addLog(m);
}
void lineBad(int L, uint8_t ev) { ln[L].streak++; evAcc[L] |= ev; }
void seqCancel(int L, const char *why) {
  SeqLine &q = ln[L];
  if (q.stage) {
    q.inc++; lineBad(L, EV_INC);
    char m[64]; snprintf(m, sizeof(m), "%sCycle incomplete (%s)", linePre(L), why);
    seqEvent(m, true);
  }
  q.stage = 0; q.allOffSince = 0;
}
void seqStart(int L, unsigned long now) {
  SeqLine &q = ln[L];
  q.stage = 1; q.stageMs = q.cycleStartMs = q.lastActMs = now; q.allOffSince = 0;
  q.sawRun = (sysState == ST_RUNNING);
  char ts[24]; getCurrentTime(ts);
  strncpy(q.loaded, strlen(ts) > 9 ? ts + 9 : ts, sizeof(q.loaded) - 1); q.loaded[sizeof(q.loaded) - 1] = 0;
  char m[64]; snprintf(m, sizeof(m), "%s1/%u %s", linePre(L), q.n, q.st[0].name.c_str());
  seqEvent(m, false);
}
void batchAdd() {
  batchCnt++;
  uint16_t bs = effBatch();
  if (bs && batchCnt >= bs && !batchFull) {
    batchNo++;
    evAcc[2] |= EV_BATCH;
    char m[64]; snprintf(m, sizeof(m), "BATCH %lu complete (%lu pcs)", batchNo, batchCnt); addLog(m); Serial.println(m);
    bzLeft = 2;
    apiForcePush = true;
    if (cfg.bAuto) batchCnt = 0; else batchFull = true;
  }
}
void seqCountNow(int L, unsigned long now) {
  SeqLine &q = ln[L];
  unsigned long cyc = (now - q.cycleStartMs) / 1000;
  const char *P = linePre(L);
  char m[64];
  if (cfg.cycMinS && cyc < cfg.cycMinS) { q.inc++; lineBad(L, EV_INC); snprintf(m, sizeof(m), "%sCycle only %lus (< %us) -> glitch, no count", P, cyc, cfg.cycMinS); seqEvent(m, true); return; }
  if (cfg.gapMs && q.lastCountMs && now - q.lastCountMs < cfg.gapMs) { snprintf(m, sizeof(m), "%sCount gap -> ignored", P); seqEvent(m, false); return; }
  if (!powerOk) { q.inc++; snprintf(m, sizeof(m), "%sCount during POWER CUT -> ignored", P); seqEvent(m, true); return; }
  // Status URL se: poore cycle me machine ek baar bhi RUNNING nahi hui (IDLE / STOPPED) -> sensor Live me dikhenge, count nahi.
  // (cycle ke beech RUNNING thi aur Exit par IDLE ho gayi -> count hoga; URL offline / sensor mode -> pehle jaisa count)
  if (!q.sawRun && sysState != ST_RUNNING && strcmp(stUsing, "url") == 0) {
    q.inc++; snprintf(m, sizeof(m), "%sMachine %s -> cycle ignored, no count", P, stateName(sysState)); seqEvent(m, true); return;
  }
  if (countBlocked) { q.inc++; snprintf(m, sizeof(m), "%sCount blocked (rule: %s) - ignored", P, countBlockBy); seqEvent(m, true); return; }
  unsigned long val;
  if (L == 0) { productionCount = productionCount + 1; todayProd++; shiftCount(false); val = productionCount; }
  else        { countB = countB + 1; todayB++; if (curShift >= 0) shiftStat[curShift].cntB++; val = countB; }
  q.done++; q.lastCycleS = cyc; q.lastCountMs = now; lastCountTime = now; q.lastActMs = now; q.streak = 0;
  q.cycSum += cyc; q.cycN++;
  if (!q.cycMin || cyc < q.cycMin) q.cycMin = cyc;
  if (cyc > q.cycMax) q.cycMax = cyc;
  evAcc[L] |= EV_COUNT;
  countHooks();                         // U2.3: ghanta / part / tool life
  batchAdd();
  if (effTarget() && !targetLogged && shiftTotal() >= effTarget()) {
    targetLogged = true;
    snprintf(m, sizeof(m), "TARGET reached: %lu / %lu (shift %s)", shiftTotal(), (unsigned long)effTarget(), shiftName(curShift)); addLog(m);
    bzLeft = 3; apiForcePush = true;
  }
  snprintf(m, sizeof(m), "%sCOUNT %lu (cycle %lus)", P, val, cyc);
  seqEvent(m, false);
}

void seqLineLoop(int L, unsigned long now) {
  SeqLine &q = ln[L];
  if (q.n < 1 || q.mask == 0) return;
  if (estopActive) { if (q.stage) seqCancel(L, "E-STOP"); q.prevM0 = true; return; }
  if (q.stage && sysState == ST_RUNNING) q.sawRun = true;

  bool m0 = stepMatchL(q, 0);
  bool rise0 = m0 && !q.prevM0;
  if (rise0) q.m0Since = now;
  q.prevM0 = m0;

  if (q.stage == 0) {
    if (!rise0) return;
    seqStart(L, now);
    if (q.n == 1) { seqCountNow(L, now); q.stage = 0; }
    return;
  }

  int cur = q.stage - 1, nxt = q.stage;
  unsigned long inStage = now - q.stageMs;

  // Step 1 dobara (2 s stable) cycle ke beech -> purana incomplete, naya cycle
  if (cfg.restart && q.stage >= 2 && m0 && !stepMatchL(q, cur) && now - q.m0Since >= 2000) {
    seqCancel(L, "new entry before finish");
    seqStart(L, now);
    return;
  }
  // max time
  if (q.st[cur].maxS && inStage > (unsigned long)q.st[cur].maxS * 1000UL) {
    char w[48]; snprintf(w, sizeof(w), "timeout in %s", q.st[cur].name.c_str());
    seqCancel(L, w);
    return;
  }
  // is line ke sab sensors OFF -> cancel
  if (cfg.rstOffS) {
    if ((senMaskNow & q.mask) == 0) {
      if (!q.allOffSince) q.allOffSince = now;
      else if (now - q.allOffSince >= (unsigned long)cfg.rstOffS * 1000UL) { seqCancel(L, "all sensors off"); return; }
    } else q.allOffSince = 0;
  }
  if (!stepMatchL(q, nxt)) return;

  // agla step aa gaya
  if (q.st[cur].minS && inStage < (unsigned long)q.st[cur].minS * 1000UL) {
    q.rej++; shiftCount(true); lineBad(L, EV_REJECT);
    char m[64]; snprintf(m, sizeof(m), "%sREJECTED: %s only %lus (< %us)", linePre(L), q.st[cur].name.c_str(), inStage / 1000, q.st[cur].minS);
    seqEvent(m, true);
    bzLeft = 2;
    apiForcePush = true;
    q.stage = 0;
    return;
  }
  q.stage++; q.stageMs = now; q.lastActMs = now; q.allOffSince = 0;
  if (q.stage >= q.n) { seqCountNow(L, now); q.stage = 0; return; }
  char m[64]; snprintf(m, sizeof(m), "%s%u/%u %s", linePre(L), q.stage, q.n, q.st[q.stage - 1].name.c_str());
  seqEvent(m, false);
}
void seqLoop() {
  unsigned long now = millis();
  seqLineLoop(0, now);
  if (cfg.bOn) seqLineLoop(1, now);
}

// ==================== U2.3: PART / GHANTE-WISE / MAINTENANCE ====================
const PartCfg *partCur() { return (partSel >= 1 && partSel <= NPART && cfg.part[partSel - 1].name.length()) ? &cfg.part[partSel - 1] : nullptr; }
const char *partName() { const PartCfg *p = partCur(); return p ? p->name.c_str() : ""; }
uint32_t effTarget() { const PartCfg *p = partCur(); return (p && p->target) ? p->target : cfg.target; }
uint16_t effBatch()  { const PartCfg *p = partCur(); return (p && p->batch) ? p->batch : cfg.batch; }
uint16_t effIdeal()  { const PartCfg *p = partCur(); return (p && p->idealDs) ? p->idealDs : cfg.idealDs; }
// ghante ka target: part ka -> Machine Setup ka -> shift target / shift ke ghante
uint32_t effHrTgt() {
  const PartCfg *p = partCur();
  if (p && p->hrTgt) return p->hrTgt;
  if (cfg.hrTgt) return cfg.hrTgt;
  uint32_t t = effTarget();
  if (!t) return 0;
  int s = curShift >= 0 ? curShift : 0;
  long len = (shiftStartMin[(s + 1) % 3] - shiftStartMin[s] + 1440) % 1440; if (!len) len = 480;
  return (t * 60UL + len / 2) / len;
}
// part badlo (0 = koi nahi). Naya part = batch ginti 0, part ki ginti 0
bool partSelect(int n, const char *who) {
  if (n < 0 || n > NPART) return false;
  if (n > 0 && !cfg.part[n - 1].name.length()) return false;
  if (n == partSel) return true;
  String from = partSel ? cfg.part[partSel - 1].name : String("-");
  partSel = n; preferences.putUChar("partSel", partSel);
  partCnt = 0; lastSavedPartCnt = 0; preferences.putULong("ptCnt", 0);
  batchCnt = 0; batchFull = false; preferences.putULong("bcnt", 0); lastSavedBatch = batchNo * 100000UL;
  targetLogged = false;
  if (hrCur >= 0) hrTg[hrCur] = effHrTgt();
  char m[64]; snprintf(m, sizeof(m), "PART: %s -> %s (%s)", from.c_str(), n ? cfg.part[n - 1].name.c_str() : "-", who); addLog(m); Serial.println(m);
  apiForcePush = true;
  return true;
}
bool partNext(const char *who) {         // button: agla part (khaali chhod ke)
  for (int k = 1; k <= NPART; k++) { int n = (partSel + k - 1) % NPART + 1; if (cfg.part[n - 1].name.length()) return partSelect(n, who); }
  return false;
}
// ---- ghante-wise (har 60 s + power / state / restart par) ----
void hourSave(bool slow) {
  if (memcmp(hrCnt, hrSaved, sizeof(hrCnt))) { preferences.putBytes("hrc", hrCnt, sizeof(hrCnt)); memcpy(hrSaved, hrCnt, sizeof(hrSaved)); }
  if (!slow) return;
  if (memcmp(hrTg, hrTgS, sizeof(hrTg)))    { preferences.putBytes("hrt", hrTg, sizeof(hrTg)); memcpy(hrTgS, hrTg, sizeof(hrTgS)); }
  if (memcmp(hrRun, hrRunS, sizeof(hrRun))) { preferences.putBytes("hrr", hrRun, sizeof(hrRun)); memcpy(hrRunS, hrRun, sizeof(hrRunS)); }
}
void hourReset(bool persist) {
  memset(hrCnt, 0, sizeof(hrCnt)); memset(hrTg, 0, sizeof(hrTg)); memset(hrRun, 0, sizeof(hrRun));
  if (persist) {
    preferences.putBytes("hrc", hrCnt, sizeof(hrCnt)); preferences.putBytes("hrt", hrTg, sizeof(hrTg)); preferences.putBytes("hrr", hrRun, sizeof(hrRun));
    memcpy(hrSaved, hrCnt, sizeof(hrSaved)); memcpy(hrTgS, hrTg, sizeof(hrTgS)); memcpy(hrRunS, hrRun, sizeof(hrRunS));
  }
}
// din khatam: us din ke ghante CSV me (/hour_dd_mm_yy.csv) — History me download
void hourCsvDay() {
  if (strlen(hrDay) != 8) return;
  bool any = false;
  for (int h = 0; h < 24; h++) if (hrCnt[h] || hrRun[h]) { any = true; break; }
  if (!any) return;
  char fn[40]; dayFile(fn, "hour", hrDay);
  if (LittleFS.exists(fn)) return;
  File f = LittleFS.open(fn, "w"); if (!f) return;
  f.println("date,hour,count,target,run_min");
  int h0 = shiftStartMin[0] / 60;
  for (int k = 0; k < 24; k++) { int h = (h0 + k) % 24; if (hrCnt[h] || hrRun[h] || hrTg[h]) f.printf("%s,%02d:00,%u,%u,%u\n", hrDay, h, hrCnt[h], hrTg[h], (unsigned)((hrRun[h] + 30) / 60)); }
  f.close();
}
// production din = Shift A ke start se agle Shift A tak (shift counters bhi tabhi 0 hote hain)
void prodDay(time_t now, char *out) {
  time_t pt = now - (time_t)shiftStartMin[0] * 60; struct tm pd; localtime_r(&pt, &pd);
  strftime(out, 9, "%d/%m/%y", &pd);
}
void hourTick(time_t now, int h) {      // har 1 s (ghadi chal rahi ho to)
  char day[9]; prodDay(now, day);
  if (!hrLoaded) {                       // boot ke baad pehli baar: flash wale ghante (aaj ke hon to)
    hrLoaded = true;
    String d = preferences.isKey("hrDay") ? preferences.getString("hrDay", "") : String();
    if (d.length() == 8) {
      if (preferences.getBytesLength("hrc") == sizeof(hrCnt)) preferences.getBytes("hrc", hrCnt, sizeof(hrCnt));
      if (preferences.getBytesLength("hrt") == sizeof(hrTg))  preferences.getBytes("hrt", hrTg, sizeof(hrTg));
      if (preferences.getBytesLength("hrr") == sizeof(hrRun)) preferences.getBytes("hrr", hrRun, sizeof(hrRun));
      memcpy(hrSaved, hrCnt, sizeof(hrSaved)); memcpy(hrTgS, hrTg, sizeof(hrTgS)); memcpy(hrRunS, hrRun, sizeof(hrRunS));
      strncpy(hrDay, d.c_str(), 8); hrDay[8] = 0;
    } else { strncpy(hrDay, day, 8); hrDay[8] = 0; preferences.putString("hrDay", hrDay); }
  }
  if (hrCur >= 0 && hrCur != h) alertHour(hrCur);   // U2.4: pichhla ghanta poora hua
  if (strcmp(day, hrDay) != 0) {         // naya din
    hourCsvDay(); hourReset(true);
    strncpy(hrDay, day, 8); hrDay[8] = 0; preferences.putString("hrDay", hrDay);
  }
  hrCur = h;
  uint32_t ht = effHrTgt(); hrTg[h] = ht > 65535 ? 65535 : (uint16_t)ht;
  if (sysState == ST_RUNNING && hrRun[h] < 3600) hrRun[h]++;
}
String hourArr(const uint16_t *a) { String j = "["; for (int h = 0; h < 24; h++) { if (h) j += ","; j += String(a[h]); } return j + "]"; }
// ---- maintenance / tool life ----
void mntSave() { if (memcmp(mntUsed, mntSaved, sizeof(mntUsed))) { preferences.putBytes("mntu", mntUsed, sizeof(mntUsed)); memcpy(mntSaved, mntUsed, sizeof(mntSaved)); } }
// flash ki umar: tool life + part ki ginti har 60 s (aur power / state / restart par turant). Mukhya ginti 10 s wali hi.
void slowSave() { mntSave(); if (partCnt != lastSavedPartCnt) { preferences.putULong("ptCnt", partCnt); lastSavedPartCnt = partCnt; } }
uint64_t mntLimU(int i) { return cfg.mnt[i].type == 2 ? (uint64_t)cfg.mnt[i].lim * 3600ULL : (uint64_t)cfg.mnt[i].lim; }
bool mntOn(int i) { return cfg.mnt[i].type && cfg.mnt[i].lim && cfg.mnt[i].name.length(); }
void mntEval() {
  static bool first = true;
  uint8_t d = 0, w = 0;
  for (int i = 0; i < NMNT; i++) {
    if (!mntOn(i)) continue;
    uint64_t L = mntLimU(i), u = mntUsed[i];
    if (u >= L) d |= (1 << i); else if (u * 10 >= L * 9) w |= (1 << i);
  }
  uint8_t nw = d & ~mntDue;
  if (nw && !first) {                    // boot par alarm log khud batata hai
    for (int i = 0; i < NMNT; i++) if (nw & (1 << i)) { char m[64]; snprintf(m, sizeof(m), "SERVICE DUE: %s", cfg.mnt[i].name.c_str()); addLog(m); Serial.println(m); }
    apiForcePush = true;
  }
  first = false;
  mntDue = d; mntWarn = w;
}
void mntTick(unsigned long ms) {         // har 1 s
  if (sysState == ST_RUNNING) for (int i = 0; i < NMNT; i++) if (cfg.mnt[i].type == 2) mntUsed[i]++;
  mntEval();
  static unsigned long sv = 0;
  if (ms - sv >= 60000UL) { sv = ms; slowSave(); }
}
int mntIdx(String a) { a.trim(); return (a.length() == 1 && a[0] >= '0' && a[0] < '0' + NMNT) ? a[0] - '0' : -1; }
bool mntReset(int i, const char *who) {
  if (i < 0 || i >= NMNT || !cfg.mnt[i].type) return false;
  char t[80];
  if (cfg.mnt[i].type == 2) snprintf(t, sizeof(t), "Maintenance done: %s (%.1f h) - %s", cfg.mnt[i].name.c_str(), mntUsed[i] / 3600.0f, who);
  else snprintf(t, sizeof(t), "Maintenance done: %s (%lu pcs) - %s", cfg.mnt[i].name.c_str(), (unsigned long)mntUsed[i], who);
  addLog(t); Serial.println(t);
  mntUsed[i] = 0; mntSave(); mntEval(); apiForcePush = true;
  return true;
}
// api = cloud ke naam (name/type/used/limit/due), warna dashboard (chhote naam + index)
String mntJson(bool api) {
  String j = "["; bool f = true;
  for (int i = 0; i < NMNT; i++) {
    if (!mntOn(i)) continue;
    const MntCfg &m = cfg.mnt[i];
    String u = m.type == 2 ? String(mntUsed[i] / 3600.0f, 1) : String((unsigned long)mntUsed[i]);
    bool d = (mntDue >> i) & 1, w = (mntWarn >> i) & 1;
    if (!f) j += ","; f = false;
    if (api) j += "{\"name\":\"" + jsonEscape(m.name) + "\",\"type\":\"" + String(m.type == 2 ? "hours" : "pcs") + "\",\"used\":" + u + ",\"limit\":" + String(m.lim) + ",\"due\":" + String(d ? 1 : 0) + "}";
    else j += "{\"i\":" + String(i) + ",\"n\":\"" + jsonEscape(m.name) + "\",\"t\":" + String(m.type) + ",\"u\":" + u + ",\"l\":" + String(m.lim) + ",\"d\":" + String(d ? 1 : 0) + ",\"w\":" + String(w ? 1 : 0) + "}";
  }
  return j + "]";
}
void countHooks() {                      // har production count par (Line A / B)
  if (hrCur >= 0 && hrCnt[hrCur] < 65535) hrCnt[hrCur]++;
  partCnt++;
  for (int i = 0; i < NMNT; i++) if (cfg.mnt[i].type == 1) mntUsed[i]++;
  mntEval();
}

// ==================== COUNTS: reset / batch / reject ====================
// U2.2: ginti badli -> turant flash me (10 s me max ek baar, tez machine par flash ki umar);
// power cut / state badla / restart se pehle turant (shift bhi)
bool countsDirty() {
  return productionCount != lastSavedCount || todayProd != lastSavedToday || countB != lastSavedB || todayB != lastSavedTodayB ||
         batchCnt + batchNo * 100000UL != lastSavedBatch || mRejToday != lastSavedMRej || memcmp(cVal, cSaved, sizeof(cVal)) != 0;
}
void countSave(bool all) {
  static char dayS[9] = "";
  lastCountSaveMs = millis();
  bool dayNeed = false;
  if (productionCount != lastSavedCount) { preferences.putULong("pcount", productionCount); lastSavedCount = productionCount; }
  if (todayProd != lastSavedToday)       { preferences.putULong("tpCnt", todayProd); lastSavedToday = todayProd; dayNeed = true; }
  if (countB != lastSavedB)              { preferences.putULong("pcountb", countB); lastSavedB = countB; }
  if (todayB != lastSavedTodayB)         { preferences.putULong("tpCntB", todayB); lastSavedTodayB = todayB; dayNeed = true; }
  unsigned long bk = batchCnt + batchNo * 100000UL;
  if (bk != lastSavedBatch)              { preferences.putULong("bcnt", batchCnt); preferences.putULong("bno", batchNo); lastSavedBatch = bk; }
  if (mRejToday != lastSavedMRej)        { preferences.putULong("tpRej", mRejToday); lastSavedMRej = mRejToday; dayNeed = true; }
  if (dayNeed && strcmp(dayS, powerDay) != 0) { preferences.putString("tpDay", powerDay); strncpy(dayS, powerDay, sizeof(dayS) - 1); dayS[sizeof(dayS) - 1] = 0; }
  if (memcmp(cVal, cSaved, sizeof(cVal))) { preferences.putBytes("cval", cVal, sizeof(cVal)); memcpy(cSaved, cVal, sizeof(cSaved)); }
  if (all) { shiftSave(); shiftSaveMs = millis(); hourSave(true); slowSave(); }   // U2.3: ghanta / part / tool bhi
}
void resetAllCounts(const char *who) {
  productionCount = 0; sessionStartCount = 0; todayProd = 0; countB = 0; todayB = 0;
  batchCnt = 0; batchFull = false; mRejToday = 0;
  for (int L = 0; L < NLINE; L++) { SeqLine &q = ln[L]; q.done = q.inc = q.rej = q.streak = 0; q.cycSum = q.cycN = q.cycMin = q.cycMax = 0; q.lastCycleS = 0; }
  preferences.putULong("pcount", 0); preferences.putULong("tpCnt", 0); preferences.putULong("pcountb", 0); preferences.putULong("tpCntB", 0);
  preferences.putULong("bcnt", 0); preferences.putULong("tpRej", 0);
  lastSavedCount = lastSavedToday = lastSavedB = lastSavedTodayB = lastSavedBatch = lastSavedMRej = 0;
  partCnt = 0; lastSavedPartCnt = 0; preferences.putULong("ptCnt", 0); hourReset(true);   // U2.3 (tool life nahi)
  char m[48]; snprintf(m, sizeof(m), "Counter Reset to 0 (%s)", who); addLog(m); Serial.println(m);
  apiForcePush = true;
}
void batchReset(const char *who) {
  char m[64]; snprintf(m, sizeof(m), "Batch reset (was %lu pcs) - %s", batchCnt, who); addLog(m); Serial.println(m);
  batchCnt = 0; batchFull = false;
  preferences.putULong("bcnt", 0); lastSavedBatch = 0;
  apiForcePush = true;
}
void manualReject(const char *who) {
  mRejToday++;
  if (curShift >= 0) shiftStat[curShift].mrej++;
  evAcc[0] |= EV_REJECT;
  char m[48]; snprintf(m, sizeof(m), "REJECT +1 (%s) = %lu today", who, mRejToday); addLog(m); Serial.println(m);
  apiForcePush = true;
}

// ==================== DI BUTTONS (batch reset / count reset / reject / call / reason) ====================
void fnLoop(bool seed) {
  static bool prev[NSEN];
  unsigned long now = millis();
  for (int i = 0; i < NSEN; i++) {
    bool on = senStable[i];
    if (seed) { prev[i] = on; cntRstHeld[i] = 0; continue; }
    bool rise = on && !prev[i];
    prev[i] = on;
    if (i == cfg.estopDi || i == cfg.powerDi) continue;
    switch (cfg.fn[i]) {
      case FN_BATCHRST: if (rise) batchReset("button"); break;
      case FN_REJECT:   if (rise) manualReject("button"); break;
      case FN_CALL:
        if (rise) {
          callActive = !callActive;
          char m[48]; snprintf(m, sizeof(m), "OPERATOR CALL %s (DI%d)", callActive ? "ON" : "off", i + 1); addLog(m); Serial.println(m);
          apiForcePush = true;
        }
        break;
      case FN_REASON:
        if (rise) {
          if (sysState == ST_RUNNING) Serial.printf("[FN] DI%d reason: machine RUNNING -> ignore\n", i + 1);
          else setDownReason(cfg.sn[i], "", "button");
        }
        break;
      case FN_PART:          // U2.3: agla part
        if (rise) { if (partNext("button")) bzLeft = 1; else Serial.println(F("[FN] no part set (Studio Machine Setup card 7B)")); }
        break;
      case FN_CNTRST:        // 3 s dabake rakho (galti se na ho)
        if (on) {
          if (!cntRstHeld[i]) cntRstHeld[i] = now;
          else if (cntRstHeld[i] != 1 && now - cntRstHeld[i] >= 3000) { resetAllCounts("button 3s"); bzLeft = 1; cntRstHeld[i] = 1; }
        } else cntRstHeld[i] = 0;
        break;
      default: break;
    }
  }
}

// ==================== ALARMS ====================
const char *almName(int b) {
  switch (b) { case 0: return "Sensor stuck"; case 1: return "No count"; case 2: return "Cycle too long"; case 3: return "Repeated incomplete cycles"; case 4: return "Operator call"; case 5: return "Service due"; case 6: return "No data from PLC"; case 7: return "Warranty expired - next START blocked"; }
  return "?";
}
String almText(int b) {           // b = bit; 8+ = rule alarm
  if (b >= 8) { const RuleCfg &R = cfg.rule[b - 8]; return R.name.length() ? R.name : ("Rule " + String(b - 7)); }
  String t = almName(b);
  if (b == 0 && almStuckDi >= 0) t += " DI" + String(almStuckDi + 1) + " " + cfg.sn[almStuckDi];
  if (b == 1) t += " (" + String(cfg.alDeadM) + " min)";
  if (b == 2) t += " (> " + String(cfg.alCycS) + " s)";
  if (b == 3) t += " (" + String(cfg.alInc) + "x)";
  if (b == 5) { String n; for (int i = 0; i < NMNT; i++) if ((mntDue >> i) & 1) { n += n.length() ? ", " : ": "; n += cfg.mnt[i].name; } t += n; }
  if (b == 6) { char e[72]; portENTER_CRITICAL(&mbMux); strlcpy(e, mbLink.err, sizeof(e)); portEXIT_CRITICAL(&mbMux); if (e[0]) { t += " ("; t += e; t += ")"; } }   // U2.5
  return t;
}
uint32_t alarmsBuiltIn(unsigned long now) {
  uint32_t a = 0;
  if (cfg.alStuckS) {
    almStuckDi = -1;
    for (int i = 0; i < NSEN; i++)
      if ((countMask & (1 << i)) && senStable[i] && now - senLastChg[i] >= (unsigned long)cfg.alStuckS * 1000UL) { a |= AL_STUCK; almStuckDi = i; break; }
  }
  if (cfg.alDeadM && sysState == ST_RUNNING) {
    unsigned long ref = lastCountTime > phaseStartMillis ? lastCountTime : phaseStartMillis;
    if (now - ref >= (unsigned long)cfg.alDeadM * 60000UL) a |= AL_DEAD;
  }
  for (int L = 0; L < NLINE; L++) {
    if (L == 1 && !cfg.bOn) break;
    const SeqLine &q = ln[L];
    if (cfg.alCycS && q.stage && now - q.cycleStartMs > (unsigned long)cfg.alCycS * 1000UL) a |= AL_CYCLE;
    if (cfg.alInc && q.streak >= cfg.alInc) a |= AL_INC;
  }
  if (callActive) a |= AL_CALL;
  if (mntDue) a |= AL_MAINT;
  if (cfg.mbAlm && mbDownFor(10000)) a |= AL_PLC;  // U2.5: 10 s se PLC ka ek bhi tag nahi aaya
  if (cldLockNow) a |= AL_LOCK;                     // U2.6: warranty khatam
  return a;
}
void alarmsLog(uint32_t old, uint32_t now) {
  uint32_t ch = old ^ now;
  if (!ch) return;
  bool rose = false;
  for (int b = 0; b < 8 + NRULE; b++) {
    if (!(ch & (1UL << b))) continue;
    bool on = now & (1UL << b);
    String t = (on ? "ALARM: " : "Alarm cleared: ") + almText(b);
    addLog(t.c_str()); Serial.println(t);
    if (cfg.phAlm) alertAlarm(b, on, almText(b));   // U2.4
    if (on) rose = true;
  }
  if (rose && cfg.alBz) bzLeft = 3;
  apiForcePush = true;
}

// ==================== RULES (AGAR ... TO ...) ====================
// a = line*10000 + n   (line: 0 = A, 1 = B, 2 = A ya B)
static bool lineEv(uint32_t a, uint8_t ev) {
  int ls = a / 10000;
  if (ls == 1) return evCur[1] & ev;
  if (ls == 2) return (evCur[0] | evCur[1]) & ev;
  return evCur[0] & ev;
}
uint8_t diForRules() { return (senMaskNow & ~forceDi) | (forceDiVal & forceDi); }   // Force sirf rules me; count / E-STOP asli sensor se
bool condEval(uint8_t c, uint32_t a) {
  int ls = a / 10000, n = a % 10000;
  const SeqLine &q = ln[ls == 1 ? 1 : 0];
  switch (c) {
    case C_DION:     return n >= 1 && n <= NSEN && ((diForRules() >> (n - 1)) & 1);
    case C_DIOFF:    return n >= 1 && n <= NSEN && !((diForRules() >> (n - 1)) & 1);
    case C_RUN:      return sysState == ST_RUNNING;
    case C_IDLE:     return sysState == ST_IDLE;
    case C_STOP:     return sysState == ST_STOPPED;
    case C_NOTRUN:   return sysState != ST_RUNNING;
    case C_STEP:     if (ls == 2) return (ln[0].stage == n) || (cfg.bOn && ln[1].stage == n); return q.stage == n;
    case C_CYCLE:    if (ls == 2) return ln[0].stage || (cfg.bOn && ln[1].stage); return q.stage > 0;
    case C_EVERYN: {
      if (!n || !lineEv(a, EV_COUNT)) return false;
      unsigned long v = (ls == 1) ? countB : (ls == 2 ? productionCount + countB : productionCount);
      return v % n == 0;
    }
    case C_COUNT:     return lineEv(a, EV_COUNT);
    case C_REJECT:    return lineEv(a, EV_REJECT);
    case C_INC:       return lineEv(a, EV_INC);
    case C_TARGET:    return effTarget() && shiftTotal() >= effTarget();
    case C_BATCHDONE: return evCur[2] & EV_BATCH;
    case C_BATCHFULL: return batchFull;
    case C_ANYALM:    return almMask != 0;
    case C_ALSTUCK:   return almMask & AL_STUCK;
    case C_ALDEAD:    return almMask & AL_DEAD;
    case C_ALCYC:     return almMask & AL_CYCLE;
    case C_ALINC:     return almMask & AL_INC;
    case C_CALL:      return callActive;
    case C_ESTOP:     return estopActive;
    case C_POWERCUT:  return !powerOk;
    case C_REASON:    return reasonLock || reasonNeeded();
    case C_SHIFT:     return evCur[2] & EV_SHIFT;
    case C_ALWAYS:    return true;
    case C_MON:       return a < NMEM && ((mSnap >> a) & 1);
    case C_MOFF:      return a < NMEM && !((mSnap >> a) & 1);
    case C_DOON:      return a >= 1 && a <= 8 && ((relayShadow >> (a - 1)) & 1);
    case C_DOOFF:     return a >= 1 && a <= 8 && !((relayShadow >> (a - 1)) & 1);
    case C_CGE:       return ls < NCTR && n > 0 && cSnap[ls] >= n;
    case C_DIUP:      return n >= 1 && n <= NSEN && ((diUp >> (n - 1)) & 1);
    case C_DIDN:      return n >= 1 && n <= NSEN && ((diDn >> (n - 1)) & 1);
    case C_FIRST:     return plcFirst;
    // U2.5: PLC tag (a = 1..16) - sirf taaza value par; link toota ho to ON / OFF dono false
    case C_TAGON:     { double v; return a >= 1 && a <= NTAG && mbGet(a - 1, v) && v != 0; }
    case C_TAGOFF:    { double v; return a >= 1 && a <= NTAG && mbGet(a - 1, v) && v == 0; }
    case C_TAGHI:     { double v; return a >= 1 && a <= NTAG && cfg.tag[a - 1].hasHi && mbGet(a - 1, v) && v >= cfg.tag[a - 1].hi; }
    case C_TAGLO:     { double v; return a >= 1 && a <= NTAG && cfg.tag[a - 1].hasLo && mbGet(a - 1, v) && v <= cfg.tag[a - 1].lo; }
    case C_PLCERR:    return mbDownFor(3000);
    default:          return false;
  }
}
uint8_t ruleOn = 0, ruleOff = 0; bool ruleAllOff = false; uint32_t ruleAlm = 0;
static void setCountBlock(bool block, const char *by) {
  if (block == countBlocked) return;
  countBlocked = block;
  if (block) { strncpy(countBlockBy, by, sizeof(countBlockBy) - 1); countBlockBy[sizeof(countBlockBy) - 1] = 0; }
  char m[64]; snprintf(m, sizeof(m), block ? "Count blocked (rule: %s)" : "Count resumed (%s)", block ? countBlockBy : "rule cleared");
  addLog(m); Serial.println(m);
}
// ek PLC scan: input (DI / event / M / C ki tasveer) -> saare rules -> M / C / latch ek saath badalte hain
void rulesLoop(unsigned long now) {
  for (int k = 0; k < 3; k++) { evCur[k] = evAcc[k]; evAcc[k] = 0; }
  static uint8_t diPrev = 0; static bool diSeed = false;
  uint8_t di = diForRules();
  if (!diSeed) { diPrev = di; diSeed = true; }
  diUp = di & ~diPrev; diDn = diPrev & ~di; diPrev = di;
  if (!plcRun) {                                 // STOP
    ruleOn = ruleOff = 0; ruleAllOff = false; ruleAlm = 0; ruleActive = ruleC1 = ruleC2 = 0;
    setCountBlock(false, "");
    return;
  }
  mSnap = mLatch | mCoil; memcpy(cSnap, cVal, sizeof(cSnap));
  uint16_t mOn = 0, mSet = 0, mRst = 0, mTog = 0; uint8_t lSet = 0, lRst = 0, lTog = 0, cRst = 0;
  uint32_t tr1 = 0, tr2 = 0;
  uint8_t on = 0, off = 0; bool alloff = false, block = false; uint32_t alm = 0, actv = 0;
  const char *blockBy = "";
  for (int r = 0; r < NRULE; r++) {
    const RuleCfg &R = cfg.rule[r];
    RuleRt &t = rrt[r];
    if (!R.en || R.c1 == C_NONE || R.act == A_NONE) { if (t.active || t.pulseUntil || t.pendAt || t.trueSince) t = RuleRt(); continue; }
    bool v1 = condEval(R.c1, R.a1), v = v1;
    if (v1) tr1 |= (1UL << r);
    if (R.op && R.c2 != C_NONE) {
      bool v2 = condEval(R.c2, R.a2);
      if (v2) tr2 |= (1UL << r);
      v = (R.op == 1) ? (v1 && v2) : (R.op == 2) ? (v1 || v2) : (v1 && !v2);
    }
    bool isEv = condIsEvent(R.c1) || (R.op == 2 && condIsEvent(R.c2)) || (R.op == 1 && condIsEvent(R.c2));
    bool fire;
    if (isEv) {                                  // event: on-delay = event ke itne sec baad
      if (v) t.pendAt = (now + (unsigned long)R.dly * 1000UL) | 1;
      fire = t.pendAt && (long)(now - t.pendAt) >= 0;
      if (fire) t.pendAt = 0;
    } else {                                     // level: itne sec lagatar true
      if (v) { if (!t.trueSince) t.trueSince = now ? now : 1; fire = now - t.trueSince >= (unsigned long)R.dly * 1000UL; }
      else { t.trueSince = 0; fire = false; }
    }
    if (fire) t.holdUntil = R.hold ? ((now + (unsigned long)R.hold * 1000UL) | 1) : 0;
    bool act = fire || (t.holdUntil && (long)(now - t.holdUntil) < 0);
    if (!act) t.holdUntil = 0;
    bool rise = act && !t.active;
    t.active = act;
    uint8_t bit = (R.out >= 1 && R.out <= 8) ? (1 << (R.out - 1)) : 0;
    uint16_t mb = (R.out >= 1 && R.out <= NMEM) ? (1 << (R.out - 1)) : 0;
    if (rise) {
      t.n++;
      switch (R.act) {
        case A_PULSE:    t.pulseUntil = (now + (unsigned long)(R.tm ? R.tm : 1) * 1000UL) | 1; break;
        case A_BATCHRST: batchReset("rule"); break;
        case A_REJECT:   manualReject("rule"); break;
        case A_BEEP:     bzLeft = R.tm ? (R.tm > 20 ? 20 : R.tm) : 1; break;
        case A_REASON:   if (sysState != ST_RUNNING && !reasonGiven) setDownReason(R.name.length() ? R.name : String("Rule"), "", "rule"); break;
        case A_SET:      lSet |= bit; break;
        case A_TOG:      lTog |= bit; break;
        case A_MSET:     mSet |= mb; break;
        case A_MTOG:     mTog |= mb; break;
        case A_CINC:     if (bit && cVal[R.out - 1] < 9999) cVal[R.out - 1]++; break;
        case A_PHONE:    alertRule(r); break;    // U2.4
        default: break;
      }
    }
    if (act) {
      actv |= (1UL << r);
      switch (R.act) {
        case A_ON:     on |= bit; break;
        case A_RESET:  lRst |= bit; break;       // RESET jab tak daba, SET nahi lagega (STOP button jaisa)
        case A_MON:    mOn |= mb; break;
        case A_MRST:   mRst |= mb; break;
        case A_CRST:   cRst |= bit; break;
        case A_BLINK:  { unsigned long p = (unsigned long)(R.tm ? R.tm : 5) * 100UL; if ((now / p) % 2 == 0) on |= bit; } break;
        case A_OFF:    off |= bit; break;
        case A_ALLOFF: alloff = true; break;
        case A_ALARM:  alm |= (1UL << r); break;
        case A_BLOCK:  block = true; blockBy = R.name.length() ? R.name.c_str() : "rule"; break;
        default: break;
      }
    }
    if (t.pulseUntil) { if ((long)(now - t.pulseUntil) < 0) { on |= bit; actv |= (1UL << r); } else t.pulseUntil = 0; }
    if (actv & (1UL << r)) t.seenMs = now ? now : 1;
    else if (t.seenMs && now - t.seenMs < 700) actv |= (1UL << r);      // pal bhar ke event bhi Online me dikhein
  }
  mLatch = ((mLatch ^ mTog) | mSet) & ~mRst;     // RESET sabse upar
  mCoil = mOn;
  latchMask = ((latchMask ^ lTog) | lSet) & ~lRst;
  if (estopActive && cfg.estopOff) latchMask = 0; // E-STOP chhodne par latch wala DO apne aap wapas ON nahi
  for (int k = 0; k < NCTR; k++) if (cRst & (1 << k)) cVal[k] = 0;
  ruleOn = on; ruleOff = off; ruleAllOff = alloff; ruleAlm = alm; ruleActive = actv; ruleC1 = tr1; ruleC2 = tr2;
  setCountBlock(block, blockBy);
  plcFirst = false;
}

// ==================== PLC CONTROL: RUN / STOP, Force, M / C likhna ====================
// "" = ho gaya, warna galti ka text
String plcCmd(String c, const char *who) {
  c.trim(); c.toLowerCase();
  char m[64];
  if (c == "run" || c == "stop") {
    bool r = (c == "run");
    if (r != plcRun) {
      plcRun = r; pcfg.putBool("plcrun", r);
      mLatch = mCoil = mSnap = 0; latchMask = 0; manualOut = 0; plcFirst = true;
      for (int i = 0; i < NRULE; i++) rrt[i] = RuleRt();
      snprintf(m, sizeof(m), r ? "PLC RUN (%s)" : "PLC STOP - rules off, DO OFF (%s)", who); addLog(m); Serial.println(m);
      outputsLoop(); apiForcePush = true;
    }
    return "";
  }
  if (c == "force clr") {
    if (forceDi || forceDo) addLog("All forces cleared");
    forceDi = forceDiVal = forceDo = forceDoVal = 0; outputsLoop(); return "";
  }
  int sp = c.lastIndexOf(' ');
  if (sp < 0) return "run / stop / force di1 1 / force do1 0 / force clr / m 0 1 / c 0 0";
  String val = c.substring(sp + 1), t = c.substring(0, sp); t.trim();
  if (t.startsWith("force ")) {
    t = t.substring(6); t.trim();
    bool di = t.startsWith("di"), dq = t.startsWith("do");
    int n = t.length() == 3 ? t[2] - '0' : 0;
    if ((!di && !dq) || n < 1 || n > 8) return "force di1..di8 / do1..do8";
    if (val != "0" && val != "1" && val != "x") return "force 1 / 0 / x";
    uint8_t b = 1 << (n - 1), &fm = di ? forceDi : forceDo, &fv = di ? forceDiVal : forceDoVal;
    if (dq && val == "1" && estopActive && cfg.estopOff) return "E-STOP pressed - DO force ON not allowed";
    if (val == "x") { fm &= ~b; fv &= ~b; } else { fm |= b; if (val == "1") fv |= b; else fv &= ~b; }
    snprintf(m, sizeof(m), "FORCE %s%d %s (%s)", di ? "DI" : "DO", n, val == "x" ? "cleared" : (val == "1" ? "ON" : "OFF"), who); addLog(m); Serial.println(m);
    if (dq) outputsLoop();
    return "";
  }
  if ((t.startsWith("m ") || t.startsWith("c ")) && t.length() > 2) {
    if (!isdigit((unsigned char)t[2]) || !isdigit((unsigned char)val[0])) return "m 0..15 0/1 | c 0..7 0..9999";
    int n = t.substring(2).toInt(); long v = val.toInt();
    if (t[0] == 'm') { if (n >= NMEM) return "M0..M15"; if (!plcRun) return "PLC is in STOP - RUN first"; if (v) mLatch |= (1 << n); else mLatch &= ~(1 << n); }
    else { if (n >= NCTR || v > 9999) return "C0..C7, 0..9999"; cVal[n] = v; }
    snprintf(m, sizeof(m), "%c%d = %ld (%s)", t[0] == 'm' ? 'M' : 'C', n, t[0] == 'm' ? (v ? 1L : 0L) : v, who); addLog(m); Serial.println(m);
    return "";
  }
  return "unknown PLC command";
}
// Online monitor. full = Machine Setup table (har rule ka haal), warna chhota (Live / dashboard)
String plcJson(bool full) {
  String j = ",\"run\":" + String(plcRun ? 1 : 0) + ",\"m\":" + String((uint16_t)(mLatch | mCoil)) + ",\"mUse\":" + String(mUse) + ",\"cUse\":" + String(cUse) + ",\"c\":[";
  for (int i = 0; i < NCTR; i++) { if (i) j += ","; j += String(cVal[i]); }
  j += "],\"fDi\":" + String(forceDi) + ",\"fDiV\":" + String(forceDiVal) + ",\"fDo\":" + String(forceDo) + ",\"fDoV\":" + String(forceDoVal);
  if (!full) return j;
  unsigned long now = millis();
  j += ",\"c1\":" + String(ruleC1) + ",\"c2\":" + String(ruleC2) + ",\"rn\":[";
  for (int r = 0; r < NRULE; r++) { if (r) j += ","; j += String(rrt[r].n); }
  j += "],\"rt\":[";                             // timer 0.1 s: + = on-delay kitna hua, - = pulse / off-delay kitna baaki
  for (int r = 0; r < NRULE; r++) {
    const RuleRt &t = rrt[r]; long v = 0;
    if (t.pulseUntil) v = -(long)(t.pulseUntil - now) / 100;
    else if (t.holdUntil && !t.trueSince) v = -(long)(t.holdUntil - now) / 100;
    else if (cfg.rule[r].dly && t.pendAt) v = (long)cfg.rule[r].dly * 10 - (long)(t.pendAt - now) / 100;
    else if (cfg.rule[r].dly && t.trueSince) { v = (now - t.trueSince) / 100; if (v > (long)cfg.rule[r].dly * 10) v = (long)cfg.rule[r].dly * 10; }
    if (r) j += ","; j += String(v);
  }
  return j + "]";
}

// ==================== OUTPUTS (status DO + rules + manual) ====================
void outputsLoop() {
  static bool prevEstop = false;
  if (estopActive && !prevEstop) {                           // E-STOP ke baad manual / force ON DO apne aap wapas ON nahi
    manualOut = 0;
    if (forceDoVal) { forceDo &= ~forceDoVal; forceDoVal = 0; addLog("E-STOP: DO force ON cleared"); }
  }
  prevEstop = estopActive;
  uint8_t runBit = (cfg.outCh >= 1 && cfg.outCh <= 8) ? (1 << (cfg.outCh - 1)) : 0;
  uint8_t want = manualOut & ~ruleOutMask & ~runBit;
  if (runBit && sysState == ST_RUNNING) want |= runBit;
  want |= ruleOn | latchMask;
  want &= ~ruleOff;
  if (ruleAllOff || !plcRun) want = 0;
  want = (want & ~forceDo) | (forceDoVal & forceDo);         // Force rules aur STOP se upar ...
  if (estopActive && cfg.estopOff) want = 0;                 // ... par E-STOP se neeche
  // U2.6: START permit DO - sirf warranty lock chalata hai (rules / manual / force / STOP / E-STOP isko nahi chhoote)
  if (cfg.cldDo >= 1 && cfg.cldDo <= 8) {
    uint8_t pb = 1 << (cfg.cldDo - 1);
    bool on = cfg.cldInv ? cldBlocked : !cldBlocked;
    want = on ? (want | pb) : (want & ~pb);
  }
  relayState = (sysState == ST_RUNNING);
  if (want != relayShadow || !relayWritten) {
    relayShadow = want; relayWritten = true;
    if (!tcaWrite(TCA_REG_OUTPUT, outByte(relayShadow))) Serial.println(F("WARNING: TCA9554 write failed"));
  }
}
void buzzerLoop() {
  unsigned long now = millis();
  if (bzLeft && (long)(now - bzNextMs) >= 0) { beep(2200, 150); bzLeft--; bzNextMs = now + 300; }
}
// U2.9: password bhool gaye -> board chalte hue BOOT button 10 s dabaye rakho -> 3 beep + neeli LED, USB 10 min khula
void usbBootBtnLoop() {
  static unsigned long downAt = 0; static bool fired = false;
  unsigned long now = millis();
  if (digitalRead(BOOT_BTN_PIN) == LOW) {
    if (!downAt) downAt = now | 1UL;
    else if (!fired && now - downAt >= 10000UL) {
      fired = true; usbAuthOpen("BOOT button");
      bzLeft = 3; bzNextMs = now; flashLed(0, 0, 80, 3000);
      Serial.println(F("@@OK auth boot - USB unlocked for 10 min (BOOT button)"));
    }
  } else { downAt = 0; fired = false; }
}

// ==================== E-STOP / POWER ====================
void updateEstop() {
  bool e = cfg.estopDi >= 0 && senStable[cfg.estopDi];
  if (e != estopActive) {
    estopActive = e;
    Serial.printf("[ESTOP] %s\n", e ? "PRESSED" : "released");
    addLog(e ? "EMERGENCY STOP pressed -> STOPPED" : "Emergency stop released");
    if (cfg.phAlm) alertPush(e ? 1 : 2, e ? "EMERGENCY STOP pressed" : "E-STOP released", "", false);   // U2.4
  }
}
void checkPower() {
  unsigned long now = millis();
  bool raw = (cfg.powerDi >= 0) ? senStable[cfg.powerDi] : true;
  if (!powerInitDone) { powerOk = powerLastRaw = raw; powerRawSince = now; powerInitDone = true; return; }
  if (raw != powerLastRaw) { powerLastRaw = raw; powerRawSince = now; if (!raw && now - lastCountSaveMs > 1000) countSave(true); return; }   // U2.2: power ja rahi -> pehle save
  if (raw == powerOk || now - powerRawSince < POWER_STABLE_MS) return;
  powerOk = raw;
  char ts[24]; getCurrentTime(ts); syncPowerDay(ts);
  if (!powerOk) {
    strncpy(powerCutStartTime, ts, sizeof(powerCutStartTime) - 1); powerCutStartTime[sizeof(powerCutStartTime) - 1] = '\0';
    powerCutStartMillis = now; todayPowerCuts++;
    addLog("POWER CUT detected"); Serial.println(F("POWER FAILURE DETECTED"));
    if (cfg.phAlm) alertPush(1, "POWER CUT", "Machine power lost", false);   // U2.4
  } else {
    unsigned long dur = (now - powerCutStartMillis) / 1000;
    todayPowerCutSec += dur; savePowerCut(powerCutStartTime, ts, dur);
    char m[64]; snprintf(m, sizeof(m), "POWER RESTORED after %lum %lus", dur / 60, dur % 60); addLog(m); Serial.println(m);
    if (cfg.phAlm) { char b[48]; snprintf(b, sizeof(b), "Power was off: %lu min %lu s", dur / 60, dur % 60); alertPush(2, "Power restored", b, false); }   // U2.4
    beep(2000, 80); delay(100); beep(2000, 80);
  }
}

// ==================== 3-STATE MACHINE ====================
void setSystemState(SysState newState, const char *reason) {
  if (newState == sysState) return;
  countSave(true);                       // U2.2: state badla -> ginti + shift turant flash me
  SysState oldState = sysState;
  unsigned long now = millis();
  char ts[24]; getCurrentTime(ts); syncPowerDay(ts);
  unsigned long phaseSec = (now - phaseStartMillis) / 1000;
  if (oldState == ST_RUNNING) {
    strncpy(lastOffTime, ts, sizeof(lastOffTime) - 1); lastOffTime[sizeof(lastOffTime) - 1] = '\0';
    unsigned long sc = productionCount - sessionStartCount;
    saveSession(lastOnTime, ts, sc, phaseSec);
    lastSessionCount = sc; lastSessionDuration = phaseSec;
    todayRunSec += phaseSec; todayCount += sc; todaySessions++;
    char msg[64]; snprintf(msg, sizeof(msg), "RUNNING ended (%lu items, %s)", sc, reason); addLog(msg);
  } else if (oldState == ST_IDLE) {
    todayIdleSec += phaseSec; todayIdles++;
    if (phaseSec >= 5) {
      String rs = reasonGiven ? downReason : String(reason);
      if (reasonGiven && downNote.length()) rs += " - " + downNote;
      rs.replace(",", ";");
      saveIdle(idleSince, ts, phaseSec, rs.c_str());
    }
  } else {
    todayStoppedSec += phaseSec;
  }
  if (oldState == ST_RUNNING) downSinceMillis = now;
  sysState = newState; phaseStartMillis = now;
  strncpy(stateWhy, reason, sizeof(stateWhy) - 1); stateWhy[sizeof(stateWhy) - 1] = 0;
  char msg[72];
  if (newState == ST_RUNNING) {
    strncpy(lastOnTime, ts, sizeof(lastOnTime) - 1); lastOnTime[sizeof(lastOnTime) - 1] = '\0';
    sessionStartCount = productionCount; sessionStartMillis = now;
    snprintf(msg, sizeof(msg), "RUNNING MODE Started (%s)", reason); addLog(msg);
    beep(2500, 120);
    downReason = ""; downNote = ""; reasonGiven = false; reasonLock = false;
  } else if (newState == ST_IDLE) {
    strncpy(idleSince, ts, sizeof(idleSince) - 1); idleSince[sizeof(idleSince) - 1] = '\0';
    strncpy(lastOffTime, ts, sizeof(lastOffTime) - 1); lastOffTime[sizeof(lastOffTime) - 1] = '\0';
    snprintf(msg, sizeof(msg), "IDLE MODE Started (%s)", reason); addLog(msg);
    beep(1500, 150);
    if (oldState == ST_RUNNING) flashLed(60, 0, 0, 2000);
  } else {
    strncpy(stoppedSince, ts, sizeof(stoppedSince) - 1); stoppedSince[sizeof(stoppedSince) - 1] = '\0';
    snprintf(msg, sizeof(msg), "STOPPED (%s)", reason); addLog(msg);
    beep(800, 400);
  }
  relayState = (newState == ST_RUNNING);
  outputsLoop();                 // RUN output (outch) + rules turant
  updateStatusLed();
  apiForcePush = true;
  Serial.printf("STATE: %s -> %s  (%s)\n", stateName(oldState), stateName(newState), reason);
}

// ==================== STATUS (URL / sensors) ====================
bool srcIsUrl() { return cfg.stSrc == 0 && cfg.stUrl.length() > 0; }
bool urlFresh(UrlSt &u) { return u.everOk && u.mapped >= 0 && (millis() - u.lastOkMs) < (unsigned long)cfg.stStaleS * 1000UL; }

SysState statusFromSensors(const char **why) {
  unsigned long now = millis();
  static unsigned long offSince = 0;
  if (countMask && (senMaskNow & countMask) == 0) { if (!offSince) offSince = now; } else offSince = 0;
  if (cfg.offStopS && offSince && now - offSince >= (unsigned long)cfg.offStopS * 1000UL) { *why = "sensors: all off"; return ST_STOPPED; }
  for (int L = 0; L < NLINE; L++) {
    if (L == 1 && !cfg.bOn) break;
    if (ln[L].stage > 0) { *why = "sensors: cycle"; return ST_RUNNING; }
    if (ln[L].lastActMs && now - ln[L].lastActMs < (unsigned long)cfg.runHoldS * 1000UL) { *why = "sensors: recent count"; return ST_RUNNING; }
  }
  *why = "sensors: no activity";
  return ST_IDLE;
}

void statusLoop() {
  unsigned long now = millis();
  SysState want; const char *why = "";
  static char whyBuf[48];
  bool immediate = false;
  if (estopActive)   { want = ST_STOPPED; why = "EMERGENCY STOP"; immediate = true; stUsing = "estop"; }
  else if (!powerOk) { want = ST_STOPPED; why = "POWER CUT"; immediate = true; stUsing = "power"; }
  else if (srcIsUrl()) {
    UrlSt u; portENTER_CRITICAL(&urlMux); u = urlSt; portEXIT_CRITICAL(&urlMux);
    if (urlFresh(u)) {
      want = (SysState)u.mapped; snprintf(whyBuf, sizeof(whyBuf), "URL: %s", u.val); why = whyBuf; stUsing = "url";
    } else {
      switch (cfg.stFb) {
        case 0:  want = sysState;   why = "URL offline (hold)"; break;
        case 1:  want = ST_IDLE;    why = "URL offline"; break;
        case 2:  want = ST_STOPPED; why = "URL offline"; break;
        default: want = statusFromSensors(&why); break;
      }
      stUsing = "fallback";
    }
  } else if (cfg.stSrc == 2 && cfg.stTag >= 1 && cfg.stTag <= NTAG && cfg.tag[cfg.stTag - 1].area) {   // U2.5: PLC tag se
    double v; bool f = mbGet(cfg.stTag - 1, v);
    String vt = f ? mbNum(v) : String("");
    int8_t m = f ? mapStatus(vt, cfg.stRun, cfg.stIdle, cfg.stStop) : -1;
    if (m >= 0) { want = (SysState)m; snprintf(whyBuf, sizeof(whyBuf), "PLC: %s = %s", cfg.tag[cfg.stTag - 1].name.c_str(), vt.c_str()); why = whyBuf; stUsing = "plc"; }
    else {
      const char *w = f ? "PLC value not in list" : "PLC offline";
      switch (cfg.stFb) {
        case 0:  want = sysState;   why = w; break;
        case 1:  want = ST_IDLE;    why = w; break;
        case 2:  want = ST_STOPPED; why = w; break;
        default: want = statusFromSensors(&why); break;
      }
      stUsing = "fallback";
    }
  } else { want = statusFromSensors(&why); stUsing = "sensors"; }

  if (want != stCand) { stCand = want; stCandSince = now; }
  if (want == sysState) return;
  if (want == ST_RUNNING) immediate = true;
  if (immediate || now - stCandSince >= (unsigned long)cfg.stStabS * 1000UL) setSystemState(want, why);
}

// ==================== DOWNTIME REASON ====================
unsigned long reasonDownSec() { return (millis() - downSinceMillis) / 1000; }
bool reasonNeeded() { return reasonAfterSec > 0 && sysState != ST_RUNNING && !reasonGiven && reasonDownSec() >= (unsigned long)reasonAfterSec; }
void checkReasonLock() {
  if (!reasonLock && reasonNeeded()) {
    reasonLock = true;
    char msg[80]; snprintf(msg, sizeof(msg), "REASON REQUIRED - machine %lu s down", reasonDownSec());
    addLog(msg); Serial.println(msg);
    beep(1200, 80); delay(60); beep(1200, 80);
    apiForcePush = true;
  }
}
void setDownReason(const String &r, const String &note, const char *who) {
  downReason = r; downNote = note; reasonGiven = true; reasonLock = false;
  char msg[96]; snprintf(msg, sizeof(msg), "Downtime reason: %s%s%s (%s)", r.c_str(), note.length() ? " - " : "", note.c_str(), who);
  addLog(msg); Serial.println(msg);
  beep(2000, 80);
  apiForcePush = true;
}

// ==================== NETWORK HELPERS ====================
bool networkUp() { return eth_connected || (WiFi.status() == WL_CONNECTED); }
void applyPublicDNS() { ip_addr_t d1, d2; IP_ADDR4(&d1, 8, 8, 8, 8); IP_ADDR4(&d2, 1, 1, 1, 1); dns_setserver(0, &d1); dns_setserver(1, &d2); }
void applyRoutePreference() {
  if (eth_connected) { ETH.setDefault(); applyPublicDNS(); }
  else if (WiFi.status() == WL_CONNECTED) { WiFi.STA.setDefault(); }
}

// ==================== U3.2: LAN WATCHDOG (netTask, core 0) ====================
// W5500 kabhi kabhi atak jata hai: LAN link + IP theek dikhte hain par board kuch RECEIVE nahi karta (portal / API "-1", PC se ping /
// ARP nahi, dashboard nahi khulta) — pehle sirf restart se theek hota tha (RF26-000006 par U3.1 LAN OTA ke beech; factory F1.7 me bhi).
// Ab: LAN se 60 s koi jawab nahi (portal / API / status URL ka koi bhi HTTP jawab, ya LAN se dashboard request = zinda) ->
//   gateway ko ping (3) + TCP port 80, portal host + status URL host ko TCP. Koi bhi jawab (SYN-ACK ya RST) = LAN zinda -> kuch nahi.
//   Sab chup = Ethernet chip dobara chalu (ETH.end + begin = W5500 reset; static IP wahi) — counting / DO / rules par koi asar nahi
//   (ye alag task hai, loop chalta rehta hai). 60 s me phir chup = ek baar aur. Phir bhi = board restart, SIRF jab machine RUNNING
//   nahi aur cycle beech me nahi (cloud OTA wala niyam, count pehle save). Is boot me LAN se kabhi jawab aaya hi nahi (khaali LAN /
//   gateway ping nahi deta) = watchdog kuch nahi karta (bina wajah reset nahi). Cable nikla = "ETH Down" = watchdog ka kaam nahi.
#define NET_QUIET_MS 60000UL
volatile uint32_t netRxAt = 0;                       // aakhri baar LAN se jawab (millis)
volatile bool     netEver = false;                   // is boot me LAN se kabhi jawab aaya
volatile bool     netSim = false;                    // USB "NET SIM" (AUTH): jaanch — LAN ko chup maano
volatile bool     netResetReq = false;               // USB "NET RESET" (AUTH): Ethernet abhi dobara chalu
volatile bool     netRestartReq = false, netHung = false;   // loop: board restart jab machine nahi chal rahi
volatile bool     netEvtReset = false, netEvtBack = false;  // loop: addLog / mDNS (task se addLog nahi)
volatile uint16_t netResets = 0;                     // is boot me kitni baar Ethernet dobara chalu kiya
uint8_t           netStage = 0;                      // 0 theek · 1, 2 = itni baar dobara chalu kiya, ab jawab ka intezaar (sirf netTask)
unsigned long     netResetAt = 0;
char              netWhy[64] = "";
String            ethSip, ethSgw, ethSmk;            // static IP (boot par padha; ETHCFG ke baad waise bhi REBOOT)
void netAlive() { if (netSim || !eth_connected) return; netRxAt = millis(); netEver = true; }
void ethStart(bool boot) {                           // W5500 chalu + static IP (setup + watchdog)
  ETH.begin(ETH_PHY_W5500, 1, ETH_CS_PIN, ETH_INT_PIN, cfg.board ? 39 : -1, SPI);
  if (boot) {
    ethSip = preferences.getString("ethIp", ""); ethSgw = preferences.getString("ethGw", ETH_GW_DEFAULT); ethSmk = preferences.getString("ethMask", ETH_MASK_DEFAULT);
    if (ethSip.equalsIgnoreCase("dhcp")) ethSip = "";
  }
  IPAddress ip, gw, mk;
  if (ethSip.length() && ip.fromString(ethSip) && gw.fromString(ethSgw) && mk.fromString(ethSmk)) {
    ETH.config(ip, gw, mk, IPAddress(8, 8, 8, 8), IPAddress(1, 1, 1, 1));
    if (boot) Serial.printf("ETH static IP: %s  gw %s\n", ethSip.c_str(), ethSgw.c_str());
  } else if (boot) Serial.println(F("ETH: DHCP"));
}
static volatile int pingRx = 0; static volatile bool pingEnd = false;
static void pingOkCb(esp_ping_handle_t, void *) { pingRx = pingRx + 1; }
static void pingEndCb(esp_ping_handle_t, void *) { pingEnd = true; }
bool pingIp(const IPAddress &ip, int n) {            // ICMP echo; true = kam se kam ek jawab
  if (!(uint32_t)ip) return false;
  esp_ping_config_t c = ESP_PING_DEFAULT_CONFIG();
  c.count = n; c.interval_ms = 300; c.timeout_ms = 1000; c.data_size = 32; c.task_stack_size = 3072;
  IP_ADDR4(&c.target_addr, ip[0], ip[1], ip[2], ip[3]);
  esp_ping_callbacks_t cb = {}; cb.on_ping_success = pingOkCb; cb.on_ping_end = pingEndCb;
  esp_ping_handle_t h = nullptr; pingRx = 0; pingEnd = false;
  if (esp_ping_new_session(&c, &cb, &h) != ESP_OK) return false;
  esp_ping_start(h);
  unsigned long t = millis(); while (!pingEnd && millis() - t < (unsigned long)n * 1400UL + 600UL) vTaskDelay(pdMS_TO_TICKS(50));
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
bool netProbe(String &how) {                         // true = LAN se jawab aaya
  if (netSim) { how = "simulated silence (NET SIM)"; return false; }
  IPAddress gw = ethGwC;
  if (pingIp(gw, 3)) { how = "gateway " + gw.toString() + " answers ping"; return true; }
  if (tcpAnswer(gw, 80, 2000)) { how = "gateway " + gw.toString() + " answers TCP"; return true; }
  String u1, u2; xSemaphoreTake(cfgMux, portMAX_DELAY); u1 = cfg.cldOn ? cfg.cldUrl : String(""); u2 = cfg.stUrl; xSemaphoreGive(cfgMux);
  IPAddress h; uint16_t p = 0;
  if (urlHostIp(u1, h, p) && !(h == gw) && tcpAnswer(h, p, 2000)) { how = "portal host answers TCP"; return true; }
  if (urlHostIp(u2, h, p) && !(h == gw) && tcpAnswer(h, p, 2000)) { how = "status URL host answers TCP"; return true; }
  how = "no reply from gateway " + gw.toString();
  return false;
}
static void netGuardCb(void *) { netHung = true; }   // ETH.end / begin khud atak gaya (20 s) -> loop board restart (machine idle par)
void ethRestart(const char *why) {                   // sirf netTask
  netResets = netResets + 1; netStage++;
  strlcpy(netWhy, why, sizeof(netWhy));
  Serial.printf("[NET] LAN silent %lu s - %s - restarting the Ethernet chip (%u this boot)\n", (unsigned long)((millis() - netRxAt) / 1000UL), why, (unsigned)netResets);
  esp_timer_handle_t g = nullptr; esp_timer_create_args_t ga = {}; ga.callback = netGuardCb; ga.name = "netguard";
  if (esp_timer_create(&ga, &g) == ESP_OK) esp_timer_start_once(g, 20000000ULL);
  eth_connected = false; vTaskDelay(pdMS_TO_TICKS(300));    // doosre task "eth_connected ?" dekh kar ruk jayein
  ETH.end(); vTaskDelay(pdMS_TO_TICKS(300));
  ethStart(false);
  if (g) { esp_timer_stop(g); esp_timer_delete(g); }
  netResetAt = millis(); netEvtReset = true;
  Serial.println(F("[NET] Ethernet restarted - waiting for LAN"));
}
void netWatchStep() {
  static bool saidOk = false;
  unsigned long now = millis();
  if (netResetReq) { netResetReq = false; if (eth_connected || netStage) ethRestart("USB NET RESET"); else Serial.println(F("[NET] LAN down (cable / switch) - nothing to restart")); return; }
  if (netStage && (long)(netRxAt - netResetAt) > 0) {
    netStage = 0; netRestartReq = false; netEvtBack = true;
    Serial.printf("[NET] LAN answering again after Ethernet restart (%u this boot)\n", (unsigned)netResets);
  }
  if (!netStage && (!eth_connected || !netEver || now - netRxAt < NET_QUIET_MS)) { if (now - netRxAt < NET_QUIET_MS) saidOk = false; return; }
  if (netStage && now - netResetAt < NET_QUIET_MS) return;     // abhi dobara chalu kiya: 60 s jawab ka intezaar
  if (otaCldBusy) return;                                      // cloud OTA download chal raha: uske apne timeout
  String how;
  if (eth_connected && netProbe(how)) { netAlive(); if (!saidOk) Serial.printf("[NET] servers silent but LAN answers (%s) - LAN OK\n", how.c_str()); saidOk = true; return; }
  if (!eth_connected) how = "LAN did not come back";
  if (netStage >= 2) {
    if (!netRestartReq) { netRestartReq = true; Serial.printf("[NET] Ethernet restarted twice, LAN still silent (%s) - board restart when the machine is not running\n", how.c_str()); }
    return;
  }
  ethRestart(how.c_str());
}
void netTask(void *) {
  vTaskDelay(pdMS_TO_TICKS(20000));
  unsigned long last = 0;
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(1000));
    if (netResetReq || millis() - last >= 5000UL) { last = millis(); netWatchStep(); }
  }
}
String netJson() {
  String j = "{\"eth\":" + String(eth_connected ? 1 : 0) + ",\"ip\":\"" + ethIpC.toString() + "\",\"gw\":\"" + ethGwC.toString() + "\"";
  j += ",\"last\":" + String(netEver ? (long)((millis() - netRxAt) / 1000UL) : -1L) + ",\"stage\":" + String(netStage) + ",\"resets\":" + String((unsigned)netResets);
  j += ",\"restartWait\":" + String((netRestartReq || netHung) ? 1 : 0) + ",\"sim\":" + String(netSim ? 1 : 0) + ",\"why\":\"" + jsonEscape(String(netWhy)) + "\"}";
  return j;
}
String isoUtcNow() { time_t now = time(nullptr); struct tm *g = gmtime(&now); char b[24]; strftime(b, sizeof(b), "%Y-%m-%dT%H:%M:%SZ", g); return String(b); }

// ==================== STATUS URL POLL (apiTask) ====================
int urlPoll(const String &url, const String &key, const String &run, const String &idle, const String &stop) {
  static NetworkClient plainC;
  static NetworkClientSecure tlsC;
  static HTTPClient uh;
  static bool begun = false;
  static String curUrl;
  if (stUrlChanged || url != curUrl) { if (begun) uh.end(); begun = false; stUrlChanged = false; curUrl = url; }
  if (!begun) {
    uh.setTimeout(2500); uh.setConnectTimeout(2500); uh.setReuse(true);
    bool ok;
    if (url.startsWith("https")) { tlsC.setInsecure(); ok = uh.begin(tlsC, url); }
    else ok = uh.begin(plainC, url);
    if (!ok) { portENTER_CRITICAL(&urlMux); urlSt.http = -1; urlSt.failN++; portEXIT_CRITICAL(&urlMux); return -1; }
    uh.addHeader("Accept", "application/json, text/plain");
    begun = true;
  }
  int code = uh.GET();
  String body = (code > 0) ? uh.getString() : String("");
  if (code < 0) { uh.end(); begun = false; }
  else netAlive();                                   // U3.2
  UrlSt u; portENTER_CRITICAL(&urlMux); u = urlSt; portEXIT_CRITICAL(&urlMux);
  u.http = code;
  if (code >= 200 && code < 300) {
    String b = body; b.trim();
    String v = (b.startsWith("{") || b.startsWith("[")) ? jsonPath(b, key) : b;
    v.trim(); if (v.length() > 23) v = v.substring(0, 23);
    strlcpy(u.val, v.c_str(), sizeof(u.val));
    int8_t m = mapStatus(v, run, idle, stop);
    if (m >= 0) { u.mapped = m; u.lastOkMs = millis(); u.okN++; u.everOk = true; }
    else u.failN++;
  } else u.failN++;
  portENTER_CRITICAL(&urlMux); urlSt = u; portEXIT_CRITICAL(&urlMux);
  return code;
}

// ==================== OEE (is shift ka; shift time na mile to aaj ka) ====================
// A = RUNNING / (RUNNING + IDLE)   (STOPPED = machine band / power cut -> planned off maana)
// P = (count + reject cycle) x ideal cycle / RUNNING time      (ideal 0 = P nahi, -1)
// Q = good / (count + reject cycle),  good = count - button/rule reject
Oee oeeCalc() {
  Oee r;
  unsigned long cnt, rej, mrej;
  if (curShift >= 0) {
    const ShiftStat &s = shiftStat[curShift];
    cnt = s.count + s.cntB; rej = s.rej; mrej = s.mrej; r.run = s.run; r.idle = s.idle;
  } else {
    unsigned long ph = (millis() - phaseStartMillis) / 1000;
    cnt = todayProd + todayB; rej = ln[0].rej + ln[1].rej; mrej = mRejToday;
    r.run = todayRunSec + (sysState == ST_RUNNING ? ph : 0); r.idle = todayIdleSec + (sysState == ST_IDLE ? ph : 0);
  }
  r.total = cnt + rej;
  r.good = cnt > mrej ? cnt - mrej : 0;
  r.bad = r.total - r.good;
  r.a = (r.run + r.idle) ? (float)r.run / (float)(r.run + r.idle) : -1;
  r.p = (effIdeal() && r.run) ? (float)r.total * effIdeal() / 10.0f / (float)r.run : -1;
  if (r.p > 1) r.p = 1;
  r.q = r.total ? (float)r.good / (float)r.total : -1;
  r.o = (r.a >= 0 && r.p >= 0 && r.q >= 0) ? r.a * r.p * r.q : -1;
  return r;
}
static String pct(float v) { return v < 0 ? String("null") : String(v * 100.0f, 1); }
// alarm list JSON ["text",...]
String almJson() {
  String j = "[";
  bool first = true;
  for (int b = 0; b < 8 + NRULE; b++) {
    if (!(almMask & (1UL << b))) continue;
    if (!first) j += ",";
    first = false;
    j += "\"" + jsonEscape(almText(b)) + "\"";
  }
  return j + "]";
}

// ==================== CLOUD API PUSH ====================
// cfgMux lock ke andar bulao (cfg Strings padhta hai)
String buildApiPayload() {
  unsigned long nowMs = millis();
  unsigned long phaseSec = (nowMs - phaseStartMillis) / 1000;
  bool running = (sysState == ST_RUNNING);
  unsigned long sessCount = running ? (productionCount - sessionStartCount) : lastSessionCount;
  unsigned long sessSec   = running ? phaseSec : lastSessionDuration;
  float rate = (sessSec >= 30) ? (sessCount * 60.0f / sessSec) : 0.0f;
  unsigned long runNow  = todayRunSec     + (sysState == ST_RUNNING ? phaseSec : 0);
  unsigned long idleNow = todayIdleSec    + (sysState == ST_IDLE    ? phaseSec : 0);
  unsigned long stopNow = todayStoppedSec + (sysState == ST_STOPPED ? phaseSec : 0);
  unsigned long cutNow  = todayPowerCutSec + (!powerOk ? (nowMs - powerCutStartMillis) / 1000 : 0);
  const char *st = stateLower(sysState);
  String ts = isoUtcNow();
  UrlSt u; portENTER_CRITICAL(&urlMux); u = urlSt; portEXIT_CRITICAL(&urlMux);
  bool urlOn = urlFresh(u);

  if (cfg.apiFmt == 2) {
    String q = "{";
    q += "\"machineId\":\"" + jsonEscape(cfg.id) + "\",\"status\":\"" + String(st) + "\",\"data\":{";
    q += "\"PROD_COUNT\":" + String((unsigned long)productionCount) + ",\"TODAY_COUNT\":" + String(todayProd) + ",";
    q += "\"REJECT_COUNT\":" + String(ln[0].rej) + ",\"CYCLES_OK\":" + String(ln[0].done) + ",\"CYCLES_INCOMPLETE\":" + String(ln[0].inc) + ",";
    q += "\"CYCLE_STEP\":" + String(ln[0].stage) + ",\"LAST_CYCLE_SEC\":" + String(ln[0].lastCycleS) + ",";
    {
      Oee e = oeeCalc();
      q += "\"MANUAL_REJECT\":" + String(mRejToday) + ",\"GOOD_COUNT\":" + String(e.good) + ",\"AVG_CYCLE_SEC\":" + String(ln[0].cycN ? (float)ln[0].cycSum / ln[0].cycN : 0, 1) + ",";
      q += "\"TARGET\":" + String(effTarget()) + ",\"BATCH_NO\":" + String(batchNo) + ",\"BATCH_COUNT\":" + String(batchCnt) + ",\"BATCH_SIZE\":" + String(effBatch()) + ",";
      q += "\"PART\":" + String(partSel) + ",\"PART_NAME\":\"" + jsonEscape(String(partName())) + "\",\"PART_COUNT\":" + String(partCnt) + ",";   // U2.3
      q += "\"HOUR\":" + String(hrCur) + ",\"HOUR_COUNT\":" + String(hrCur >= 0 ? hrCnt[hrCur] : 0) + ",\"HOUR_TARGET\":" + String(effHrTgt()) + ",\"HOURLY\":" + hourArr(hrCnt) + ",";
      q += "\"MAINT_DUE\":" + String(__builtin_popcount(mntDue)) + ",\"MAINT\":" + mntJson(true) + ",";
      q += "\"OEE\":" + pct(e.o) + ",\"OEE_A\":" + pct(e.a) + ",\"OEE_P\":" + pct(e.p) + ",\"OEE_Q\":" + pct(e.q) + ",";
      q += "\"ALARM_COUNT\":" + String(__builtin_popcount(almMask)) + ",\"ALARMS\":" + almJson() + ",\"OPERATOR_CALL\":" + String(callActive ? 1 : 0) + ",";
      if (cfg.bOn) q += "\"LINE_B_COUNT\":" + String((unsigned long)countB) + ",\"LINE_B_TODAY\":" + String(todayB) + ",\"LINE_B_REJECT\":" + String(ln[1].rej) + ",\"LINE_B_CYCLES_INCOMPLETE\":" + String(ln[1].inc) + ",";
    }
    q += "\"POWER_OK\":" + String(powerOk ? 1 : 0) + ",\"EMERGENCY_STOP\":" + String(estopActive ? 1 : 0) + ",";
    q += "\"STATUS_SOURCE\":\"" + String(stUsing) + "\",\"STATUS_LINK\":" + String(urlOn ? 1 : 0) + ",\"STATUS_VALUE\":\"" + jsonEscape(String(u.val)) + "\",";
    q += "\"SHIFT\":\"" + String(shiftName(curShift)) + "\",\"SHIFT_COUNT\":" + String(curShift >= 0 ? shiftStat[curShift].count : 0) + ",\"SHIFT_REJECT\":" + String(curShift >= 0 ? shiftStat[curShift].rej : 0) + ",\"SHIFT_RUN_SEC\":" + String(curShift >= 0 ? shiftStat[curShift].run : 0) + ",\"SHIFT_IDLE_SEC\":" + String(curShift >= 0 ? shiftStat[curShift].idle : 0) + ",\"SHIFT_STOP_SEC\":" + String(curShift >= 0 ? shiftStat[curShift].stop : 0) + ",";
    if (adsFound) q += "\"PRESSURE_BAR\":" + String(pressFault ? 0 : pressBar, 2) + ",\"PRESSURE_MA\":" + String(pressMa, 2) + ",\"PRESSURE_FAULT\":" + String(pressFault) + ",";
    if (cfg.mbApi && cfg.mbMode) { bool lk; String o = mbApiObj(lk); q += "\"PLC_LINK\":" + String(lk ? 1 : 0) + ",\"PLC\":" + o + ","; }   // U2.5
    q += "\"runSecToday\":" + String(runNow) + ",\"idleSecToday\":" + String(idleNow) + ",\"stoppedSecToday\":" + String(stopNow) + ",";
    q += "\"powerCutsToday\":" + String(todayPowerCuts) + ",\"powerCutSecToday\":" + String(cutNow) + ",";
    q += "\"downtimeReason\":\"" + jsonEscape(downReason) + "\",";
    q += "\"timestamp\":\"" + ts + "\",\"source\":\"rectrofit-universal " FW_VERSION "\"";
    q += "}}";
    return q;
  }
  String d = "{";
  d += "\"status\":\"" + String(st) + "\",\"timestamp\":\"" + ts + "\",";
  d += "\"production\":" + String(todayProd) + ",\"speed\":" + String(rate, 2) + ",\"temperature\":" + String(readTemp(), 1) + ",\"waterFlow\":0,";
  if (adsFound) d += "\"pressureBar\":" + String(pressFault ? 0 : pressBar, 2) + ",\"pressureMa\":" + String(pressMa, 2) + ",";
  if (cfg.mbApi && cfg.mbMode) { bool lk; String o = mbApiObj(lk); d += "\"plcLink\":" + String(lk ? "true" : "false") + ",\"plc\":" + o + ","; }   // U2.5
  d += "\"totalCount\":" + String((unsigned long)productionCount) + ",\"sessionCount\":" + String(sessCount) + ",\"sessionSec\":" + String(sessSec) + ",\"phaseSec\":" + String(phaseSec) + ",";
  d += "\"runSecToday\":" + String(runNow) + ",\"idleSecToday\":" + String(idleNow) + ",\"stoppedSecToday\":" + String(stopNow) + ",";
  d += "\"powerOk\":" + String(powerOk ? "true" : "false") + ",\"powerCutsToday\":" + String(todayPowerCuts) + ",\"powerCutSecToday\":" + String(cutNow) + ",";
  d += "\"emergencyStop\":" + String(estopActive ? "true" : "false") + ",\"statusSource\":\"" + String(stUsing) + "\",\"statusLink\":" + String(urlOn ? "true" : "false") + ",";
  d += "\"cycleStep\":" + String(ln[0].stage) + ",\"cyclesCompleted\":" + String(ln[0].done) + ",\"rejected\":" + String(ln[0].rej) + ",\"cyclesIncomplete\":" + String(ln[0].inc) + ",\"lastCycleSec\":" + String(ln[0].lastCycleS) + ",";
  {
    Oee e = oeeCalc();
    d += "\"rejectManual\":" + String(mRejToday) + ",\"goodCount\":" + String(e.good) + ",\"target\":" + String(effTarget()) + ",\"shiftCount\":" + String(shiftTotal()) + ",";
    d += "\"batchNo\":" + String(batchNo) + ",\"batchCount\":" + String(batchCnt) + ",\"batchSize\":" + String(effBatch()) + ",";
    d += "\"part\":" + String(partSel) + ",\"partName\":\"" + jsonEscape(String(partName())) + "\",\"partCount\":" + String(partCnt) + ",";   // U2.3
    d += "\"hour\":" + String(hrCur) + ",\"hourCount\":" + String(hrCur >= 0 ? hrCnt[hrCur] : 0) + ",\"hourTarget\":" + String(effHrTgt()) + ",\"hourly\":" + hourArr(hrCnt) + ",";
    d += "\"maintDue\":" + String(__builtin_popcount(mntDue)) + ",\"maint\":" + mntJson(true) + ",";
    d += "\"oee\":" + pct(e.o) + ",\"oeeA\":" + pct(e.a) + ",\"oeeP\":" + pct(e.p) + ",\"oeeQ\":" + pct(e.q) + ",";
    d += "\"alarms\":" + almJson() + ",\"operatorCall\":" + String(callActive ? "true" : "false") + ",";
    if (cfg.bOn) d += "\"lineBCount\":" + String((unsigned long)countB) + ",\"lineBToday\":" + String(todayB) + ",\"lineBRejected\":" + String(ln[1].rej) + ",\"lineBIncomplete\":" + String(ln[1].inc) + ",";
  }
  d += "\"downtimeReason\":\"" + jsonEscape(downReason) + "\",\"downtimeNote\":\"" + jsonEscape(downNote) + "\",";
  d += "\"reasonPending\":" + String((reasonLock || reasonNeeded()) ? "true" : "false") + ",\"downtimeSec\":" + String(running ? 0 : reasonDownSec()) + ",";
  d += "\"operator\":\"" + jsonEscape(operatorName) + "\",\"lastOn\":\"" + String(lastOnTime) + "\",\"lastOff\":\"" + String(lastOffTime) + "\",";
  d += "\"uptimeSec\":" + String(nowMs / 1000) + ",\"ethIp\":\"" + ethIpC.toString() + "\",";
  d += "\"wifiIp\":\"" + (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : String("0.0.0.0")) + "\",";
  d += "\"rssi\":" + String(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0) + ",\"freeHeap\":" + String(ESP.getFreeHeap()) + "}";
  String p = "{";
  p += "\"machineId\":\"" + jsonEscape(cfg.id) + "\",\"machineName\":\"" + jsonEscape(cfg.name) + "\",\"machineType\":\"" + jsonEscape(cfg.type) + "\",";
  p += "\"timestamp\":\"" + ts + "\",\"data\":" + d + "}";
  return p;
}

int apiPost(const String &url, const String &key, const String &body) {
  NetworkClientSecure client;
  NetworkClient plain;
  client.setInsecure(); client.setTimeout(API_TIMEOUT_MS / 1000);
  HTTPClient http;
  http.setTimeout(API_TIMEOUT_MS); http.setConnectTimeout(API_TIMEOUT_MS);
  bool https = url.startsWith("https");
  if (https ? !http.begin(client, url) : !http.begin(plain, url)) return -1;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Accept", "application/json");
  http.addHeader("x-api-key", key);
  int code = http.POST(body);
  http.end();
  if (code > 0) netAlive();                          // U3.2
  return code;
}

// ---- U2.2: cloud push + offline queue (sirf apiTask) ----
// U3.1: server tak connection hi nahi (code < 0: band / doosra network / galat IP) = "SERVER NOT REACHABLE" (amber), FAIL nahi
void apiNetStatus(bool queued) {
  apiState = 2;
  if (queued) snprintf(apiStatus, sizeof(apiStatus), "SERVER NOT REACHABLE - %lu saved%s", (unsigned long)apiQN, apiQSize >= APIQ_HARD ? " (FULL)" : " on board");
  else strncpy(apiStatus, "SERVER NOT REACHABLE - not saved (queue off)", sizeof(apiStatus));
}
// U3.1: dobara kab - no connection: 30 s, 60, 120, 240, max 300 s (har koshish apiTask ko 8 s tak rok sakti hai); server error: 30 s
void apiRetryLater(int code) {
  apiQFailAt = millis();
  if (code >= 0 || apiQWait < 30000UL) apiQWait = 30000UL;
  else { apiQWait *= 2UL; if (apiQWait > 300000UL) apiQWait = 300000UL; }
}
int apiPush(const String &url, const String &key, const String &body, bool fromQ) {
  int code = apiPost(url, key, body);
  apiLastHttp = code; apiLastPushMillis = millis();
  time_t now = time(nullptr); struct tm *lt = localtime(&now); strftime(apiLastTime, sizeof(apiLastTime), "%H:%M:%S", lt);
  if (API_OK(code)) {
    apiOkCount++; apiState = 1; apiQWait = 0;
    if (fromQ) snprintf(apiStatus, sizeof(apiStatus), "OK #%lu - %lu queued left", apiOkCount, (unsigned long)(apiQN ? apiQN - 1 : 0));
    else snprintf(apiStatus, sizeof(apiStatus), "OK #%lu HTTP %d (%u B)", apiOkCount, code, (unsigned)body.length());
  } else {
    apiFailCount++;
    if (code < 0) apiNetStatus(fromQ || apiQN);          // caller queue me daale to count wahi theek karta hai
    else { apiState = 3; snprintf(apiStatus, sizeof(apiStatus), "FAIL #%lu HTTP %d%s", apiFailCount, code, (apiQN || fromQ) ? " (queued)" : ""); }
    Serial.printf("[API] FAIL #%lu HTTP %d (%s)%s\n", apiFailCount, code, code < 0 ? HTTPClient::errorToString(code).c_str() : "server", fromQ ? " [queued record]" : "");
  }
  return code;
}
void qClear() { LittleFS.remove(APIQ_FILE); LittleFS.remove(APIQ_POS); apiQN = 0; apiQPos = 0; apiQSize = 0; }
void qSavePos() { File p = LittleFS.open(APIQ_POS, "w"); if (p) { p.printf("%lu %lu\n", (unsigned long)apiQPos, (unsigned long)apiQLost); p.close(); } }
void qLoad() {                              // boot: bache records gino (pos ke baad)
  apiQN = 0; apiQPos = 0; apiQSize = 0;
  File f = LittleFS.open(APIQ_FILE, "r");
  if (!f) { LittleFS.remove(APIQ_POS); return; }
  apiQSize = f.size();
  File p = LittleFS.open(APIQ_POS, "r");
  if (p) { p.setTimeout(20); String t = p.readString(); p.close(); unsigned long a = 0, b = 0; if (sscanf(t.c_str(), "%lu %lu", &a, &b) >= 1) { apiQPos = a; apiQLost = b; } }
  if (apiQPos >= apiQSize || !f.seek(apiQPos)) { f.close(); qClear(); return; }
  uint8_t buf[256]; int r; uint32_t n = 0;
  while ((r = f.read(buf, sizeof(buf))) > 0) for (int i = 0; i < r; i++) if (buf[i] == '\n') n++;
  f.close();
  apiQN = n;
  if (!n) qClear(); else Serial.printf("[API] offline queue: %lu records pending (%lu KB)\n", (unsigned long)n, (unsigned long)((apiQSize - apiQPos) / 1024));
}
void qAppend(const String &body, bool important) {
  static unsigned long lastSparse = 0;
  size_t fsFree = LittleFS.totalBytes() - LittleFS.usedBytes();
  if (apiQSize >= APIQ_HARD || fsFree < 1024UL * 1024UL) { apiQLost = apiQLost + 1; apiState = 5; strncpy(apiStatus, "QUEUE FULL - new data dropped", sizeof(apiStatus)); return; }
  if (apiQSize >= APIQ_SOFT) {               // bahut jama: ab sirf event + har 15 min ek
    if (!important && lastSparse && millis() - lastSparse < 900000UL) { apiQLost = apiQLost + 1; return; }
    lastSparse = millis();
  }
  String rec = body; rec.replace("\n", " "); rec.replace("\r", " ");
  int k = rec.lastIndexOf('}');
  if (k > 0) rec = rec.substring(0, k) + ",\"queued\":1" + rec.substring(k);    // baad me bheja gaya record (timestamp purana)
  File f = LittleFS.open(APIQ_FILE, "a");
  if (!f) { apiQLost = apiQLost + 1; return; }
  size_t w = f.print(rec); w += f.print('\n'); f.close();
  apiQSize += w;
  if (w == rec.length() + 1) apiQN = apiQN + 1; else apiQLost = apiQLost + 1;
}
bool qSendOne(const String &url, const String &key) {   // true = bheja, aur bhejo
  File f = LittleFS.open(APIQ_FILE, "r");
  if (!f) { qClear(); return false; }
  if (!f.seek(apiQPos)) { f.close(); qClear(); return false; }
  f.setTimeout(20);
  String rec = f.readStringUntil('\n'); f.close();
  uint32_t adv = rec.length() + 1;
  rec.trim();
  if (rec.length() > 1) {
    int code = apiPush(url, key, rec, true);
    if (!API_OK(code) && !API_REJECT(code)) { apiRetryLater(code); return false; }   // net / server fail: baad me (U3.1: net = 30 s .. 5 min)
    apiQWait = 0;
    if (API_REJECT(code)) apiQLost = apiQLost + 1; else apiQSent = apiQSent + 1;
  }
  apiQPos += adv; if (apiQN) apiQN = apiQN - 1;
  if (apiQN == 0 || apiQPos >= apiQSize) {
    Serial.printf("[API] offline queue done: %lu sent, %lu dropped\n", (unsigned long)apiQSent, (unsigned long)apiQLost);
    qClear(); return false;
  }
  static uint8_t k = 0; if (++k >= 5) { k = 0; qSavePos(); }
  return true;
}
void apiTask(void *) {
  vTaskDelay(pdMS_TO_TICKS(8000));
  qLoad();
  unsigned long lastSt = 0;
  for (;;) {
    // ---- config snapshot ----
    String sUrl, sKey, sRun, sIdle, sStop, aUrl, aKey; uint8_t src; uint16_t poll, aSec; bool aOn, aQ;
    xSemaphoreTake(cfgMux, portMAX_DELAY);
    sUrl = cfg.stUrl; sKey = cfg.stKey; sRun = cfg.stRun; sIdle = cfg.stIdle; sStop = cfg.stStop;
    src = cfg.stSrc; poll = cfg.stPollMs; aUrl = cfg.apiUrl; aKey = cfg.apiKey; aSec = cfg.apiSec; aOn = cfg.apiOn; aQ = cfg.apiQ;
    xSemaphoreGive(cfgMux);

    // ---- status URL ----
    if (src == 0 && sUrl.length() && networkUp() && millis() - lastSt >= poll) {
      lastSt = millis();
      int c = urlPoll(sUrl, sKey, sRun, sIdle, sStop);
      static int lastCode = 1;
      if (c != lastCode) { Serial.printf("[STATUS-URL] %s -> HTTP %d\n", sUrl.c_str(), c); lastCode = c; }
    }

    if (apiQClrReq) { apiQClrReq = false; qClear(); apiQLost = 0; apiQSent = 0; Serial.println(F("[API] offline queue cleared")); }
    // U3.1: naya network / IP (jaise board plant LAN par laga) -> server ko turant phir try karo, 5 min wait nahi
    {
      static uint32_t netSig = 0;
      uint32_t ns = (eth_connected ? (uint32_t)ethIpC : 0UL) ^ (WiFi.status() == WL_CONNECTED ? (uint32_t)WiFi.localIP() * 31UL : 0UL);
      if (ns != netSig) { netSig = ns; apiQWait = 0; }
    }
    // ---- cloud push (U2.2: fail / net band -> record board par jama; net aate hi purane pehle, time ke saath) ----
    if (!aOn || aUrl.length() < 8) { apiState = 0; strncpy(apiStatus, "cloud push OFF", sizeof(apiStatus)); apiForcePush = false; }
    else {
      bool imp = apiForcePush;
      if (imp || millis() - apiLastBuildMs >= (unsigned long)aSec * 1000UL) {
        apiForcePush = false; apiLastBuildMs = millis();
        xSemaphoreTake(cfgMux, portMAX_DELAY);
        String body = buildApiPayload();
        xSemaphoreGive(cfgMux);
        if (!aQ && apiState == 2 && networkUp() && millis() - apiQFailAt < apiQWait) {
          apiNetStatus(false);                                // U3.1: queue off + server nahi milta: har 30 s 8 s ka timeout nahi, backoff
        } else if (networkUp() && (apiQN == 0 || !aQ)) {
          int code = apiPush(aUrl, aKey, body, false);
          if (!API_OK(code) && !API_REJECT(code) && aQ) { qAppend(body, imp); apiRetryLater(code); if (code < 0 && apiState == 2) apiNetStatus(true); }   // purana bug: fail wala payload hamesha retry hota tha; turant dobara timeout nahi
          else if (!API_OK(code) && !API_REJECT(code)) apiRetryLater(code);
        } else if (aQ) {
          qAppend(body, imp);
          if (!networkUp()) { apiState = 4; snprintf(apiStatus, sizeof(apiStatus), "no network - %lu records queued", (unsigned long)apiQN); }
          else if (apiState == 2) apiNetStatus(true);        // U3.1: ginti live rahe
        } else if (!networkUp()) { apiState = 4; strncpy(apiStatus, "waiting for network", sizeof(apiStatus)); }
      }
    }
    // jama records: purane pehle (push OFF ho to ruke rehte hain)
    if (aOn && aUrl.length() >= 8 && apiQN && networkUp() && millis() - apiQFailAt >= apiQWait) {
      unsigned long t0 = millis();
      while (apiQN && millis() - t0 < 1500 && qSendOne(aUrl, aKey)) {}
    }
    vTaskDelay(pdMS_TO_TICKS(200));
  }
}

// ==================== U2.5: PLC LINK (Modbus TCP / RTU) - sirf PADHNA ====================
// mbTask (core 0): har "poll" ms me saare chalu tag ek-ek karke padhta hai (ek tag ki galti baaki ko nahi rokti).
// Board PLC me kabhi kuch nahi likhta: sirf FC 1 / 2 / 3 / 4. loop() har scan me mbS[] (copy) dekhta hai.
#define MBE_TMO  20
#define MBE_CRC  21
#define MBE_BAD  22
#define MBE_CONN 23
#define MBE_CFG  24
NetworkClient mbCli;
uint16_t mbTid = 0;
const char *mbErrTxt(uint8_t e) {
  switch (e) {
    case 0:        return "OK";
    case 1:        return "PLC: illegal function (not supported)";
    case 2:        return "PLC: illegal address (not in PLC)";
    case 3:        return "PLC: illegal value / quantity";
    case 4:        return "PLC: device fault";
    case 6:        return "PLC busy";
    case 10:
    case 11:       return "Gateway: no path to PLC";
    case MBE_TMO:  return "no response (timeout)";
    case MBE_CRC:  return "CRC error (wiring A/B, baud, parity?)";
    case MBE_BAD:  return "invalid response";
    case MBE_CONN: return "cannot connect to PLC";
    case MBE_CFG:  return "invalid setting";
  }
  return "Modbus error";
}
static uint16_t mbCrc(const uint8_t *b, int n) {
  uint16_t c = 0xFFFF;
  for (int i = 0; i < n; i++) { c ^= b[i]; for (int k = 0; k < 8; k++) c = (c & 1) ? (c >> 1) ^ 0xA001 : (c >> 1); }
  return c;
}
static void mbSetErr(const char *e) { portENTER_CRITICAL(&mbMux); strlcpy(mbLink.err, e, sizeof(mbLink.err)); portEXIT_CRITICAL(&mbMux); }
static void mbMarkAll(const MbJob *job, uint8_t e) {
  portENTER_CRITICAL(&mbMux);
  for (int i = 0; i < NTAG; i++) if (job[i].area) { mbVal[i].q = 2; mbVal[i].err = e; }
  portEXIT_CRITICAL(&mbMux);
}
static void mbWait(unsigned long c0, unsigned long ms) { do { vTaskDelay(pdMS_TO_TICKS(20)); } while (millis() - c0 < ms && !mbKick); }
// ---- Modbus TCP (MBAP) ----
static int mbTcpRead(uint8_t *b, int n, unsigned long t0, uint16_t tmo) {   // -> kitne byte mile (n = poora)
  int got = 0;
  while (got < n) {
    if (mbCli.available() > 0) { int r = mbCli.read(b + got, n - got); if (r > 0) { got += r; continue; } }
    if (!mbCli.connected()) return got;
    if (millis() - t0 >= tmo) return got;
    vTaskDelay(1);
  }
  return got;
}
// Ek tag ka timeout = connection CHALU rehta hai (warna us tag ke baad wale tag kabhi nahi padhte).
// Der se aaya purana jawab transaction id se pehchaan kar chhod dete hain. Aadha frame / galat frame = dobara jodo.
static uint8_t mbTcpReq(uint8_t uid, uint8_t fc, uint16_t addr, uint16_t qty, uint16_t tmo, uint8_t *data, uint8_t &n) {
  if (!mbCli.connected()) return MBE_CONN;
  while (mbCli.available() > 0) mbCli.read();             // pichhla der se aaya jawab
  uint16_t tid = ++mbTid;
  uint8_t q[12] = {(uint8_t)(tid >> 8), (uint8_t)tid, 0, 0, 0, 6, uid, fc, (uint8_t)(addr >> 8), (uint8_t)addr, (uint8_t)(qty >> 8), (uint8_t)qty};
  if (mbCli.write(q, 12) != 12) { mbCli.stop(); return MBE_CONN; }
  unsigned long t0 = millis();
  for (;;) {
    uint8_t h[7], b[64];
    int g = mbTcpRead(h, 7, t0, tmo);
    if (g < 7) { if (!mbCli.connected()) { mbCli.stop(); return MBE_CONN; } if (g) mbCli.stop(); return MBE_TMO; }
    uint16_t len = ((uint16_t)h[4] << 8) | h[5];
    if (h[2] || h[3] || len < 3 || len > 64) { mbCli.stop(); return MBE_BAD; }   // frame se bhatka - dobara jodo
    if (mbTcpRead(b, len - 1, t0, tmo) < len - 1) { bool c = mbCli.connected(); mbCli.stop(); return c ? MBE_TMO : MBE_CONN; }   // aadha frame
    if (h[0] != q[0] || h[1] != q[1]) continue;           // purane (timeout wale) request ka jawab - chhodo, apna padho
    if (b[0] == (fc | 0x80)) return b[1] ? b[1] : MBE_BAD; // PLC ne mana kiya (exception)
    if (b[0] != fc || b[1] > 8 || len != (uint16_t)(3 + b[1])) { mbCli.stop(); return MBE_BAD; }
    n = b[1]; memcpy(data, b + 2, n);
    return 0;
  }
}
// ---- Modbus RTU (RS485; RS232 = converter se) ----
static void mbSerBegin(uint32_t baud, uint8_t fmt, bool rts) {
  static const uint32_t F[4] = {SERIAL_8N1, SERIAL_8E1, SERIAL_8O1, SERIAL_8N2};
  mbSer.end();
  mbSer.setRxBufferSize(256);
  mbSer.begin(baud, F[fmt & 3], RS485_RX_PIN, RS485_TX_PIN);
  if (rts) { mbSer.setPins(RS485_RX_PIN, RS485_TX_PIN, -1, RS485_RTS_PIN); mbSer.setMode(UART_MODE_RS485_HALF_DUPLEX); }   // Board 1: direction pin
  Serial.printf("[PLC] RS485 %lu baud fmt %u%s\n", (unsigned long)baud, fmt, rts ? " (RTS 21)" : "");
}
static uint8_t mbRtuReq(uint8_t uid, uint8_t fc, uint16_t addr, uint16_t qty, uint16_t tmo, uint32_t baud, uint8_t *data, uint8_t &n) {
  uint8_t q[8] = {uid, fc, (uint8_t)(addr >> 8), (uint8_t)addr, (uint8_t)(qty >> 8), (uint8_t)qty, 0, 0};
  uint16_t c = mbCrc(q, 6); q[6] = c & 0xFF; q[7] = c >> 8;
  vTaskDelay(pdMS_TO_TICKS(40000UL / baud + 2));          // do frame ke beech 3.5 akshar ki chuppi
  while (mbSer.available()) mbSer.read();
  mbSer.write(q, 8); mbSer.flush();
  uint8_t r[32]; int got = 0; bool echoDone = false;
  unsigned long t0 = millis();
  for (;;) {
    bool nw = false;
    while (mbSer.available() && got < (int)sizeof(r)) { r[got++] = (uint8_t)mbSer.read(); nw = true; }
    if (nw) {
      if (!echoDone && got >= 8) { echoDone = true; if (!memcmp(r, q, 8)) { memmove(r, r + 8, got - 8); got -= 8; } }   // kuch RS485 chip apna bheja hua bhi lautate hain
      if (got >= 3) {
        int need = (r[1] & 0x80) ? 5 : 5 + r[2];
        if (need > (int)sizeof(r)) return MBE_BAD;
        if (got >= need) {
          uint16_t cc = mbCrc(r, need - 2);
          if (r[need - 2] == (cc & 0xFF) && r[need - 1] == (cc >> 8)) {
            if (r[0] != uid) return MBE_BAD;
            if (r[1] == (fc | 0x80)) return r[2] ? r[2] : MBE_BAD;
            if (r[1] != fc || r[2] > 8) return MBE_BAD;
            n = r[2]; memcpy(data, r + 3, n); return 0;
          }
          if (echoDone) return MBE_CRC;                 // (8 byte se kam = shayad echo ka tukda: aur ruko)
        }
      }
    }
    if (millis() - t0 >= tmo) return got ? MBE_CRC : MBE_TMO;
    vTaskDelay(1);
  }
}
static bool mbDecode(const MbJob &t, const uint8_t *d, uint8_t n, double &v) {
  if (t.area <= 2) { if (n < 1) return false; v = d[0] & 1; return true; }
  if (n < 2) return false;
  uint16_t w0 = ((uint16_t)d[0] << 8) | d[1];
  if (t.type == 1) { v = (t.bit <= 15) ? ((w0 >> t.bit) & 1) : (w0 != 0); return true; }
  if (t.type == 2) { v = w0 * t.mul; return true; }
  if (t.type == 3) { v = (int16_t)w0 * t.mul; return true; }
  if (n < 4) return false;
  uint16_t w1 = ((uint16_t)d[2] << 8) | d[3];
  uint32_t u = t.swap ? (((uint32_t)w1 << 16) | w0) : (((uint32_t)w0 << 16) | w1);
  if (t.type == 4) v = (double)u * t.mul;
  else if (t.type == 5) v = (double)(int32_t)u * t.mul;
  else { float f; memcpy(&f, &u, 4); if (isnan(f) || isinf(f)) return false; v = (double)f * t.mul; }
  return true;
}
void mbTask(void *) {
  vTaskDelay(pdMS_TO_TICKS(4000));                       // boot: pehle LAN aane do
  uint8_t curMode = 0, curFmt = 255; uint32_t curBaud = 0; bool curRts = false;
  unsigned long nextTry = 0; uint8_t backoff = 0; String curIp; uint16_t curPort = 0;
  for (;;) {
    MbJob job[NTAG]; String ipS; uint8_t mode, uid, fmt, brd; uint16_t port, poll, tmo; uint32_t baud;
    xSemaphoreTake(cfgMux, portMAX_DELAY);
    mode = cfg.mbMode; ipS = cfg.mbIp; uid = cfg.mbUid; fmt = cfg.mbFmt; brd = cfg.board; port = cfg.mbPort; poll = cfg.mbPoll; tmo = cfg.mbTmo; baud = cfg.mbBaud;
    for (int i = 0; i < NTAG; i++) { const MbTag &t = cfg.tag[i]; job[i].area = t.area; job[i].type = t.type; job[i].bit = t.bit; job[i].swap = t.swap; job[i].addr = t.addr; job[i].mul = t.mul; }
    xSemaphoreGive(cfgMux);
    mbKick = false;
    ipcServe(ipS, port);                                   // Studio ka "IP check" (agar maanga ho)
    unsigned long c0 = millis();
    if (mode != curMode) {                                 // TCP <-> RTU <-> band
      if (curMode == 1) mbCli.stop();
      if (curMode == 2) { mbSer.end(); curBaud = 0; }
      curMode = mode; nextTry = 0; backoff = 0; curIp = ""; curPort = 0;
      portENTER_CRITICAL(&mbMux);
      for (int i = 0; i < NTAG; i++) { mbVal[i].q = 0; mbVal[i].err = 0; }
      mbLink.conn = false; mbLink.okN = mbLink.failN = mbLink.cyc = 0; mbLink.lastOkMs = 0; mbLink.rtMs = 0;
      portEXIT_CRITICAL(&mbMux);
      mbSetErr(mode ? "starting..." : "off");
      if (mode) Serial.printf("[PLC] %s started\n", mode == 1 ? "Modbus TCP" : "Modbus RTU");
    }
    if (!mode) { mbWait(c0, 500); continue; }
    if (mode == 1 && (ipS != curIp || port != curPort)) {   // PLC IP / port badla: purana connection chhodo
      mbCli.stop(); curIp = ipS; curPort = port; nextTry = 0; backoff = 0;
      portENTER_CRITICAL(&mbMux); for (int i = 0; i < NTAG; i++) mbVal[i].q = 0; mbLink.conn = false; portEXIT_CRITICAL(&mbMux);
    }
    IPAddress ip; const char *cerr = nullptr;
    if (mode == 1) {
      if (!ipS.length()) cerr = "PLC IP not set";
      else if (!ip.fromString(ipS)) cerr = "invalid PLC IP";
      else if (!eth_connected && WiFi.status() != WL_CONNECTED) cerr = "board LAN / WiFi not connected";
      else if (eth_connected && ip == ethIpC) cerr = "PLC IP = board IP! (conflict - use different IPs)";
      else if (eth_connected && ip == ethGwC) cerr = "PLC IP = router (gateway) IP!";
    } else {
      if (!uid || uid > 247) cerr = "RTU needs slave ID 1-247";
      bool rts = (brd == 1);
      if (!cerr && (baud != curBaud || fmt != curFmt || rts != curRts)) { mbSerBegin(baud, fmt, rts); curBaud = baud; curFmt = fmt; curRts = rts; }
    }
    if (cerr) {
      if (mode == 1) mbCli.stop();
      mbMarkAll(job, MBE_CFG); mbSetErr(cerr);
      portENTER_CRITICAL(&mbMux); mbLink.conn = false; portEXIT_CRITICAL(&mbMux);
      mbWait(c0, poll < 1000 ? 1000 : poll); continue;
    }
    if (mode == 1 && !mbCli.connected()) {
      if (nextTry && (long)(millis() - nextTry) < 0) { mbWait(c0, poll); continue; }   // connect fail: thoda ruk ke
      mbCli.stop();
      unsigned long t0 = millis();
      if (!mbCli.connect(ip, port, tmo < 300 ? 300 : tmo)) {
        backoff = backoff < 5 ? backoff + 1 : 5;
        nextTry = (millis() + (1000UL << backoff)) | 1;    // 2, 4, 8, 16, 32 s
        mbMarkAll(job, MBE_CONN);
        char e[72]; snprintf(e, sizeof(e), "No connection to PLC %s:%u (%lu ms) - IP / port / cable?", ipS.c_str(), port, millis() - t0); mbSetErr(e);
        portENTER_CRITICAL(&mbMux); mbLink.conn = false; mbLink.failN++; portEXIT_CRITICAL(&mbMux);
        mbWait(c0, poll); continue;
      }
      mbCli.setNoDelay(true); backoff = 0; nextTry = 0;
      portENTER_CRITICAL(&mbMux); mbLink.conn = true; portEXIT_CRITICAL(&mbMux);
    }
    uint32_t okC = 0, failC = 0, rtSum = 0; uint8_t tmoRow = 0, lastE = 0; int lastI = -1;
    for (int i = 0; i < NTAG; i++) {
      const MbJob &t = job[i];
      if (!t.area) continue;
      uint8_t fc = t.area, qty = (t.area >= 3 && t.type >= 4) ? 2 : 1, d[8], n = 0, e;
      double v = 0;
      if (tmoRow >= 2 || lastE == MBE_CONN) e = lastE;     // PLC chup / link toota: baaki tag par time mat gawao
      else {
        unsigned long t0 = millis();
        e = (mode == 1) ? mbTcpReq(uid, fc, t.addr, qty, tmo, d, n) : mbRtuReq(uid, fc, t.addr, qty, tmo, baud, d, n);
        if (!e) rtSum += millis() - t0;
        if (!e && !mbDecode(t, d, n, v)) e = MBE_BAD;
      }
      tmoRow = (e == MBE_TMO) ? tmoRow + 1 : 0;
      unsigned long now = millis();
      portENTER_CRITICAL(&mbMux);
      if (!e) { mbVal[i].v = v; mbVal[i].q = 1; mbVal[i].err = 0; mbVal[i].okMs = now; }
      else { mbVal[i].q = 2; mbVal[i].err = e; }
      portEXIT_CRITICAL(&mbMux);
      if (!e) okC++; else { failC++; lastE = e; lastI = i; }
    }
    if (mode == 1 && !okC && failC && mbCli.connected()) mbCli.stop();   // poori cycle fail = adha-mara connection? agli baar naya jodo
    portENTER_CRITICAL(&mbMux);
    mbLink.cyc++; mbLink.okN += okC; mbLink.failN += failC;
    if (okC) { mbLink.lastOkMs = millis(); mbLink.rtMs = rtSum / okC; }
    mbLink.cycMs = millis() - c0;
    mbLink.conn = (mode == 1) ? mbCli.connected() : (okC > 0);
    portEXIT_CRITICAL(&mbMux);
    if (!okC && !failC) mbSetErr(mode == 1 ? "PLC connected - no tags yet (add tags in Studio)" : "no tags (add tags in Studio)");
    else if (failC) { char e[72]; snprintf(e, sizeof(e), "%s%u tags failed - T%d: %s", okC ? "" : "ALL ", (unsigned)failC, lastI + 1, mbErrTxt(lastE)); mbSetErr(e); }
    else mbSetErr("");
    mbWait(c0, poll);
  }
}
// ---- loop() side ----
void mbSnapTake() {
  portENTER_CRITICAL(&mbMux); memcpy(mbS, mbVal, sizeof(mbS)); portEXIT_CRITICAL(&mbMux);
}
unsigned long mbStaleMs() { unsigned long s = 3UL * cfg.mbPoll + 2UL * cfg.mbTmo; return s < 5000 ? 5000 : s; }
bool mbFresh(int i) { return cfg.mbMode && i >= 0 && i < NTAG && cfg.tag[i].area && mbS[i].q == 1 && millis() - mbS[i].okMs < mbStaleMs(); }
bool mbGet(int i, double &v) { if (!mbFresh(i)) return false; v = mbS[i].v; return true; }
int mbTagsUsed() { int n = 0; for (int i = 0; i < NTAG; i++) if (cfg.tag[i].area) n++; return n; }
bool mbAnyFresh() { for (int i = 0; i < NTAG; i++) if (mbFresh(i)) return true; return false; }
// PLC link toota = chalu tag hain par ek bhi taaza nahi (boot ke pehle 8 s nahi gine)
void mbDownTick(unsigned long now) {
  bool down = cfg.mbMode && mbTagsUsed() && !mbAnyFresh() && now > 8000;
  if (!down) mbDownSince = 0; else if (!mbDownSince) mbDownSince = now | 1;
}
bool mbDownFor(unsigned long ms) { return mbDownSince && millis() - mbDownSince >= ms; }
String mbNum(double v) {                           // JSON / status ke liye: poora ank ya 3 dashamlav tak
  if (isnan(v) || isinf(v)) return String("null");
  double r = round(v) + 0.0;
  char b[40];
  if (fabs(v - r) < 1e-9 && fabs(v) < 1e15) { snprintf(b, sizeof(b), "%.0f", r); return String(b); }
  snprintf(b, sizeof(b), "%.3f", v);
  char *p = b + strlen(b) - 1; while (p > b && *p == '0') *p-- = 0; if (*p == '.') *p = 0;
  if (!strcmp(b, "-0")) return String("0");       // -0.0001 -> "0" (Studio jaisa)
  return String(b);
}
String mbWarn() {                                  // IP takraav / galat setting (Studio + dashboard dikhate hain)
  if (cfg.mbMode != 1) return "";
  IPAddress ip;
  if (!cfg.mbIp.length()) return "PLC IP not set";
  if (!ip.fromString(cfg.mbIp)) return "invalid PLC IP";
  if (!eth_connected) return "Board LAN cable not connected";
  IPAddress me = ethIpC, gw = ethGwC, mk = ethMaskC;
  if (ip == me) return "PLC IP = board IP! Use different IPs";
  if (ip == gw) return "PLC IP = router (gateway) IP!";
  if (((uint32_t)ip ^ (uint32_t)me) & (uint32_t)mk) return "PLC is on a different network (board " + me.toString() + " / " + mk.toString() + ") - traffic goes via the router. Put the PLC on the board's network";
  return "";
}
String mbJson() {
  MbLink L; portENTER_CRITICAL(&mbMux); L = mbLink; portEXIT_CRITICAL(&mbMux);
  unsigned long now = millis();
  bool link = cfg.mbMode && (mbTagsUsed() ? mbAnyFresh() : L.conn);
  String j; j.reserve(1400);
  j = "{\"mode\":" + String(cfg.mbMode) + ",\"ip\":\"" + cfg.mbIp + "\",\"port\":" + String(cfg.mbPort) + ",\"uid\":" + String(cfg.mbUid) + ",\"baud\":" + String(cfg.mbBaud);
  j += ",\"link\":" + String(link ? 1 : 0) + ",\"conn\":" + String(L.conn ? 1 : 0) + ",\"rt\":" + String(L.rtMs) + ",\"cyc\":" + String(L.cyc) + ",\"cycMs\":" + String(L.cycMs);
  j += ",\"ok\":" + String(L.okN) + ",\"fail\":" + String(L.failN) + ",\"age\":" + String(L.lastOkMs ? (long)((now - L.lastOkMs) / 1000) : -1L);
  j += ",\"err\":\"" + jsonEscape(String(L.err)) + "\",\"warn\":\"" + jsonEscape(mbWarn()) + "\",\"down\":" + String(mbDownFor(5000) ? 1 : 0) + ",\"t\":[";
  bool first = true;
  for (int i = 0; i < NTAG; i++) {
    const MbTag &t = cfg.tag[i];
    if (!t.area) continue;
    bool f = mbFresh(i); const MbVal &m = mbS[i];
    if (!first) j += ",";
    first = false;
    j += "{\"i\":" + String(i) + ",\"n\":\"" + jsonEscape(t.name) + "\",\"u\":\"" + jsonEscape(t.unit) + "\",\"v\":" + (f ? mbNum(m.v) : String("null")) + ",\"q\":" + String(f ? 1 : (m.q == 2 ? 2 : 0)) + ",\"e\":" + String(m.err);
    if (f && t.hasHi && m.v >= t.hi) j += ",\"hi\":1";
    if (f && t.hasLo && m.v <= t.lo) j += ",\"lo\":1";
    j += "}";
  }
  return j + "]}";
}
String mbApiObj(bool &link) {                      // cloud: {"tag naam":value,...}  (apiTask, cfgMux ke andar - apni copy leta hai)
  MbVal s[NTAG]; portENTER_CRITICAL(&mbMux); memcpy(s, mbVal, sizeof(s)); portEXIT_CRITICAL(&mbMux);
  unsigned long now = millis(), st = mbStaleMs();
  String j = "{"; bool first = true; link = false;
  for (int i = 0; i < NTAG; i++) {
    const MbTag &t = cfg.tag[i];
    if (!t.area) continue;
    bool f = s[i].q == 1 && now - s[i].okMs < st; if (f) link = true;
    String k = t.name.length() ? t.name : ("T" + String(i + 1));
    for (int p = 0; p < i; p++) if (cfg.tag[p].area && cfg.tag[p].name == t.name) { k += "_" + String(i + 1); break; }   // naam do baar = alag key
    if (!first) j += ",";
    first = false;
    j += "\"" + jsonEscape(k) + "\":" + (f ? mbNum(s[i].v) : String("null"));
  }
  return j + "}";
}
String mbLiveJson() {                              // Studio Live / Logic live: chhota (16 value, null = taaza nahi)
  String j = "{\"l\":" + String(mbAnyFresh() ? 1 : 0) + ",\"d\":" + String(mbDownFor(5000) ? 1 : 0) + ",\"v\":[";
  for (int i = 0; i < NTAG; i++) { if (i) j += ","; double v; j += mbGet(i, v) ? mbNum(v) : String("null"); }
  return j + "]}";
}
// ---- IP check: ARP se "yeh IP kiske paas hai" (board ke LAN me) + PLC port khula? ----
struct ArpJob { ip4_addr_t ip, me; int st; uint8_t mac[6]; };          // st: -2 = LAN netif nahi, -1 = jawab nahi, 0 = mila
static esp_err_t arpSendCb(void *ctx) {
  ArpJob *j = (ArpJob *)ctx; struct netif *n; j->st = -2;
  NETIF_FOREACH(n) if (netif_is_up(n) && ip4_addr_get_u32(netif_ip4_addr(n)) == ip4_addr_get_u32(&j->me)) { etharp_request(n, &j->ip); j->st = -1; break; }
  return ESP_OK;
}
static esp_err_t arpFindCb(void *ctx) {
  ArpJob *j = (ArpJob *)ctx; struct netif *n;
  NETIF_FOREACH(n) if (netif_is_up(n) && ip4_addr_get_u32(netif_ip4_addr(n)) == ip4_addr_get_u32(&j->me)) {
    struct eth_addr *ea = nullptr; const ip4_addr_t *ipr = nullptr;
    if (etharp_find_addr(n, &j->ip, &ea, &ipr) >= 0 && ea) { memcpy(j->mac, ea->addr, 6); j->st = 0; }
    break;
  }
  return ESP_OK;
}
String ipCheckJson(String ipS, uint16_t port, const String &plcIp, uint16_t plcPort) {   // mbTask (core 0) me chalta hai
  ipS.trim(); IPAddress ip;
  if (!ip.fromString(ipS)) return "{\"ok\":false,\"err\":\"invalid IP\"}";
  if (!eth_connected) return "{\"ok\":false,\"err\":\"board LAN (Ethernet) not connected\"}";
  IPAddress me = ethIpC, gw = ethGwC, mk = ethMaskC;
  bool self = (ip == me), same = (((uint32_t)ip ^ (uint32_t)me) & (uint32_t)mk) == 0;
  String j = "{\"ok\":true,\"ip\":\"" + ip.toString() + "\",\"board\":\"" + me.toString() + "\",\"gw\":\"" + gw.toString() + "\",\"mask\":\"" + mk.toString() + "\",\"bmac\":\"" + ethMacC + "\"";
  j += ",\"self\":" + String(self ? 1 : 0) + ",\"isgw\":" + String(ip == gw ? 1 : 0) + ",\"same\":" + String(same ? 1 : 0) + ",\"plc\":" + String(plcIp.length() && ip.toString() == plcIp ? 1 : 0);
  int used = -1; String mac;                          // -1 = pata nahi (alag network: ARP nahi chalta)
  if (self) { used = 1; mac = ethMacC; }
  else if (same) {
    ArpJob job; memset(&job, 0, sizeof(job));
    IP4_ADDR(&job.ip, ip[0], ip[1], ip[2], ip[3]); IP4_ADDR(&job.me, me[0], me[1], me[2], me[3]);
    esp_netif_tcpip_exec(arpSendCb, &job);
    if (job.st == -1) {
      unsigned long t0 = millis(); bool again = false;
      while (millis() - t0 < 1000) {
        delay(40); esp_netif_tcpip_exec(arpFindCb, &job);
        if (job.st == 0) break;
        if (!again && millis() - t0 > 450) { again = true; esp_netif_tcpip_exec(arpSendCb, &job); }
      }
      used = job.st == 0 ? 1 : 0;
      if (used) { char b[18]; snprintf(b, sizeof(b), "%02X:%02X:%02X:%02X:%02X:%02X", job.mac[0], job.mac[1], job.mac[2], job.mac[3], job.mac[4], job.mac[5]); mac = b; }
    }
  }
  j += ",\"used\":" + String(used) + ",\"mac\":\"" + mac + "\"";
  if (port && (port == 502 || port == plcPort) && used != 0 && !self) {   // sirf Modbus port (board ko port scanner nahi banana)
    NetworkClient c; unsigned long t0 = millis(); bool op = c.connect(ip, port, 800); c.stop();
    j += ",\"port\":" + String(port) + ",\"open\":" + String(op ? 1 : 0) + ",\"ms\":" + String(millis() - t0);
  }
  return j + "}";
}
// IP check ~2 s leta hai -> loop() (sensor ginti) ko nahi rokna: mbTask karta hai, web / USB baad me jawab uthate hain
// 0 = koi aur check chal raha (busy), 2 = naya shuru kiya, 1 = jawab taiyaar (ipcRes), -1 = IP galat
int ipcAsk(const String &ipIn, uint16_t port, uint8_t from) {
  IPAddress t; String s = ipIn; s.trim();
  if (!t.fromString(s)) return -1;
  String ip = t.toString();
  if (ipcSt == 3 && ip == ipcIp && port == ipcPort && millis() - ipcDoneMs < 15000) return 1;
  if (ipcSt == 1 || ipcSt == 2) return 0;
  strlcpy(ipcIp, ip.c_str(), sizeof(ipcIp)); ipcPort = port; ipcFrom = from;
  __sync_synchronize(); ipcSt = 1; mbKick = true;
  return 2;                                                     // 2 = naya check shuru
}
void ipcServe(const String &plcIp, uint16_t plcPort) {          // mbTask se
  if (ipcSt != 1) return;
  ipcSt = 2;
  String r = ipCheckJson(String(ipcIp), ipcPort, plcIp, plcPort);
  strlcpy(ipcRes, r.c_str(), sizeof(ipcRes)); ipcDoneMs = millis();
  __sync_synchronize(); ipcSt = 3;
}
void ipcLoop() {                                                // loop(): USB wale ko jawab
  if (ipcSt == 3 && ipcFrom == 1) { ipcFrom = 0; serialSendLine("@@IPCHECK ", String(ipcRes)); }
}
void handleIpCheck() {
  addCorsHeaders(); server.sendHeader("Cache-Control", "no-store");
  int r = ipcAsk(server.arg("ip"), (uint16_t)server.arg("port").toInt(), 0);
  if (r < 0) server.send(200, "application/json", "{\"ok\":false,\"err\":\"invalid IP\"}");
  else if (r != 1) server.send(200, "application/json", "{\"busy\":1}");   // Studio 300 ms baad dobara poochhe
  else server.send(200, "application/json", String(ipcRes));
}
void handleMb() { addCorsHeaders(); if (server.arg("cmd") == "poll") mbKick = true; server.send(200, "application/json", mbJson()); }

// ==================== U2.4: BOARD DHOONDHO (Studio ki auto board list) ====================
// Studio UDP 48321 par "RECTROFIT?" broadcast karta hai -> board apni pehchaan wapas bhejta hai.
// Sirf wahi cheezein jo /api/data bina password deta hai (naam, ID, IP, MAC, fw, haal) - koi setting / password nahi.
#define DISC_PORT 48321
WiFiUDP discUdp;
bool discUp = false;
String macStr() {                                 // base MAC (module label wala) = board ki pakki pehchaan (IP badle tab bhi)
  uint64_t m = ESP.getEfuseMac(); char b[18];
  snprintf(b, sizeof(b), "%02X:%02X:%02X:%02X:%02X:%02X", (unsigned)(m & 0xFF), (unsigned)((m >> 8) & 0xFF), (unsigned)((m >> 16) & 0xFF),
           (unsigned)((m >> 24) & 0xFF), (unsigned)((m >> 32) & 0xFF), (unsigned)((m >> 40) & 0xFF));
  return String(b);
}
String netIpTxt() {
  String t = eth_connected ? ("LAN " + ethIpC.toString()) : String("no LAN");
  if (WiFi.status() == WL_CONNECTED) t += " | WiFi " + WiFi.localIP().toString();
  return t;
}
String discJson() {
  bool w = (WiFi.status() == WL_CONNECTED);
  String j; j.reserve(360);
  j = "{\"rf\":1,\"id\":\"" + jsonEscape(cfg.id) + "\",\"name\":\"" + jsonEscape(cfg.name) + "\",\"site\":\"" + jsonEscape(cfg.site) + "\",\"fw\":\"" FW_VERSION "\",\"auto\":1";
  j += ",\"ip\":\"" + (eth_connected ? ethIpC.toString() : String("")) + "\",\"wifiIp\":\"" + (w ? WiFi.localIP().toString() : String("")) + "\"";
  j += ",\"apIp\":\"" + ((WiFi.getMode() & WIFI_MODE_AP) ? WiFi.softAPIP().toString() : String("")) + "\"";
  j += ",\"mac\":\"" + macStr() + "\",\"emac\":\"" + ethMacC + "\",\"host\":\"" + jsonEscape(hostStr) + "\",\"board\":" + String((int)cfg.board);
  j += ",\"state\":\"" + String(stateName(sysState)) + "\",\"count\":" + String((unsigned long)productionCount);
  if (cfg.mbMode) j += ",\"plc\":\"" + cfg.mbIp + "\"";   // U2.5: Studio IP takraav dekh sake
  j += ",\"new\":" + String(cfg.id == "NEW01" ? 1 : 0) + ",\"up\":" + String((unsigned long)(millis() / 1000)) + "}";
  return j;
}
void discLoop() {                                 // har loop: non-blocking
  static unsigned long tryAt = 0, winAt = 0; static uint8_t winN = 0;
  unsigned long now = millis();
  if (!discUp) {
    if (tryAt && now - tryAt < 5000) return;
    tryAt = now | 1;
    if (discUdp.begin(DISC_PORT)) { discUp = true; Serial.printf("Board discovery: UDP %d on\n", DISC_PORT); }
    return;
  }
  for (int k = 0; k < 4; k++) {                   // ek loop me 4 packet tak
    int n = discUdp.parsePacket();
    if (n <= 0) return;
    char b[16]; int l = discUdp.read(b, sizeof(b) - 1); if (l < 0) l = 0; b[l] = 0;
    discUdp.clear();                              // bacha hissa phenko - warna core agla packet kabhi nahi deta (rx_buffer atka)
    if (n < 10 || n > 12 || strncmp(b, "RECTROFIT?", 10) != 0) continue;
    if (now - winAt >= 1000) { winAt = now; winN = 0; }
    if (winN >= 10) continue;                     // 10 jawab / s se zyada nahi
    winN++;
    String j = discJson();
    if (discUdp.beginPacket(discUdp.remoteIP(), discUdp.remotePort())) { discUdp.print(j); discUdp.endPacket(); }
  }
}

// ==================== U2.4: PHONE ALERT (Telegram + Email) ====================
// loop (core 1) alertPush() se RAM queue me daalta hai; alertTask (core 0) bhejta hai -> ginti / rules kabhi nahi rukte
extern const uint8_t x509_crt_bundle_start[] asm("_binary_x509_crt_bundle_start");   // ESP-IDF ka CA bundle (sahi server hi)
extern const uint8_t x509_crt_bundle_end[]   asm("_binary_x509_crt_bundle_end");
// UTF-8 akshar beech se kaate bina copy
void utf8Copy(char *dst, const char *src, size_t n) {
  size_t L = strlen(src);
  if (L < n) { memcpy(dst, src, L + 1); return; }
  size_t k = n - 1;
  while (k > 0 && ((uint8_t)src[k] & 0xC0) == 0x80) k--;
  memcpy(dst, src, k); dst[k] = 0;
}
String durTxt(unsigned long sec) {
  unsigned long m = sec / 60;
  if (m < 60) return String(m) + " min";
  return String(m / 60) + " h " + String(m % 60) + " min";
}
const char *alIcon(uint8_t k) {          // 0 info, 1 kharab, 2 theek, 3 chetavni, 4 report, 5 test
  switch (k) { case 1: return "\xF0\x9F\x94\xB4"; case 2: return "\xF0\x9F\x9F\xA2"; case 3: return "\xF0\x9F\x9F\xA0"; case 4: return "\xF0\x9F\x93\x8A"; case 5: return "\xF0\x9F\x93\xA8"; }
  return "\xE2\x84\xB9\xEF\xB8\x8F";
}
// abhi kin par jayega: bit 0..2 = Telegram chat 1..3, bit 3 = Email
uint8_t alTargets() {
  uint8_t m = 0;
  if (cfg.tgOn && cfg.tgTok.length()) { String c[3]; int n = listSplit(cfg.tgChat, c, 3); for (int i = 0; i < n; i++) m |= (1 << i); }
  if (cfg.mlOn && cfg.mlHost.length() && cfg.mlTo.length()) m |= (1 << 3);
  return m;
}
// sirf loop task se. force = test (ghante ki limit nahi)
bool alertPush(uint8_t kind, const String &title, const String &body, bool force) {
  if (!alMux) return false;
  uint8_t m = alTargets();
  if (!m) return false;
  unsigned long now = millis();
  if (!force) {                                   // spam rok: 40 alert / ghanta
    if (!alHourAt || now - alHourAt >= 3600000UL) {
      alHourAt = now | 1; alHourN = 0;
      if (alDropN) { char d[64]; snprintf(d, sizeof(d), "PHONE: %u alerts dropped (limit 40/hour)", alDropN); addLog(d); alDropN = 0; }
    }
    if (alHourN >= 40) { alDropN++; alLost = alLost + 1; return false; }
    alHourN++;
  }
  char ts[24]; getCurrentTime(ts);
  String t = String(alIcon(kind)) + " " + cfg.name + " (" + cfg.id + ")\n" + title;
  if (body.length()) t += "\n" + body;
  t += "\n\xF0\x9F\x95\x92 " + String(ts);
  String sj = cfg.name + ": " + title;
  xSemaphoreTake(alMux, portMAX_DELAY);
  int k = -1, ko = 0; uint32_t oldest = 0xFFFFFFFFUL;
  for (int i = 0; i < NALQ; i++) { if (!alQ[i].pend) { k = i; break; } if (alQ[i].id < oldest) { oldest = alQ[i].id; ko = i; } }
  if (k < 0) { k = ko; alLost = alLost + 1; }      // queue bhari: sabse purana hatao
  AlertMsg &a = alQ[k];
  memset(&a, 0, sizeof(a));
  a.id = alNextId++; a.pend = m; a.born = now;
  utf8Copy(a.subj, sj.c_str(), sizeof(a.subj)); utf8Copy(a.txt, t.c_str(), sizeof(a.txt));
  alQueued = alQueued + 1;
  utf8Copy(alLast, title.c_str(), sizeof(alLast));
  xSemaphoreGive(alMux);
  String lg = "PHONE: " + title; addLog(lg.c_str());
  Serial.printf("[ALERT] queue: %s\n", title.c_str());
  return true;
}
void alertAlarm(int b, bool on, const String &t) {
  static unsigned long at[8 + NRULE]; static uint32_t sent = 0;
  if (b < 0 || b >= 8 + NRULE) return;
  unsigned long now = millis();
  if (on) {
    if (at[b] && now - at[b] < 300000UL) return;   // wahi alarm 5 min me dobara nahi
    at[b] = now | 1;
    if (alertPush(b == 4 ? 3 : 1, "ALARM: " + t, "", false)) sent |= (1UL << b);
  } else if (sent & (1UL << b)) {
    sent &= ~(1UL << b);
    alertPush(2, "Alarm cleared: " + t, "", false);
  }
}
void alertRule(int r) {                           // rule action 21: 1 min me ek hi
  static unsigned long at[NRULE];
  if (r < 0 || r >= NRULE) return;
  unsigned long now = millis();
  if (at[r] && now - at[r] < 60000UL) return;
  at[r] = now | 1;
  const RuleCfg &R = cfg.rule[r];
  alertPush(3, R.name.length() ? R.name : ("Rule " + String(r + 1)), "Sent by rule " + String(r + 1), false);
}
void alertHour(int h) {                           // ghanta poora: ginti target ke phTgt % se kam?
  if (!cfg.phTgt || h < 0 || h > 23) return;
  uint32_t tg = hrTg[h], c = hrCnt[h], run = hrRun[h];
  if (!tg || run < 300) return;                   // 5 min bhi nahi chali = "machine band" alert hi kaafi
  if (c * 100UL >= tg * (uint32_t)cfg.phTgt) return;
  char t[48]; snprintf(t, sizeof(t), "Behind target: %02d:00-%02d:00", h, (h + 1) % 24);
  char b[96]; snprintf(b, sizeof(b), "Count %lu / target %lu (%lu%%)\nMachine ran: %lu min", (unsigned long)c, (unsigned long)tg, (unsigned long)(c * 100UL / tg), (unsigned long)(run / 60));
  String body = b; if (partName()[0]) body += "\nPart: " + String(partName());
  alertPush(3, t, body, false);
}
void alertShift(int s) {                          // shift khatam: report (shift reset se pehle)
  if (s < 0 || s > 2) return;
  const ShiftStat &st = shiftStat[s];
  unsigned long cnt = st.count + st.cntB;
  if (!cnt && st.run < 60) return;                // machine chali hi nahi
  Oee e = oeeCalc();
  uint32_t tg = effTarget();
  String t = "Shift " + String(shiftName(s)) + " report (" + shiftStartStr[s] + "-" + shiftStartStr[(s + 1) % 3] + ")";
  String b = "Count: " + String(cnt);
  if (tg) b += " / target " + String(tg) + " (" + String(cnt * 100UL / tg) + "%)";
  if (cfg.bOn) b += "\n" + cfg.aName + ": " + String(st.count) + " | " + cfg.bName + ": " + String(st.cntB);
  b += "\nReject: " + String(st.rej + st.mrej);
  b += "\nRun " + durTxt(st.run) + " | Idle " + durTxt(st.idle) + " | Stopped " + durTxt(st.stop);
  if (e.o >= 0) b += "\nOEE " + pct(e.o) + "%"; else if (e.a >= 0) b += "\nAvailability " + pct(e.a) + "%";
  if (partName()[0]) b += "\nPart: " + String(partName());
  alertPush(4, t, b, false);
}
String alertTest(const char *who) {
  if (!alTargets()) return "Telegram / Email not enabled (or token / chat id / email empty) - save settings first";
  unsigned long now = millis();
  if (alTestAt && now - alTestAt < 15000UL) return "wait 15 s";
  alTestAt = now | 1;
  alertPush(5, "Test message", String("Test from RECTROFIT board (") + who + "). Alerts will arrive here.", true);
  return "";
}
const char *rstWhy() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "power on";
    case ESP_RST_SW: return "restart (OTA / Studio / setting)";
    case ESP_RST_PANIC: return "CRASH (panic)";
    case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "watchdog (board was stuck)";
    case ESP_RST_BROWNOUT: return "low voltage (brownout)";
    case ESP_RST_EXT: return "reset button";
    case ESP_RST_DEEPSLEEP: return "wake from sleep";
    default: return "unknown";
  }
}
// har loop: board log + har 1 s: machine band / wapas chalu, boot message
void alertLoop() {
  unsigned long now = millis();
  if (alLogMsg[0] && alMux) { char m[72]; xSemaphoreTake(alMux, portMAX_DELAY); strlcpy(m, alLogMsg, sizeof(m)); alLogMsg[0] = 0; xSemaphoreGive(alMux); addLog(m); }
  static unsigned long last = 0;
  if (now - last < 1000) return;
  last = now;
  static bool bootSent = false;
  if (!bootSent && now > 15000UL) { bootSent = true; if (cfg.phAlm) alertPush(0, "Board started (" FW_VERSION ")", String("Reason: ") + rstWhy() + "\nIP: " + netIpTxt(), false); }
  static bool stopSent = false;
  if (sysState == ST_RUNNING) {
    if (stopSent) { stopSent = false; alertPush(2, "Machine running again", "Was down for: " + durTxt((phaseStartMillis - downSinceMillis) / 1000), false); }
  } else if (cfg.phStop && !stopSent && now - downSinceMillis >= (unsigned long)cfg.phStop * 60000UL) {
    stopSent = true;
    String b = "State: " + String(stateName(sysState)) + " (" + String(stateWhy) + ")";
    b += "\nReason: " + (reasonGiven ? downReason + (downNote.length() ? " - " + downNote : String("")) : String("not given yet"));
    b += "\nCount today: " + String(todayProd);
    if (partName()[0]) b += "\nPart: " + String(partName());
    alertPush(1, "Machine down for " + String(cfg.phStop) + " min", b, false);
  }
}
String alertJson() {
  uint8_t qn = 0; AlertSt s0, s1; uint32_t lost = 0, sent = 0; char last[64];
  if (alMux) {
    xSemaphoreTake(alMux, portMAX_DELAY);
    for (int i = 0; i < NALQ; i++) if (alQ[i].pend) qn++;
    s0 = alS[0]; s1 = alS[1]; lost = alLost; sent = alQueued; strlcpy(last, alLast, sizeof(last));
    xSemaphoreGive(alMux);
  } else { memset(&s0, 0, sizeof(s0)); memset(&s1, 0, sizeof(s1)); last[0] = 0; }
  String c[3], to[3]; int nc = listSplit(cfg.tgChat, c, 3), nt = listSplit(cfg.mlTo, to, 3);
  String j = "{\"tg\":{\"on\":" + String(cfg.tgOn ? 1 : 0) + ",\"set\":" + String(cfg.tgTok.length() ? 1 : 0) + ",\"n\":" + String(nc) + ",\"ok\":" + String(s0.ok) + ",\"fail\":" + String(s0.fail) + ",\"st\":\"" + jsonEscape(String(s0.st)) + "\"}";
  j += ",\"ml\":{\"on\":" + String(cfg.mlOn ? 1 : 0) + ",\"set\":" + String(cfg.mlPass.length() ? 1 : 0) + ",\"n\":" + String(nt) + ",\"ok\":" + String(s1.ok) + ",\"fail\":" + String(s1.fail) + ",\"st\":\"" + jsonEscape(String(s1.st)) + "\"}";
  j += ",\"q\":" + String(qn) + ",\"sent\":" + String(sent) + ",\"lost\":" + String(lost) + ",\"last\":\"" + jsonEscape(String(last)) + "\"";
  j += ",\"stop\":" + String(cfg.phStop) + ",\"alm\":" + String(cfg.phAlm ? 1 : 0) + ",\"tgt\":" + String(cfg.phTgt) + ",\"sh\":" + String(cfg.phSh ? 1 : 0);
  j += ",\"heap\":" + String(ESP.getFreeHeap()) + ",\"minHeap\":" + String(ESP.getMinFreeHeap()) + "}";
  return j;
}

// ---- bhejna (sirf alertTask) ----  1 = gaya, 0 = baad me phir (net / server), -1 = pakka galat (token / chat / password)
int tgSend(const String &tok, const String &chat, const char *txt, String &err) {
  NetworkClientSecure c;
  c.setCACertBundle(x509_crt_bundle_start, x509_crt_bundle_end - x509_crt_bundle_start);
  c.setHandshakeTimeout(20);
  HTTPClient h; h.setTimeout(15000); h.setConnectTimeout(10000); h.setReuse(false);
  if (!h.begin(c, "https://api.telegram.org/bot" + tok + "/sendMessage")) { err = "begin fail"; return 0; }
  h.addHeader("Content-Type", "application/json");
  String body = "{\"chat_id\":\"" + jsonEscape(chat) + "\",\"text\":\"" + jsonEscape(String(txt)) + "\",\"disable_web_page_preview\":true}";
  int code = h.POST(body);
  String r = code > 0 ? h.getString() : String();
  h.end();
  if (code > 0) netAlive();                          // U3.2
  if (code == 200 && r.indexOf("\"ok\":true") >= 0) return 1;
  if (code < 0) {
    char e[64] = ""; c.lastError(e, sizeof(e));
    err = HTTPClient::errorToString(code); if (e[0]) err += String(" / ") + e;
    return 0;
  }
  String d = jsonPath(r, "description"); if (d.length() > 60) d = d.substring(0, 60);
  err = "HTTP " + String(code) + (d.length() ? " " + d : String(""));
  if (code == 400 || code == 401 || code == 403 || code == 404) return -1;
  return 0;                                        // 429 / 5xx = baad me
}
String b64(const uint8_t *p, size_t n) {
  size_t cap = 4 * ((n + 2) / 3) + 2, ol = 0;
  char *o = (char *)malloc(cap); if (!o) return String();
  if (mbedtls_base64_encode((unsigned char *)o, cap, &ol, p, n) != 0) ol = 0;
  o[ol] = 0; String s(o); free(o); return s;
}
String b64s(const String &v) { return b64((const uint8_t *)v.c_str(), v.length()); }
// SMTP jawab: code (220 / 250 ...), multi-line ka aakhri; all = saari lines (EHLO caps)
int smtpRead(NetworkClientSecure &c, String &all, unsigned long tmo) {
  unsigned long t0 = millis(); String cur; all = "";
  while (millis() - t0 < tmo) {
    while (c.available()) {
      int ch = c.read();
      if (ch < 0) break;
      if (ch == '\r') continue;
      if (ch != '\n') { if (cur.length() < 240) cur += (char)ch; continue; }
      if (all.length() < 600) { all += cur; all += '\n'; }
      if (cur.length() >= 3 && (cur.length() == 3 || cur[3] != '-')) return cur.substring(0, 3).toInt();
      cur = "";
    }
    if (!c.connected()) return -1;
    vTaskDelay(pdMS_TO_TICKS(10));
  }
  return -1;
}
int smtpCmd(NetworkClientSecure &c, const String &cmd, String &all) {
  c.print(cmd); c.print("\r\n");
  return smtpRead(c, all, 15000);
}
String smtpLine(const String &all) { int e = all.indexOf('\n'); String l = e > 0 ? all.substring(0, e) : all; if (l.length() > 60) l = l.substring(0, 60); return l; }
int mlSend(const String &host, uint16_t port, const String &user, String pass, const String &toList, const char *subj, const char *txt, String &err) {
  if (host.indexOf("gmail") >= 0) pass.replace(" ", "");      // Gmail App password "abcd efgh ..." -> bina space
  String to[3]; int nt = listSplit(toList, to, 3);
  if (!nt) { err = "email recipient (To) empty"; return -1; }
  NetworkClientSecure c;
  c.setCACertBundle(x509_crt_bundle_start, x509_crt_bundle_end - x509_crt_bundle_start);
  c.setHandshakeTimeout(20);
  bool tls = (port == 465);
  if (!tls) c.setPlainStart();
  if (!c.connect(host.c_str(), port, 10000)) {
    char e[64] = ""; c.lastError(e, sizeof(e));
    err = "cannot connect " + host + ":" + String(port) + (e[0] ? String(" / ") + e : String(""));
    return 0;
  }
  String a; int r;
  r = smtpRead(c, a, 15000);
  if (r != 220) { err = "server: " + (r < 0 ? String("no response") : smtpLine(a)); c.stop(); return 0; }
  r = smtpCmd(c, "EHLO rectrofit", a);
  if (r != 250) { err = "EHLO: " + smtpLine(a); c.stop(); return 0; }
  if (!tls && a.indexOf("STARTTLS") >= 0) {
    r = smtpCmd(c, "STARTTLS", a);
    if (r != 220) { err = "STARTTLS: " + smtpLine(a); c.stop(); return 0; }
    if (!c.startTLS()) { char e[64] = ""; c.lastError(e, sizeof(e)); err = String("TLS fail ") + e; c.stop(); return 0; }
    r = smtpCmd(c, "EHLO rectrofit", a);
    if (r != 250) { err = "EHLO2: " + smtpLine(a); c.stop(); return 0; }
  }
  if (user.length() && pass.length()) {
    if (a.indexOf("PLAIN") >= 0) {
      size_t n = user.length() + pass.length() + 2;
      char *buf = (char *)malloc(n); if (!buf) { err = "out of RAM"; c.stop(); return 0; }
      buf[0] = 0; memcpy(buf + 1, user.c_str(), user.length()); buf[1 + user.length()] = 0; memcpy(buf + 2 + user.length(), pass.c_str(), pass.length());
      String enc = b64((const uint8_t *)buf, n); free(buf);
      r = smtpCmd(c, "AUTH PLAIN " + enc, a);
    } else {
      r = smtpCmd(c, "AUTH LOGIN", a);
      if (r == 334) r = smtpCmd(c, b64s(user), a);
      if (r == 334) r = smtpCmd(c, b64s(pass), a);
    }
    if (r != 235) {
      err = "LOGIN failed: " + smtpLine(a);
      c.stop();
      return (r == 535 || r == 534 || r == 530 || r == 504) ? -1 : 0;
    }
  }
  String from = user.indexOf('@') > 0 ? user : ("rectrofit@" + hostStr + ".local");
  r = smtpCmd(c, "MAIL FROM:<" + from + ">", a);
  if (r != 250) { err = "MAIL FROM: " + smtpLine(a); c.stop(); return r >= 500 ? -1 : 0; }
  int okTo = 0; String toHdr, bad;
  for (int i = 0; i < nt; i++) {
    r = smtpCmd(c, "RCPT TO:<" + to[i] + ">", a);
    if (r == 250 || r == 251) { okTo++; if (toHdr.length()) toHdr += ", "; toHdr += to[i]; }
    else bad = smtpLine(a);
  }
  if (!okTo) { err = "RCPT: " + bad; c.stop(); return -1; }
  r = smtpCmd(c, "DATA", a);
  if (r != 354) { err = "DATA: " + smtpLine(a); c.stop(); return 0; }
  String hd = "From: =?UTF-8?B?" + b64s(cfg.name.length() ? cfg.name : String("RECTROFIT")) + "?= <" + from + ">\r\n";
  hd += "To: " + toHdr + "\r\n";
  hd += "Subject: =?UTF-8?B?" + b64((const uint8_t *)subj, strlen(subj)) + "?=\r\n";
  time_t now = time(nullptr);
  if (now > 1700000000) { struct tm lt; localtime_r(&now, &lt); char d[48]; strftime(d, sizeof(d), "%a, %d %b %Y %H:%M:%S %z", &lt); hd += "Date: " + String(d) + "\r\n"; }
  hd += "Message-ID: <" + String((unsigned long)now) + "." + String(millis()) + "@" + hostStr + ".rectrofit>\r\n";
  hd += "MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n";
  c.print(hd);
  String body = b64((const uint8_t *)txt, strlen(txt));
  for (size_t i = 0; i < body.length(); i += 76) { c.print(body.substring(i, i + 76)); c.print("\r\n"); }
  r = smtpCmd(c, ".", a);
  if (r != 250) { err = "send: " + smtpLine(a); c.stop(); return r >= 500 ? -1 : 0; }
  smtpCmd(c, "QUIT", a);
  c.stop();
  if (okTo < nt) err = "some recipients rejected: " + bad;
  return 1;
}
void alertTask(void *) {
  static const unsigned long BACK[] = {15000UL, 30000UL, 60000UL, 120000UL, 300000UL, 600000UL};
  vTaskDelay(pdMS_TO_TICKS(5000));
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(400));
    unsigned long now = millis();
    int qi = -1, tg = -1; static AlertMsg m;
    xSemaphoreTake(alMux, portMAX_DELAY);
    if (alClrReq) { alClrReq = false; for (int i = 0; i < NALQ; i++) alQ[i].pend = 0; }
    uint32_t best = 0xFFFFFFFFUL;
    for (int i = 0; i < NALQ; i++) {
      AlertMsg &a = alQ[i];
      if (!a.pend) continue;
      if (now - a.born > 7200000UL) { a.pend = 0; alLost = alLost + 1; continue; }   // 2 ghante purana: chhodo
      for (int t = 0; t < NALT; t++)
        if (((a.pend >> t) & 1) && (!a.nextAt[t] || (long)(now - a.nextAt[t]) >= 0) && a.id < best) { best = a.id; qi = i; tg = t; }
    }
    if (qi >= 0) m = alQ[qi];
    xSemaphoreGive(alMux);
    if (qi < 0) continue;
    AlertSt &S = alS[tg == 3 ? 1 : 0];
    if (!networkUp()) {
      xSemaphoreTake(alMux, portMAX_DELAY); strlcpy(S.st, "no network - message queued, sends when online", sizeof(S.st)); xSemaphoreGive(alMux);
      vTaskDelay(pdMS_TO_TICKS(3000)); continue;
    }
    // config snapshot
    String tok, chat, host, user, pass, to; uint16_t port = 465; bool on;
    xSemaphoreTake(cfgMux, portMAX_DELAY);
    if (tg < 3) { on = cfg.tgOn && cfg.tgTok.length(); tok = cfg.tgTok; String c[3]; int n = listSplit(cfg.tgChat, c, 3); if (tg < n) chat = c[tg]; }
    else { on = cfg.mlOn; host = cfg.mlHost; port = cfg.mlPort; user = cfg.mlUser; pass = cfg.mlPass; to = cfg.mlTo; }
    xSemaphoreGive(cfgMux);
    String err; int r;
    if (!on || (tg < 3 && !chat.length()) || (tg == 3 && (!to.length() || !host.length()))) r = -2;   // band kar diya: chhodo
    else {
      unsigned long t0 = millis();
      r = (tg < 3) ? tgSend(tok, chat, m.txt, err) : mlSend(host, port, user, pass, to, m.subj, m.txt, err);
      Serial.printf("[ALERT] %s%s #%lu -> %s %s (%lu ms, heap %u)\n", tg < 3 ? "Telegram chat " : "Email", tg < 3 ? String(tg + 1).c_str() : "", (unsigned long)m.id,
                    r == 1 ? "OK" : (r < 0 ? "INVALID" : "FAIL"), err.c_str(), millis() - t0, (unsigned)ESP.getFreeHeap());
    }
    char hms[12] = "--:--:--"; { time_t tn = time(nullptr); if (tn > 1700000000) { struct tm lt; localtime_r(&tn, &lt); strftime(hms, sizeof(hms), "%H:%M:%S", &lt); } }
    xSemaphoreTake(alMux, portMAX_DELAY);
    AlertMsg &a = alQ[qi];
    if (a.id == m.id && ((a.pend >> tg) & 1)) {
      if (r != 0) a.pend &= ~(1 << tg);
      else {
        uint8_t n = a.tries[tg]; a.tries[tg] = n + 1;
        a.nextAt[tg] = (millis() + BACK[n < 6 ? n : 5]) | 1;
        if (a.tries[tg] >= 10) { a.pend &= ~(1 << tg); alLost = alLost + 1; }
      }
    }
    if (r == 1) { S.ok++; snprintf(S.st, sizeof(S.st), "OK %s%s%s", hms, err.length() ? " - " : "", err.c_str()); }
    else if (r != -2) {
      S.fail++;
      snprintf(S.st, sizeof(S.st), "%s %s: %s", r < 0 ? "INVALID" : "FAIL (retrying)", hms, err.c_str());
      if (r < 0) snprintf(alLogMsg, sizeof(alLogMsg), "%s alert not sent: %s", tg < 3 ? "Telegram" : "Email", err.c_str());
    }
    xSemaphoreGive(alMux);
  }
}
// POST /api/alert  pw=...&do=test | clr
void handleAlert() {
  addCorsHeaders();
  if (!needPw()) return;
  String d = server.arg("do"), e;
  if (d == "test") e = alertTest("network");
  else if (d == "clr") { alClrReq = true; addLog("Phone alert queue cleared"); }
  else e = "do = test / clr";
  if (e.length()) server.send(400, "application/json", "{\"ok\":false,\"err\":\"" + jsonEscape(e) + "\"}");
  else server.send(200, "application/json", "{\"ok\":true}");
}

// ==================== U2.6: RECTROFIT CLOUD (portal) ====================
// cldTask (core 0): har 15 s POST <cldurl>/api/dev/hello  (X-Serial + X-Key). Jawab: lock / warranty / approve hue badlav / setting maango.
// loop: badlav cfgSet se lagata hai (Studio jaise) + jawab agli hello me; lock -> alarm + START permit DO; 30 / 7 / 1 din chetavni.
// Task kabhi I2C (RTC) / addLog nahi chhoota - woh loop karta hai.
#define CLD_EVERY_MS 15000UL
volatile bool cldChgPend = false, cldRtcFix = false;
// JSON string (i = '"' par) -> band '"' ke baad ka index, -1 = galat.  \uXXXX -> UTF-8
static int jsStr(const String &s, int i, String &out) {
  int n = s.length();
  if (i < 0 || i >= n || s[i] != '"') return -1;
  out = ""; i++;
  while (i < n) {
    char c = s[i++];
    if (c == '"') return i;
    if (c != '\\') { out += c; continue; }
    if (i >= n) return -1;
    char e = s[i++];
    if (e == 'n') out += '\n'; else if (e == 't') out += '\t'; else if (e == 'r') out += '\r';
    else if (e == 'b' || e == 'f') {}
    else if (e == 'u') {
      if (i + 4 > n) return -1;
      uint32_t cp = strtoul(s.substring(i, i + 4).c_str(), nullptr, 16); i += 4;
      if (cp >= 0xD800 && cp <= 0xDBFF && i + 6 <= n && s[i] == '\\' && s[i + 1] == 'u') {
        uint32_t lo = strtoul(s.substring(i + 2, i + 6).c_str(), nullptr, 16);
        if (lo >= 0xDC00 && lo <= 0xDFFF) { cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00); i += 6; }
      }
      if (cp < 0x80) out += (char)cp;
      else if (cp < 0x800) { out += (char)(0xC0 | (cp >> 6)); out += (char)(0x80 | (cp & 0x3F)); }
      else if (cp < 0x10000) { out += (char)(0xE0 | (cp >> 12)); out += (char)(0x80 | ((cp >> 6) & 0x3F)); out += (char)(0x80 | (cp & 0x3F)); }
      else { out += (char)(0xF0 | (cp >> 18)); out += (char)(0x80 | ((cp >> 12) & 0x3F)); out += (char)(0x80 | ((cp >> 6) & 0x3F)); out += (char)(0x80 | (cp & 0x3F)); }
    } else out += e;                                    // \"  \\  \/
  }
  return -1;
}
static int jsWs(const String &s, int i) { while (i >= 0 && i < (int)s.length() && (s[i] == ' ' || s[i] == '\n' || s[i] == '\r' || s[i] == '\t')) i++; return i; }
// [ ... ] / { ... } poora (string ke andar ke bracket chhod kar); i = khulne wale bracket par -> band ke baad ka index, -1 = adhoora
static int jsSkip(const String &s, int i) {
  int n = s.length(), d = 0; bool q = false;
  for (; i >= 0 && i < n; i++) {
    char c = s[i];
    if (q) { if (c == '\\') i++; else if (c == '"') q = false; continue; }
    if (c == '"') q = true;
    else if (c == '[' || c == '{') d++;
    else if (c == ']' || c == '}') { if (--d == 0) return i + 1; }
  }
  return -1;
}
static String jsGetStr(const String &b, const char *k) { int i = jsonFindKey(b, k, 0); String o; if (i >= 0 && jsStr(b, i, o) < 0) o = ""; return o; }
// portal se kabhi nahi: secret / network / cloud / lock wali setting (portal bhi rokta hai - ye doosri deewar)
static bool cldDeny(const String &k) {
  static const char *const D[] = {"pw", "bpw", "wpass", "wssid", "wifi", "board", "ethip", "ethgw", "ethmask", "apikey", "tgtok", "mlpass",
                                  "cldon", "cldurl", "cldser", "cldkey", "clddo", "cldinv"};
  for (const char *d : D) if (k == d) return true;
  return false;
}
// U3.3: board portal se juda? (serial + key, aur portal board ko pehchanta hai)
bool cldLinked() { return cfg.cldSer.length() && cfg.cldKey.length() && cld401Run < 3; }
// U3.3: local badlav ka raasta (cfgMux ke andar): 0 = seedha lagao, 1 = portal approval ke liye bheja, 2 = band (link / password), 3 = line bhari
static int cldLocalRoute(String k, const String &v) {
  k.trim(); k.toLowerCase();
  if (!cldLinked()) return 0;
  static const char *const LOCKK[] = {"cldon", "cldurl", "cldser", "cldkey", "clddo", "cldinv", "bpw"};
  for (const char *l : LOCKK) if (k == l) return 2;
  static const char *const LOCAL[] = {"pw", "wpass", "wssid", "wifi", "board", "ethip", "ethgw", "ethmask", "apikey", "stkey", "tgtok", "mlpass"};
  for (const char *l : LOCAL) if (k == l) return 0;     // network / secret: portal kabhi nahi bhejta -> site par yahin
  String e = "\"" + jsonEscape(k) + "\":\"" + jsonEscape(v) + "\"";
  if (cldReqKv.length() + e.length() > 3000) return 3;
  if (cldReqKv.length()) cldReqKv += ",";
  cldReqKv += e;
  return 1;
}
static void cldJsAdd(String &l, const String &k) { if (l.length() < 300) { if (l.length()) l += ","; l += "\"" + jsonEscape(k) + "\""; } }
// loop: portal ke badlav  [{"id":5,"kv":{"target":"500",...}}, ...]  -> cfgSet + save; jawab cldAck me (agli hello)
void cldApply(const String &a) {
  int n = a.length(), i = jsWs(a, 0);
  if (i >= n || a[i] != '[') return;
  i++;
  while (i >= 0 && i < n) {
    i = jsWs(a, i);
    if (i >= n || a[i] == ']') break;
    if (a[i] == ',') { i++; continue; }
    if (a[i] != '{') return;
    int objEnd = jsSkip(a, i);
    if (objEnd < 0) return;
    i++;
    uint32_t id = 0; int ok = 0; bool reboot = false; String unk, bad, deny, done;
    xSemaphoreTake(cfgMux, portMAX_DELAY);
    while (i >= 0 && i < objEnd) {
      i = jsWs(a, i);
      if (a[i] == '}') break;
      if (a[i] == ',') { i++; continue; }
      String key; i = jsStr(a, i, key); if (i < 0) break;
      i = jsWs(a, i); if (a[i] != ':') { i = -1; break; }
      i = jsWs(a, i + 1);
      if (key == "id") { id = strtoul(a.c_str() + i, nullptr, 10); while (i < n && isdigit((unsigned char)a[i])) i++; }
      else if (key == "kv" && a[i] == '{') {
        int kvEnd = jsSkip(a, i); if (kvEnd < 0) { i = -1; break; }
        i++;
        while (i >= 0 && i < kvEnd) {
          i = jsWs(a, i);
          if (a[i] == '}') break;
          if (a[i] == ',') { i++; continue; }
          String k, v; i = jsStr(a, i, k); if (i < 0) break;
          i = jsWs(a, i); if (a[i] != ':') { i = -1; break; }
          i = jsWs(a, i + 1);
          if (a[i] == '"') { i = jsStr(a, i, v); if (i < 0) break; }
          else { int e = i; while (e < kvEnd && a[e] != ',' && a[e] != '}') e++; v = a.substring(i, e); v.trim(); if (v == "null") v = ""; i = e; }
          k.trim(); k.toLowerCase();
          if (cldDeny(k)) { cldJsAdd(deny, k); continue; }
          v.replace("\r", " "); v.replace("\n", " ");
          int r = cfgSet(k, v);
          if (r == 0) cldJsAdd(unk, k);
          else if (r == 3) cldJsAdd(bad, k);
          else { ok++; if (r == 2) reboot = true; if (done.length() < 60) { if (done.length()) done += ","; done += k; } }
        }
        if (i < 0) break;
        i = kvEnd;
      } else {                                          // anjaan field: chhodo
        if (a[i] == '"') { String x; i = jsStr(a, i, x); }
        else if (a[i] == '{' || a[i] == '[') i = jsSkip(a, i);
        else { while (i < objEnd && a[i] != ',' && a[i] != '}') i++; }
      }
    }
    if (ok) { cfgAfterChange(); cfgSaveAll(); cfgDirty = false; }
    bool good = id && !unk.length() && !bad.length() && !deny.length();
    if (id && cldAck.length() < 4000) {
      if (cldAck.length()) cldAck += ",";
      cldAck += "{\"id\":" + String(id) + ",\"ok\":" + String(good ? "true" : "false") + ",\"n\":" + String(ok) + ",\"reboot\":" + String(reboot ? 1 : 0) +
                ",\"unknown\":[" + unk + "],\"bad\":[" + bad + "],\"deny\":[" + deny + "]}";
    }
    xSemaphoreGive(cfgMux);
    if (id) {
      cldChgN = cldChgN + 1;
      char m[64]; snprintf(m, sizeof(m), "Cloud change #%lu: %d settings applied%s", (unsigned long)id, ok, good ? "" : " (some rejected)");
      addLog(m); Serial.printf("[CLOUD] %s  %s\n", m, done.c_str());
    }
    if (i < 0) return;
    i = objEnd;
  }
}
// portal ko poori setting: cfgJson se apikey / stkey hatao (baaki secret cfgJson me pehle se nahi)
static void jsDropStr(String &j, const char *key) {
  String p = ",\""; p += key; p += "\":\"";
  int a = j.indexOf(p);
  if (a < 0) return;
  int e = a + p.length();
  while (e < (int)j.length() && j[e] != '"') { if (j[e] == '\\') e++; e++; }
  if (e < (int)j.length()) j.remove(a, e + 1 - a);
}
String cfgJsonCloud() {
  String j = cfgJson();
  jsDropStr(j, "apikey"); jsDropStr(j, "stkey");
  return j;
}
long cldDaysLeft() {                              // -99999 = pata nahi (abhi warranty shuru nahi)
  uint32_t we = cldWEnd;
  if (!we) return -99999;
  time_t t = time(nullptr);
  if (t > 1700000000) { long s = (long)we - (long)t; return s <= 0 ? 0 : (s + 86399) / 86400; }
  return cldDaysSrv;
}
// cldTask: cfgMux ke andar (cfg Strings). I2C / addLog nahi.
String cldDataJson() {
  Oee e = oeeCalc();
  String al;
  for (int b = 0; b < 8 + NRULE; b++) if (almMask & (1UL << b)) { if (al.length() > 160) { al += " ..."; break; } if (al.length()) al += " | "; al += almText(b); }
  char ts[24] = "";
  { time_t t = time(nullptr); if (t > 1700000000) { struct tm lt; localtime_r(&t, &lt); strftime(ts, sizeof(ts), "%d/%m/%y %H:%M:%S", &lt); } }
  String d; d.reserve(700);
  d = "{\"state\":\"" + String(stateName(sysState)) + "\",\"count\":" + String((unsigned long)productionCount) + ",\"today\":" + String(todayProd);
  d += ",\"target\":" + String(effTarget()) + ",\"shift\":\"" + String(shiftName(curShift)) + "\",\"shiftCnt\":" + String(shiftTotal());
  d += ",\"good\":" + String(e.good) + ",\"bad\":" + String(e.bad) + ",\"oee\":" + pct(e.o) + ",\"cyc\":" + String(ln[0].lastCycleS);
  d += ",\"part\":\"" + jsonEscape(String(partName())) + "\",\"op\":\"" + jsonEscape(operatorName) + "\",\"alm\":\"" + jsonEscape(al) + "\"";
  if (cfg.bOn) d += ",\"lineB\":" + String((unsigned long)countB);
  if (cfg.mbMode) d += ",\"plc\":\"" + String(mbDownFor(10000) ? "DOWN" : "OK") + "\"";
  if (cfg.cldDo) d += ",\"permit\":\"" + String(cldBlocked ? "START BLOCKED" : "START OK") + "\"";
  d += ",\"power\":\"" + String(powerOk ? "OK" : "CUT") + "\",\"estop\":" + String(estopActive ? 1 : 0) + ",\"up\":" + String(millis() / 60000UL);
  if (netResets) d += ",\"nrst\":" + String((unsigned)netResets);   // U3.2: is boot me LAN atka -> Ethernet khud dobara chalu (kitni baar)
  d += ",\"time\":\"" + String(ts) + "\",\"fw\":\"" FW_VERSION "\"}";
  return d;
}
int cldPost(const String &url, const String &ser, const String &key, const String &body, String &resp) {
  NetworkClientSecure tls; NetworkClient plain;
  HTTPClient h; h.setTimeout(10000); h.setConnectTimeout(6000); h.setReuse(false);
  bool https = url.startsWith("https://");
  if (https) { tls.setCACertBundle(x509_crt_bundle_start, x509_crt_bundle_end - x509_crt_bundle_start); tls.setHandshakeTimeout(15); }   // sahi server hi (key bachi rahe)
  if (https ? !h.begin(tls, url) : !h.begin(plain, url)) return -1;
  h.addHeader("Content-Type", "application/json");
  h.addHeader("X-Serial", ser);
  h.addHeader("X-Key", key);
  int code = h.POST(body);
  resp = code > 0 ? h.getString() : String();
  h.end();
  if (code > 0) netAlive();                          // U3.2: koi bhi HTTP jawab = LAN receive zinda
  return code;
}
static void cldSetSt(const char *s) { portENTER_CRITICAL(&cldMux); if (strcmp(cldSt, s)) strlcpy(cldSt, s, sizeof(cldSt)); portEXIT_CRITICAL(&cldMux); }
// ---- U2.7: cloud OTA (cldTask me; loop chalta rehta hai) ----
// naya OTA code apne aap "pakka" nahi - 2 min theek chale tab (cldLoop). Usse pehle restart = bootloader purana code wapas.
// (verifyRollbackLater = true: rollback.cpp file me - .ino me C-linkage function Arduino ka preprocessor bigaad deta hai)
static void otaSetSt(const char *s, const char *e) { portENTER_CRITICAL(&cldMux); strlcpy(otaSt, s, sizeof(otaSt)); strlcpy(otaErr, e ? e : "", sizeof(otaErr)); portEXIT_CRITICAL(&cldMux); }
static void otaGetSt(char *s, char *e) { portENTER_CRITICAL(&cldMux); strlcpy(s, otaSt, sizeof(otaSt)); if (e) strlcpy(e, otaErr, sizeof(otaErr)); portEXIT_CRITICAL(&cldMux); }
static bool hexBytes(const String &h, uint8_t *out, size_t n) {
  if (h.length() != n * 2) return false;
  for (size_t i = 0; i < n; i++) {
    char a = h[2 * i], b = h[2 * i + 1];
    if (!isxdigit((unsigned char)a) || !isxdigit((unsigned char)b)) return false;
    char t[3] = {a, b, 0}; out[i] = (uint8_t)strtoul(t, nullptr, 16);
  }
  return true;
}
// ECDSA P-256: SHA-256(poori .bin) par signature, sirf FW_PUBKEY (gupt key super admin ke PC par)
static bool fwSigOk(const uint8_t hash[32], const uint8_t sig[64]) {
  mbedtls_ecp_group grp; mbedtls_ecp_point Q; mbedtls_mpi r, s;
  mbedtls_ecp_group_init(&grp); mbedtls_ecp_point_init(&Q); mbedtls_mpi_init(&r); mbedtls_mpi_init(&s);
  bool ok = mbedtls_ecp_group_load(&grp, MBEDTLS_ECP_DP_SECP256R1) == 0 &&
            mbedtls_ecp_point_read_binary(&grp, &Q, FW_PUBKEY, sizeof(FW_PUBKEY)) == 0 &&
            mbedtls_ecp_check_pubkey(&grp, &Q) == 0 &&
            mbedtls_mpi_read_binary(&r, sig, 32) == 0 && mbedtls_mpi_read_binary(&s, sig + 32, 32) == 0 &&
            mbedtls_ecdsa_verify(&grp, hash, 32, &Q, &r, &s) == 0;
  mbedtls_mpi_free(&r); mbedtls_mpi_free(&s); mbedtls_ecp_point_free(&Q); mbedtls_ecp_group_free(&grp);
  return ok;
}
// 0 = laga (restart), 1 = baad me (machine chali / net), 2 = FAIL (ye job chhodo)
static int cldOtaRun(const String &base, const String &ser, const String &key, String &why) {
  uint8_t wantSha[32], sig[64];
  if (!hexBytes(otaJobSha, wantSha, 32) || !hexBytes(otaJobSig, sig, 64)) { why = "invalid SHA / signature from portal"; return 2; }
  if (otaJobSize < 65536 || otaJobSize > 0x300000) { why = "invalid file size"; return 2; }
  if (!otaJobUrl.startsWith("/api/dev/fw")) { why = "firmware only from own portal"; return 2; }   // doosri website se kabhi nahi
  String url = base + otaJobUrl;
  NetworkClientSecure tls; NetworkClient plain;
  HTTPClient h; h.setTimeout(15000); h.setConnectTimeout(8000); h.setReuse(false);
  bool https = url.startsWith("https://");
  if (https) { tls.setCACertBundle(x509_crt_bundle_start, x509_crt_bundle_end - x509_crt_bundle_start); tls.setHandshakeTimeout(15); }
  if (https ? !h.begin(tls, url) : !h.begin(plain, url)) { why = "invalid URL"; return 1; }
  h.addHeader("X-Serial", ser); h.addHeader("X-Key", key);
  int code = h.GET();
  if (code != 200) { why = "download HTTP " + String(code); h.end(); return (code == 404 || code == 410) ? 2 : 1; }
  int len = h.getSize();
  if (len != (int)otaJobSize) { why = "size mismatch (" + String(len) + ")"; h.end(); return 2; }
  if (Update.isRunning()) Update.abort();
  if (!Update.begin(otaJobSize, U_FLASH)) { why = String("Update.begin: ") + Update.errorString(); h.end(); return 2; }
  mbedtls_sha256_context sc; mbedtls_sha256_init(&sc); mbedtls_sha256_starts(&sc, 0);
  NetworkClient *st = h.getStreamPtr();
  uint8_t *buf = (uint8_t *)malloc(4096);
  size_t got = 0; unsigned long t0 = millis(), lastRx = millis(); int res = -1;
  if (!buf) { why = "out of RAM"; res = 1; }
  while (res < 0 && got < otaJobSize) {
    if (!cldOtaSafe) { why = "machine started - will retry after it stops"; res = 1; break; }
    if (millis() - t0 > 300000UL) { why = "download not finished in 5 min"; res = 1; break; }
    size_t av = st ? st->available() : 0;
    if (!av) {
      if (!st || (!h.connected() && !st->available())) { why = "connection lost"; res = 1; break; }
      if (millis() - lastRx > 20000UL) { why = "no data for 20 s"; res = 1; break; }
      vTaskDelay(pdMS_TO_TICKS(5)); continue;
    }
    size_t want = otaJobSize - got; if (want > 4096) want = 4096; if (want > av) want = av;
    size_t n = st->readBytes(buf, want);
    if (!n) continue;
    if (got == 0 && buf[0] != 0xE9) { why = "not an ESP32 app .bin"; res = 2; break; }
    mbedtls_sha256_update(&sc, buf, n);
    if (Update.write(buf, n) != n) { why = String("flash write failed: ") + Update.errorString(); res = 2; break; }
    got += n; lastRx = millis(); otaPct = (uint8_t)(got * 100ULL / otaJobSize);
  }
  if (buf) free(buf);
  h.end();
  uint8_t sha[32]; mbedtls_sha256_finish(&sc, sha); mbedtls_sha256_free(&sc);
  if (res < 0) {
    if (memcmp(sha, wantSha, 32)) { why = "SHA-256 mismatch (file corrupt / modified)"; res = 2; }
    else if (!fwSigOk(sha, sig)) { why = "SIGNATURE INVALID - not signed with our key"; res = 2; }
    else if (!Update.end(false)) { why = String("Update.end: ") + Update.errorString(); res = 2; }   // image check + agla boot
    else res = 0;
  }
  if (res != 0 && Update.isRunning()) Update.abort();
  return res;
}
volatile bool otaRestartGo = false;                // "ok" portal ko bata diya -> loop restart
void cldTask(void *) {
  vTaskDelay(pdMS_TO_TICKS(7000));                 // boot: LAN / ghadi aane do
  unsigned long last = 0; bool first = true; uint8_t failRun = 0;
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(250));
    String url, ser, key; bool on;
    xSemaphoreTake(cfgMux, portMAX_DELAY); on = cfg.cldOn; url = cfg.cldUrl; ser = cfg.cldSer; key = cfg.cldKey; xSemaphoreGive(cfgMux);
    const char *why = !on ? "cloud off (Studio: card 11 Cloud)" : url.length() < 10 ? "portal URL not set" :
                      (!ser.length() || !key.length()) ? "not registered (Studio: Cloud -> register)" : !networkUp() ? "no network - waiting" : nullptr;
    if (why) { cldSetSt(why); first = true; failRun = 0; continue; }
    while (url.endsWith("/")) url.remove(url.length() - 1);
    unsigned long now = millis();
    bool live = cldLiveUntil && (long)(cldLiveUntil - now) > 0;
    unsigned long wait = live ? 2000UL : CLD_EVERY_MS;                    // U2.7: portal par koi Live dekh raha = har 2 s
    if (failRun) { wait = CLD_EVERY_MS << (failRun > 3 ? 3 : failRun); if (wait > 120000UL) wait = 120000UL; }   // fail: 30 / 60 / 120 s
    if (!(first || cldKick || now - last >= wait)) continue;
    if (cldCfgSt == 1) continue;                    // loop setting bana raha (agle 250 ms me)
    if (live && cldLiveSt == 0) { cldLiveSt = 1; continue; }              // loop poora /api/data banaye
    if (cldLiveSt == 1) continue;
    cldKick = false; first = false; last = now;
    char ost[10], oer[72]; otaGetSt(ost, oer);
    xSemaphoreTake(cfgMux, portMAX_DELAY);
    String ack = cldAck; bool sendCfg = (cldCfgSt == 2), sendLive = (cldLiveSt == 2);
    String body; body.reserve(1200 + ack.length() + (sendCfg ? cldCfgTxt.length() : 0) + (sendLive ? cldLiveTxt.length() : 0));
    body = "{\"fw\":\"" FW_VERSION "\",\"ip\":\"" + (eth_connected ? ethIpC.toString() : WiFi.localIP().toString()) + "\",\"mac\":\"" + ethMacC + "\"";
    body += ",\"data\":" + cldDataJson() + ",\"applied\":[" + ack + "]";
    if (sendCfg) body += ",\"cfg\":" + cldCfgTxt;
    if (sendLive) body += ",\"live\":" + cldLiveTxt;
    xSemaphoreGive(cfgMux);
    body += ",\"safe\":" + String(cldOtaSafe ? 1 : 0);
    uint32_t rqId; String rqKv;                                           // U3.3: local badlav -> portal approval
    xSemaphoreTake(cfgMux, portMAX_DELAY); rqId = cldReqId; rqKv = cldReqKv; xSemaphoreGive(cfgMux);
    if (rqId && rqKv.length()) body += ",\"req\":{\"id\":" + String((unsigned long)rqId) + ",\"kv\":{" + rqKv + "}}";
    if (otaJob) body += ",\"ota\":{\"id\":" + String(otaJob) + ",\"st\":\"" + String(ost) + "\",\"pct\":" + String(otaPct) + ",\"err\":\"" + jsonEscape(String(oer)) + "\"}";
    else if (otaBootJob) body += ",\"ota\":{\"id\":" + String(otaBootJob) + ",\"st\":\"boot\",\"pct\":100,\"err\":\"\"}";   // naye code se pehli baar
    body += "}";
    String resp; unsigned long t0 = millis();
    int code = cldPost(url + "/api/dev/hello", ser, key, body, resp);
    cldHttp = code;
    if (sendLive) cldLiveSt = 0;
    if (otaRestartReq) otaRestartGo = true;          // "ok" bhej diya (jawab jo bhi) -> loop restart
    char hms[12] = "--:--:--"; { time_t tn = time(nullptr); if (tn > 1700000000) { struct tm lt; localtime_r(&tn, &lt); strftime(hms, sizeof(hms), "%H:%M:%S", &lt); } }
    int ci = resp.indexOf("\"changes\"");
    String top = ci > 0 ? resp.substring(0, ci) : resp;
    if (code == 200 && jsonPath(top, "ok") == "true") {
      bool lk = jsonPath(top, "lock") == "1";
      uint32_t we = strtoul(jsonPath(top, "warranty_end").c_str(), nullptr, 10);
      String dl = jsonPath(top, "days_left");
      bool want = jsonPath(top, "want_cfg") == "1";
      uint32_t st = strtoul(jsonPath(top, "t").c_str(), nullptr, 10);
      String mid = jsGetStr(top, "machine_id"), mn = jsGetStr(top, "machine_name");
      String chg;
      int ai = jsonFindKey(resp, "changes", 0);
      if (ai >= 0 && resp[ai] == '[') { int e = jsSkip(resp, ai); if (e > ai + 2) chg = resp.substring(ai, e); }
      xSemaphoreTake(cfgMux, portMAX_DELAY);
      if (ack.length() && cldAck.startsWith(ack)) { cldAck.remove(0, ack.length()); if (cldAck.startsWith(",")) cldAck.remove(0, 1); }
      if (sendCfg) { cldCfgTxt = ""; cldCfgSt = 0; }
      if (chg.length() && !cldChgPend) { cldChgIn = chg; cldChgPend = true; }   // pichhla abhi nahi laga: portal 60 s baad phir bhejega
      xSemaphoreGive(cfgMux);
      if (want && cldCfgSt == 0) cldCfgSt = 1;
      if (lk != cldLk || we != cldWEnd) { if (we > cldWEnd) cldWarnReset = true; cldLk = lk; cldWEnd = we; cldNvsDirty = true; }
      cldDaysSrv = (dl.length() && dl != "null") ? dl.toInt() : -99999;
      if (st > 1700000000UL) {                      // ghadi galat / nahi: portal ki ghadi lo (loop RTC me likhega)
        time_t me = time(nullptr);
        if (me < 1700000000 || labs((long)((long)me - (long)st)) > 600) { struct timeval tv = {(time_t)st, 0}; settimeofday(&tv, nullptr); cldRtcFix = true; }
      }
      cldOkN = cldOkN + 1; cldLastOkMs = millis(); failRun = 0; cld401Run = 0;
      uint32_t rok = strtoul(jsonPath(top, "req_ok").c_str(), nullptr, 10);   // U3.3: portal ne request le li
      if (rok) { xSemaphoreTake(cfgMux, portMAX_DELAY); if (rok == cldReqId) { cldReqKv = ""; cldReqId = 0; } xSemaphoreGive(cfgMux);
                 Serial.printf("[CLOUD] local change request %lu is waiting for approval on the portal\n", (unsigned long)rok); }
      // U2.7 live: portal par koi dekh raha (secs) -> har 2 s
      long ls = jsonPath(top, "live").toInt();
      cldLiveUntil = ls > 0 ? ((millis() + (unsigned long)(ls > 600 ? 600 : ls) * 1000UL) | 1UL) : 0;
      // U2.7 OTA: portal ka job {"id","url","size","sha","sig","ver"}
      if (otaBootJob) { otaBootJob = 0; otaBootClr = true; }                  // naya code chal gaya - bata diya
      if (otaJob && !strcmp(ost, "fail")) { otaFailId = otaJob; otaJob = 0; otaSetSt("", ""); }   // fail bata diya, job chhodo
      String oj; int oi = jsonFindKey(top, "ota", 0);
      if (oi >= 0 && top[oi] == '{') { int e = jsSkip(top, oi); if (e > oi) oj = top.substring(oi, e); }
      if (oj.length() && !otaRestartReq) {
        uint32_t id = strtoul(jsonPath(oj, "id").c_str(), nullptr, 10);
        if (id && id != otaJob && id != otaFailId) {
          otaJob = id; otaJobUrl = jsGetStr(oj, "url"); otaJobSha = jsGetStr(oj, "sha"); otaJobSig = jsGetStr(oj, "sig"); otaJobVer = jsGetStr(oj, "ver");
          otaJobSize = strtoul(jsonPath(oj, "size").c_str(), nullptr, 10); otaPct = 0; otaSetSt("wait", "");
          Serial.printf("[OTA] portal job %lu: %s (%lu bytes) - runs when machine is not RUNNING\n", (unsigned long)id, otaJobVer.c_str(), (unsigned long)otaJobSize);
        }
      } else if (!oj.length() && otaJob && !strcmp(ost, "wait")) { otaJob = 0; otaSetSt("", ""); }   // portal ne cancel kiya
      char s[80]; snprintf(s, sizeof(s), "OK %s (%lu ms)%s", hms, millis() - t0, lk ? " - LOCK" : "");
      portENTER_CRITICAL(&cldMux); strlcpy(cldSt, s, sizeof(cldSt)); strlcpy(cldMid, mid.c_str(), sizeof(cldMid)); strlcpy(cldMname, mn.c_str(), sizeof(cldMname)); strlcpy(cldLastT, hms, sizeof(cldLastT)); portEXIT_CRITICAL(&cldMux);
    } else {
      if (failRun < 250) failRun++;
      cldFailN = cldFailN + 1;
      String err = code < 0 ? HTTPClient::errorToString(code) : ("HTTP " + String(code));
      if (code == 401) { err = "invalid board key - register again from Studio"; if (cld401Run < 250) cld401Run++; }   // U3.3: 3x = link khule
      else if (code > 0) { String e = jsGetStr(resp, "err"); if (e.length()) err += " " + e; }
      char s[80]; snprintf(s, sizeof(s), "FAIL %s: %s", hms, err.c_str());
      cldSetSt(s);
      Serial.printf("[CLOUD] hello FAIL %d %s\n", code, err.c_str());
    }
    // U2.7 cloud OTA: sirf jab machine RUNNING nahi + cycle beech me nahi (60 s se). Pehle portal ko "dl" batao, phir download.
    if (code == 200 && otaJob && !otaRestartReq) {
      otaGetSt(ost, nullptr);
      if (!strcmp(ost, "wait") && cldOtaSafe) { otaPct = 0; otaSetSt("dl", ""); cldKick = true; }
      else if (!strcmp(ost, "dl")) {
        if (!cldOtaSafe) { otaSetSt("wait", "machine running - waiting until it stops"); continue; }
        otaCldBusy = true; cldSetSt("OTA: downloading new firmware...");
        Serial.printf("[OTA] job %lu download started (%s)\n", (unsigned long)otaJob, otaJobVer.c_str());
        String w; int r = cldOtaRun(url, ser, key, w);
        otaCldBusy = false;
        if (r == 0) { otaSetSt("ok", ""); otaRestartReq = true; cldKick = true; }    // portal ko "ok" -> loop count save + restart
        else if (r == 1) otaSetSt("wait", w.c_str());
        else { otaSetSt("fail", w.c_str()); cldKick = true; }
        Serial.printf("[OTA] job %lu: %s %s\n", (unsigned long)otaJob, r == 0 ? "OK - restart" : r == 1 ? "later:" : "FAIL:", w.c_str());
      }
    }
  }
}
// har loop: lock / permit, badlav lagana, setting banana, NVS, chetavni
void cldLoop() {
  unsigned long now = millis();
  if (cldChgPend) {
    String chg;
    xSemaphoreTake(cfgMux, portMAX_DELAY); chg = cldChgIn; cldChgIn = ""; cldChgPend = false; xSemaphoreGive(cfgMux);
    if (chg.length()) { cldApply(chg); cldKick = true; }   // jawab turant
  }
  // U2.7: portal Live ke liye poora /api/data (task ne maanga)
  if (cldLiveSt == 1) {
    String j = buildDataJson();
    xSemaphoreTake(cfgMux, portMAX_DELAY); cldLiveTxt = j; cldLiveSt = 2; xSemaphoreGive(cfgMux);
  }
  // U2.7: cloud OTA kab ho sakta hai - machine RUNNING nahi aur koi cycle beech me nahi, lagatar 60 s
  {
    static unsigned long busyAt = 0;
    bool busy = sysState == ST_RUNNING || ln[0].stage || (cfg.bOn && ln[1].stage);
    if (busy || !busyAt) busyAt = now | 1UL;
    cldOtaSafe = !busy && now - busyAt >= 60000UL;
    static unsigned long rqAt = 0;
    if (otaRestartReq) {
      if (!rqAt) { rqAt = now | 1UL; addLog("Cloud OTA: new firmware verified (signature OK) - restart"); }
      if (otaRestartGo || now - rqAt > 15000UL) {
        countSave(true); preferences.putUInt("otajob", otaJob);
        Serial.println(F("[OTA] cloud OTA -> restart")); delay(400); ESP.restart();
      }
    }
    if (otaBootClr) { otaBootClr = false; preferences.remove("otajob"); }
    // U3.2: LAN watchdog (netTask) ke kaam jo sirf loop kar sakta hai: log, mDNS, aur board restart SIRF jab machine nahi chal rahi
    if (netEvtReset) { netEvtReset = false; char m[100]; snprintf(m, sizeof(m), "LAN froze (%s) - Ethernet chip restarted automatically (%u)", netWhy, (unsigned)netResets); addLog(m); }
    if (netEvtBack) { netEvtBack = false; addLog("LAN answering again after Ethernet restart"); startMDNS(); }
    if ((netRestartReq || netHung) && cldOtaSafe && now > 150000UL && !otaCldBusy && !otaRestartReq) {
      addLog(netHung ? "Ethernet restart hung - board restart (machine not running)" : "LAN still silent after 2 Ethernet restarts - board restart (machine not running)");
      countSave(true); Serial.println(F("[NET] board restart (LAN watchdog)")); delay(400); ESP.restart();
    }
    if (!otaValidDone && now > 120000UL) {             // 2 min theek chala = naya code pakka (warna restart par purana)
      otaValidDone = true;
      const esp_partition_t *p = esp_ota_get_running_partition(); esp_ota_img_states_t s;
      if (p && esp_ota_get_state_partition(p, &s) == ESP_OK && s == ESP_OTA_IMG_PENDING_VERIFY && esp_ota_mark_app_valid_cancel_rollback() == ESP_OK) {
        addLog("New firmware " FW_VERSION " confirmed (ran OK for 2 min)"); Serial.println(F("[OTA] new firmware confirmed - rollback off"));
      }
    }
  }
  if (cldCfgSt == 1) {
    String j = cfgJsonCloud();
    xSemaphoreTake(cfgMux, portMAX_DELAY); cldCfgTxt = j; cldCfgSt = 2; xSemaphoreGive(cfgMux);
    cldKick = true;
  }
  if (cldNvsDirty) {
    cldNvsDirty = false;
    preferences.putBool("cldlk", cldLk); preferences.putUInt("cldwe", cldWEnd);
    if (cldWarnReset) { cldWarnReset = false; cldWarned = 0; preferences.putUChar("cldwn", 0); }
  }
  if (cldRtcFix) {
    cldRtcFix = false;
    time_t t = time(nullptr); struct tm lt; localtime_r(&t, &lt);
    writeRTC(lt.tm_year % 100, lt.tm_mon + 1, lt.tm_mday, lt.tm_hour, lt.tm_min, lt.tm_sec);
    addLog("Clock corrected from portal");
  }
  bool want = cldLockWant();
  if (want != cldLockNow) {
    cldLockNow = want;
    addLog(want ? "WARRANTY EXPIRED - machine not stopped, next START blocked" : "Warranty renewed - START enabled");
    Serial.println(want ? F("[CLOUD] LOCK: warranty expired - next START blocked") : F("[CLOUD] UNLOCK: START enabled"));
    apiForcePush = true; cldKick = true;
  }
  if (!want) cldBlocked = false;
  else if (!cldBlocked && sysState != ST_RUNNING && now > 30000UL) {   // RUNNING khatam hote hi (boot ke 30 s baad: status jam jaye)
    cldBlocked = true;
    if (cfg.cldDo) { char m[48]; snprintf(m, sizeof(m), "START permit DO%u OFF (warranty)", cfg.cldDo); addLog(m); }
  }
  static unsigned long lastChk = 0;
  if (!lastChk || now - lastChk >= 60000UL) {
    lastChk = now | 1;
    long d = cldDaysLeft();
    if (!want && d != -99999 && d >= 0) {
      uint8_t lvl = d <= 1 ? 7 : d <= 7 ? 3 : d <= 30 ? 1 : 0;   // 30 / 7 / 1 din: ek-ek baar
      if (lvl & ~cldWarned) {
        cldWarned |= lvl; preferences.putUChar("cldwn", cldWarned);
        char t[48]; snprintf(t, sizeof(t), "Warranty expires in %ld days", d);
        addLog(t);
        alertPush(3, t, "After expiry the next machine START will be blocked (a running machine is not stopped). Ask the super admin to renew.", false);
      }
    }
  }
}
String cldJson() {
  char st[80], mid[24], mn[44], lt[12];
  portENTER_CRITICAL(&cldMux); strlcpy(st, cldSt, sizeof(st)); strlcpy(mid, cldMid, sizeof(mid)); strlcpy(mn, cldMname, sizeof(mn)); strlcpy(lt, cldLastT, sizeof(lt)); portEXIT_CRITICAL(&cldMux);
  long d = cldDaysLeft();
  String j; j.reserve(420);
  j = "{\"on\":" + String(cfg.cldOn ? 1 : 0) + ",\"url\":\"" + jsonEscape(cfg.cldUrl) + "\",\"ser\":\"" + jsonEscape(cfg.cldSer) + "\",\"key\":" + String(cfg.cldKey.length() ? 1 : 0);
  j += ",\"st\":\"" + jsonEscape(String(st)) + "\",\"last\":\"" + String(lt) + "\",\"ok\":" + String((unsigned long)cldOkN) + ",\"fail\":" + String((unsigned long)cldFailN) + ",\"http\":" + String((int)cldHttp);
  j += ",\"age\":" + String(cldLastOkMs ? (long)((millis() - cldLastOkMs) / 1000) : -1L);
  j += ",\"mid\":\"" + jsonEscape(String(mid)) + "\",\"mname\":\"" + jsonEscape(String(mn)) + "\",\"wend\":" + String((unsigned long)cldWEnd) + ",\"days\":" + (d == -99999 ? String("null") : String(d));
  j += ",\"lock\":" + String(cldLockNow ? 1 : 0) + ",\"blk\":" + String(cldBlocked ? 1 : 0) + ",\"do\":" + String(cfg.cldDo) + ",\"inv\":" + String(cfg.cldInv ? 1 : 0) + ",\"chg\":" + String((unsigned long)cldChgN);
  {                                                // U2.7: portal Live + cloud OTA ka haal
    char os[10], oe[72]; otaGetSt(os, oe); unsigned long lu = cldLiveUntil, nw = millis();
    j += ",\"live\":" + String(lu && (long)(lu - nw) > 0 ? (lu - nw) / 1000UL : 0UL) + ",\"safe\":" + String(cldOtaSafe ? 1 : 0);
    j += ",\"ota\":\"" + String(os) + "\",\"otaid\":" + String((unsigned long)otaJob) + ",\"otapct\":" + String(otaPct) + ",\"otaerr\":\"" + jsonEscape(String(oe)) + "\",\"key\":\"" FW_PUBKEY_ID "\"}";
  }
  return j;
}
void handleCloud() { addCorsHeaders(); if (server.arg("cmd") == "hello") cldKick = true; server.send(200, "application/json", cldJson()); }

// ==================== OTA ====================
const char OTA_HTML[] PROGMEM = R"~~(<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Firmware update</title>
<style>body{font-family:system-ui,sans-serif;background:#f4f6fb;margin:0;padding:24px}.c{max-width:460px;margin:40px auto;background:#fff;border-radius:18px;padding:28px;box-shadow:0 10px 30px rgba(0,0,0,.08)}h2{margin:0 0 6px;color:#1b4dd6}p{color:#555;font-size:.9rem}input[type=file],input[type=password]{width:100%;box-sizing:border-box;margin:10px 0;padding:10px;border:1px solid #ddd;border-radius:10px}button{width:100%;padding:12px;border:0;border-radius:12px;background:#1b4dd6;color:#fff;font-weight:700;font-size:1rem}#bar{height:10px;background:#eee;border-radius:99px;overflow:hidden;margin-top:14px}#bar i{display:block;height:100%;width:0;background:#16a34a}#msg{margin-top:10px;font-weight:700}</style></head><body><div class="c">
<h2>&#9881; Firmware update</h2><p>Only <code>*.ino.bin</code> (not merged.bin) <b>plus its signature</b> <code>*.ino.bin.rfsig</code> (made by SIGN_FIRMWARE.bat). Unsigned code, FACTORY firmware and versions older than U3.0 are refused. The board restarts in 10 s; settings / history are kept.</p>
<form id="f"><input type="password" id="pw" placeholder="Board password"><label>.bin<input type="file" id="file" accept=".bin" required></label><label>.rfsig<input type="file" id="sig" accept=".rfsig,.json" required></label><button type="submit">Update</button></form>
<div id="bar"><i id="bi"></i></div><div id="msg"></div>
<script>function M(t){document.getElementById('msg').textContent=t}document.getElementById('f').onsubmit=function(e){e.preventDefault();var f=document.getElementById('file').files[0],s=document.getElementById('sig').files[0];if(!f||!s)return M('Choose the .bin and its .rfsig');var rd=new FileReader();rd.onload=function(){var j;try{j=JSON.parse(rd.result)}catch(er){return M('This is not a valid .rfsig file')}if(!j||!/^[0-9a-f]{128}$/i.test(j.sig||'')||!/^[0-9a-f]{64}$/i.test(j.sha256||''))return M('This is not a valid .rfsig file');if(j.size&&j.size!==f.size)return M('The .rfsig does not belong to this .bin (size differs)');var fd=new FormData();fd.append('update',f);var x=new XMLHttpRequest();x.open('POST','/update?pw='+encodeURIComponent(document.getElementById('pw').value)+'&sha='+j.sha256+'&sig='+j.sig);x.upload.onprogress=function(ev){if(ev.lengthComputable)document.getElementById('bi').style.width=Math.round(ev.loaded*100/ev.total)+'%'};x.onload=function(){M(x.responseText);if(x.status==200)setTimeout(function(){location.href='/'},12000)};x.onerror=function(){M('Connection lost (board is probably restarting). Open the dashboard after 15 s.')};x.send(fd);M('Uploading... do not switch off power')};rd.readAsText(s)};</script></div></body></html>)~~";

void handleUpdatePage() { server.send_P(200, "text/html", OTA_HTML); }
void handleUpdateDone() {
  server.sendHeader("Connection", "close");
  server.sendHeader("Access-Control-Allow-Origin", "*");
  if (!otaAuthOk) { server.send(401, "text/plain", "UPDATE FAILED: wrong board password"); return; }
  if (!otaBegun && (otaCldBusy || otaRestartReq)) { otaAuthOk = false; server.send(409, "text/plain", "UPDATE FAILED: cloud OTA from portal in progress - retry in 2 min"); return; }
  if (otaWebErr.length()) {                       // U3.0: signature / version mana (password sahi tha)
    String e = otaWebErr; otaWebErr = ""; otaAuthOk = false; otaBegun = false;
    server.send(403, "text/plain", "UPDATE FAILED: " + e); return;
  }
  bool ok = otaBegun && !Update.hasError() && Update.isFinished();
  server.send(ok ? 200 : 500, "text/plain", ok ? "UPDATE OK - restarting..." : String("UPDATE FAILED: ") + (otaBegun ? Update.errorString() : "no file received / begin fail"));
  otaAuthOk = false; otaBegun = false;
  if (ok) { addLog("Firmware updated via web OTA"); countSave(true); delay(500); ESP.restart(); }
}
// U3.0: upload ke andar "RFFW:<ver>:RFFW" tag (sign tool bhi yahi padhta hai). Signature poori .bin par hai, isliye
// signature sahi = ye version bhi asli. Byte-byte ring (32), chunk ki seema par toota tag bhi milta hai.
static inline uint8_t otaTagAt(int back) { return otaTagRing[(otaTagPos - 1 - back) & 31]; }
static bool otaTagCh(uint8_t c) { return isalnum(c) || c == '.' || c == '_' || c == '-'; }
static void otaTagScan(const uint8_t *p, size_t n) {
  for (size_t i = 0; i < n && !otaWebVer[0]; i++) {
    otaTagRing[otaTagPos & 31] = p[i]; otaTagPos++;
    if (p[i] != 'W' || otaTagAt(1) != 'F' || otaTagAt(2) != 'F' || otaTagAt(3) != 'R' || otaTagAt(4) != ':') continue;   // ":RFFW" khatam
    for (int L = 4; L <= 14; L++) {                                  // version L akshar: back 4+L .. 5
      if (otaTagAt(5 + L) != ':' || otaTagAt(6 + L) != 'W' || otaTagAt(7 + L) != 'F' || otaTagAt(8 + L) != 'F' || otaTagAt(9 + L) != 'R') continue;
      char v[16]; bool good = true;
      for (int k = 0; k < L; k++) { uint8_t c = otaTagAt(4 + L - k); if (!otaTagCh(c)) { good = false; break; } v[k] = (char)c; }
      v[L] = 0;
      if (good && (v[0] == 'U' || v[0] == 'F') && isdigit((unsigned char)v[1])) { strlcpy(otaWebVer, v, sizeof(otaWebVer)); break; }
    }
  }
}
void handleUpdateUpload() {
  HTTPUpload &up = server.upload();
  static size_t otaRx = 0, otaMark = 0;
  if (up.status == UPLOAD_FILE_START) {
    otaAuthOk = (pwCheck(server.arg("pw")) == 1); otaBegun = false; otaWebErr = "";
    if (!otaAuthOk) { Serial.println(F("OTA: wrong password")); return; }
    if (otaCldBusy || otaRestartReq) { Serial.println(F("OTA: cloud OTA in progress - web OTA later")); return; }   // U2.7
    { xSemaphoreTake(cfgMux, portMAX_DELAY); bool lk = cldLinked(); xSemaphoreGive(cfgMux);            // U3.3: sirf portal OTA (approval)
      if (lk) { otaWebErr = "This board is linked to the company portal - new firmware only through portal OTA (with approval)";
                Serial.println(F("OTA: refused - board linked to portal")); addLog("Web OTA refused: board linked to portal"); return; } }
    // U3.0: sirf signed firmware - password jaanne wala bhi apna (bina signature) code nahi daal sakta
    if (!hexBytes(server.arg("sig"), otaWebSig, 64)) {
      otaWebErr = "SIGNATURE MISSING - this board (U3.0+) accepts only signed firmware: send the .bin together with its .rfsig (Studio 3.5+ does this; sign with SIGN_FIRMWARE.bat)";
      Serial.println(F("OTA: refused - no signature")); addLog("Web OTA refused: no signature"); return;
    }
    otaWebHasSha = hexBytes(server.arg("sha"), otaWebWant, 32);
    if (Update.isRunning()) Update.abort();
    Serial.printf("OTA: start %s\n", up.filename.c_str());
    addLog("Web OTA started"); otaRx = 0; otaMark = 0;
    otaBegun = Update.begin(UPDATE_SIZE_UNKNOWN);
    if (!otaBegun) { Serial.print(F("OTA: begin FAIL: ")); Update.printError(Serial); return; }
    if (otaWebShaOn) mbedtls_sha256_free(&otaWebSc);
    mbedtls_sha256_init(&otaWebSc); mbedtls_sha256_starts(&otaWebSc, 0); otaWebShaOn = true;
    otaWebVer[0] = 0; memset(otaTagRing, 0, sizeof(otaTagRing)); otaTagPos = 0;
  } else if (up.status == UPLOAD_FILE_WRITE) {
    if (!otaAuthOk || !otaBegun) return;
    if (otaRx == 0 && up.currentSize > 0 && up.buf[0] != 0xE9) { Serial.println(F("OTA: not an ESP32 app .bin")); otaWebErr = "not an ESP32 app .bin - choose *.ino.bin (not merged.bin)"; Update.abort(); otaBegun = false; if (otaWebShaOn) { mbedtls_sha256_free(&otaWebSc); otaWebShaOn = false; } return; }
    mbedtls_sha256_update(&otaWebSc, up.buf, up.currentSize);
    otaTagScan(up.buf, up.currentSize);
    if (Update.write(up.buf, up.currentSize) != up.currentSize) { Serial.print(F("OTA: write FAIL: ")); Update.printError(Serial); }
    otaRx += up.currentSize;
    if (otaRx - otaMark >= 131072) { otaMark = otaRx; Serial.printf("OTA: %u KB\n", (unsigned)(otaRx / 1024)); }
  } else if (up.status == UPLOAD_FILE_END) {
    if (!otaAuthOk || !otaBegun) return;
    uint8_t sha[32]; mbedtls_sha256_finish(&otaWebSc, sha); mbedtls_sha256_free(&otaWebSc); otaWebShaOn = false;
    int maj = 0, mnr = 0; bool uni = otaWebVer[0] == 'U' && sscanf(otaWebVer + 1, "%d.%d", &maj, &mnr) == 2;
    if (otaWebHasSha && memcmp(sha, otaWebWant, 32)) otaWebErr = "SHA-256 MISMATCH - the .rfsig does not belong to this .bin (or the file is damaged)";
    else if (!fwSigOk(sha, otaWebSig)) otaWebErr = "SIGNATURE INVALID - not signed with our key";
    else if (!uni) otaWebErr = otaWebVer[0] ? String("REFUSED - ") + otaWebVer + " is not Universal firmware (FACTORY firmware never goes on a machine)" : String("REFUSED - no RECTROFIT version tag in this .bin");
    else if (maj < 3) otaWebErr = String("REFUSED - ") + otaWebVer + " is older than U3.0 (it would accept unsigned code again). An older version only via the portal (super admin)";
    if (otaWebErr.length()) {
      Update.abort(); otaBegun = false;
      Serial.println("OTA: " + otaWebErr); String l = "Web OTA refused: " + otaWebErr.substring(0, 60); addLog(l.c_str());
    } else if (Update.end(true)) { Serial.printf("OTA: done, %u bytes, %s signed OK\n", up.totalSize, otaWebVer); String l = String("Web OTA ") + otaWebVer + " signature OK"; addLog(l.c_str()); }
    else { Serial.print(F("OTA: end FAIL: ")); Update.printError(Serial); }
  } else if (up.status == UPLOAD_FILE_ABORTED) {
    Update.abort(); otaBegun = false;
    if (otaWebShaOn) { mbedtls_sha256_free(&otaWebSc); otaWebShaOn = false; }
    Serial.printf("OTA: ABORTED after %u KB\n", (unsigned)(otaRx / 1024)); addLog("Web OTA aborted (connection lost)");
  }
}
void setupOTA() {
  server.on("/update", HTTP_GET, handleUpdatePage);
  server.on("/update", HTTP_POST, handleUpdateDone, handleUpdateUpload);
  // U3.0: ArduinoOTA (IDE network port) hata diya - wo signature nahi jaanch sakta. mDNS startMDNS() me alag se chalta hai.
}

// ==================== WEB API ====================
void addCorsHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "Content-Type");
  server.sendHeader("Cache-Control", "no-store");
}

String buildDataJson() {
  char timeStr[24]; getCurrentTime(timeStr);
  bool wifiOk = (WiFi.status() == WL_CONNECTED);
  unsigned long phaseSec = (millis() - phaseStartMillis) / 1000;
  String json; json.reserve(8200);
  json = "{";
  json += "\"fw\":\"" FW_VERSION "\",\"auto\":1,";
  json += "\"time\":\"" + jsonEscape(String(timeStr)) + "\",";
  json += "\"op\":\"" + jsonEscape(operatorName) + "\",";
  json += "\"ip\":\"" + ethIpC.toString() + "\",";
  json += "\"wifiIp\":\"" + (wifiOk ? WiFi.localIP().toString() : String("0.0.0.0")) + "\",";
  json += "\"apIp\":\"" + WiFi.softAPIP().toString() + "\",";
  json += "\"mac\":\"" + macStr() + "\",\"emac\":\"" + ethMacC + "\",";
  json += "\"usblock\":" + String(usbLockState()) + ",";                         // U2.9: eFuse USB lock (0/1/2)
  json += "\"wifiSsid\":\"" + jsonEscape(wifiSsid) + "\",";
  json += "\"wifiOk\":" + String(wifiOk ? "true" : "false") + ",";
  json += "\"wifiRssi\":" + String(wifiOk ? WiFi.RSSI() : 0) + ",";
  json += "\"count\":" + String((unsigned long)productionCount) + ",";
  json += "\"relay\":" + String(sysState == ST_RUNNING ? "true" : "false") + ",";
  json += "\"state\":\"" + String(stateName(sysState)) + "\",";
  json += "\"stateWhy\":\"" + jsonEscape(String(stateWhy)) + "\",";
  json += "\"stoppedSince\":\"" + String(stoppedSince) + "\",";
  json += "\"runSig\":" + String(sysState == ST_RUNNING ? "true" : "false") + ",";
  {
    unsigned long idleNow = todayIdleSec + (sysState == ST_IDLE ? phaseSec : 0);
    unsigned long stopNow = todayStoppedSec + (sysState == ST_STOPPED ? phaseSec : 0);
    unsigned long runNow  = todayRunSec + (sysState == ST_RUNNING ? phaseSec : 0);
    unsigned long sessCount = (sysState == ST_RUNNING) ? (productionCount - sessionStartCount) : lastSessionCount;
    unsigned long sessSec   = (sysState == ST_RUNNING) ? phaseSec : lastSessionDuration;
    float rate = (sessSec >= 30) ? (sessCount * 60.0f / sessSec) : 0.0f;
    json += "\"phaseSec\":" + String(phaseSec) + ",\"runSec\":" + String(runNow) + ",\"idleSec\":" + String(idleNow) + ",\"stopSec\":" + String(stopNow) + ",";
    json += "\"todayCount\":" + String(todayProd) + ",";
    json += "\"sessions\":" + String(todaySessions + (sysState == ST_RUNNING ? 1 : 0)) + ",\"idles\":" + String(todayIdles + (sysState == ST_IDLE ? 1 : 0)) + ",";
    json += "\"sessCount\":" + String(sessCount) + ",\"rate\":" + String(rate, 1) + ",\"idleSince\":\"" + String(idleSince) + "\",";
  }
  json += "\"di\":[";
  for (int i = 0; i < NSEN; i++) { if (i) json += ","; json += (digitalRead(DI_PINS[i]) == LOW) ? "1" : "0"; }
  json += "],";
  // sensors (debounced, polarity ke baad)
  json += "\"sen\":{\"en\":" + String(cfg.senEn) + ",\"inv\":" + String(cfg.senInv) + ",\"dirty\":" + String(cfgDirty ? 1 : 0) + ",\"v\":" + String(senMaskNow) + ",\"estop\":" + String(cfg.estopDi + 1) + ",\"power\":" + String(cfg.powerDi + 1) + ",\"n\":[";
  for (int i = 0; i < NSEN; i++) { if (i) json += ","; json += "\"" + jsonEscape(cfg.sn[i]) + "\""; }
  json += "]},";
  // count sequence: "seq" = Line A (purana format), "seqB" = Line B
  for (int L = 0; L < NLINE; L++) {
    if (L == 1 && !cfg.bOn) break;
    const SeqLine &q = ln[L];
    json += L ? "\"seqB\":{" : "\"seq\":{";
    json += "\"line\":\"" + jsonEscape(L ? cfg.bName : cfg.aName) + "\",\"stage\":" + String(q.stage) + ",\"n\":" + String(q.n) + ",\"name\":\"" + jsonEscape(q.stage ? q.st[q.stage - 1].name : String("WAIT")) + "\"";
    json += ",\"next\":\"" + jsonEscape(q.stage < q.n ? q.st[q.stage].name : String("")) + "\"";
    json += ",\"stageSec\":" + String(q.stage ? (millis() - q.stageMs) / 1000 : 0) + ",\"cycleSec\":" + String(q.stage ? (millis() - q.cycleStartMs) / 1000 : 0);
    json += ",\"loaded\":\"" + String(q.loaded[0] ? q.loaded : "--:--:--") + "\",\"completed\":" + String(q.done) + ",\"incomplete\":" + String(q.inc) + ",\"rejected\":" + String(q.rej) + ",\"lastCycleSec\":" + String(q.lastCycleS);
    json += ",\"avg\":" + String(q.cycN ? (float)q.cycSum / q.cycN : 0, 1) + ",\"min\":" + String(q.cycMin) + ",\"max\":" + String(q.cycMax) + ",\"streak\":" + String(q.streak);
    if (L) json += ",\"count\":" + String((unsigned long)countB) + ",\"today\":" + String(todayB);
    json += ",\"event\":\"" + jsonEscape(String(seqLastEvent)) + "\",\"steps\":[";
    for (int s = 0; s < q.n; s++) { if (s) json += ","; json += "{\"n\":\"" + jsonEscape(q.st[s].name) + "\",\"p\":\"" + q.st[s].pat + "\",\"min\":" + String(q.st[s].minS) + ",\"max\":" + String(q.st[s].maxS) + "}"; }
    json += "]},";
  }
  // U2.0: target / batch / reject / OEE / alarms / rules
  {
    Oee e = oeeCalc();
    json += "\"x\":{\"target\":" + String(effTarget()) + ",\"shiftCnt\":" + String(shiftTotal()) + ",\"batch\":" + String(effBatch()) + ",\"batchCnt\":" + String(batchCnt) + ",\"batchNo\":" + String(batchNo) + ",\"batchFull\":" + String(batchFull ? 1 : 0);
    json += ",\"mrej\":" + String(mRejToday) + ",\"good\":" + String(e.good) + ",\"total\":" + String(e.total) + ",\"bad\":" + String(e.bad);
    json += ",\"oee\":" + pct(e.o) + ",\"a\":" + pct(e.a) + ",\"p\":" + pct(e.p) + ",\"q\":" + pct(e.q) + ",\"ideal\":" + String(effIdeal());
    json += ",\"alm\":" + almJson() + ",\"almMask\":" + String(almMask) + ",\"call\":" + String(callActive ? 1 : 0) + ",\"blk\":\"" + jsonEscape(String(countBlocked ? countBlockBy : "")) + "\"";
    json += String("") + ",\"pn\":\"" + jsonEscape(String(partName())) + "\",\"hh\":" + String(hrCur) + ",\"hc\":" + String(hrCur >= 0 ? hrCnt[hrCur] : 0) + ",\"ht\":" + String(effHrTgt()) + ",\"md\":" + String(__builtin_popcount(mntDue));   // U2.3
    json += ",\"rules\":" + String(ruleActive) + ",\"ruleOut\":" + String(ruleOutMask) + plcJson(true) + ",\"fn\":[";
    for (int i = 0; i < NSEN; i++) { if (i) json += ","; json += String(cfg.fn[i]); }
    json += "]},";
  }
  // U2.3: ghante-wise / part / maintenance
  json += "\"hr\":{\"h\":" + String(hrCur) + ",\"t\":" + String(effHrTgt()) + ",\"c\":" + hourArr(hrCnt) + ",\"tg\":" + hourArr(hrTg) + ",\"r\":" + hourArr(hrRun) + "},";
  json += "\"part\":{\"sel\":" + String(partSel) + ",\"name\":\"" + jsonEscape(String(partName())) + "\",\"cnt\":" + String(partCnt) + ",\"list\":[";
  for (int i = 0; i < NPART; i++) { if (i) json += ","; json += "\"" + jsonEscape(cfg.part[i].name) + "\""; }
  json += "]},\"mnt\":" + mntJson(false) + ",";
  json += "\"alert\":" + alertJson() + ",";   // U2.4
  json += "\"mb\":" + mbJson() + ",";         // U2.5: PLC link
  json += "\"cld\":" + cldJson() + ",";       // U2.6: cloud portal / warranty
  // status source
  {
    UrlSt u; portENTER_CRITICAL(&urlMux); u = urlSt; portEXIT_CRITICAL(&urlMux);
    json += "\"st\":{\"src\":\"" + String(cfg.stSrc == 0 ? "url" : cfg.stSrc == 2 ? "plc" : "sensors") + "\",\"tag\":" + String(cfg.stTag) + ",\"using\":\"" + String(stUsing) + "\",\"url\":\"" + jsonEscape(cfg.stUrl) + "\",\"key\":\"" + jsonEscape(cfg.stKey) + "\"";
    json += ",\"on\":" + String(urlFresh(u) ? 1 : 0) + ",\"val\":\"" + jsonEscape(String(u.val)) + "\",\"mapped\":\"" + String(u.mapped >= 0 ? stateName((SysState)u.mapped) : "?") + "\"";
    json += ",\"http\":" + String(u.http) + ",\"age\":" + String(u.lastOkMs ? (millis() - u.lastOkMs) / 1000 : 0) + ",\"ok\":" + String(u.okN) + ",\"fail\":" + String(u.failN) + ",\"fb\":" + String(cfg.stFb) + "},";
  }
  json += "\"relays\":" + String(relayShadow) + ",";
  json += "\"rsn\":{\"sec\":" + String(reasonAfterSec) + ",\"locked\":" + String(reasonLock ? 1 : 0) +
          ",\"need\":" + String((reasonLock || reasonNeeded()) ? 1 : 0) +
          ",\"given\":\"" + jsonEscape(downReason) + "\",\"note\":\"" + jsonEscape(downNote) +
          "\",\"downSec\":" + String(sysState == ST_RUNNING ? 0 : reasonDownSec()) +
          ",\"list\":\"" + jsonEscape(reasonList) + "\"},";
  json += "\"net\":{\"eth\":" + String(eth_connected ? 1 : 0) + ",\"ethIp\":\"" + (eth_connected ? ethIpC.toString() : String("")) +
          "\",\"wifi\":" + String(wifiOk ? 1 : 0) + ",\"inet\":\"" + String(eth_connected ? "LAN" : (wifiOk ? "WiFi" : "none")) + "\",\"nrst\":" + String((unsigned)netResets) + "},";
  json += "\"machine\":\"" + jsonEscape(cfg.name) + "\",\"machineId\":\"" + jsonEscape(cfg.id) + "\",\"site\":\"" + jsonEscape(cfg.site) + "\",";
  json += "\"apiUrl\":\"" + jsonEscape(cfg.apiOn ? cfg.apiUrl : String("(cloud push OFF)")) + "\",\"apiLabel\":\"" + jsonEscape(cfg.apiLabel) + "\",";
  { String eip = preferences.getString("ethIp", ""); if (eip.equalsIgnoreCase("dhcp")) eip = "";
    json += "\"ethCfg\":{\"ip\":\"" + eip + "\",\"gw\":\"" + preferences.getString("ethGw", ETH_GW_DEFAULT) + "\",\"mask\":\"" + preferences.getString("ethMask", ETH_MASK_DEFAULT) + "\"},"; }
  json += "\"apName\":\"" + jsonEscape(apStr) + "\",\"host\":\"" + hostStr + "\",";
  json += "\"apiFmt\":" + String(cfg.apiFmt) + ",\"api\":\"" + jsonEscape(String(apiStatus)) + "\",\"apiOk\":" + String(apiOkCount) + ",\"apiFail\":" + String(apiFailCount) + ",\"apiLast\":\"" + String(apiLastTime) + "\",\"apiQ\":" + String((unsigned long)apiQN) + ",\"apiQLost\":" + String((unsigned long)apiQLost) + ",\"apiQon\":" + String(cfg.apiQ ? 1 : 0) + ",";
  { unsigned long el = millis() - apiQFailAt, w = apiQWait;   // U3.1: haal ka number + agli koshish kitne s me
    json += "\"apiSt\":" + String((unsigned)apiState) + ",\"apiNext\":" + String(apiState == 2 && w > el ? (w - el + 999UL) / 1000UL : 0UL) + ","; }
  json += "\"onTime\":\"" + String(lastOnTime) + "\",\"offTime\":\"" + String(lastOffTime) + "\",";
  json += "\"temp\":" + String(readTemp(), 1) + ",";
  json += shiftJson();
  json += pressureJson();
  json += "\"lastSessCount\":" + String(lastSessionCount) + ",\"lastSessDur\":" + String(lastSessionDuration) + ",";
  syncPowerDay(timeStr);
  unsigned long cutSecNow = todayPowerCutSec + (!powerOk ? (millis() - powerCutStartMillis) / 1000 : 0);
  json += "\"powerOk\":" + String(powerOk ? "true" : "false") + ",\"powerSense\":" + String(cfg.powerDi >= 0 ? 1 : 0) + ",";
  json += "\"estop\":" + String(estopActive ? 1 : 0) + ",\"estopSense\":" + String(cfg.estopDi >= 0 ? 1 : 0) + ",";
  json += "\"powerCutStart\":\"" + String(powerCutStartTime) + "\",\"powerCuts\":" + String(todayPowerCuts) + ",\"powerCutSec\":" + String(cutSecNow) + ",";
  json += "\"logs\":[";
  int start = (logCount < MAX_LOGS) ? 0 : logHead;
  for (int i = logCount - 1; i >= 0; i--) {
    int idx = (start + i) % MAX_LOGS;
    if (i < logCount - 1) json += ",";
    json += "{\"t\":\"" + jsonEscape(String(logs[idx].timestamp)) + "\",\"e\":\"" + jsonEscape(String(logs[idx].event)) + "\"}";
  }
  json += "]}";
  return json;
}
void netAliveWeb() { if (eth_connected && server.client().localIP() == ethIpC) netAlive(); }   // U3.2: LAN se dashboard / Studio request aayi = LAN zinda
void handleData() { netAliveWeb(); addCorsHeaders(); server.send(200, "application/json", buildDataJson()); }

// ---- LIVE MONITOR: chhota + tez JSON, since=N ke baad ke saare DI events (koi pulse miss nahi) ----
String buildLiveJson(uint32_t since) {
  unsigned long now = millis();
  uint8_t raw = 0;
  for (int i = 0; i < NSEN; i++) if (digitalRead(DI_PINS[i]) == LOW) raw |= (1 << i);
  String j; j.reserve(2400);
  j = "{\"t\":" + String(now) + ",\"fw\":\"" FW_VERSION "\",\"v\":" + String(senMaskNow) + ",\"raw\":" + String(raw);
  j += ",\"inv\":" + String(cfg.senInv) + ",\"dirty\":" + String(cfgDirty ? 1 : 0) + ",\"en\":" + String(cfg.senEn) + ",\"estop\":" + String(cfg.estopDi + 1) + ",\"power\":" + String(cfg.powerDi + 1);
  j += ",\"out\":" + String(relayShadow) + ",\"outch\":" + String(cfg.outCh) + ",\"board\":" + String(cfg.board);
  j += ",\"id\":\"" + jsonEscape(cfg.id) + "\",\"name\":\"" + jsonEscape(cfg.name) + "\"";
  j += ",\"state\":\"" + String(stateName(sysState)) + "\",\"why\":\"" + jsonEscape(String(stUsing)) + "\",\"count\":" + String(productionCount) + ",\"today\":" + String(todayProd);
  j += ",\"stage\":" + String(ln[0].stage) + ",\"nstep\":" + String(ln[0].n) + ",\"stageMs\":" + String(ln[0].stage ? now - ln[0].stageMs : 0);
  j += ",\"done\":" + String(ln[0].done) + ",\"inc\":" + String(ln[0].inc) + ",\"rej\":" + String(ln[0].rej);
  // U2.0
  j += ",\"fn\":[";  for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += String(cfg.fn[i]); } j += "]";
  if (cfg.bOn) {
    j += ",\"b\":{\"name\":\"" + jsonEscape(cfg.bName) + "\",\"count\":" + String((unsigned long)countB) + ",\"today\":" + String(todayB) + ",\"stage\":" + String(ln[1].stage) + ",\"nstep\":" + String(ln[1].n);
    j += ",\"stageMs\":" + String(ln[1].stage ? now - ln[1].stageMs : 0) + ",\"done\":" + String(ln[1].done) + ",\"inc\":" + String(ln[1].inc) + ",\"rej\":" + String(ln[1].rej) + ",\"steps\":[";
    for (int s = 0; s < ln[1].n; s++) { if (s) j += ","; j += "\"" + jsonEscape(cfg.stB[s].name) + "\""; }
    j += "]}";
  }
  {
    Oee e = oeeCalc();
    j += ",\"x\":{\"target\":" + String(effTarget()) + ",\"shiftCnt\":" + String(shiftTotal()) + ",\"batch\":" + String(effBatch()) + ",\"batchCnt\":" + String(batchCnt) + ",\"batchNo\":" + String(batchNo) + ",\"batchFull\":" + String(batchFull ? 1 : 0);
    j += ",\"mrej\":" + String(mRejToday) + ",\"good\":" + String(e.good) + ",\"oee\":" + pct(e.o) + ",\"a\":" + pct(e.a) + ",\"p\":" + pct(e.p) + ",\"q\":" + pct(e.q);
    j += ",\"avg\":" + String(ln[0].cycN ? (float)ln[0].cycSum / ln[0].cycN : 0, 1) + ",\"last\":" + String(ln[0].lastCycleS);
    j += ",\"alm\":" + almJson() + ",\"call\":" + String(callActive ? 1 : 0) + ",\"blk\":\"" + jsonEscape(String(countBlocked ? countBlockBy : "")) + "\"";
    j += String("") + ",\"pn\":\"" + jsonEscape(String(partName())) + "\",\"hh\":" + String(hrCur) + ",\"hc\":" + String(hrCur >= 0 ? hrCnt[hrCur] : 0) + ",\"ht\":" + String(effHrTgt()) + ",\"md\":" + String(__builtin_popcount(mntDue));   // U2.3
    j += ",\"rules\":" + String(ruleActive) + ",\"ruleOut\":" + String(ruleOutMask) + plcJson(false) + "}";
  }
  if (cfg.mbMode) j += ",\"mb\":" + mbLiveJson();   // U2.5
  j += ",\"sev\":" + String(seqEvId) + ",\"sevMs\":" + String(seqEvMs) + ",\"sevt\":\"" + jsonEscape(String(seqLastEvent)) + "\"";
  j += ",\"steps\":[";  for (int s = 0; s < cfg.nStep; s++) { if (s) j += ","; j += "\"" + jsonEscape(cfg.st[s].name) + "\""; }
  j += "],\"n\":[";     for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += "\"" + jsonEscape(cfg.sn[i]) + "\""; }
  j += "],\"cnt\":[";   for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += String(senOnCnt[i]); }
  j += "],\"lc\":[";    for (int i = 0; i < NSEN; i++) { if (i) j += ","; j += String(senLastChg[i]); }
  uint32_t from = since;
  if (since > liveEvId) from = 0;                                            // board reboot hua -> sab bhejo
  bool lost = (liveEvId - from > LIVE_EVN);
  if (lost) from = liveEvId - LIVE_EVN;
  j += "],\"last\":" + String(liveEvId) + ",\"lost\":" + String(lost ? 1 : 0) + ",\"ev\":[";
  bool first = true;
  for (uint32_t id = from + 1; id <= liveEvId; id++) {
    const LiveEv &e = liveEv[id % LIVE_EVN];
    if (e.id != id) continue;
    if (!first) j += ",";
    first = false;
    j += "[" + String(e.id) + "," + String(e.i) + "," + String(e.on) + "," + String(e.ms) + "]";
  }
  j += "]}";
  return j;
}
void handleLive() {
  netAliveWeb();
  addCorsHeaders(); server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", buildLiveJson((uint32_t)strtoul(server.arg("since").c_str(), nullptr, 10)));
}

// GET /api/config -> JSON ;  POST /api/config  pw=...&key=value...
void handleConfig() {
  addCorsHeaders();
  if (server.method() == HTTP_POST) {
    if (!needPw()) return;
    int n = 0, nq = 0; bool reboot = false; String unknown, bad, lockd;   // U3.3: nq = approval ke liye, lockd = band
    bool tmp = server.arg("tmp") == "1";          // tmp=1: sirf abhi ke liye (flash me save nahi). Sirf pw bhejo = RAM wali setting save
    xSemaphoreTake(cfgMux, portMAX_DELAY);
    for (int i = 0; i < server.args(); i++) {
      String k = server.argName(i);
      if (k == "plain" || k == "tmp") continue;
      int lr = cldLocalRoute(k, server.arg(i));                         // U3.3: board portal se juda
      if (lr == 1) { nq++; continue; }
      if (lr >= 2) { if (lockd.length() < 200) { if (lockd.length()) lockd += ","; lockd += "\"" + jsonEscape(k) + "\""; } continue; }
      int r = cfgSet(k, server.arg(i));
      if (r == 0) { if (unknown.length() < 200) { if (unknown.length()) unknown += ","; unknown += "\"" + jsonEscape(k) + "\""; } }
      else if (r == 3) { if (bad.length() < 200) { if (bad.length()) bad += ","; bad += "\"" + jsonEscape(k) + "\""; } }
      else { n++; if (r == 2) reboot = true; }
    }
    if (nq) { cldReqId = esp_random() | 1UL; cldKick = true; }            // U3.3: naya request (pichhla + naya = ek)
    cfgAfterChange();
    if (tmp) { if (n) cfgDirty = true; }
    else { cfgSaveAll(); cfgDirty = false; }
    xSemaphoreGive(cfgMux);
    char m[64]; snprintf(m, sizeof(m), "Config %s (%d settings)%s", tmp ? "temporary" : "saved", n, reboot ? " - reboot" : ""); if (!tmp) addLog(m); Serial.println(m);
    if (nq) { char q[72]; snprintf(q, sizeof(q), "%d setting(s) sent to the portal for approval", nq); addLog(q); Serial.println(q); }   // U3.3
    server.send(200, "application/json", "{\"ok\":true,\"n\":" + String(n) + ",\"saved\":" + String(tmp ? "false" : "true") + ",\"dirty\":" + String(cfgDirty ? "true" : "false") + ",\"reboot\":" + String(reboot ? "true" : "false") + ",\"unknown\":[" + unknown + "],\"bad\":[" + bad + "]"
                + ",\"approval\":" + String(nq) + ",\"locked\":[" + lockd + "],\"linked\":" + String(cldLinked() ? 1 : 0) + "}");
    return;
  }
  server.send(200, "application/json", cfgJson());
}

void handleReason() {
  addCorsHeaders();
  String r = server.arg("r"), n = server.arg("note"); r.trim(); n.trim();
  if (r.length() == 0) { server.send(400, "text/plain", "reason required"); return; }
  if (r.length() > 40) r = r.substring(0, 40);
  if (n.length() > 60) n = n.substring(0, 60);
  if (sysState == ST_RUNNING) { server.send(200, "text/plain", "MACHINE RUNNING"); return; }
  setDownReason(r, n, "dashboard");
  server.send(200, "text/plain", "OK");
}
void handleReasons() {
  addCorsHeaders();
  if (server.method() == HTTP_POST) {
    if (!needPw()) return;
    if (server.hasArg("sec")) { reasonAfterSec = clampU(server.arg("sec"), 0, 7200); preferences.putUShort("rsnSec", reasonAfterSec); }
    if (server.hasArg("list")) { String l = server.arg("list"); l.trim(); l.replace(",", ";"); if (l.length() > 400) l = l.substring(0, 400); if (l.length()) { reasonList = l; preferences.putString("rsnList", reasonList); } }
    if (reasonAfterSec == 0 && reasonLock) setDownReason("Not required", "", "settings");
    char msg[64]; snprintf(msg, sizeof(msg), "Reason settings: after %u s", reasonAfterSec); addLog(msg);
  }
  server.send(200, "application/json", "{\"sec\":" + String(reasonAfterSec) + ",\"list\":\"" + jsonEscape(reasonList) + "\"}");
}
void handleEthCfg() {
  addCorsHeaders();
  if (!needPw()) return;
  String ip = server.arg("ip"), gw = server.arg("gw"), mk = server.arg("mask"); ip.trim(); gw.trim(); mk.trim();
  if (ip.length() == 0) { preferences.putString("ethIp", "dhcp"); preferences.remove("ethGw"); preferences.remove("ethMask"); addLog("Ethernet -> DHCP (reboot)"); server.send(200, "text/plain", "DHCP set - reboot"); return; }
  IPAddress t;
  if (!t.fromString(ip) || !t.fromString(gw)) { server.send(400, "text/plain", "Invalid IP / gateway"); return; }
  if (t.fromString(ip) && cfg.mbIp.length() && t.toString() == cfg.mbIp) { server.send(400, "text/plain", "Invalid: board IP = PLC IP! Use different IPs"); return; }   // U2.5
  if (mk.length() == 0 || !t.fromString(mk)) mk = "255.255.255.0";
  preferences.putString("ethIp", ip); preferences.putString("ethGw", gw); preferences.putString("ethMask", mk);
  char m[96]; snprintf(m, sizeof(m), "Ethernet static IP %s saved (reboot)", ip.c_str()); addLog(m);
  server.send(200, "text/plain", "Saved - reboot required");
}
void handleShifts() {
  addCorsHeaders();
  if (!needPw()) return;
  if (server.hasArg("reset")) { shiftReset(); shiftSave(); addLog("Shift counters reset (manual)"); server.send(200, "text/plain", "OK"); return; }
  if (shiftSetTimes(server.arg("s1"), server.arg("s2"), server.arg("s3"))) server.send(200, "text/plain", "OK");
  else server.send(400, "text/plain", "HH:MM format");
}
void handlePressure() {
  addCorsHeaders();
  if (!needPw()) return;
  float r = server.arg("range").toFloat(); if (r > 0 && r <= 10000) { pressRange = r; preferences.putFloat("prRange", r); }
  float sh = server.arg("shunt").toFloat(); if (sh >= 10 && sh <= 300) { pressShunt = sh; preferences.putFloat("prShunt", sh); }
  if (server.hasArg("mode")) { pressMode = server.arg("mode").toInt() ? 1 : 0; preferences.putUChar("prMode", pressMode); }
  pressMinBar = 1e9; pressMaxBar = -1e9;
  server.send(200, "text/plain", "OK");
}
void handleOut() {
  addCorsHeaders();
  if (!needPw()) return;
  int ch = server.arg("ch").toInt(); bool on = server.arg("on") == "1";
  if (ch < 1 || ch > 8) { server.send(400, "text/plain", "ch 1..8"); return; }
  if (ch == cfg.outCh) { server.send(403, "text/plain", "this output follows machine status"); return; }
  if (ruleOutMask & (1 << (ch - 1))) { server.send(403, "text/plain", "this output is driven by Rules"); return; }
  if (!plcRun) { server.send(403, "text/plain", "PLC in STOP mode - all DO OFF"); return; }
  if (on) manualOut |= (1 << (ch - 1)); else manualOut &= ~(1 << (ch - 1));
  outputsLoop();
  char msg[48]; snprintf(msg, sizeof(msg), "Output %d %s (api)", ch, on ? "ON" : "OFF"); addLog(msg);
  server.send(200, "text/plain", "OK");
}
// POST /api/act  do=reject | batch | call | callclr   (Studio Live / dashboard buttons)
bool doAct(const String &w, const char *who) {
  if (w == "reject")       manualReject(who);
  else if (w == "batch")   batchReset(who);
  else if (w.startsWith("part")) {      // U2.3: "part 3" / "part 0" (koi nahi) / "part next"
    String a = w.substring(4); a.trim();
    if (a == "" || a == "next") return partNext(who);
    if (!isDigit((unsigned char)a[0])) return false;
    return partSelect(a.toInt(), who);
  }
  else if (w == "call" || w == "callclr") {
    bool nv = (w == "call") ? !callActive : false;
    if (nv != callActive) { callActive = nv; char m[48]; snprintf(m, sizeof(m), "OPERATOR CALL %s (%s)", nv ? "ON" : "off", who); addLog(m); apiForcePush = true; }
  }
  else return false;
  return true;
}
void handleAct() {
  addCorsHeaders();
  String w = server.arg("do"); if (w == "part") w += " " + server.arg("n");
  if (doAct(w, "api")) server.send(200, "application/json", "{\"ok\":true}");
  else server.send(400, "application/json", "{\"ok\":false,\"err\":\"do = reject / batch / call / callclr / part (n = 0..10, the part name must be set)\"}");
}
// POST /api/mnt  pw=...&do=reset&i=0..3   (U2.3: maintenance ho gaya -> ginti 0)
void handleMnt() {
  addCorsHeaders();
  if (!needPw()) return;
  if (server.arg("do") != "reset" || !server.hasArg("i")) { server.send(400, "application/json", "{\"ok\":false,\"err\":\"do=reset&i=0..3\"}"); return; }
  if (mntReset(mntIdx(server.arg("i")), "api")) server.send(200, "application/json", "{\"ok\":true}");
  else server.send(400, "application/json", "{\"ok\":false,\"err\":\"no maintenance set at this number\"}");
}
// POST /api/plc  pw=...&cmd=run | stop | force do2 1 ...   (output chala sakta hai, isliye password)
void handlePlc() {
  addCorsHeaders();
  if (!needPw()) return;
  String e = plcCmd(server.arg("cmd"), "api");
  if (e.length()) server.send(400, "application/json", "{\"ok\":false,\"err\":\"" + jsonEscape(e) + "\"}");
  else server.send(200, "application/json", "{\"ok\":true}");
}
void handleRelay() { addCorsHeaders(); server.send(200, "text/plain", "AUTO"); }   // status URL / sensors se chalta hai
void handleSetOperator() {
  addCorsHeaders();
  if (!server.hasArg("op")) { server.send(400, "text/plain", "Missing op"); return; }
  operatorName = cleanTxt(server.arg("op"), 24); if (!operatorName.length()) operatorName = "Guest";
  preferences.putString("opName", operatorName);
  char msg[64]; snprintf(msg, sizeof(msg), "Operator changed to: %s", operatorName.c_str()); addLog(msg);
  server.send(200, "text/plain", "OK");
}
void handleSenClr() {           // Live Monitor: har sensor ki ON-ginti 0 (production count nahi chhoota)
  addCorsHeaders();
  for (int i = 0; i < NSEN; i++) senOnCnt[i] = 0;
  server.send(200, "text/plain", "OK");
}
void handleReset() {
  addCorsHeaders();
  if (!needPw()) return;
  resetAllCounts("api");
  server.send(200, "text/plain", "OK");
}
void handleWiFiScan() {
  addCorsHeaders();
  int n = WiFi.scanNetworks(false, false);
  String json = "{\"networks\":[";
  for (int i = 0; i < n; ++i) { if (i) json += ","; json += "\"" + jsonEscape(WiFi.SSID(i)) + "\""; }
  json += "]}"; WiFi.scanDelete();
  server.send(200, "application/json", json);
}
void handleWiFiConfig() {
  addCorsHeaders();
  if (!needPw()) return;
  if (!server.hasArg("ssid")) { server.send(400, "text/plain", "Missing parameters"); return; }
  wifiSsid = server.arg("ssid"); wifiPass = server.arg("pass");
  preferences.putString("wifi_ssid", wifiSsid); preferences.putString("wifi_pass", wifiPass);
  server.send(200, "text/plain", "OK");
  WiFi.disconnect(false, true); delay(200);
  if (wifiSsid.length() > 0 && cfg.wifiEn) { WiFi.begin(wifiSsid.c_str(), wifiPass.c_str()); lastWifiRetry = millis(); addLog("WiFi Settings Saved"); }
  else { wifiWasConnected = false; addLog("WiFi Credentials Cleared"); }
}
void handleSetTime() {
  addCorsHeaders();
  if (!server.hasArg("t")) { server.send(400, "text/plain", "Missing t"); return; }
  if (time(nullptr) > 1700000000 && !needPw()) return;   // ghadi chal rahi -> password; ghadi nahi (Wait...) -> bina password
  time_t epoch = (time_t)strtoul(server.arg("t").c_str(), nullptr, 10);
  if (epoch < 1700000000) { server.send(400, "text/plain", "Bad time"); return; }
  struct timeval tv; tv.tv_sec = epoch; tv.tv_usec = 0; settimeofday(&tv, nullptr);
  struct tm *ti = localtime(&epoch);
  writeRTC(ti->tm_year % 100, ti->tm_mon + 1, ti->tm_mday, ti->tm_hour, ti->tm_min, ti->tm_sec);
  char ts[24]; getCurrentTime(ts);
  addLog("Time synced from phone/PC");
  server.send(200, "text/plain", ts);
}
void handleReboot() { addCorsHeaders(); if (!needPw()) return; server.send(200, "text/plain", "Rebooting..."); countSave(true); delay(500); ESP.restart(); }
// POST /api/apiq  pw=...&do=clr   (jama cloud records hatao)
void handleApiQ() {
  addCorsHeaders();
  if (server.arg("do") == "clr") { if (!needPw()) return; apiQClrReq = true; addLog("Queued cloud records deleted"); }
  server.send(200, "application/json", "{\"ok\":true,\"n\":" + String((unsigned long)apiQN) + ",\"lost\":" + String((unsigned long)apiQLost) + ",\"kb\":" + String((unsigned long)((apiQSize - apiQPos) / 1024)) + "}");
}
void handleOptions() { addCorsHeaders(); server.send(204); }

void handleFolders() {
  addCorsHeaders();
  String names[64]; int n = 0;
  File dir = LittleFS.open("/");
  if (dir && dir.isDirectory()) {
    File file = dir.openNextFile();
    while (file && n < 64) {
      String fn = String(file.name()); if (fn.startsWith("/")) fn = fn.substring(1);
      String day = "";
      if (fn.startsWith("data_") && fn.endsWith(".csv")) day = fn;
      else if (fn.startsWith("power_") && fn.endsWith(".csv")) day = "data_" + fn.substring(6);
      else if (fn.startsWith("idle_") && fn.endsWith(".csv"))  day = "data_" + fn.substring(5);
      else if (fn.startsWith("hour_") && fn.endsWith(".csv"))  day = "data_" + fn.substring(5);
      if (day.length()) { bool dup = false; for (int i = 0; i < n; i++) if (names[i] == day) { dup = true; break; } if (!dup) names[n++] = day; }
      file = dir.openNextFile();
    }
  }
  String json = "{\"folders\":[";
  for (int i = 0; i < n; i++) { if (i) json += ","; json += "\"" + names[i] + "\""; }
  json += "]}";
  server.send(200, "application/json", json);
}
void handleHistory() {
  addCorsHeaders();
  String fn = server.hasArg("file") ? "/" + server.arg("file") : "";
  String json = "{\"sessions\":[";
  if (fn.startsWith("/data_") && LittleFS.exists(fn)) {
    File f = LittleFS.open(fn, "r");
    if (f) {
      f.readStringUntil('\n'); bool first = true;
      while (f.available()) {
        String line = f.readStringUntil('\n'); line.trim(); if (line.length() < 5) continue;
        int c1 = line.indexOf(','), c2 = line.indexOf(',', c1 + 1), c3 = line.indexOf(',', c2 + 1), c4 = line.indexOf(',', c3 + 1);
        if (c1 < 0 || c2 < 0 || c3 < 0 || c4 < 0) continue;
        if (!first) json += ",";
        json += "{\"d\":\"" + line.substring(0, c1) + "\",\"s\":\"" + line.substring(c1 + 1, c2) + "\",\"e\":\"" + line.substring(c2 + 1, c3) + "\",\"c\":" + line.substring(c3 + 1, c4) + ",\"dur\":" + line.substring(c4 + 1) + "}";
        first = false;
      }
      f.close();
    }
  }
  json += "]}";
  server.send(200, "application/json", json);
}
void handleIdleLog() {
  addCorsHeaders();
  String fn = server.hasArg("file") ? "/" + server.arg("file") : "";
  String json = "{\"idles\":[";
  if (fn.startsWith("/idle_") && LittleFS.exists(fn)) {
    File f = LittleFS.open(fn, "r");
    if (f) {
      f.readStringUntil('\n'); bool first = true;
      while (f.available()) {
        String line = f.readStringUntil('\n'); line.trim(); if (line.length() < 5) continue;
        int c1 = line.indexOf(','), c2 = line.indexOf(',', c1 + 1), c3 = line.indexOf(',', c2 + 1), c4 = line.indexOf(',', c3 + 1);
        if (c1 < 0 || c2 < 0 || c3 < 0) continue;
        String dur = (c4 < 0) ? line.substring(c3 + 1) : line.substring(c3 + 1, c4);
        String rsn = (c4 < 0) ? "" : line.substring(c4 + 1);
        if (!first) json += ",";
        json += "{\"d\":\"" + line.substring(0, c1) + "\",\"s\":\"" + line.substring(c1 + 1, c2) + "\",\"e\":\"" + line.substring(c2 + 1, c3) + "\",\"dur\":" + dur + ",\"r\":\"" + jsonEscape(rsn) + "\"}";
        first = false;
      }
      f.close();
    }
  }
  json += "]}";
  server.send(200, "application/json", json);
}
void handlePowerLog() {
  addCorsHeaders();
  String fn = server.hasArg("file") ? "/" + server.arg("file") : "";
  String json = "{\"cuts\":[";
  if (fn.startsWith("/power_") && LittleFS.exists(fn)) {
    File f = LittleFS.open(fn, "r");
    if (f) {
      f.readStringUntil('\n'); bool first = true;
      while (f.available()) {
        String line = f.readStringUntil('\n'); line.trim(); if (line.length() < 5) continue;
        int c1 = line.indexOf(','), c2 = line.indexOf(',', c1 + 1), c3 = line.indexOf(',', c2 + 1);
        if (c1 < 0 || c2 < 0 || c3 < 0) continue;
        if (!first) json += ",";
        json += "{\"d\":\"" + line.substring(0, c1) + "\",\"s\":\"" + line.substring(c1 + 1, c2) + "\",\"e\":\"" + line.substring(c2 + 1, c3) + "\",\"dur\":" + line.substring(c3 + 1) + "}";
        first = false;
      }
      f.close();
    }
  }
  json += "]}";
  server.send(200, "application/json", json);
}
void handleDownload() {
  addCorsHeaders();
  String fn = server.hasArg("file") ? "/" + server.arg("file") : "";
  if (fn.length() > 1 && fn.indexOf("..") < 0 && LittleFS.exists(fn)) {
    File f = LittleFS.open(fn, "r");
    server.sendHeader("Content-Disposition", "attachment; filename=" + server.arg("file"));
    server.streamFile(f, "text/csv"); f.close();
  } else server.send(404, "text/plain", "File not found");
}
void handleClearData() {
  addCorsHeaders();
  if (!needPw()) return;
  String a = server.arg("file");
  if (a.startsWith("data_") && a.endsWith(".csv")) {
    String day = a.substring(5); int n = 0;
    const char *pre[4] = {"/data_", "/idle_", "/power_", "/hour_"};
    for (int i = 0; i < 4; i++) { String fn = String(pre[i]) + day; if (LittleFS.exists(fn)) { LittleFS.remove(fn); n++; } }
    addLog("Day records deleted");
    server.send(200, "text/plain", n ? "OK" : "Nothing");
  } else server.send(400, "text/plain", "Bad file");
}
void handleRoot() {
  server.sendHeader("Cache-Control", "no-store");
  server.sendHeader("Content-Encoding", "gzip");
  server.send_P(200, "text/html", (const char *)dashboard_gz, dashboard_gz_len);
}
void handleNotFound() {
  if (server.method() == HTTP_OPTIONS) { handleOptions(); return; }
  if (server.uri().startsWith("/api/")) { addCorsHeaders(); server.send(404, "text/plain", "unknown api"); return; }
  handleRoot();
}

// ==================== USB SERIAL BRIDGE ====================
// Studio USB par: JSON -> @@DATA {..} | CFGGET -> @@CFG {..} | CFGSET k=v -> @@OK | CFGSAVE -> @@OK saved
void serialSendLine(const char *prefix, const String &body) {
#if ARDUINO_USB_CDC_ON_BOOT && ARDUINO_USB_MODE
  Serial.setTxTimeoutMs(300);
#endif
  Serial.print(prefix);
  const char *p = body.c_str(); size_t n = body.length();
  for (size_t i = 0; i < n; i += 128) { size_t k = (n - i < 128) ? (n - i) : 128; Serial.write((const uint8_t *)p + i, k); Serial.flush(); }
  Serial.println(); Serial.flush();
#if ARDUINO_USB_CDC_ON_BOOT && ARDUINO_USB_MODE
  Serial.setTxTimeoutMs(0);
#endif
}
void serialBridge() {
  static String line;
  static bool usbReboot = false;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c != '\n') { if (line.length() < 700) line += c; continue; }
    String cmd = line; line = ""; cmd.trim();
    if (cmd.length() == 0) continue;
    String up = cmd; up.toUpperCase();
    // U2.9: USB password — AUTH <board password | 6-digit portal code>, LOCK, AUTH? ; badlav wale command bina AUTH ke mana
    if (up.startsWith("AUTH ")) {
      String p = cmd.substring(5); p.trim();
      int r = pwCheck(p);
      if (r == 1) { usbAuthOpen("password"); Serial.println(F("@@OK auth")); }
      else if (r < 0) Serial.println(F("@@ERR auth locked - 5 wrong tries, wait 1 min"));
      else if (usbCodeOk(p)) { pwBad = 0; pwLockUntil = 0; usbCodeUsed = p; usbAuthOpen("portal code"); Serial.println(F("@@OK auth code")); }
      else Serial.println(F("@@ERR auth wrong password"));
      continue;
    }
    if (up == "AUTH?") { Serial.printf("@@AUTH %lu\n", usbAuthOk() ? (unsigned long)((usbAuthUntil - millis()) / 1000UL) : 0UL); continue; }
    if (up == "LOCK")  { usbAuthUntil = 0; Serial.println(F("@@OK lock")); continue; }
    if (usbNeedsAuth(up)) {
      if (!usbAuthOk()) { Serial.println(F("@@ERR auth password needed - send AUTH <board password>")); continue; }
      usbAuthUntil = (millis() + USB_AUTH_MS) | 1UL;     // har badlav par 10 min aage
    }
    if (up == "JSON")            serialSendLine("@@DATA ", buildDataJson());
    else if (up == "LIVE" || up.startsWith("LIVE ")) serialSendLine("@@LIVE ", buildLiveJson(up.length() > 5 ? (uint32_t)strtoul(cmd.substring(5).c_str(), nullptr, 10) : 0));
    else if (up == "CFGGET")     serialSendLine("@@CFG ", cfgJson());
    else if (up.startsWith("CFGSET ")) {
      String kv = cmd.substring(7); int eq = kv.indexOf('=');
      if (eq <= 0) { Serial.println(F("@@ERR CFGSET key=value")); continue; }
      xSemaphoreTake(cfgMux, portMAX_DELAY);
      int lr = cldLocalRoute(kv.substring(0, eq), kv.substring(eq + 1));   // U3.3: board portal se juda
      if (lr == 1) { cldReqId = esp_random() | 1UL; cldKick = true; }
      int r = lr ? -1 : cfgSet(kv.substring(0, eq), kv.substring(eq + 1));
      xSemaphoreGive(cfgMux);
      if (lr == 1) { Serial.println("@@OK " + kv.substring(0, eq) + " (sent to the portal for approval)"); continue; }
      if (lr >= 2) { Serial.println("@@ERR locked " + kv.substring(0, eq) + " - board is linked to the portal"); continue; }
      if (r == 0) Serial.println("@@ERR unknown key " + kv.substring(0, eq));
      else if (r == 3) Serial.println("@@ERR bad value " + kv.substring(0, eq));
      else { cfgDirty = true; if (r == 2) usbReboot = true; Serial.println("@@OK " + kv.substring(0, eq)); }
    }
    else if (up == "CFGSAVE") {
      xSemaphoreTake(cfgMux, portMAX_DELAY); cfgAfterChange(); cfgSaveAll(); xSemaphoreGive(cfgMux);
      addLog("Config saved (USB)");
      Serial.println(usbReboot ? F("@@OK saved reboot") : F("@@OK saved"));
      cfgDirty = false; usbReboot = false;
    }
    else if (up == "REASONS")    serialSendLine("@@REASONS ", "{\"sec\":" + String(reasonAfterSec) + ",\"list\":\"" + jsonEscape(reasonList) + "\"}");
    else if (up.startsWith("REASON ")) { setDownReason(cmd.substring(7), "", "usb"); Serial.println(F("@@OK reason")); }
    else if (up.startsWith("OP "))     { operatorName = cleanTxt(cmd.substring(3), 24); preferences.putString("opName", operatorName); Serial.println(F("@@OK op")); }
    else if (up.startsWith("SHIFTS ")) { String a = cmd.substring(7); a.trim(); int p1 = a.indexOf(' '), p2 = a.lastIndexOf(' ');
      if (p1 > 0 && p2 > p1 && shiftSetTimes(a.substring(0, p1), a.substring(p1 + 1, p2), a.substring(p2 + 1))) Serial.println(F("@@OK shifts")); else Serial.println(F("@@ERR SHIFTS 06:00 14:00 22:00")); }
    else if (up == "SHIFTRESET") { shiftReset(); shiftSave(); Serial.println(F("@@OK shiftreset")); }
    else if (up.startsWith("ETHCFG")) {
      String a = cmd.substring(6); a.trim();
      if (a.length() == 0 || a.equalsIgnoreCase("DHCP")) { preferences.putString("ethIp", "dhcp"); preferences.remove("ethGw"); preferences.remove("ethMask"); Serial.println(F("@@OK ethcfg dhcp - REBOOT required")); }
      else {
        int s1 = a.indexOf(' '); String ip = s1 < 0 ? a : a.substring(0, s1); String rest = s1 < 0 ? "" : a.substring(s1 + 1); rest.trim();
        int s2 = rest.indexOf(' '); String gw = s2 < 0 ? rest : rest.substring(0, s2); String mk = s2 < 0 ? "" : rest.substring(s2 + 1); mk.trim();
        IPAddress t;
        if (!t.fromString(ip) || !t.fromString(gw)) Serial.println(F("@@ERR ethcfg: ETHCFG <ip> <gateway> [mask]"));
        else if (t.fromString(ip) && cfg.mbIp.length() && t.toString() == cfg.mbIp) Serial.println(F("@@ERR ethcfg: board IP = PLC IP - use different IPs"));   // U2.5
        else { if (mk.length() == 0 || !t.fromString(mk)) mk = "255.255.255.0"; preferences.putString("ethIp", ip); preferences.putString("ethGw", gw); preferences.putString("ethMask", mk); Serial.println("@@OK ethcfg " + ip + " - REBOOT required"); }
      }
    }
    else if (up == "SENCLR") { for (int i = 0; i < NSEN; i++) senOnCnt[i] = 0; Serial.println(F("@@OK senclr")); }
    else if (up == "RESET")  { resetAllCounts("USB"); Serial.println(F("@@OK reset")); }
    else if (up.startsWith("ACT ")) { String w = cmd.substring(4); w.trim(); w.toLowerCase(); if (doAct(w, "USB")) Serial.println("@@OK act " + w); else Serial.println(F("@@ERR act")); }
    else if (up.startsWith("PLC ")) { String e = plcCmd(cmd.substring(4), "USB"); if (e.length()) Serial.println("@@ERR plc " + e); else Serial.println(F("@@OK plc")); }
    else if (up == "REBOOT") { Serial.println(F("@@OK reboot")); countSave(true); delay(200); ESP.restart(); }
    else if (up == "APIQ")     { Serial.printf("@@APIQ %lu %lu %lu\n", (unsigned long)apiQN, (unsigned long)apiQLost, (unsigned long)(apiQSize - apiQPos)); }
    else if (up == "APIP") { xSemaphoreTake(cfgMux, portMAX_DELAY); String b = buildApiPayload(); xSemaphoreGive(cfgMux); Serial.print(F("@@APIP ")); Serial.println(b); }   // U2.3: cloud ko kya jayega (bhejta nahi)
    else if (up == "NVS") { nvs_stats_t st; if (nvs_get_stats(NULL, &st) == ESP_OK) Serial.printf("@@NVS used %u free %u total %u ns %u\n", (unsigned)st.used_entries, (unsigned)st.free_entries, (unsigned)st.total_entries, (unsigned)st.namespace_count); else Serial.println(F("@@ERR nvs")); }   // U2.3: settings memory kitni bhari
    else if (up.startsWith("MNT RESET ")) { if (mntReset(mntIdx(cmd.substring(10)), "USB")) Serial.println(F("@@OK mnt reset")); else Serial.println(F("@@ERR mnt")); }
    else if (up == "APIQ CLR") { apiQClrReq = true; Serial.println(F("@@OK apiq clr")); }
    else if (up == "ALERT")      serialSendLine("@@ALERT ", alertJson());   // U2.4
    else if (up == "ALERT TEST") { String e = alertTest("USB"); if (e.length()) Serial.println("@@ERR alert " + e); else Serial.println(F("@@OK alert test")); }
    else if (up == "ALERT CLR")  { alClrReq = true; Serial.println(F("@@OK alert clr")); }
    else if (up == "MB")         serialSendLine("@@MB ", mbJson());   // U2.5: PLC link
    else if (up == "MB POLL")    { mbKick = true; Serial.println(F("@@OK mb poll")); }
    else if (up == "CLOUD")      serialSendLine("@@CLOUD ", cldJson());   // U2.6: cloud portal
    else if (up == "CLOUD HELLO") { cldKick = true; Serial.println(F("@@OK cloud hello")); }
    else if (up.startsWith("IPCHECK ")) { String a = cmd.substring(8); a.trim(); int s = a.indexOf(' '); uint16_t pt = s > 0 ? (uint16_t)a.substring(s + 1).toInt() : 0;
      int r = ipcAsk(s > 0 ? a.substring(0, s) : a, pt, 1);   // jawab ~2 s me ipcLoop() chhapega
      if (r < 0) Serial.println(F("@@IPCHECK {\"ok\":false,\"err\":\"invalid IP\"}"));
      else if (r == 1) serialSendLine("@@IPCHECK ", String(ipcRes));
      else if (r == 0) Serial.println(F("@@IPCHECK {\"ok\":false,\"busy\":1,\"err\":\"previous check still running - retry in 2 s\"}")); }
    else if (up == "PING")   { Serial.println(F("@@PONG")); }
    else if (up == "NET")    serialSendLine("@@NET ", netJson());                         // U3.2: LAN watchdog haal
    else if (up == "NET RESET") { netResetReq = true; Serial.println(F("@@OK net reset - Ethernet chip restarts within 1 s")); }
    else if (up == "NET SIM")   { netSim = true; Serial.println(F("@@OK net sim - LAN treated as silent: Ethernet restart ~60 s, again ~2 min, then board restart when the machine is not running (REBOOT = off)")); }
    else if (up == "EFUSE")  { Serial.printf("@@EFUSE %d\n", usbLockState()); }          // U2.9: USB lock haal (padhna khula)
    else if (up.startsWith("EFUSE LOCK ")) {                                              // U2.9: HAMESHA KE LIYE (upar AUTH gate)
      String m = cmd.substring(11); m.trim(); m.toUpperCase();
      String mac = macStr(); mac.replace(":", ""); mac = mac.substring(mac.length() - 6);
      if (cfg.bpw == OTA_PASSWORD) Serial.println(F("@@ERR efuse set your own board password first (Machine Setup card 5)"));
      else if (m != mac) Serial.println(F("@@ERR efuse confirm code does not match this board (last 6 of MAC)"));
      else {
        countSave(true);
        String e = usbLockBurn();
        if (e.length()) { String l = "USB lock (eFuse) FAILED: " + e; addLog(l.c_str()); Serial.println("@@ERR efuse " + e); }
        else { addLog("USB flashing LOCKED forever (eFuse)"); Serial.println(F("@@OK efuse locked")); }
      }
    }
    else Serial.println("@@ERR unknown: " + cmd);
  }
}

// ==================== SETUP ====================
void setup() {
#if ARDUINO_USB_CDC_ON_BOOT && ARDUINO_USB_MODE
  Serial.setTxBufferSize(8192);
#endif
  Serial.begin(115200);
#if ARDUINO_USB_CDC_ON_BOOT && ARDUINO_USB_MODE
  Serial.setTxTimeoutMs(0);
  #if USB_NO_REBOOT_ON_MONITOR
    #if defined(RTC_CNTL_USB_CONF_REG) && defined(RTC_CNTL_USB_RESET_DISABLE)
      REG_SET_BIT(RTC_CNTL_USB_CONF_REG, RTC_CNTL_USB_RESET_DISABLE);
    #endif
    #ifdef USB_SERIAL_JTAG_USB_UART_CHIP_RST_DIS
      REG_SET_BIT(USB_SERIAL_JTAG_CHIP_RST_REG, USB_SERIAL_JTAG_USB_UART_CHIP_RST_DIS);
    #endif
  #endif
#endif
  unsigned long bootWait = millis();
  while (!Serial && millis() - bootWait < 2500) delay(10);
  delay(300);
  Serial.println(F("\n=== RECTROFIT UNIVERSAL " FW_VERSION " (ESP32-S3) ==="));

  cfgMux = xSemaphoreCreateMutex();
  alMux = xSemaphoreCreateMutex();
  preferences.begin("counter", false);
  pcfg.begin("ucfg", false);
  cfgLoad();
  cfgCompile();
  cfgLastInv = cfg.senInv;
  Serial.printf("Machine: %s (%s)  site %s  board %s\n", cfg.name.c_str(), cfg.id.c_str(), cfg.site.c_str(), cfg.board ? "8DI-8DO" : "8DI-8RO");

  for (int i = 0; i < NSEN; i++) pinMode(DI_PINS[i], INPUT_PULLUP);
  pinMode(BOOT_BTN_PIN, INPUT_PULLUP);
  pinMode(BUZZER_PIN, OUTPUT); digitalWrite(BUZZER_PIN, LOW);
  setLed(0, 0, 30);

  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(100000);
  if (!relayInit()) Serial.println(F("WARNING: TCA9554 output expander not found at 0x20!"));
  if (adsInit()) Serial.println(F("ADS1115 found -> pressure ON"));
  uint8_t ty, tm2, td, th, tmin, ts2;
  Serial.println(readRTC(ty, tm2, td, th, tmin, ts2) ? F("RTC OK") : F("WARNING: RTC not set (will be set from NTP)"));

  operatorName = preferences.getString("opName", "Guest");
  wifiSsid = preferences.getString("wifi_ssid", "");
  wifiPass = preferences.getString("wifi_pass", "");
  reasonAfterSec = preferences.getUShort("rsnSec", 0);
  reasonList = preferences.getString("rsnList", REASON_DEFAULT_LIST);
  if (reasonList.length() < 2) reasonList = REASON_DEFAULT_LIST;
  pressRange = preferences.getFloat("prRange", pressRange);
  pressShunt = preferences.getFloat("prShunt", pressShunt);
  pressMode = preferences.getUChar("prMode", pressMode);
  productionCount = preferences.getULong("pcount", 0); lastSavedCount = productionCount;
  countB = preferences.getULong("pcountb", 0); lastSavedB = countB;
  batchCnt = preferences.getULong("bcnt", 0); batchNo = preferences.getULong("bno", 0); lastSavedBatch = batchCnt + batchNo * 100000UL;
  partSel = preferences.getUChar("partSel", 0);                          // U2.3
  if (partSel > NPART || (partSel && !cfg.part[partSel - 1].name.length())) partSel = 0;
  partCnt = preferences.getULong("ptCnt", 0); lastSavedPartCnt = partCnt;
  if (preferences.getBytesLength("mntu") == sizeof(mntUsed)) preferences.getBytes("mntu", mntUsed, sizeof(mntUsed));
  memcpy(mntSaved, mntUsed, sizeof(mntSaved));
  plcRun = pcfg.getBool("plcrun", true);
  cldLk = preferences.getBool("cldlk", false); cldWEnd = preferences.getUInt("cldwe", 0); cldWarned = preferences.getUChar("cldwn", 0);   // U2.6
  cldLockNow = cldLockWant(); cldBlocked = false;
  if (preferences.getBytesLength("cval") == sizeof(cVal)) preferences.getBytes("cval", cVal, sizeof(cVal));
  memcpy(cSaved, cVal, sizeof(cSaved));
  shiftLoad();
  downSinceMillis = millis();

  // WiFi: apna AP + hotspot / plant WiFi
  if (!cfg.wifiEn) { WiFi.persistent(false); WiFi.mode(WIFI_OFF); Serial.println(F("WiFi OFF (LAN only)")); }
  else {
    WiFi.persistent(false); WiFi.mode(WIFI_AP_STA); WiFi.setSleep(false); WiFi.setAutoReconnect(true);
    WiFi.setHostname(hostStr.c_str());
    WiFi.softAP(apStr.c_str(), AP_PASS);
    Serial.printf("AP \"%s\" IP: %s\n", apStr.c_str(), WiFi.softAPIP().toString().c_str());
    if (wifiSsid.length()) { WiFi.begin(wifiSsid.c_str(), wifiPass.c_str()); lastWifiRetry = millis(); }
  }

  bool fsOk = LittleFS.begin(true, "/littlefs", 10, "spiffs");
  if (!fsOk) fsOk = LittleFS.begin(true, "/littlefs", 10, "ffat");
  if (!fsOk) Serial.println(F("WARNING: LittleFS mount failed!"));

  WiFi.onEvent([](arduino_event_id_t event) {
    switch (event) {
      case ARDUINO_EVENT_ETH_START: ETH.setHostname(hostStr.c_str()); break;
      case ARDUINO_EVENT_ETH_GOT_IP:                 // U3.2: IP / gateway / mask yahin ek baar (baaki code cache padhta hai, ETH object nahi)
        ethIpC = ETH.localIP(); ethGwC = ETH.gatewayIP(); ethMaskC = ETH.subnetMask();
        Serial.print(F("ETH IP: ")); Serial.println(ethIpC); eth_connected = true; applyRoutePreference(); break;
      case ARDUINO_EVENT_ETH_DISCONNECTED: Serial.println(F("ETH Down")); eth_connected = false; applyRoutePreference(); break;
      case ARDUINO_EVENT_ETH_STOP: Serial.println(F("ETH Down")); eth_connected = false; ethIpC = IPAddress(); applyRoutePreference(); break;
      case ARDUINO_EVENT_WIFI_STA_GOT_IP: applyRoutePreference(); break;
      default: break;
    }
  });
  SPI.begin(ETH_SCLK_PIN, ETH_MISO_PIN, ETH_MOSI_PIN, -1);
  ethStart(true);                                    // U3.2: begin + static IP ek function me (LAN watchdog bhi yahi chalata hai)
  ethMacC = ETH.macAddress();
  for (int i = 0; i < 16 && !eth_connected; i++) delay(500);

  configTime(19800, 0, "pool.ntp.org", "time.nist.gov");   // IST
  time_t now = time(nullptr);
  for (int i = 0; i < 12 && now < 8 * 3600 * 2; i++) { delay(500); now = time(nullptr); }
  if (now >= 8 * 3600 * 2) { struct tm *ti = localtime(&now); writeRTC(ti->tm_year % 100, ti->tm_mon + 1, ti->tm_mday, ti->tm_hour, ti->tm_min, ti->tm_sec); Serial.println(F("NTP -> RTC")); }
  else {                                   // U2.6: internet nahi -> RTC ki ghadi (shift + warranty ki tareekh offline bhi chale; NTP baad me theek kar dega)
    uint8_t y, m, d, h, mi, s;
    if (readRTC(y, m, d, h, mi, s) && y >= 24 && y < 80 && m >= 1 && m <= 12 && d >= 1 && d <= 31 && h < 24 && mi < 60 && s < 60) {
      struct tm t = {}; t.tm_year = 100 + y; t.tm_mon = m - 1; t.tm_mday = d; t.tm_hour = h; t.tm_min = mi; t.tm_sec = s; t.tm_isdst = 0;
      time_t e = mktime(&t);
      if (e > 1700000000) { struct timeval tv = {e, 0}; settimeofday(&tv, nullptr); Serial.println(F("No NTP -> clock from RTC")); }
    }
  }

  readSensors(true);
  for (int L = 0; L < NLINE; L++) ln[L].prevM0 = true;
  fnLoop(true);
  checkPower(); updateEstop();

  server.on("/",              HTTP_GET,  handleRoot);
  server.on("/api/data",      HTTP_GET,  handleData);
  server.on("/api/live",      HTTP_GET,  handleLive);
  server.on("/api/config",    HTTP_GET,  handleConfig);
  server.on("/api/config",    HTTP_POST, handleConfig);
  server.on("/api/folders",   HTTP_GET,  handleFolders);
  server.on("/api/history",   HTTP_GET,  handleHistory);
  server.on("/api/powerlog",  HTTP_GET,  handlePowerLog);
  server.on("/api/idlelog",   HTTP_GET,  handleIdleLog);
  server.on("/api/download",  HTTP_GET,  handleDownload);
  server.on("/api/wifiscan",  HTTP_GET,  handleWiFiScan);
  server.on("/api/relay",     HTTP_POST, handleRelay);
  server.on("/api/setoperator", HTTP_POST, handleSetOperator);
  server.on("/api/reset",     HTTP_POST, handleReset);
  server.on("/api/senclr",    HTTP_POST, handleSenClr);
  server.on("/api/act",       HTTP_POST, handleAct);
  server.on("/api/plc",       HTTP_POST, handlePlc);
  server.on("/api/apiq",      HTTP_POST, handleApiQ);
  server.on("/api/mnt",       HTTP_POST, handleMnt);
  server.on("/api/alert",     HTTP_POST, handleAlert);
  server.on("/api/mb",        HTTP_GET,  handleMb);          // U2.5: PLC link haal (?cmd=poll = abhi padho)
  server.on("/api/ipcheck",   HTTP_GET,  handleIpCheck);     // U2.5: ?ip=..&port=502 -> IP kiske paas hai
  server.on("/api/cloud",     HTTP_GET,  handleCloud);       // U2.6: cloud portal haal (?cmd=hello = abhi bhejo)
  server.on("/api/reboot",    HTTP_POST, handleReboot);
  server.on("/api/settime",   HTTP_POST, handleSetTime);
  server.on("/api/out",       HTTP_POST, handleOut);
  server.on("/api/reason",    HTTP_POST, handleReason);
  server.on("/api/reasons",   HTTP_GET,  handleReasons);
  server.on("/api/reasons",   HTTP_POST, handleReasons);
  server.on("/api/shifts",    HTTP_POST, handleShifts);
  server.on("/api/pressure",  HTTP_POST, handlePressure);
  server.on("/api/ethcfg",    HTTP_POST, handleEthCfg);
  server.on("/api/cleardata", HTTP_POST, handleClearData);
  server.on("/api/wifi",      HTTP_POST, handleWiFiConfig);
  server.onNotFound(handleNotFound);
  setupOTA();
  server.begin();
  startMDNS();
  discLoop();                          // U2.4: board dhoondho (UDP 48321)

  xTaskCreatePinnedToCore(apiTask, "apiTask", 16384, nullptr, 1, nullptr, 0);
  xTaskCreatePinnedToCore(alertTask, "alertTask", 16384, nullptr, 1, nullptr, 0);   // U2.4: phone alert
  xTaskCreatePinnedToCore(mbTask, "mbTask", 8192, nullptr, 1, nullptr, 0);          // U2.5: PLC link (Modbus)
  otaBootJob = preferences.getUInt("otajob", 0);                                   // U2.7: cloud OTA ke baad pehli boot -> portal ko batao
  if (otaBootJob) Serial.printf("[OTA] first boot after cloud OTA job %lu (%s)\n", (unsigned long)otaBootJob, FW_VERSION);
  Serial.printf("[FW] %s link %s\n", FW_TAG, RF_LINK_TAG);                    // U3.3: RF_LINK_TAG bhi use = .bin me rehta hai
  Serial.printf("[FW] %s key %s\n", FW_TAG, FW_PUBKEY_ID);                         // FW_TAG yahan use = linker .bin se nahi hatata (portal isi se version pehchanta hai)
  xTaskCreatePinnedToCore(cldTask, "cldTask", 16384, nullptr, 1, nullptr, 0);       // U2.6: cloud portal
  xTaskCreatePinnedToCore(netTask, "netTask", 6144, nullptr, 1, nullptr, 0);        // U3.2: LAN watchdog (W5500 atka = khud dobara chalu)

  addLog("System Booted (" FW_VERSION ")");
  getCurrentTime(lastOffTime); getCurrentTime(idleSince);
  loadTodayTotals();
  phaseStartMillis = millis();
  sysState = (estopActive || !powerOk) ? ST_STOPPED : ST_IDLE;
  stCand = sysState; stCandSince = millis();
  updateStatusLed();
  outputsLoop();
  beep(2000, 60);
  Serial.printf("Ready. LAN http://%s  |  AP http://%s  |  http://%s.local\n", ethIpC.toString().c_str(), WiFi.softAPIP().toString().c_str(), hostStr.c_str());
  Serial.printf("Count logic: %u steps, sensors mask 0x%02X | status: %s %s\n", cfg.nStep, countMask, cfg.stSrc == 0 ? "URL" : "sensors", cfg.stUrl.c_str());
  { int nr = 0; for (int r = 0; r < NRULE; r++) if (cfg.rule[r].en) nr++;
    Serial.printf("Line B: %s | rules: %d | target %lu | batch %u\n", cfg.bOn ? "ON" : "off", nr, (unsigned long)cfg.target, cfg.batch);
    Serial.printf("PLC: %s\n", plcRun ? "RUN" : "STOP (rules off, DO OFF)");
    Serial.printf("Cloud: %s %s serial %s | permit DO %u | lock %d\n", cfg.cldOn ? "ON" : "off", cfg.cldUrl.c_str(), cfg.cldSer.length() ? cfg.cldSer.c_str() : "-", cfg.cldDo, cldLockNow ? 1 : 0);
    if (!plcRun) addLog("Booted in PLC STOP mode - rules off"); }
}

// ==================== LOOP ====================
void wifiLoop() {
  if (!cfg.wifiEn) return;
  static unsigned long lastWifiCheck = 0;
  if (millis() - lastWifiCheck < 5000) return;
  lastWifiCheck = millis();
  bool nowConn = (WiFi.status() == WL_CONNECTED);
  if (nowConn && !wifiWasConnected) { wifiWasConnected = true; Serial.printf("WiFi connected: %s  IP %s\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str()); addLog("WiFi Connected"); startMDNS(); }
  else if (!nowConn && wifiWasConnected) { wifiWasConnected = false; addLog("WiFi Disconnected"); }
#if WIFI_OFF_IF_SAME_LAN
  if (eth_connected && nowConn) {
    IPAddress e = ethIpC, w = WiFi.localIP(), m = ethMaskC;
    if (((uint32_t)e & (uint32_t)m) == ((uint32_t)w & (uint32_t)m)) { wifiHeldOff = true; WiFi.disconnect(false); addLog("WiFi STA off - same LAN as ETH"); }
  }
  if (wifiHeldOff && !eth_connected) { wifiHeldOff = false; lastWifiRetry = 0; }
#endif
  if (!nowConn && !wifiHeldOff && wifiSsid.length() > 0 && millis() - lastWifiRetry > 15000) { lastWifiRetry = millis(); WiFi.begin(wifiSsid.c_str(), wifiPass.c_str()); }
  static unsigned long lastRouteFix = 0;
  if (eth_connected && millis() - lastRouteFix > 30000) { lastRouteFix = millis(); applyRoutePreference(); }
}

void loop() {
  serialBridge();
  usbBootBtnLoop();                    // U2.9
  shiftTick();
  server.handleClient();
  wifiLoop();
  discLoop();                          // U2.4: Studio ki auto board list ko jawab
  ipcLoop();                           // U2.5: USB wale IP check ka jawab
  pressureLoop();

  readSensors(false);
  updateEstop();
  checkPower();
  seqLoop();
  fnLoop(false);
  mbSnapTake(); mbDownTick(millis());   // U2.5: PLC tag ki taaza copy (status / rules / alarm ek hi value dekhein)
  statusLoop();
  checkReasonLock();
  {                                   // alarms -> rules -> outputs (har loop)
    unsigned long now = millis();
    uint32_t old = almMask;
    uint32_t a = alarmsBuiltIn(now);
    almMask = a | (old & ~0xFFUL);
    rulesLoop(now);
    almMask = a | ((uint32_t)ruleAlm << 8);
    alarmsLog(old, almMask);
    outputsLoop();
    buzzerLoop();
  }
  alertLoop();                         // U2.4: machine band / wapas, boot, board log
  cldLoop();                           // U2.6: cloud portal - lock / START permit / badlav

  static unsigned long lastLedRefresh = 0;
  if (millis() - lastLedRefresh > 250) { lastLedRefresh = millis(); updateStatusLed(); }

  // count log + save (har 1 s log, har 60 s flash)
  static unsigned long lastCountLog = 0; static unsigned long lastLogged = 0;
  if (productionCount != lastLogged && millis() - lastCountLog > 1000) {
    lastCountLog = millis(); lastLogged = productionCount;
    char msg[48]; snprintf(msg, sizeof(msg), "Production Count: %lu", (unsigned long)productionCount); addLog(msg);
  }
  // U2.2: ginti badli -> turant save, par 10 s me ek hi baar (pehle 60 s)
  if (millis() - lastCountSaveMs >= 10000UL && countsDirty()) countSave(false);
  delay(2);
}
