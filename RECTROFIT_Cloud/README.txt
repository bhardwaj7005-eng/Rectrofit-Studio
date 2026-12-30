RECTROFIT CLOUD — PORTAL DEMO (v0.5, 22-12-2026)
=================================================
Sirf Python (koi pip / extra package nahi). Abhi is PC par demo; baad me VPS + domain + HTTPS.

v0.9.9.1 — INTERNET SERVER DEPLOY (Windows VPS + HTTPS):
  - python tools\make_deploy_zip.py  -> Desktop\RECTROFIT_Cloud_Server_<ver>.zip  (portal code + deploy\ scripts; data / gupt key KABHI nahi)
  - Server par: deploy\DEPLOY_GUIDE.txt — 1_SETUP_SERVER.bat (Caddy HTTPS + auto-start + roz backup + firewall), 4_IMPORT_DATA.bat
  - Data: is PC par EXPORT_DATA_FOR_SERVER.bat (tools\export_data.py) -> RECTROFIT_DATA_<time>.zip (gupt — import ke baad delete)
  - RF_TRUST_PROXY=1: Caddy ke peeche asli client IP X-Forwarded-For ki aakhri entry se (sirf 127.0.0.1 se aayi request par)
  - Server par nahi: portal khud sign / .ino compile (key + arduino-cli sirf office PC), TSC seedha print (browser print hota hai)

CHALAO
  1. START_PORTAL.bat         -> server chalu, browser me http://127.0.0.1:8800 khulega
  2. Pehli baar: "Super admin banao" — apna Login ID + password khud chuno (8+ akshar). Ye password kahin aur save nahi hota.
  3. START_NAQLI_BOARDS.bat   -> 4 naqli board (asli ESP32 ki jagah) portal se judte hain, "Stock" card aate hain.
  Band karna: dono kaali windows band kar do (data data\cloud.db me rehta hai).
  Shuru se karna ho: dono band karo, data\cloud.db* aur data\sim_boards.json hatao.

POORA FLOW
  1. FACTORY (pehla code)   Studio naye board par code daalte hi factory key se register karega -> SERIAL (RF26-000001)
                            board me save, portal -> 🎫 Machine token tab -> "⚪ Naye board" list me aata hai
                            (Machines me card abhi nahi). Ek board (MAC) = hamesha wahi serial. Factory key: 🔑 Factory / Serial.
  2. TOKEN (super admin)    Upar header -> 🎫 Machine token -> board (serial) chuno -> Company + Machine ID + naam ->
                            "🎫 Token banao" -> TOKEN (jaise CNC07-Y3LHFS) + 🏭 Machines me card 🔵 "install baaki".
                            Token copy / machine badlo / naya token bhi isi tab se (card ke andar se nahi).
  3. INSTALL (site par)     Engineer board ko LAN / internet se jodta hai -> board ki pehli hello -> card 🟢 GREEN,
                            (0.5: warranty apne aap NAHI — engineer / super admin machine page par "🛡 Warranty activate"
                            dabaye, us din se 1 saal). 90 s tak hello nahi = 🔴 offline.
  4. ENGINEER               Apna Login ID + password -> machine token -> us machine ka dashboard: live data, "board se poori
                            setting mangao", data download (JSON), setting badlav, service note.
                            Badlav = ⏳ pending -> super admin ✔ Approve -> board ki agli hello par jaata hai -> ✅ "board par lag gaya"
                            (ya ✖ "board ne nahi liya": anjaan setting / galat value — tab kuch bhi nahi lagta).
                            Super admin ka apna badlav seedha approve. Har cheez log me: kisne, kab, kya.
  5. WARRANTY               30 din pehle se ⚠ card + machine page par chetavni (board bhi alarm me dikhata hai).
                            Khatam: engineer ke liye data / badlav band; board ko "lock" -> chalti machine BEECH ME NAHI RUKTI,
                            cycle khatam hote hi agla START band (U2.6 me permit DO).
                            Renew: super admin "Renew +1 saal", ya "6 ank ka code" (1 min, ek hi baar) -> engineer machine page par
                            daale -> +1 saal, turant unlock, ruke hue badlav bhi chale jaate hain.

SURAKSHA (demo me bhi)
  - Password PBKDF2 hash (200k), kabhi saaf nahi. 5 galat password = 5 min lock. 5 galat token / code = 5 min lock.
  - Engineer zyada se zyada 10 active. Band kiya = turant logout. Naya token = purana turant band.
  - Board ki apni key (serial ke saath); factory key alag; dono badal sakte ho.
  - Secret setting (board password, WiFi password, API key, Telegram token, mail password) portal par na dikhti hai na badalti.
  - Network setting (board IP, gateway, WiFi, cloud URL) portal se nahi — door se galti = board offline. Machine par Studio se.
  - Server abhi sirf 127.0.0.1 par. Internet par sirf HTTPS (Caddy / nginx) ke peeche, RF_SECURE=1 ke saath.

ASLI BOARD JODNA (firmware U2.6 + Studio 3.0)
  1. START_PORTAL_LAN.bat (START_PORTAL.bat wali window pehle band). Window me is PC ka IPv4 dikhega, jaise 192.168.1.33.
     Windows me Ethernet "Public" ho to pehle Private karo (Settings -> Network & internet -> Ethernet -> Network profile type),
     phir Firewall poochhe to sirf "Private network" par Allow. Board aur ye PC ek hi LAN / switch par.
  2. Board me Universal firmware U2.6 (Studio -> "⬆ Universal firmware daalo", ya OTA).
  3. Studio -> Machine Setup -> board padho -> card 11 "RECTROFIT Cloud":
       Portal URL = http://192.168.1.33:8800  (127.0.0.1 / localhost NAHI — board khud ko dhoondhega; Studio rok deta hai)
       Factory key = portal -> 🔑 Factory / Serial -> "☁ Cloud par register". Board password Studio poochhega.
     Board ko SERIAL milta hai, key seedha board par (Studio / file / portal me kabhi nahi dikhti).
  4. 15 s me portal -> 🎫 Machine token -> "⚪ Naye board" me serial aata hai. Super admin wahin token banaye -> Machines me card ->
     board ki agli hello = 🟢 + warranty shuru. Engineer ko token do.
  5. START permit (card 11): ek khaali DO chuno (RUNNING batti wala DO nahi). Relay contact SIRF START push-button ke raaste me
     series me — RUN / self-hold / E-STOP chain me kabhi nahi. Seedha: DO ON = START chalu (NO contact; board band = START band).
     Ulta tick: DO ON = START band (NC contact; board band = START chalu).
  Badlav: portal (pending -> approve) -> board agli hello par cfgSet se lagata hai -> "✅ laga" / "◐ aadha laga" / "✖ nahi liya".
     Super admin: upar header -> ⚙ Setting badlo -> machine chuno -> (pehli baar "⟳ Board se poori setting mangao")
     -> list se setting chuno (jaise "Din ka target [target] — abhi: 0") + nayi value -> "📤 Badlav bhejo"
     -> "pakka?" (purani -> nayi value dikhati hai) -> neeche "Is machine ke badlav" me haal.
     Setting ka naam ab haath se nahi likhte (pehle browser ki suggestion se galat setting chun jaati thi).
  Portal sirf EK baar chalao: doosri window me dobara chalaoge to "PORT 8800 PEHLE SE CHALU HAI" likh kar band ho jaayega.
     Lagi hui setting ki portal wali "abhi" value bhi turant nayi ho jaati hai.
  Secret / network / cloud setting portal se kabhi nahi (portal bhi rokta hai, board bhi).
  Board dashboard: Settings -> "☁ RECTROFIT Cloud" panel + 7 din se kam / khatam par upar laal-peela patta.
  USB: CLOUD · CLOUD HELLO      LAN: GET /api/cloud[?cmd=hello]

v0.3 + U2.7 (22-12-2026) — PORTAL ME STUDIO VIEW + PORTAL SE FIRMWARE (OTA)
  Portal update ke baad: portal band karo -> dobara chalao (ek hi) -> sab browser me F5 (engineer bhi).
     Purana page (F5 nahi) se badlav / OTA nahi jaata: "Portal update hua hai … F5" aata hai.
  STUDIO VIEW: machine kholo -> "🖥 Studio view" -> 🛠 Machine Setup / 📈 Live Monitor / ⬆ Firmware (OTA).
     Studio ka apna Machine Setup + Live Monitor portal ke andar (sensors, logic, rules, alarm, PLC… sab card).
     "⬇ Board se padho" = board se taaza poori setting (agli hello, 2-15 s). "☁ Portal se board par bhejo" = sirf badli hui
     setting -> "pakka?" (purani -> nayi) -> super admin seedha / engineer = approval -> board agli hello par lagata hai.
     Live: Studio view khula ho tab board har 2 s poora data bhejta hai (band = 15 s wala hi). U2.6 board par Live nahi (U2.7 chahiye).
     Portal se kabhi nahi: password, IP / WiFi, cloud setting, reboot, force DO, count 0, USB / flash / code (machine par PC Studio se).
  FIRMWARE (OTA) — sirf aapki gupt key se sign hua firmware:
     1) Studio / Arduino se compile -> RECTROFIT_Universal.ino.bin (merged.bin nahi).
     2) Is PC par RECTROFIT\SIGN_FIRMWARE.bat par .bin khinch kar chhodo -> bagal me .bin.rfsig.
        Gupt key: RECTROFIT\_FW_SIGN_KEY\ (sirf is PC par; portal / VPS par kabhi nahi; backup pen-drive me rakho).
        Key kho gayi = naya key + naya firmware (fw_pubkey.h) har board me LAN / USB se — isliye backup zaroori.
        Public key: fw_pubkey.txt (portal folder) + RECTROFIT_Universal\fw_pubkey.h (firmware). Pehli baar: python tools\fwsign.py keygen.
     3) Portal -> super admin -> ⬆ Firmware (OTA) -> .bin + .rfsig -> Upload (portal signature + version jaanchta hai).
     4) Machine -> ⬆ Firmware update (OTA) -> firmware chuno -> bhejo. Super admin = seedha; engineer = ✅ Approval tab me approve.
     5) Board khud tab lagata hai jab machine RUNNING na ho aur koi cycle beech me na ho (60 s se). Download ke beech machine chali =
        ruk kar baad me. Board SHA-256 + signature jaanchta hai (galat = mana). Count save -> restart ~20 s.
        Naya code 2 min theek na chale (crash / restart) = board purana code wapas chalata hai (portal par "✖ Fail … rollback").
        OTA ke baad 2 min board ki bijli mat kaato (warna rollback). Count / setting nahi mitte. Warranty khatam = OTA band.
     Pehli baar har board me U2.7 machine par Studio (LAN -> OTA tab) se daalna hai — uske baad har update portal se.
  tools\sync_studio.py: Studio ka ui.html badle to chalao (portal ka web\studio\ui.html naya).

v0.4 + FACTORY F1.0 (22-12-2026) — NAYA BOARD: SELF-TEST -> PORTAL APPROVAL -> SERIAL -> APNE AAP UNIVERSAL; QR LABEL; MAC TRACING
  1) Naye board par USB se FACTORY_RECTROFIT.ino.merged.bin (RECTROFIT Studio -> Flash; sketch: ..\RECTROFIT_Factory).
     Portal ka pata firmware me: http://192.168.1.33:8800 (badalna ho: USB serial par  URL http://<portal>:8800).
  2) Board ko LAN se jodo. Board khud self-test karta hai (flash 16 MB, PSRAM, OTA jagah, file system, DO chip, RTC, ADC,
     garmi, LAN, restart ki wajah, DI khali, portal) aur har 10 s portal se approval maangta hai. Factory key NAHI chahiye.
     LED: neela = LAN nahi · peela jhapak = approval baaki · hara = approve · cyan = OTA · laal jhapak = reject / test FAIL.
  3) Portal -> super admin -> 🏭 Naye board: MAC, IP, self-test (✔ / ✖), DI -> ✔ Approve (test FAIL ho to "phir bhi" poochhta hai)
     ya ✖ Reject (wajah board ko jaati hai). Approve sirf jab board online ho.
  4) Approve -> serial (RF26-…) -> board ki agli poll (≈10 s) par serial + key SIRF us board ko (board ka apna gupt nonce;
     usi MAC se koi aur maange to key nahi, wapas "approval baaki" + chetavni). Key portal DB me sirf hash.
  5) Key milte hi portal apne aap ⬆ Firmware tab ka sabse naya signed universal OTA bhejta hai -> board SHA-256 + signature
     jaanch kar universal par. Universal usi serial + key se portal se juda (cldon / cldurl / cldser / cldkey board ne khud likhe).
     Portal par universal firmware nahi = approve hota hai, OTA nahi (log batata hai) — baad me machine kholo -> OTA bhejo.
  6) 🏷 Label: QR me  SN:RF26-000006 MAC:2A:84:85:29:C2:C0 IP:192.168.1.41  + saaf likha. Size: 50×25 (default), 40×30,
     50×30, 60×40, 100×50 mm. TSC printer: Windows "Printing Preferences -> Page Setup" me wahi label size;
     print dialog me Margins: None, Scale: 100 % (Fit to page band), Headers and footers band. Pehle 1 label test karo.
  7) 🔍 Tracing: 🏭 Naye board tab ke upar box me MAC (kisi bhi roop me), serial ya QR scanner se poora label text ->
     board ka poora itihaas (factory test, kisne approve, company / machine, firmware, warranty, log). Machine card me bhi 🏷 Label.
  Purana board (pehle se serial) factory firmware se aaye = wahi serial, machine / token / warranty wahi, sirf nayi key.
  USB serial (115200): STATUS · URL http://… · FRESH (serial / key bhool kar phir approval) · REBOOT.
  tools\fake_board.py --factory --n 2 --fail rtc   (naqli naye board, demo)

v0.5 + FACTORY F1.1 + STUDIO 3.1 (22-12-2026) — FAULT ALERT, WARRANTY BUTTON SE, QR ITIHAAS ENGINEER KO, FACTORY FW UPDATE
  1) FAULT ALERT: naye board ke self-test me hardware FAIL (flash / PSRAM / OTA jagah / file system / DO chip / RTC / LAN chip)
     -> BOARD: buzzer (shuru me 3 lambi beep, phir har 30 s 2 chhoti, approve hone tak) + LED laal jhapakti.
        USB serial "CHUP" = buzzer band (restart tak). Portal tak nahi pahuncha = LED JAMUNI (fault nahi).
     -> PORTAL (super admin, kisi bhi tab par): upar laal jhapakti patti "🚨 N naye board me FAULT" + awaaz (har 60 s jab tak
        "✔ Dekh liya"); "🔇 Hamesha chup" = is browser me awaaz band. Tab par 🏭 Naye board 🚨N, card laal, log me "⚠ FAULT".
        Board theek hote hi patti hat jaati hai (log: "✔ Fault theek").
  2) WARRANTY SIRF BUTTON SE: board machine par online aane se warranty shuru NAHI hoti (0.4 tak hoti thi; purane board ki
     wahi rahi: "apne aap (0.4 tak: pehli online)"). Machine page -> "🛡 Warranty activate karo (aaj se 1 saal)" —
     sirf service engineer (us machine ka token khula ho) ya super admin. Kisne / kab = log + machine page par "Activate kisne".
     Machines tab: "🛡 Warranty activate nahi" gin-ti + filter. Activate nahi = lock bhi nahi (machine chalti rahti hai).
  3) WARRANTY HAATH SE (sirf super admin): machine page -> "✎ Warranty taareekh haath se badlo" -> shuru / khatam taareekh +
     WAJAH (zaroori) -> log me pehle / ab dono. Dono khaali = warranty hatao. Khatam taareekh beet chuki = lock (agla START band).
  4) QR ITIHAAS (koi bhi engineer, sirf dekhna): engineer login -> "🔎 Board ka itihaas — QR scan" -> label ka QR (scanner) /
     serial / MAC -> factory test, kisne approve, company / machine, warranty kab se kab tak + kisne, OTA, setting badlav,
     service note, log. Badlav ke liye fir bhi machine token chahiye. Engineer ka dekhna bhi log me (60 baar / 10 min tak).
  5) FACTORY FIRMWARE UPDATE: Studio 3.1 -> USB Flash tab -> "🏭 Factory firmware daalo" (1 click, naya board).
     Portal -> ⬆ Firmware tab par FACTORY .bin (F1.2 ...) + .rfsig upload -> approval ka intezaar kar rahe board (F1.1+)
     khud update (SHA-256 + signature). Fail ho to card par "⚠ Factory firmware khud-update FAIL: wajah". Factory firmware
     machine par kabhi OTA nahi hota (alag "Kism" column). F1.0 wale board khud update nahi karte — unme ek baar USB se F1.1.

FILES
  server.py               server + database (data\cloud.db) + data\fw\ (upload hue firmware)
  rfsig.py                ECDSA P-256 signature (bina pip)
  web\index.html, app.js  portal (super admin + engineer, ek hi page)
  web\studio\ui.html + web\studio_shim.js/.css   Studio view (Studio ka ui.html, sandbox iframe, network band)
  START_PORTAL_LAN.bat    LAN par (asli board ke liye) — RF_HOST=0.0.0.0
  tools\fwsign.py         keygen / sign / verify (..\SIGN_FIRMWARE.bat isi ko chalata hai)
  tools\fake_board.py     naqli board (asli U2.6 / U2.7 jaisa: aadha lagana, mana setting, live, OTA + signature)
  qr.py                   QR code (bina pip) — board label
  tools\test_cloud.py     poore flow ka test (alag temp DB, test key): python tools\test_cloud.py  -> 346 PASS

BAAKI (agla kadam)
  - Asli board par pehla test (U2.6 OTA ke baad): register, hello, badlav, lock -> permit DO.
  - U2.7 LAN se daalne ke baad portal OTA ka pehla asli test (naya version chahiye, jaise U2.7.1).
  - VPS + domain + HTTPS par chadhana (board https:// ka certificate check karta hai); WhatsApp par engineer ko password / token.

================================================================================================================
v0.6 (23-12-2026) — ALL ENGLISH
  Every page, message, log text and label is in English. Old log entries keep the text they were saved with.
  Warranty labels of old boards were renamed once at start ("automatic (up to 0.4: first online)", "(manual)").
  Test: python tools\test_cloud.py  ->  346 PASS. Studio view: after a Studio update run  python tools\sync_studio.py

================================================================================================================
v0.7 (23-12-2026) — USB UNLOCK CODE (board password forgotten)
  Super admin: machine page -> "🔓 USB unlock code" -> reason (required) -> Create code. 6 digits, works this hour and the next,
  once. The person at the machine types it in Studio when the board (U2.9+) asks for its password over USB -> USB open 10 min.
  The board computes the same code itself from its key (HMAC-SHA256, no internet needed). The log keeps who / when / reason
  (never the code). Test: python tools\test_cloud.py  ->  355 PASS. After a Studio update: python tools\sync_studio.py

================================================================================================================
v0.7 (23-12-2026) — OTA ONLY TO THE MACHINES YOU TICK
  Upload (⬆ Firmware (OTA) tab) only STORES the firmware — no board gets it by itself.
  To install: Firmware list -> "⬆ Send to machines…" -> tick the machines (search, "Tick all shown") -> Send -> confirm
  (the confirm box lists exactly which machines). Machines that cannot take it are greyed out with the reason
  (already on that version / below U2.7 / warranty expired). Each ticked board still waits until its machine is not
  RUNNING and checks the signature itself. Machine page -> ⬆ Firmware update still works for one machine.
  Only automatic OTA: a NEW board you approve in 🏭 New boards gets the newest Universal once (it is not on a machine yet).
  Test: python tools\test_cloud.py  ->  369 PASS.

v0.9.3 (24-12-2026) — OTA ✅ ONLY AFTER THE BOARD CONFIRMS + ONE LINE PER BOARD
  - A new firmware is only final after it ran 2 min without restart (U3.x marks itself valid). Before, the portal showed
    "✅ New firmware running" at the first boot, people unplugged the board, and it went back to the old firmware later.
    Now: first boot = "🔁 New firmware started — confirming (2 min)" + "Keep the board ON"; ✅ only when the board's
    uptime ("up", minutes) is >= 3. Switched off / restarted before that = "Failed" with the reason (rollback) — send again.
    Boards without "up" in their data (old firmware) keep the old behaviour.
  - Log line when a board that ran Universal shows up with FACTORY firmware again (rollback or USB flash).
  - OTA lists (Firmware tab + machine page): only the newest OTA per board; "Show history" link shows all.
    The newest line warns when the board is no longer on that version ("went back later — send again").
  - FACTORY F1.7 (boot blink): at every power-on before approval the board blinks DO1→DO8 one by one (0.25 s each). With the
    jig connected this is the I/O test; PASS/FAIL arrives here by itself ("started by automatic at boot (DO blink)"), so
    "▶ Run I/O test" is optional. No jig = only the LEDs blink, nothing is sent (an earlier PASS stays). Any DI ON at boot = no blink.
  Test: python tools\test_cloud.py  ->  553 PASS.

v0.9.9 (24-12-2026) — ACCESS TICKS PER POST
  Users tab -> Step 1 Posts: when you create a Service engineer post, the 6 default ticks are already set (open machine with
  token, send setting changes, request OTA, upload code, warranty, QR history) — untick / tick before "Create post", or later with
  "☑ Ticks" -> "💾 Save ticks" (applies at once to every user of that post, no new login; "↺ Default ticks" resets).
  4 extra ticks (off unless you tick them):
    - See ALL machines without a token  -> "🏭 All machines" tab, view only (live, Studio view, request settings); no changes / notes / OTA
    - Settings and OTA apply directly   -> no super admin approval for that post's setting changes and OTA (code uploads still need approval)
    - Machine token                     -> "🎫 Machine token" tab: create, new token, remove (token visible)
    - New boards                        -> "🏭 New boards" tab: approve factory test (Approve only), I/O test, print board label
  Always super admin only (no tick): USB lock (eFuse), password label / board password, factory key, firmware list + signing,
  approving code uploads, users + posts, warranty date edit, tracing, log.
  A Super admin post always has every tick (locked). Old engineer posts = default ticks. The server checks every tick (403 + message).
  The engineer page shows only what the post allows ("🔐 Your post ... allows: ...").
  Test: python tools\test_cloud.py  ->  761 PASS.

v0.9.8.2 (24-12-2026) — SERIAL = NUMBER ONLY AGAIN
  New boards get RF + year + "-" + 6 digits again: next one RF26-000016. The real date/time of everything is in the board history
  (Register date, factory approval, OTA, warranty, log). The 0.9.7 date serial was never issued on the real portal.
  Test: python tools\test_cloud.py  ->  707 PASS.

v0.9.8.1 (24-12-2026) — "IoT Engineer" POST + ACCESS TABLE
  Default post "IoT Engineer" (Service engineer access) is added once at start (not if a post with that name already exists;
  a deleted one does not come back). Users tab -> "🔐 What each access can do": a table of what Super admin and Service engineer
  can do (machines, token, settings, OTA, code upload, firmware signing, warranty, QR history, new boards, users, log, password).
  Test: python tools\test_cloud.py  ->  707 PASS.

v0.9.8 (24-12-2026) — POSTS (JOB TITLES) · NAME SHOWS WITH ITS POST · ONLY ONE SUPER ADMIN
  👥 Users tab:
    Step 1 — Posts: create a post = name + access, e.g. "Field Engineer" (Service engineer access). Default posts made at the
      first start: "IoT Manager" (Super admin access, given to the super admin) and "Service Engineer" (old engineers).
      ✏ Rename a post (shows everywhere at once). 🗑 Delete only a post no user has. A post's access changes only while it is empty.
    Step 2 — Add a user: choose the POST (access comes from the post), name, login ID, phone, first password.
      Preview "Will show as: Aryan Singh · Field Engineer". 🏷 Change post later (only posts with the same access; no new login).
  Only ONE super admin (you). Super admin posts are greyed out in the dropdown; a second one is refused.
  The name shows with its post everywhere: header (Demo Admin · IoT Manager), log, approvals, OTA, last engineer on the card.
  Test: python tools\test_cloud.py  ->  702 PASS.

v0.9.7 (24-12-2026) — REMOVE A MACHINE TOKEN · USERS WITH ROLE DROPDOWN · DATE IN NEW SERIALS
  🗑 Remove token (super admin): 🎫 Machine token tab -> All machine tokens -> "🗑 Remove token" on the machine row (reason optional).
    The token stops working at once (engineers' open pages too), the card leaves 🏭 Machines and the board goes back to
    "New boards (stock)" — give it a new token later the normal way. Pending setting changes / OTA requests / code uploads for
    it are cancelled. The board keeps running; its history and warranty stay with the board. Logged ("Machine token REMOVED").
  👥 Users tab (was "Engineers"): Add a new user -> Role dropdown "Service engineer" / "Super admin" -> name, login ID, phone,
    first password. A super admin needs YOUR OWN password to add (full access — only for people you fully trust). List shows
    every user with its role; Disable / Enable, 🔑 New password, ⇄ Change role. Changing a super admin or any role change needs
    your own password; the user is logged out and gets the new role at the next login. You cannot disable yourself or change
    your own role. Limits: 10 active service engineers, 5 active super admins.
  (Withdrawn in 0.9.8.2 — serials are numbers only again.) New serials carry the date: RF + YYMMDD + "-" + board number, e.g. RF261224-013.
    Old boards keep RF26-000005 … RF26-000012 (stored on the board); QR / trace search finds both kinds.
  Test: python tools\test_cloud.py  ->  695 PASS.

v0.9.6 (24-12-2026) — ENGINEER UPLOADS THE .ino DIRECTLY — THE PORTAL COMPILES IT
  Engineer: edit RECTROFIT_Universal.ino in Arduino IDE, set a NEW FW_VERSION (higher than the board), Save ->
    machine page / Studio view -> ⬆ Firmware (OTA) -> "⬆ Upload your code (.ino) or compiled firmware (.bin)" -> choose the .ino.
    Status "⚙ Compiling on the portal… (1–4 min)" -> "⏳ Waiting for the super admin" (or "✖ Compile failed" + the error lines).
  The portal compiles on THIS PC with Studio's arduino-cli (RECTROFIT_Studio2\arduino-cli.exe + arduino-cli.yaml), always with
    the correct board settings (ESP32-S3, 16 MB, 3MB APP/9.9MB FATFS, OPI PSRAM). The other sketch files (fw_pubkey.h,
    rollback.cpp, dashboard_gz.h) come from the official RECTROFIT_Universal folder on this PC — only the .ino is the engineer's.
    One compile at a time; build files in data\fw\build\ (first compile 2–4 min, then faster).
  Safety (an .ino must not be able to pull other files of this PC — e.g. the signing key — into the firmware):
    only plain "#include <name.h>" / "#include \"name.h\"" lines (no C:\ or ..\ paths, no macros / comments inside the line,
    the word "include" nowhere else), no incbin / embed / __asm__, asm(...) only as a symbol name. Error lines shown to the
    engineer contain only lines of his .ino (no PC paths).
  Super admin: list shows "📄 .ino → compiled by portal". 🔍 View code changes = diff against the official
    RECTROFIT_Universal.ino on this PC (green = added, red = removed) -> then ✔ Approve + sign / ✖ Reject as before.
  No arduino-cli on the portal PC = only .bin upload (the page says so).
  Test: python tools\test_cloud.py  ->  638 PASS (fake compiler + small fake sketch; real compile checked separately).

v0.9.5 (24-12-2026) — ENGINEER UPLOADS HIS OWN COMPILED .bin (Arduino IDE) -> SUPER ADMIN APPROVES -> PORTAL SIGNS + OTA
  Engineer: machine page (or 🖥 Studio view -> ⬆ Firmware (OTA)) -> "⬆ Upload your own compiled firmware (.bin from Arduino IDE)".
    Arduino IDE: RECTROFIT_Universal.ino, NEW FW_VERSION (higher than the board), board "ESP32S3 Dev Module", Flash 16MB,
    Partition "16M Flash (3MB APP/9.9MB FATFS)", PSRAM OPI -> Sketch -> Export Compiled Binary -> build\...\RECTROFIT_Universal.ino.bin.
    Upload + note (what changed, required) -> status "⏳ Waiting for the super admin" (he can Cancel it).
  Portal checks before storing: 64 KB-3 MB, ESP32 app image (not merged.bin), chip = ESP32-S3, 16 MB flash, RFFW version tag
    (= RECTROFIT Universal code), not FACTORY, U3.0+, not the version the board already runs, one waiting upload per machine.
  Super admin: ✅ Approvals tab (badge counts it) or ⬆ Firmware (OTA) tab -> "Firmware uploads from engineers" ->
    ✔ Approve + sign = the portal signs the .bin with the secret key on THIS PC (RECTROFIT\_FW_SIGN_KEY, read only at that
    moment, never shown / logged), puts it in the firmware list and creates an OTA for THAT machine only (same rules: not
    RUNNING, board checks SHA + signature again, 2 min rollback). ✖ Reject = reason required, the engineer sees it.
    Super admin uploading on a machine page = signed + OTA at once.
  ⚠ Signed code is accepted by every board: approve only code you trust. If the portal later runs on an internet server,
    this feature needs the secret key on that server — otherwise keep signing on the PC (SIGN_FIRMWARE.bat + .rfsig upload).
    No key / wrong key on the portal = Approve says so clearly; the upload stays waiting.
  Files: data\fw\req\<sha>.bin while waiting (deleted after approve / reject / cancel). Table fw_req.
  Test: python tools\test_cloud.py  ->  607 PASS (test uses its own generated key via RF_SIGN_KEY_DIR, never the real one).

v0.9.4 (24-12-2026) — LAN WATCHDOG (Universal U3.2 + FACTORY F1.8)
  The W5500 LAN chip sometimes freezes: link + IP look fine but the board receives nothing (portal "HTTP -1", no ping).
  Seen on RF26-000006 (U3.1, during a Studio LAN OTA) and twice on RF26-000007 (F1.7). Before, only a restart or a LAN
  cable re-plug fixed it. Now the board checks by itself: no LAN reply for 60 s -> ping + TCP to the gateway / portal.
  All silent = it restarts its Ethernet chip (counting / outputs keep running). Twice no help = board restart
  (Universal: only when the machine is not running).
  - Portal: log "⚠ LAN froze — the board restarted its Ethernet chip by itself (N× since its last start)" when the
    board's "nrst" grows (U3.2 hello data). Factory boards show it in the self-test "eth" row.
  - Board USB: Universal "NET" (state), "NET RESET" / "NET SIM" (AUTH, test). Factory "NETPROBE" / "NETRESET" / "NETSIM".
  Test: python tools\test_cloud.py  ->  556 PASS.

v0.9.2 (23-12-2026) — I/O TEST (JIG) BEFORE APPROVE + LABEL  (needs FACTORY F1.5)
  Jig (make once): DO1->DI1 ... DO8->DI8, DI COM -> 24 V +, DO ground -> 24 V -.
  🏭 New boards -> board card -> "▶ Run I/O test" (super admin, only before approval, board online, F1.5+). The board gets
  the order at its next poll (≤10 s; an order older than 5 min is not sent) and switches DO1 … DO8 ON one at a time
  (0.15 s each, 2 rounds, ≈4 s), checking that ONLY the matching DI comes ON. Result = 8 boxes on the card:
  OK / no DI / short (+ which other DI) / wrong DI / DI stays ON / flicker. Also in the board history (QR scan) and log.
  FAIL = hardware fault on the board (buzzer + red LED). "No jig / 24 V" and "DI already ON" are warnings, not PASS.
  The board tries LOW first (Universal: 8DO = LOW ON); if a DO only answers to HIGH the test FAILS ("DO ON = HIGH").
  Approve + 🏷 Label stay locked until the I/O test PASSES. Only way round: "⚠ Approve anyway (no I/O PASS)" with a
  reason (saved in the history) — that board gets NO USB lock. 🔒 Approve + Lock USB only after PASS.
  Boards with F1.4 or older cannot run it: upload FACTORY F1.5 (.bin + .rfsig) in ⬆ Firmware — boards in factory mode
  update themselves. Re-flashed board (new nonce) = I/O test again. USB serial "IOTEST" runs the same test on the bench.
  ↩ Undo reject (super admin): a REJECTED board's card has "↩ Undo reject" -> the board is "Awaiting approval" again
  (same board, no re-flash; logged with the old reason). Then I/O test + approve / reject as usual.
  Log now says "(flashed over USB)" when a factory firmware came over USB, "(board updated itself from the portal)" only
  when it is the factory firmware uploaded in the portal.
  FACTORY F1.6: a new Waveshare board comes with a demo firmware that leaves the DO chip pins as OUTPUTS; a USB flash only
  resets the ESP, not that chip. F1.5 then stopped the I/O test ("DO chip pins not all inputs") and wrongly sounded a
  hardware FAULT. F1.6 sets the chip to all inputs + output 0xFF at boot (= all DO OFF, like Universal at boot) and before
  the I/O test. The portal explains this case on F1.5 boards (not a board fault: upload F1.6, or power the board off 5 s).
  A pending board whose firmware changes (USB flash or self-update) loses its old I/O result — run the I/O test again.
  - OTA list: an old "Failed" job is shown grey as "Failed earlier" plus "✅ Fixed later — OTA #N installed U3.1"
    when a later OTA of the same version finished on that board (no more red row for a board that is fine).
  Test: python tools\test_cloud.py  ->  541 PASS.

v0.9.1 (23-12-2026) — STUDIO TAKES THE BOARD PASSWORD FROM THE PORTAL BY ITSELF
  Nobody types the per-board password in Studio. When a board refuses the password Studio has, Studio 3.6 reads the
  board's serial + Ethernet MAC (reading is open), asks the portal (POST /api/studio/board_pw, X-Factory-Key = the
  factory key already saved in Studio card 11 ☁ Cloud) and gets that board's own password, remembers it for the board
  and repeats the action. Serial AND MAC must both match the same board; 30 requests / 10 min per PC; every hand-over
  is logged ("Board password given to Studio (PC …)", without the password). Boards approved with F1.3 or older have
  no own password -> Studio keeps the default / asks as before. If the portal has the same password the board refused,
  Studio asks (no loop). Test: test_cloud 481 PASS + Studio test 12 PASS.

v0.9 (23-12-2026) — EVERY BOARD ITS OWN PASSWORD + PASSWORD LABEL  (needs FACTORY F1.4)
  When a board with factory firmware F1.4+ is approved, the portal makes a random 10-character password for that board
  (letters + digits, no 0 / O / 1 / l / I so it is easy to read off a label) and sends it once with the serial + key.
  The board writes it into the Universal settings, so from its first boot the board password (LAN OTA, Studio changes,
  USB "AUTH") is this one — not one shared default for every board. A board approved again (FRESH / re-flash) gets the
  SAME password back, so a printed label stays valid. Boards approved with F1.3 or older keep the default password.
  🏷 Label (super admin) -> Print: "board label + password label" (2-across roll: left = QR + serial / MAC / IP for the
  board, right = password label: QR of the password only, serial, password, KEEP SAFE). Also "password label only"
  (any size). Keep the password label in the register / file — not on the board. "Show password" shows it on screen.
  The password is never in a GET reply, the log, the QR history, trace or machine pages; showing / printing it is logged
  (without the password). Engineers cannot see or print it.
  F1.4 files: Studio firmware folder (FACTORY_RECTROFIT.ino.merged.bin for USB flash; .bin + .rfsig for the portal
  Firmware tab — boards still waiting for approval on F1.3 update themselves to F1.4 once it is uploaded there).
  Test: python tools\test_cloud.py  ->  473 PASS.

v0.8.1 (23-12-2026) — LABEL STRAIGHT TO THE TSC PRINTER
  🏷 Label -> "🖨 Print on TSC TL240" (shown when the portal PC has a printer whose name contains "TSC"; another name:
  set RF_LABEL_PRINTER before python server.py). The portal sends the label in the printer's own language (TSPL, RAW
  job): exact label size from the "Label size" list, QR drawn from the same matrix as the screen, text font chosen so
  every line fits. No browser page, no date / URL header-footer, no Windows paper setting (the driver default is
  4 x 6 inch — that is why browser print put a small label in the middle of a big page). "Print (browser)" stays as the
  fallback when the portal runs on a PC without the printer. Sizes: 50x25, 38x25, 40x30, 50x30, 60x40, 100x50, 100x150 mm.
  Each print is in the log (kind "label"). Super admin only.
  "50 × 25 mm · 2 across (104 mm roll)" (default): the factory roll has 2 labels side by side — Labels: both (same
  label twice) or left only; Shift -3…+3 mm if the print sits a little left / right. Browser print of this roll put a
  4x6 page (with date / URL) across both labels — that was the "error" in the photo.
  🔒 USB lock at approval is now TWO clear buttons: "🔒 Approve + Lock USB" and "✔ Approve only (USB open)". The old
  pre-ticked box looked like a button — clicking it UNticked it, so two approvals went out without the lock.
  First real TSC print (16:10): the MAC line ran past the right edge — TSC font characters are wider than the nominal
  size and the print sat ~2 mm right. Fixed: real character widths (font 2 = 14 dots), 2 mm free on the right, QR made
  smaller when needed so the MAC fits in font 2, roll origin 0 mm. MAC now ends at 47.5 of 50 mm.
  Tests: 437 PASS (RF_LABEL_DRY = TSPL to a file, no paper).

v0.8 (23-12-2026) — 🔒 USB LOCK AT FACTORY APPROVAL + BOARD HEALTH TABLE
  🏭 New boards -> each card has "🔒 Lock USB" next to ✔ Approve (ticked by default; your untick is remembered while the
  page is open). Approve with the tick = the board (FACTORY firmware F1.3) burns the USB lock eFuses right after it gets
  its serial + key, before the Universal OTA. PERMANENT: USB flash / read / erase (Arduino IDE, esptool, Studio USB flash)
  blocked for ever; updates only by signed OTA. A confirm box says this before it is sent.
  Only when ALL hardware tests are OK: with a hardware FAIL the tick is greyed out, the portal does not send the lock
  ("approve anyway" stays possible) and the board itself refuses too. LAN / portal FAIL do not count as hardware.
  Card shows: 🔒 USB LOCKED (date) / 🔓 USB open / 🔒 requested / ✖ not done (reason). Log + QR history: kind "usb".
  "Board health" table: every self-test (F1.3 sends 17) with ✔ OK / ✖ FAIL / ⚠ check / ℹ info and, for a FAIL, what to do.
  Older F1.0–F1.2 boards still work, but cannot lock: the tick is greyed out ("needs F1.3") — flash F1.3 with Studio 3.5.2 first.
  Removed the 4 simulated test boards RF26-000001…004 (fake_board.py) on the owner's request (DB backup in .bak).
  Test: python tools\test_cloud.py  ->  402 PASS.


==================== 0.9.9.5 — SOFTWARE LICENCES (Itsybizz Hardness Tester ka activation) ====================
Tab: "Software licences" (sirf super admin).
  1) Naye PC par Hardness Tester khulta hai -> "Activation required" window -> "Request activation online".
  2) Us PC ka request code + PC ka naam is tab me "Waiting for approval" me aata hai.
  3) Customer se code mila kar "Approve" dabao -> wo PC 5-15 second me khud activate ho jaata hai.
  PC par internet nahi: "Make a code by hand" me request code likho -> activation code copy karke bhej do.
Naye file: rflic.py (GitHub me server.py aur web/app.js ke saath ye bhi upload karna zaroori hai).
GUPT KEY: Render dashboard -> Environment -> RF_LIC_KEY = owner-licence-tool\private_key.txt ke andar ki line (64 akshar).
  Ye key GitHub me KABHI nahi daalni. Key na ho to request aati rahengi par Approve / code banana band rahega.
  Apne PC par portal chalao to key yahan bhi rakh sakte ho: RECTROFIT\_LIC_KEY\lic_private.key
Test: python tools\test_lic.py <private_key.txt ka path>

---- 0.9.9.6: LICENCE NUMBER (sabse aasaan tareeka) ----
"Software licences" tab -> "New licence number": sirf PC / customer ka naam likho -> "Generate licence number".
Number (HT-XXXXX-XXXXX-XXXXX) customer ko do -> wo "Activation required" window me likh kar "Activate" dabaye (PC par ek baar internet chahiye).
Ek number = ek PC. Doosre PC par wahi number "already used" bolega. Wahi PC dobara daale to chal jaata hai.
Bina use hua number "Remove" karne par band ho jaata hai.

---- 0.9.9.7: licence number ke baad bhi APPROVAL ----
Customer licence number likhta hai -> PC turant activate NAHI hota. Request "Waiting for approval" me aati hai (tab par ginti dikhti hai).
Super admin "Approve" dabaye -> tabhi wo PC activate hota hai. "Reject" = nahi hoga.


0.9.9.8 — Software licences: Block / Unblock aur har PC ka live haal
---------------------------------------------------------------------
- "All PCs" me har activated PC ke saamne Block button. Block karne par us PC ka program lagbhag 1 minute me
  khud band ho jata hai aur dobara activation maangta hai (PC par internet hona chahiye; jo PC offline rakha
  jaye wo chalta rahega). Unblock karne par PC "Request activation online" se dobara chalu ho jata hai.
- Chalu program har minute portal ko batata hai: machine name / ID, aaj ke test, OK, NG, aakhri reading.
  "Machine · today" column me hara "Running" (2.5 minute ke andar report aayi) ya "Off".
- Naya rasta: POST /api/lic/ping (khula, rate limit ke saath; sirf activated / blocked PC ki entry badalti hai,
  anjaan PC ki koi entry nahi banti). lic table me naye column: mname, mid, stats, ping.
- Jaanch: py -3.12 tools/test_lic.py <key file> [hardness-app folder]  -> 53 checks.
