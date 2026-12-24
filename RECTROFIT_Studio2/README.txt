RECTROFIT Studio 2.3 (ITSYBIZZ) — ek software me sab:
  Dashboard (board ka live web UI) · USB Flash · Serial Terminal · OTA · Code editor + Compile · Firmware library
================================================================================================================

CHALAO
  run.bat        -> seedha (Python 3.10+ chahiye; Windows 10/11 me WebView2 pehle se hota hai)
  build_exe.bat  -> dist\RECTROFIT_Studio.exe (kisi bhi PC par, Python nahi chahiye)

UPAR KI BAR (har tab me)
  Port  = USB port (board lagao, ⟳)     Board = ESP32-S3 Waveshare
  Board IP = LAN par board (Scan LAN se list, ya haath se)  -> Dashboard / OTA isi IP par

TABS
  Dashboard  : board ka apna live dashboard isi window me — Settings, reasons, invert, static IP, sab
  USB Flash  : .ino (compile+flash) / .bin. Settings (IP, WiFi, count) safe rehti hain; "Erase" tick = poori flash (naya/corrupt board)
  Terminal   : Serial monitor, colour ([DI] [SEQ] [ESTOP] STATE), timestamp, filter, Save log
  OTA        : LAN se firmware (*.ino.bin) upload, password CHANGE_ME; LAN boards list
  Code       : .ino import -> edit -> Save -> Compile -> .bin seedha Firmware tab me (arduino-cli chahiye, neeche)
  Firmware   : har machine ka final .bin (firmware folder)

COMPILE (Code tab) KE LIYE arduino-cli
  Arduino IDE 2.x install hai -> apne aap mil jaata hai (status bar me "arduino-cli OK")
  Nahi hai -> https://github.com/arduino/arduino-cli/releases se arduino-cli_*_Windows_64bit.zip -> arduino-cli.exe
              is folder me (studio.py / exe ke saath) rakho -> Code tab -> "Setup core" (ESP32 core 3.3.0, ~1.5 GB, ek baar)
  FQBN = Arduino IDE Tools settings (default RECTROFIT firmware ke liye sahi hai: CDC on boot, 16MB, 3MB APP/9.9MB FATFS, OPI PSRAM)

FIRMWARE .bin KAHAN SE
  Code tab me Compile se, ya Arduino IDE -> Sketch -> Export Compiled Binary -> build\esp32.esp32.esp32s3\*.ino.merged.bin / *.ino.bin

FOLDERS
  firmware\   .bin library       sketches\   code (har save ka backup .bak me)      studio.json  settings

USB DASHBOARD (bina WiFi / LAN)  — v2.0 firmware (02-12-2026) ya naya chahiye
  Dashboard tab -> "USB cable" -> Port chuno -> Open. Serial apne aap connect, board har 2 s data bhejta hai.
  Reason select, operator, min-processing, invert, reset, reboot — sab USB se. WiFi/static-IP settings ke liye LAN/WiFi chahiye.
  "Saare boards" button -> LAN par jitne boards hain (Scan LAN / IP add) unke live cards; card click = uska dashboard.

PINS & LOGIC (v2.1) — code edit kiye bina naya machine
------------------------------------------------------
Code tab (ya USB Flash tab me .ino chun kar) -> "⚙ Pins & Logic" button:
  * DI1..DI8 har pin ka ROLE dropdown: RUN/IDLE relay, IN, IN+RUN (ek relay), PROCESSING, OUT (count), COUNT pulse, POWER, EMERGENCY STOP
  * har pin ka SOURCE: Relay / Proximity sensor (proximity chunte hi debounce 20 ms ho jaata hai)
  * har pin ka DETECT: "24 V aaya = active" / "0 V = active (normal 24 V)" / "BLINK = active" (relay; 0 V lagatar = STOP)
    / "PULSE bar-bar = RUNNING" (proximity roll/shaft par: pulse aa rahe = RUNNING, window sec me pulse nahi = IDLE, STOP kabhi nahi)
  PROXIMITY kaise use karo (ek sensor = ek pin, jitne sensor utne pin):
    - Production ginna        -> ROLE "COUNT pulse (sensor)", 24 V aaya = active   (har pulse = +1; "Count gap ms" se double-count rok)
    - Machine chal rahi/nahi  -> ROLE "RUN / IDLE relay", Source Proximity, DETECT "PULSE bar-bar = RUNNING" (roll ghoom raha = pulses)
    - Entry / exit detect     -> ROLE "IN" (entry) aur "OUT" (exit), 24 V aaya = active  (count = IN -> OUT)
    - Beech ka processing     -> ROLE "PROCESSING" (IN -> PROC -> OUT)
    Wiring: sensor ka output wire DIn par, sensor supply wahi 24 V / 0 V jo relay ke liye hai; NPN/PNP dono — sirf detect 24 V ya 0 V chuno.
  * RUNNING/IDLE rules: processing=running, IN/cycle=running, run relay OFF -> idle (s), IN ke baad OUT nahi -> idle (s),
    OUT ke baad IN nahi -> idle (s), sirf IN ON -> idle (s), blink window / status 0 V -> stopped
  * STOPPED: "POWER pin / E-STOP se hi"  ya  "sab relay OFF itne sec" (+ OUT ke baad grace)
  * COUNT: IN->PROC->OUT / IN->OUT (pins se khud banta hai), IN time = processing, min cycle, min processing (reject), wait warning
  * Pressure (ADS1115) card on/off, range, running >= bar
File chunte hi sab boxes us code se bhar jaate hain. Compile / Upload dabate hi ye values code ke machine block me
#define ban kar jaati hain (ek file = ek machine). Galat combo (ek role 2 pin par, OUT bina IN, IN/OUT ka detect alag) -> red warning, compile nahi hoga.
NAYA MACHINE: NEW01_Production_Counter.ino (template) import karo -> Name / ID / IP / Type bharo -> Pins & Logic set karo -> Compile -> flash.
Polarity (24 V / 0 V) baad me bhi dashboard Settings -> Invert (run / power / IN-OUT / E-STOP) se badal sakte ho (flash nahi chahiye).

CODE LOCK (v2.1): Code tab me code chhupa rehta hai — sirf Name/IP/Pins & Logic dikhte hain. "🔒 Code edit" dabao -> password (default CHANGE_ME;
config.json me "code_pw" se badlo) -> code dikhega + Save button. Compile bina unlock ke bhi chalta hai.

CODE EDITOR (v2.1): VS Code jaisa colour (CodeMirror, cm/ folder — offline). Line number, bracket match, Ctrl-F find, Ctrl-G line par jao, Ctrl-S save.
Compile error -> wahi line RED + gutter me laal dot + neeche error message; cursor us line par; agla compile par clear.
cm/ folder ui.html ke saath hi rakho (exe me build_exe.bat khud daal deta hai).

v2.2 — PLANTS, SHIFT COUNT, JCI LOGIC
-------------------------------------
PLANTS: Header me "🏭 Plant" selector — EKC chuno to Dashboard grid, Code tab ki sketch list aur Firmware library sirf EKC ki dikhegi (JCI chuno to JCI ki).
  Sketch ka plant = code ka SITE_NAME; firmware ka plant = compile record / usi ID ki sketch (Firmware tab me Plant column se badal bhi sakte ho).
  "Sab plant" = sab kuch. Grid plant-wise group me.
  "🏭 Plants" button: naya plant add (naam likho), rename ("purana=naya"), delete ("-naam"). Har board card me plant select.
  Board ka plant nahi set ho to uska SITE_NAME (code) se auto; config.json me "plants" / "board_plant".
SHIFT: Machine box me "Shift" dropdown OFF / 2 / 3 + start times (SHIFT_COUNT). Dashboard Settings -> Shifts se bhi (flash nahi).
  OFF = shift card chhupa; 2 = A/B; 3 = A/B/C.
PINS & LOGIC -> neeche naya section (JCI logic):
  Status source: DI pins  /  PLC via PC script (URL + format 1 ABB / 2 spg03)   (STATE_FROM_PC)
  Reason lock: Lock relay CH1..CH8 (COM+NC pendant START ke series), Dashboard START/STOP hide   (OUT_LOCK_CH, DASH_NO_START)
  Remote START/STOP: mode on, RUN relay, STOP relay, start pulse (0 = hold), stop pulse; FEEDBACK role DI par (contactor aux)
  Cloud/network: board API push on/off, cloud control poll, payload ITSYBIZZ/EKC, Site name, WiFi on/off

v2.3 — RECTROFIT UNIVERSAL FIRMWARE + MACHINE SETUP TAB + OTA FIX
-----------------------------------------------------------------
EK FIRMWARE SAB MACHINES: firmware\UNIVERSAL_RECTROFIT.ino.bin (sketch: sketches\RECTROFIT_Universal, FW U1.0)
  Machine ka naam / ID / IP / sensors / count logic / status URL board ki memory me — code change ya compile kabhi nahi.

PEHLI BAAR (purana per-machine firmware wala board):
  1. Upar Board IP bharo -> Machine Setup tab -> "⬆ Universal firmware daalo" -> OTA tab -> UPLOAD OTA
     (Studio pehle board ka IP board me save karta hai, upload ke baad naam / ID / site copy karta hai — IP nahi badlega)
  2. Board wapas online -> Machine Setup -> "⬇ Board se padho" -> sensors / steps / status set karo -> "💾 Board par save"
  USB se bhi: Machine Setup me "USB" chuno (Port upar). merged.bin USB se = poori flash saaf (IP / settings gayab).

MACHINE SETUP TAB
  1 Machine  : ID, naam, site, board type, RUNNING par output DO, WiFi, Ethernet IP (khaali = DHCP), shifts
  2 Sensors  : DI1..DI8 har ek: COUNT sensor / E-STOP / POWER / unused, naam, 24 V ya 0 V active, debounce. 2, 3, 4, 7 — jitne chahiye.
  3 Count logic (steps): har step = sensors ka pattern  ● ON chahiye  ○ OFF chahiye  – koi bhi
      Example 3 proximity (Preset "Entry → Process → Exit"):
        Step 1 Entry   : S1 ●  S2 ○  S3 ○      (max 300 s me agla step)
        Step 2 Process : S1 ●  S2 ●  S3 ○      (max 900 s — 3 min process yahan)
        Step 3 Exit    : S1 ○  S2 ●  S3 ●      -> COUNT +1
      Count sirf tab jab saare steps ISI order me poore hon. Koi akela sensor (ya ulta order) kabhi count nahi badhata.
      Min s se pehle agla step = REJECTED. Max s tak agla step nahi = cycle cancel (incomplete). Studio galat logic par laal warning deta hai.
      "🧪 Logic test" = bina board sensors click karke dekho count kab badhta hai.
  4 Status   : "Local server URL se" — PC / server ka URL + JSON key (jaise status). "🔍 Test URL" value aur RUNNING/IDLE/STOPPED dikhata hai,
               keys ki list deta hai (click = key set). localhost / 127.0.0.1 board se nahi chalta — Test URL PC ka LAN IP wala URL deta hai
               ("Ye URL use karo"); PC firewall me us port ko allow karo. URL offline -> fallback (sensors / IDLE / STOPPED).
               E-STOP / POWER sensor sabse upar. Production count hamesha sensors ke sequence se, URL se kabhi nahi.
  5 Cloud    : API push (EKC / ITSYBIZZ format), WiFi hotspot
  Live bar   : har 1.5 s sensors ON/off, step, count, status source.   Profile save / load = ek machine ki setting doosre par.

OTA "Timeout / connect error" — WAJAH AUR FIX
  * Is PC ka network aur board ka network alag (jaise PC 192.168.1.x, board 192.168.2.x) -> board tak raasta hi nahi.
    "🔌 Network check" batata hai. PC ko plant LAN se jodo, ya OTA tab -> "Fleet server se OTA" (plant ka Ubuntu fleet server upload karta hai).
  * Purana firmware galat password par bhi "UPDATE OK" bolta tha — universal firmware ab 401 "galat OTA password" deta hai.

EK MACHINE = EK FILE (v2.3)
  machines\<ID>.json  (jaise machines\CNC01.json) — Machine Setup me "Board se padho" ya "Board par save" par apne aap
  ISI naam par overwrite hoti hai. Usi machine par kitni bhi baar kaam karo, file ek hi rahegi (latest setting + IP + time).
  ID badla (CNC01 -> CNC01A) to purani CNC01.json hat kar CNC01A.json banti hai.  "📁 Saved machines" list se koi bhi machine kholo
  -> uska IP upar lag jaata hai -> "Board par save" = wahi setting board par (board badla / reset hua to dobara).
  Firmware bhi ek hi naam: firmware\UNIVERSAL_RECTROFIT.ino.bin (dobara compile = wahi file overwrite). Purane per-machine code:
  firmware\<ID>_RECTROFIT.ino.bin (ek ID = ek file). Export / Import = doosre PC / backup ke liye copy.

DO BOARDS — upar "Board" dropdown
  Board 1 · ESP32-S3-POE-ETH-8DI-8DO  -> INPUT + OUTPUT: proximity sensors DI1-DI8 (count sequence) + DO1-DO8 transistor output
                                         Firmware: firmware\UNIVERSAL_RECTROFIT.ino.bin  (Machine Setup tab se sab setting)
  Board 2 · ESP32-S3-ETH-8DI-8RO      -> RELAY: machine ON/OFF — CH1 relay pendant START (green) ke series me = reason aane tak START lock
                                         Firmware: firmware\CBR-01_RECTROFIT.ino.bin  (sketches\CBR01_Production_Counter, settings Dashboard / Code tab)
  Board chunte hi USB Flash aur OTA tab me usi board ka firmware apne aap lag jaata hai.

LIVE MONITOR tab (v2.3)
  Board connect karo (upar Board IP = LAN, ya Port = USB) -> "Live Monitor" tab -> apne aap start.
  DI1-DI8 tiles: sensor active = hari light (E-STOP laal, POWER peeli), kitni baar ON hua, aakhri change kab, terminal par 24V/0V.
  DO1-DO8 (Board 1) / CH1-CH8 (Board 2) output ON/off.  Timeline graph (10 s - 2 min): har sensor ka ON/OFF, COUNT par hari "+1" line.
  Log: har sensor change millisecond time ke saath + [SEQ] COUNT / REJECTED.  "Log save" = txt file.
  Universal firmware U1.1+: /api/live se har pulse (chhota 20-40 ms bhi) board ke time ke saath — koi miss nahi.
  Purana firmware (U1.0 / CBR01 / CNC01): /api/data se (poll ke beech ka bahut chhota pulse miss ho sakta hai) — Universal U1.1 daalo.

U1.2 — IDLE me count nahi
  Sensor detection hamesha Live Monitor me dikhega (IDLE / STOPPED me bhi).
  Status URL se aata ho aur poore cycle me machine ek baar bhi RUNNING nahi hui -> cycle complete hone par bhi count NAHI
  (log: "Machine IDLE -> cycle ignored, no count").  Cycle ke beech RUNNING thi aur Exit par IDLE ho gayi -> count hoga.
  URL offline / status sensors se -> pehle jaisa (cycle = count).

COM PORT (v2.3, 18-12-2026)
  Upar Port ke paas: "COM3: free" ya "🔌 COM3: Studio ke paas".  "⏏ Port chhodo" = Studio port chhod deta hai
  (Live / Setup / Dashboard apne aap dobara nahi kholte) -> ab esptool / Arduino / koi aur program flash kar sakta hai.
  Terminal tab ka Connect / Disconnect ab asli haal dikhata hai.
  Live Monitor tab kholne par USB port tabhi liya jata hai jab "▶ Live start" dabao (ya port pehle se Studio ke paas ho).
  Port kholne par board ab RESET nahi hota (pehle DTR/RTS se reboot hota tha -> aakhri ~1 min ka count ja sakta tha).

LIVE MONITOR se board par (U1.3)
  Har DI tile par "⇅ 24V = ON" / "⇅ 0V = ON" button: click = us sensor ka signal ulta (NC sensor / ulta signal) -> SIRF ABHI ke liye board par lagta hai.
  "💾 Board me save" = ⇅ wali setting board ke flash me pakki (restart ke baad bhi). Save na kiya to button amber chamakta hai,
     aur board restart par purani setting wapas aa jaati hai. (Purana firmware U1.2 network par ⇅ ko turant pakka save kar deta tha.)
  "Sensor ginti 0" = har sensor ki ON-ginti (15x jaisa) 0, board me bhi (U1.3 chahiye).
  "Count 0" = board ka production Count + aaj ki ginti 0 (confirm ke baad, wapas nahi aati).
  "Clear" = sirf screen ka log / graph saaf (board me kuch nahi badalta).

================================================================================================================
v2.4 + UNIVERSAL U2.0 (18-12-2026) — BINA CODE LIKHE PURA CONTROL (Machine Setup tab)
  Sab kuch Machine Setup se: "Board se padho" -> badlo -> "Board par save". Firmware U2.0 chahiye
  (purane firmware par Studio batata hai "Universal firmware daalo"; baaki setting phir bhi save ho sakti hai).

  1. RULES (card 8) — "AGAR ___ (aur ___) itni der sach -> TO ___" (16 rule tak)
     AGAR: DI ON/OFF, RUNNING/IDLE/STOPPED, step, cycle chal raha, ⚡ count hua, ⚡ har N piece, ⚡ reject,
           ⚡ adhoora cycle, target poora, ⚡ batch poora / batch full, koi alarm / khaas alarm, operator call,
           E-STOP, power cut, reason baaki, ⚡ shift badli, hamesha.   "aur / ya / lekin nahi" se 2 condition.
     TO:   DO ON, DO pulse (s), DO blink (x0.1 s), DO zabardasti OFF, saare DO OFF, alarm dikhao (naam),
           count roko, batch reset, reject +1, beep, downtime reason lagao, DO set (latch) / reset.
     Timer: "Itni der" = on-delay (s),  "Off-delay" = condition hatne ke baad bhi itni der chalu.
     ⚡ = pal bhar ka event: iske saath Pulse lo ya Off-delay do.
     "+ Rule" ya "Taiyaar rule jodo" (14 template: Hari/Peeli/Laal light, hooter, har 50 piece pulse, target, batch, door...).
     Jis DO par rule laga hai woh sirf rule chalata hai (Live / dashboard se haath se ON nahi hoga).
     "Abhi" column me hara dot = board par woh rule is waqt chal raha hai.
  2. RULE TEST (bina machine): Rules ke neeche "Rule test" kholo -> DI / RUNNING / step / alarm / ⚡ event click karo,
     dekho kaunsa DO ON hota hai — board ko kuch nahi bhejta.
  3. TARGET · BATCH · OEE (card 6): shift target, batch size (poora hone par auto naya batch ya "full" rukna),
     ideal cycle (s) -> OEE = Availability x Performance x Quality. STOPPED = planned off (OEE me nahi ginta).
  4. ALARMS (card 7): sensor atka (s), RUNNING me count nahi (min), cycle bahut lamba (s), lagatar N adhoore cycle,
     buzzer, E-STOP par saare DO OFF.  Alarm Live Monitor (laal patti), board dashboard aur API me jaata hai.
  5. DI BUTTONS (Sensors card me "Kaam"): Batch reset, Count 0 (3 s dabake rakho), Reject +1, Operator call (dabao = on/off),
     Downtime reason (DI ka naam hi reason banta hai; sirf jab machine RUNNING na ho).
  6. GOOD / REJECT: Live Monitor me "✖ Reject +1", "↻ Batch reset", "📣 Call" button. Good = count - reject.
     Cycle time avg / min / max bhi.
  7. LINE B (card 3B): ek board par doosri line — DI ka Kaam = "Line B sensor". Line B ki apni steps, apni ginti.
     Target / batch dono line milake ginte hain.
  8. API me naye field (purane wahi rahe): GOOD_COUNT, MANUAL_REJECT, OEE, TARGET, BATCH_*, ALARMS, LINE_B_* ...
  DHYAN: asli E-STOP / safety hamesha hardwired rakho — rules uski jagah nahi.  DO ka current limit board ke hisaab se.
  Board 2 (8DI-8RO, CBR01 code) me rules nahi — rules chahiye to us par bhi Universal firmware daalna padega.

================================================================================================================
v2.5 + UNIVERSAL U2.1 (19-12-2026) — PLC JAISA: wahi AGAR / TO table, PLC ki saari cheezein
  Card 8 "PLC Rules". Ab 24 rule. Firmware U2.1 chahiye (purane par Studio naye rule bhejta hi nahi — batata hai).

  1. PLC BAR
     ▶ RUN / ■ STOP     STOP = saare rules band + SAARE DO OFF (RUNNING light bhi). Production count chalta rehta hai.
                        Board restart ke baad bhi STOP hi rahega jab tak RUN na dabao.
     ⬇ Download         PC -> Board (wahi "Board par save"). Saare rules ek saath badalte hain; chalta count cycle nahi tootta.
     ⬆ Upload           Board -> PC (wahi "Board se padho"). Screen ke badlav mitne se pehle poochta hai.
     ⇄ Compare          board aur screen me kya alag hai — line by line. Kuch save nahi karta.
     👁 Online          sach condition hari, timer kitna hua, rule kitni baar chala (×N). "≠ board" = screen par badla, board par purana.

  2. MEMORY BIT  M0-M15   ek rule ON kare, doosra padhe. 2 se zyada condition aise jodo (template "3 condition ek saath").
     M ON (jab tak sach) · M SET / M RESET (latch) · M TOGGLE.  Restart / STOP par sab M OFF.
  3. COUNTER  C0-C7       "Counter +1", "Counter RESET", condition "Counter >= N". 9999 tak. Restart ke baad bhi yaad
                          (U2.2 se: badlav par turant save, max 10 s me ek baar).
  4. TIMER                Itni der = on-delay (TON) · Off-delay = TOF · DO pulse = TP. Timer ka natija M bit me bhi daal sakte ho.
  5. NAYE CONDITION       DI abhi ON hua / OFF hua (button ek baar) · DO ON / OFF · M ON / OFF · Counter >= N · Pehla scan
     NAYE KAAM            DO TOGGLE · M ... · Counter ...
  6. SCAN                 Saare rule scan ki shuruaat wali M / C value dekhte hain, badlav scan ke ant me — rule ka order farak nahi karta.
                          RESET hamesha SET se upar (Start aur Stop dono dabe = Stop).
  7. E-STOP               "E-STOP = saare DO OFF" ON ho to DO latch bhi hat jata hai: E-STOP chhodne par motor apne aap nahi chalti.
                          M bit nahi hatta (fault yaad rahe) — hatana ho to template "E-STOP -> M bit RESET".
  8. FORCE (wiring test)  "Force kholo" -> DI / DO / M / Counter haath se. DI force sirf rules ke liye: production count aur E-STOP
                          hamesha asli sensor se. E-STOP dabte hi DO force ON hat jata hai. Restart par saare force khatam.
                          Force OFF LOCKOUT NAHI HAI — machine par kaam karna ho to power kaato.
  9. PRODUCTION COUNT     ab bhi SIRF sensor sequence se +1. Rule ise rok sakta hai, badha nahi sakta.

  Asli E-STOP / safety hamesha hardwired. Yeh logic uski jagah nahi.
  USB: PLC run | stop | force di3 1 | force do2 0 | force di3 x | force clr | m 5 1 | c 2 0
  LAN: POST /api/plc  pw=<password>&cmd=<wahi>

================================================================================================================
v2.6 + UNIVERSAL U2.2 (21-12-2026) — PASSWORD, GINTI JALDI SAVE, CLOUD OFFLINE JAMA
  1. BOARD PASSWORD (har board ka apna)
     LAN / WiFi se in kaamon par password lagta hai: Count 0, history delete, Ethernet IP, WiFi, reboot, DO ON/OFF,
     shift time / shift reset, pressure, reason list, ghadi (sirf jab ghadi chal rahi ho), config save, PLC / Force, OTA.
     Bina password: dashboard dekhna, Reject +1 / Batch / Operator call, operator naam, downtime reason.
     USB cable par password nahi poochta (cable = board ke paas khade ho).
     5 baar galat password = 1 minute lock.
     Studio: Machine Setup -> card 5 -> "🔒 Board password" -> naya (6-32 akshar, bina space) -> "Password badlo".
       Default password (CHANGE_ME) laga ho to Studio warning deta hai. Studio har board (IP) ka password yaad rakhta hai;
       galat ho to wahi kaam karte waqt password poochta hai aur phir wahi kaam dobara karta hai.
       Bhool gaye? USB cable lagao -> Machine Setup (USB) -> naya password daalo -> "Password badlo" (purana nahi chahiye).
     Board dashboard: in button par password poochta hai, ek baar sahi daala to tab band hone tak yaad.
     Fleet server / purane script jo "CHANGE_ME" bhejte hain: board ka password badla to unme bhi naya daalo.
  2. GINTI JALDI SAVE
     Pehle har 60 s. Ab: ginti badli -> turant flash me (10 s me max ek baar, taaki flash jaldi ghise nahi).
     Machine 10 s se dheere chal rahi ho to har piece turant save. Tez machine par power jaye to max ~10 s ki ginti.
     State badla (RUNNING / IDLE / STOPPED), POWER sensor se power cut, restart / OTA se pehle -> turant save (shift ginti bhi).
     Shift ginti sirf badla hua hissa likhti hai (flash ki umar).
  3. CLOUD OFFLINE JAMA
     Net ya cloud server band ho to har record board par jama (apne time ke saath). Net aate hi purane pehle, phir naye.
     Baad me gaye record me "queued":1 hota hai (time purana). Server 4xx de (record galat) to woh record chhod deta hai.
     3 MB ke baad sirf event + har 15 min ek record; 4 MB par naya jama band (history ki jagah bachi rahe).
     Card 5: checkbox se band / chalu. "📦 Board par jama: N" dikhta hai, "Jama data hatao" se mitao.
     Purana bug theek: fail hua payload pehle hamesha wahi baar-baar bhejta tha.
  USB: CFGSET bpw=<naya> · APIQ (ginti) · APIQ CLR      LAN: POST /api/apiq pw=..&do=clr

================================================================================================================
v2.7 + UNIVERSAL U2.3 (21-12-2026) — GHANTE-WISE PRODUCTION, PART / RECIPE, MAINTENANCE / TOOL LIFE
  1. GHANTE-WISE PRODUCTION
     Board har ghante ki ginti (Line A + B), us ghante ka target aur RUNNING minute rakhta hai.
     Board dashboard -> "Ghante-wise production" card: is shift ke ghante, target vs bana, kam / zyada (lal = 80% se kam).
       "Poora din dikhao" = Shift A ke start se 24 ghante. TV par board ka IP khol do, apne aap update hota hai.
     Din = Shift A ke start se agle Shift A tak (raat ki shift ek hi din me). Din badle to us din ki file
       hour_dd_mm_yy.csv (History -> din -> "Ghante-wise CSV").
     Ghante ka target: Machine Setup card 6 "Ghante ka target" (0 = shift target / shift ke ghante), ya part ka apna.
     Cloud: EKC (fmt 2) me HOUR, HOUR_COUNT, HOUR_TARGET, HOURLY[24]; ITSYBIZZ (fmt 1) me hour, hourCount, hourTarget, hourly.
  2. PART / RECIPE (10 tak)
     Machine Setup card 7B: har part ka naam, ideal cycle, shift target, batch, ghante ka target (0 = card 6 wali value).
     Part kaise chune: board dashboard (Target card -> Part dropdown, bina password), DI button "Part agla"
       (Sensors table me DI ka kaam), ya Studio card 7B "Ye part lagao".
     Part badla = batch ginti 0, part ki ginti 0, log me likha. OEE / target / batch / ghante ka target us part ke.
     Cloud: PART, PART_NAME, PART_COUNT (fmt 1: part, partName, partCount). TARGET / BATCH_SIZE ab chalu part ke.
  3. MAINTENANCE / TOOL LIFE (4 tak)
     Machine Setup card 7C: naam, ginti kis par (Pieces = har count +1 · Running ghante = machine RUNNING rahe utne
       ghante), limit. Limit poori = alarm "Service due" (log + cloud turant). 90% par dashboard me peela.
     Kaam ho gaya: dashboard ya Studio me "Ho gaya" -> ginti 0 (password, log me likha). "Ginti kis par" badla = ginti 0.
     Hooter / tower light: PLC Rule "Koi bhi alarm -> DO".
     Cloud: MAINT_DUE, MAINT[{name,type,used,limit,due}] (fmt 1: maintDue, maint).
  Save: ghante / part / tool ki ginti har 60 s flash me (state badle / POWER sensor / restart par turant). Achanak
    power jaye to inki max ~1 min ki ginti ja sakti hai; mukhya production ginti pehle jaisi 10 s wali (flash ki umar).
  Purane field same hain, sirf naye jode. Board dashboard: Reject / Batch / Call button ab safed card par dikhte hain.
  USB: ACT part N (0 = koi nahi) · ACT part next · MNT RESET N (0-3) · NVS (settings memory kitni bhari)
  LAN: POST /api/act do=part&n=N (bina password) · POST /api/mnt pw=..&do=reset&i=N
  Purane firmware (U2.2 ya pehle) par Studio part / maintenance / ghante ka target nahi bhejta — pehle U2.3 daalo.

LIVE MONITOR → "🧠 Logic live" (Studio 2.7, 21-12-2026)
  Live start karte hi Graph ke neeche ek panel: board ke andar abhi kya chal raha hai, sab ek jagah, har 1–1.5 s:
  Board / code (firmware, Universal ya per-machine) · Machine ka haal · Production / OEE · Rules (PLC): har rule ka
  poora text, Shart 1 / 2 sach-jhooth, timer, kitni baar, abhi chal raha · M bits / Counters · Count logic steps ·
  Part / recipe · Ghante-wise · Maintenance · Shift · Cloud · Board ka log · board par saved saari settings ·
  Board ka poora data (jo bhi code /api/data me bhejta hai — CBR01 / purana code bhi; peela = abhi badla).
  Settings Live start par, har 30 s, Machine Setup me save ke baad aur board me setting badalte hi dobara padhi jaati hain.
  🔍 dhoondho = sirf woh card / field. Cloud key / password chhupe (••••). Panel band (▼) = ye extra data nahi maanga jata.

================================================================================================================
v2.8 + UNIVERSAL U2.4 (21-12-2026) — PHONE PAR ALERT (TELEGRAM + EMAIL)
  Board khud message bhejta hai (PC / Studio band ho tab bhi). Bas board ko internet chahiye (LAN ya WiFi).
  Studio -> Machine Setup -> card 9 "Phone par alert" -> setting -> "Board par save" -> "Test message bhejo".
  1. TELEGRAM (free, sabse aasaan)
     a) Phone me Telegram -> @BotFather -> /newbot -> naam do -> jo TOKEN mile (123456789:AA...) card 9 me likho.
     b) Apne naye bot ko phone se /start bhejo (group me chahiye to bot ko group me jodo, group me ek message bhejo).
     c) Card 9 -> "Chat ID dhoondho" (PC par internet chahiye) -> naam par click = Chat ID field me. 3 chat tak.
  2. EMAIL (Gmail)
     Google account -> Security -> 2-Step Verification ON -> "App passwords" -> 16 akshar ka password.
     Card 9: SMTP smtp.gmail.com, Port 465, Login email = woh Gmail, App password = 16 akshar, Kisko = 3 email tak.
     Asli Gmail password nahi chalega. Doosra server: port 465 (SSL) ya 587 (STARTTLS).
  3. KAB MESSAGE AAYEGA
     Machine X min se band (RUNNING nahi) + "phir chalu" (kitni der band rahi) · 0 = band.
     Alarm aaya / theek hua · E-STOP · bijli gayi / aayi · board chalu hua (wajah: power / OTA / crash).
     Ghante ki ginti target ke X% se kam (ghanta poora hone par) · Shift khatam = report (ginti, reject, OEE, part).
     PLC Rule ka naya action "📱 Phone par message (naam)" -> rule ka naam hi message (template: Operator call -> phone).
  4. SURAKSHA / LIMIT
     Token / password sirf board par rehta hai — Studio, dashboard, CFGGET, file me wapas kabhi nahi dikhta.
     Badalna ho to naya likho; hatana ho to sirf - likho aur save. Khaali chhoda = purana hi rahega.
     Ek hi alarm 5 min me dobara nahi; ghante me 40 se zyada alert nahi; net band ho to message board par
     ruke rehte hain (10 tak, 2 ghante tak), net aate hi jaate hain. Galat token / password = log me likha.
  Board dashboard: "Phone alert" panel (status, aakhri message, Test). Logic live: "Phone alert" card.
  USB: ALERT (status) · ALERT TEST · ALERT CLR     LAN: POST /api/alert pw=..&do=test|clr
  5. BOARD DHOONDHO (IP likhna nahi)
     Studio har 10 s network par poochhta hai "koi RECTROFIT board hai?" (UDP 48321) — U2.4 board 1-2 s me naam, ID,
       IP, MAC, firmware, haal bata deta hai. Upar "📡 N board" chip + "scan results" list; click = Board IP bhar jata hai.
       Poori list: chip par click (OTA tab -> LAN boards: IP, LAN / WiFi, firmware, MAC). "🆕 Naya board" = ID abhi NEW01.
     Scan LAN = abhi dhoondho (mile board grid me bhi). Koi U2.4 board na mile, ya Shift + Scan LAN = purana poora scan
       (20-30 s, U2.3 ya purane board bhi).
     IP badli (DHCP)? MAC wahi hai to Studio khud nayi IP le leta hai — Board IP, grid, plant, yaad wala password sab.
     USB par board laga ho to upar "🔌 USB: naam · LAN IP" — click = wahi IP Board IP me.
     Board chalu hone ka phone message (Telegram / Email) me bhi IP aati hai. /api/data me "mac" naya field.
     Sirf ek hi network (same router / switch) par chalta hai. Plant LAN (192.168.2.x) aur alag PC network ke beech
       router broadcast nahi jaane deta — wahan USB chip, phone message ya Fleet server.
  Purane firmware (U2.3 ya pehle) par Studio alert setting / "Phone par message" rule nahi bhejta — pehle U2.4 daalo.

================================================================================================================
v2.9 + UNIVERSAL U2.5 (22-12-2026) — PLC SE DATA (MODBUS TCP / RS485), IP TAKRAAV CHECK
  Board PLC se SIRF PADHTA hai (Modbus FC 1/2/3/4). PLC me kabhi kuch nahi likhta — PLC program / value safe.
  Production count hamesha sensors se hi (PLC sirf status, rules, alarm, dashboard, cloud ke liye).
  Studio -> Machine Setup -> card 10 "PLC link".
  1. JODNA
     Modbus TCP: board aur PLC ek hi switch / LAN me (D-Link switch), same network, ALAG IP.
       Jaise board 192.168.1.41, PLC 192.168.1.20, router 192.168.1.1. PLC me "Modbus TCP server" ON, port 502.
     RS485 (RTU): Board 1 ke RS485 A/B -> PLC ke A/B (+ GND common). Line ke dono sire par 120R (Board 1 me jumper).
       Baud / format (8N1 / 8E1 / 8O1 / 8N2) aur Slave ID PLC jaisa. RS232 PLC = RS232-RS485 converter lagao.
       Board 2 (8DI-8RO) par RS485 auto-direction maana hai — pehle bench par test karo.
  2. STUDIO ME SETTING (card 10)
     a) Link = Modbus TCP -> PLC IP + Port (502) -> "LAN me PLC dhoondho" (PC is LAN me ho to list aati hai, click = IP).
     b) "PLC IP check": board + PC dono se dekhta hai — IP par koi device hai? kisi aur ka MAC to nahi? port 502 khula?
        Card 1 me "IP check" = board ki nayi IP pehle se kisi aur ke paas to nahi (IP takraav).
        PLC IP = board IP / router IP ho to Studio save hi nahi karta (board bhi mana karta hai).
     c) Tag table (16 tag): Naam, Kahan (Coil / Input bit / Holding reg / Input reg), Address, Type, Scale, Unit,
        Neeche ≤ / Upar ≥ (seema). "PC se PLC padho (test)" = PC seedha PLC se padh kar dikhata hai — save se pehle check.
     d) "Board par save" -> "Board (live)" column me board ki padhi value.
     ADDRESS 0 SE GINO: PLC manual ka 40001 = Holding reg 0 · 40101 = 100 · 30001 = Input reg 0 · 00001 = Coil 0 · 10001 = Input bit 0.
     Register ka ek bit: 100.3 (type Bit apne aap). 32-bit / Float = 2 register; value ajeeb aaye to "Word ulta" tick.
     Scale: PLC 253 bheje aur asli 25.3 ho to × 0.1.
  3. KAHAN USE HOTA HAI
     Card 4 status "PLC tag se": tag ki value RUNNING / IDLE / STOPPED list se milti hai — list me NUMBER likho
       (jaise RUNNING = 1, IDLE = 0, STOPPED = 2). PLC offline ho to "URL / PLC offline ho to" wala status.
     Card 8 rules: AGAR "PLC tag ON / OFF / ≥ Upar / ≤ Neeche / PLC link toota" (simulator me bhi).
     Alarm "PLC se data nahi aa raha" (10 s) — card 10 me tick. Board dashboard: Settings -> "PLC link" panel.
     Cloud (card 10 me tick): EKC = "PLC_LINK":1, "PLC":{"Temp":25.3,...} · ITSYBIZZ = "plcLink":true, "plc":{...}
  4. TOOTE TO
     Ek tag galat (address / slave ID) ho to baaki tag chalte rehte hain; galti har tag ke aage likhi aati hai.
     PLC jawab na de to 2 timeout ke baad baaki tag us chakkar me chhode jaate hain (board atakta nahi, ginti nahi rukti).
  USB: MB · MB POLL · IPCHECK ip [port]      LAN: GET /api/mb[?cmd=poll] · GET /api/ipcheck?ip=..&port=..
  Purane firmware (U2.4 ya pehle) par Studio PLC setting / PLC rule nahi bhejta — pehle U2.5 daalo.

================================================================================================================
v3.0 + UNIVERSAL U2.6 (22-12-2026) — RECTROFIT CLOUD PORTAL SE JODNA + WARRANTY START PERMIT
  Board har 15 s portal ko live data bhejta hai (hello). Portal: super admin / engineer, badlav approve, warranty 1 saal.
  Studio -> Machine Setup -> card 11 "RECTROFIT Cloud". Portal: RECTROFIT_Cloud folder (README wahan).
  1. REGISTER (ek baar, naye board par)
     a) Portal wale PC par RECTROFIT_Cloud\START_PORTAL_LAN.bat (window me us PC ka IPv4, jaise 192.168.1.33).
     b) Card 11: Portal URL = http://192.168.1.33:8800  (127.0.0.1 / localhost NAHI — Studio rok deta hai).
     c) Factory key (portal -> super admin -> Factory / Serial) -> "☁ Cloud par register". Board password poochha jayega.
        Board ko SERIAL (RF26-...) milta hai. Board key sirf board par — Studio / machine file / portal me kabhi nahi dikhti.
        Wahi board dobara register = wahi serial, nayi key (purani key turant band).
        "is PC par yaad rakho" = factory key is PC ki Studio setting me (agli baar khaali chhodo).
  2. PORTAL
     Card aata hai -> super admin Company + Machine ID assign -> engineer token se login -> live data, setting mangao, badlav.
     Badlav = super admin approve -> board agli hello par lagata hai (Studio jaisi hi jaanch) -> "laga / aadha laga / nahi liya".
     Portal se kabhi nahi: board / WiFi password, API key, Telegram token, mail password, IP / WiFi, cloud setting.
  3. WARRANTY + START PERMIT
     Khatam (portal lock, ya board ki ghadi se — net na ho tab bhi): alarm "Warranty khatam - agla START band".
     CHALTI MACHINE BEECH ME KABHI NAHI RUKTI — RUNNING khatam hote hi permit DO OFF. Renew = agli hello (15 s) me chalu.
     30 / 7 / 1 din pehle phone par chetavni (card 9 chalu ho to) + board dashboard par patta (7 din se kam).
     Permit DO (card 11): khaali DO chuno (RUNNING batti wala nahi). Rules / manual / force / STOP / E-STOP isko nahi chhoote.
     WIRING: relay contact SIRF START push-button ke raaste me series me — RUN / self-hold / E-STOP chain me kabhi nahi.
       Seedha (default): DO ON = START chalu -> relay NO contact. Board band / bijli gayi = START band.
       Ulta (tick):      DO ON = START band  -> relay NC contact. Board band = START chalu.
     Lock ke dauran permit DO / ulta / serial nahi badalte.
  4. DEKHNA
     Card 11 live: Portal online / aakhri hello, machine, warranty din, permit. "↻ Abhi portal ko bhejo" = turant hello.
     Board dashboard: Settings -> "☁ RECTROFIT Cloud". Galti (jaise "board key galat") wahin likhi aati hai.
  USB: CLOUD · CLOUD HELLO      LAN: GET /api/cloud[?cmd=hello]
  Purane firmware (U2.5 ya pehle) par Studio cloud setting nahi bhejta — pehle U2.6 daalo.

================================================================================================================
UNIVERSAL U2.7 (22-12-2026) — PORTAL SE FIRMWARE (CLOUD OTA) + PORTAL ME STUDIO VIEW / LIVE
  Pehli baar har board me U2.7 isi Studio se: LAN -> OTA tab -> Universal firmware (firmware\UNIVERSAL_RECTROFIT.ino.bin).
  Uske baad har naya firmware RECTROFIT Cloud portal se (RECTROFIT_Cloud\README.txt -> "v0.3 + U2.7").
  - Board sirf hamari gupt key se sign hua firmware leta hai (SHA-256 + ECDSA signature). Galat = mana, purana chalta rahe.
  - Sirf tab jab machine RUNNING na ho aur koi cycle beech me na ho (60 s se). Download ke beech machine chali = ruk kar baad me.
  - Naya code 2 min theek na chale = purana wapas (rollback). OTA ke baad 2 min bijli mat kaato.
  - Portal par Studio view khula ho tab board har 2 s poora live data bhejta hai.
  - Cloud OTA ke beech LAN / ArduinoOTA upload ruka rehta hai (409).
  Sign: RECTROFIT\SIGN_FIRMWARE.bat par .bin khinch kar chhodo -> .bin.rfsig. firmware\ me U2.7 ki .rfsig pehle se bani hai.
  Sketch me 2 nayi file: fw_pubkey.h (public key), rollback.cpp. Purana U2.6: .bak\fw_U26\

================================================================================================================
v3.0.1 (22-12-2026) — USB FLASH KE BAAD BOARD KHUD CHALE
  Pehle: ESP32-S3 (Board 1 / Board 2) USB se flash ke baad kabhi-kabhi download mode me atak jaata tha —
  RGB LED band, serial chup, sirf chhoti laal power LED. Ab Studio flash / Erase / Chip info ke baad
  "watchdog reset" karta hai (esptool --after watchdog-reset), board seedha naya firmware chalata hai.
  Phir bhi RGB 5 s me na jale: board ka RST dabao, ya USB nikaal kar dobara lagao.
  Purana ESP32 / dusre chip: pehle jaisa hard reset. Purani exe: .bak\RECTROFIT_Studio.exe.v3.0_*

================================================================================================================
v3.1 (22-12-2026) — 🏭 FACTORY FIRMWARE DAALO (1 CLICK, NAYA BOARD) + FACTORY F1.1
  USB Flash tab ke sabse upar: "🏭 Factory firmware daalo". Naya board USB se lagao -> upar Port chuno -> button ->
  pakka? -> firmware\FACTORY_RECTROFIT (bootloader + partitions + app) Board 1 par. Version / signed button ke bagal me dikhta hai.
  "Pehle poori flash ERASE" tick ho to poora merged.bin + erase (serial / key / settings sab mitte).
  Flash ke baad LAN lagao -> board self-test karke portal "🏭 Naye board" me -> approve -> QR label -> apne aap universal OTA.
  FACTORY F1.1 (board par):
    - Hardware FAULT (flash / PSRAM / OTA jagah / file system / DO chip / RTC / LAN chip) = buzzer (3 lambi beep, phir har 30 s
      2 chhoti, approve tak) + LED laal jhapakti; portal par bhi laal patti + awaaz. USB serial "CHUP" = buzzer band.
    - LED jamuni = portal tak nahi pahuncha (URL / LAN dekho). Laal sthir = reject.
    - Portal par naya signed FACTORY firmware (F1.2 ...) = approval se pehle board khud update (SHA-256 + signature).
  Sketch: ..\RECTROFIT_Factory (copy: sketches\RECTROFIT_Factory). F1.0 bins: .bak\

================================================================================================================
v3.2 (22-12-2026) — HEADER ME "🏭 FACTORY TEST FIRMWARE" TAB
  Header ke aakhri (narangi) tab me naye board ka poora factory kaam ek jagah:
    - 🏭 Factory firmware daalo (Erase / Speed isi tab me). Flash ka log neeche; flash sahi hone ke 12 s baad self-test apne aap.
    - 📋 Self-test padho (USB): board se STATUS maang kar dikhata hai — Firmware, LAN, IP, MAC (label / tracing), Base MAC, Portal,
      haal (approval baaki / APPROVE / REJECT), serial + har test ✔ / ✖ / ⚠ / ℹ. Hardware FAULT = laal jhapakti patti.
      "har 4 s" tick = DI hand-test (DI ko COM se chhoo kar dekho; board 10 s me DI update karta hai).
    - 🔇 Buzzer chup (CHUP) · Portal URL board me set (URL http://...) — portal ka pata badle tabhi.
  USB Flash tab me ab sirf is tab ka rasta. Universal / machine wale board par self-test padhoge to "FACTORY jawab nahi" aayega.

================================================================================================================
v3.3 (23-12-2026) — ALL ENGLISH
  Studio (every tab, button, message and log), the board dashboard, the cloud portal and both firmwares are now in English.
    - Universal firmware U2.8 = U2.7 + English texts (same logic). firmware\UNIVERSAL_RECTROFIT.ino.bin + .rfsig (signed).
    - Factory firmware F1.2 = F1.1 + English texts. Serial command MUTE (CHUP still works). firmware\FACTORY_RECTROFIT.ino.*
    - The Factory Test tab reads both old (F1.1) and new (F1.2) self-test output.
    - Old boards (U2.7 / F1.1) still send some Hinglish words in their own messages until they get U2.8 / F1.2.
  Portal: upload UNIVERSAL_RECTROFIT.ino.bin + .rfsig (U2.8) and FACTORY_RECTROFIT.ino.bin + .rfsig (F1.2) in ⬆ Firmware (OTA).

================================================================================================================
v3.4 (23-12-2026) — USB PASSWORD (U2.9) · OTA PASSWORD REMEMBERED · USB LOCK (eFuse)
  Universal U2.9 (firmware\UNIVERSAL_RECTROFIT.ino.bin + .rfsig, signed):
    - USB changes need the board password (Save to board, Count 0, PLC RUN/STOP/Force, reboot, maintenance reset, sensor ⇅,
      alert test, cloud-queue clear, password change, IP/shift from the USB dashboard). Reading stays open (Live, Read from board,
      dashboard view, Reject +1 / batch / operator). Studio asks once and remembers it per board. USB stays open 10 min.
    - Forgot the password: (1) hold the board BOOT button 10 s while it runs -> 3 beeps, USB open 10 min, then set a new
      password in card 5; (2) super admin: portal -> machine page -> "USB unlock code" -> type the 6 digits in the Studio
      password box (works this hour + the next, once; board clock must be set); (3) erase + reflash (all settings lost).
    - Old boards (U2.8 and older) keep working over USB without a password.
  OTA password: typed once, kept in studio.json. Wrong password on OTA -> Studio asks, remembers it for that board (IP) and
    starts the OTA again. The Fleet server password is also remembered after the first good login.
  USB LOCK (eFuse) — Machine Setup card 5, USB cable only, U2.9+, own board password required:
    tick + Burn -> warning -> type the last 6 characters of the board MAC -> board password -> the BOARD itself burns
    DIS_DOWNLOAD_MODE + DIS_USB_JTAG + DIS_PAD_JTAG. FOREVER: no USB flash / erase / read (esptool, Arduino IDE, Studio USB
    Flash) and no JTAG, on this board. Studio over USB (with the password) and signed OTA keep working. Cannot be undone —
    test on a spare board first; after the lock a bad OTA cannot be repaired over USB. "⟳ Check (USB)" shows the state.

================================================================================================================
v3.5 (23-12-2026) — SIGNED LAN OTA (firmware U3.0)
  Firmware U3.0: the board takes a LAN OTA (Studio OTA tab, Fleet server, the board's /update page) only if the .bin is
    SIGNED with your key (same signature check as portal OTA). Knowing the board password is no longer enough to put
    foreign code on the board. Also refused over LAN: FACTORY firmware and any version older than U3.0 (an old U2.x
    would accept unsigned code again) — an older version only from the portal (super admin).
    Arduino IDE "network port" upload (ArduinoOTA) is removed in U3.0 — it cannot check a signature.
  Studio 3.5 OTA tab: under the firmware box it shows 🔏 signed / ✍ will be signed / ⚠ not signed.
    At upload Studio sends the .rfsig that is next to the .bin (UNIVERSAL_RECTROFIT.ino.bin.rfsig ships with Studio).
    No .rfsig, but this PC has the signing key (RECTROFIT\_FW_SIGN_KEY\) -> Studio signs it itself and writes the .rfsig.
    No .rfsig and no key -> for a U3.0+ board Studio stops BEFORE uploading and says why. A board that refuses the file
    answers HTTP 403 with the reason (signature / version) and keeps running its current firmware.
  First install of U3.0 on a U2.9 board: normal Studio OTA or portal OTA (U2.9 does not need the signature yet).
  Fleet server (rectrofit_fleet\server.py): updated to keep the .rfsig and send it with the OTA — copy the new server.py
    to the Fleet PC before using it with U3.0 boards.
v3.5.1 (23-12-2026) — firmware U3.1: API PUSH STATUS
  * Problem: the board dashboard showed a red "FAIL #6 HTTP -1 (queued)" and "Cloud: FAIL" in the office.
    Reason: the EKC API server (192.168.2.10:5000) is on the plant LAN; from the office LAN nothing reaches it
    (this PC cannot reach it either). Not a board fault. The RECTROFIT portal link was OK the whole time.
  * U3.1: "no connection at all" (HTTP -1..-11) is now amber "SERVER NOT REACHABLE - N saved on board", not FAIL.
    "FAIL #n HTTP code" now only = the server answered with an error (wrong key / URL / server fault).
    Records stay saved on the board and are sent by themselves, oldest first, when the server can be reached.
    Retry 30 s -> 60 -> 120 -> 240 -> max 5 min; at once again when the network / IP changes (moved to the plant LAN).
  * Dashboard: top shows "Portal: OK" and "EKC API: ..." separately; the side panel too. Settings explains the reason.
  * Studio 3.5.1: same dashboard for USB boards; Live tab card "API push" (was "Cloud push").
  * Install: portal -> Firmware (OTA) -> UNIVERSAL_RECTROFIT.ino.bin + .bin.rfsig (U3.1) -> tick machines -> Send,
    or Studio OTA (LAN, signed automatically). Office test data you do not want in the EKC server:
    Studio -> Machine Setup -> 5 Cloud / API push -> "Clear stored data" before installing at the plant.

v3.5.2 (23-12-2026) — FACTORY firmware F1.3: USB LOCK AT THE FACTORY + FULL BOARD HEALTH
  * firmware\FACTORY_RECTROFIT.ino.* = F1.3 (signed). 🏭 Factory Test Firmware tab -> Flash Factory firmware as before.
  * USB lock now happens in the factory, at approval: portal 0.8 -> 🏭 New boards -> card -> "🔒 Lock USB" (ticked by default)
    -> ✔ Approve. The board burns the eFuses right after it gets its serial + key, BEFORE the Universal OTA, and ONLY if all
    its hardware tests are OK (otherwise it refuses and the portal shows why). PERMANENT: after this the board can never be
    flashed / read / erased over USB again (Arduino IDE, esptool, Studio USB flash). Updates only by signed OTA.
    Studio USB serial (Factory Test STATUS, Universal with USB password) keeps working. Untick = board stays open.
    There is no serial command to lock — only the super admin on the portal.
  * Arduino OTA / web upload is not in the Factory firmware (and not in Universal U3.0+); the self-test shows it ("aota").
  * Self-test now 17 checks: flash, PSRAM (+64 KB memory test), OTA partition, file system, settings memory (NVS write/read),
    DO chip (register test — outputs are never switched), RTC, ADC, RAM, temperature, processor, LAN, last reset, DI,
    USB lock, Arduino OTA, portal. Factory Test tab shows every one with ✔ / ✖ / ⚠ / ℹ, plus a "USB lock" line.
  * Portal 0.8 shows the same "Board health" table on each new board, with what to do for every FAIL,
    and the lock state: 🔒 USB LOCKED (date) / 🔓 USB open / ✖ not done (reason). The QR history shows it too.
  * First real lock: only on a SPARE board, after the owner says yes.
