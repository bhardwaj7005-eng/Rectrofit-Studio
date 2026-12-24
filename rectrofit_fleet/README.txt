RECTROFIT Fleet (ITSYBIZZ) — Ubuntu plant-PC server
====================================================
Saare RECTROFIT boards ek jagah: live status, har board ka dashboard/Settings remote se,
code edit + compile browser me, OTA deploy ek click me (ek ya saare boards).

INSTALL (Ubuntu PC jo boards ke LAN par hai, e.g. 192.168.2.10)
  1. ye folder PC par copy karo, e.g.  /home/<user>/rectrofit_fleet
  2. cd rectrofit_fleet && bash install.sh
     (python, flask, arduino-cli + ESP32 core 3.3.0, systemd service — boot par auto start)
  3. browser:  http://<pc-ip>:8090   password: CHANGE_ME  (config.json me badlo)

PEHLI BAAR
  Boards tab -> "Scan LAN" -> saare boards list me aa jayenge (card par click = us board ka poora dashboard)
  Code tab   -> "Upload .ino" (LATHE05 / CNC02 / ... har machine ka .ino) -> edit -> Compile -> .bin Firmware tab me
  Firmware   -> .bin chuno -> boards tick -> Deploy (OTA, 15 s me restart)

USB (server) TAB
  Board ko Ubuntu PC ke USB me lagao -> USB tab -> port chuno -> Firmware library se .bin -> FLASH  (remote desktop / VPN se, laptop nahi chahiye)
  Serial Monitor bhi wahin (PING, JSON, ETHCFG <ip> <gw>, REBOOT commands bhej sakte ho).
  Pehli baar: install.sh ne user ko 'dialout' group me daala — ek baar logout/login (ya reboot) zaroori.

FQBN (zaroori!)
  config.json / Code tab me FQBN Arduino IDE ke Tools menu jaisa hi rakho:
    USB CDC On Boot = Enabled  -> CDCOnBoot=cdc
    Flash Size      = 16MB     -> FlashSize=16M         (board ke hisaab se; Waveshare S3 = 16MB)
    Partition Scheme = 16M Flash (3MB APP/9.9MB FATFS) -> PartitionScheme=app3M_fat9M_16MB
    PSRAM = OPI PSRAM -> PSRAM=opi ;  USB Mode = Hardware CDC and JTAG -> USBMode=hwcdc
  (ye RECTROFIT firmware ke header me likhe IDE settings hain — default config.json me yahi hai)
  Options dekhne ke liye:  arduino-cli board details --fqbn esp32:esp32:esp32s3
  Galat partition scheme wala .bin OTA karne par board boot nahi karega -> phir USB se merged.bin flash (RECTROFIT Studio).

BAHAR SE ACCESS (ghar / office / mobile)
  Ubuntu PC:  curl -fsSL https://tailscale.com/install.sh | sh ; sudo tailscale up
  Phone/laptop par Tailscale app, same account -> http://<pc-tailscale-ip>:8090
  (Koi router port-forward nahi, encrypted. Free 100 devices.)

FILES
  config.json        port, password, ota_password, subnet, fqbn, arduino_cli path
  data/boards.json   board list        data/firmware/   .bin library
  data/sketches/     code (har save ka backup .bak/ me)   data/build/  compile output
  logs:  journalctl -u rectrofit-fleet -f
