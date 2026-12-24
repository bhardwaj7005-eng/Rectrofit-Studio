#!/bin/bash
# RECTROFIT Fleet — Ubuntu install (ek baar chalao):  bash install.sh
set -e
cd "$(dirname "$0")"
echo "== 1/4 Python + packages"
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-venv python3-pip curl
python3 -m venv venv
./venv/bin/pip install -q --upgrade pip
./venv/bin/pip install -q flask requests pyserial esptool
sudo usermod -aG dialout $USER   # USB serial access (logout/login ke baad lagu)

echo "== 2/4 arduino-cli + ESP32 core (compile ke liye; 5-10 min, ~1.5 GB)"
if ! command -v arduino-cli >/dev/null 2>&1 && [ ! -x "$HOME/bin/arduino-cli" ]; then
  mkdir -p "$HOME/bin"
  curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR="$HOME/bin" sh
fi
CLI="$(command -v arduino-cli || echo $HOME/bin/arduino-cli)"
"$CLI" config init --overwrite >/dev/null
"$CLI" config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
"$CLI" core update-index
"$CLI" core install esp32:esp32@3.3.0
# config.json me cli ka path likho
python3 - "$CLI" <<'PY'
import json,sys,os
p="config.json"; c=json.load(open(p)) if os.path.exists(p) else {}
c["arduino_cli"]=sys.argv[1]; json.dump(c,open(p,"w"),indent=2)
PY

echo "== 3/4 systemd service (boot par auto start)"
sudo tee /etc/systemd/system/rectrofit-fleet.service >/dev/null <<UNIT
[Unit]
Description=RECTROFIT Fleet (ITSYBIZZ)
After=network-online.target
[Service]
User=$USER
WorkingDirectory=$(pwd)
ExecStart=$(pwd)/venv/bin/python server.py
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now rectrofit-fleet
sleep 2; systemctl --no-pager status rectrofit-fleet | head -5

echo "== 4/4 Done"
IP=$(hostname -I | awk '{print $1}')
echo
echo "  Open:  http://$IP:8090     (password: config.json -> CHANGE_ME)"
echo "  Bahar se: Tailscale install karo ->  curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up"
echo "            phir phone/laptop par Tailscale login -> http://<tailscale-ip>:8090"
