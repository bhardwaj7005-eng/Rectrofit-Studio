/*
  Ethernet -> WiFi router for Waveshare ESP32-S3-POE-ETH-8DI-8DO

  Plug an Ethernet cable with internet into the RJ45 port. The board gets
  an address from your network (DHCP), creates a WiFi hotspot, and shares
  the internet with phones/laptops that join it (NAT, like a home router).

  Arduino IDE setup
    Boards package : "esp32 by Espressif Systems" version 3.1.0 or newer
    Board          : ESP32S3 Dev Module
    Flash Size     : 16MB (128Mb)
    PSRAM          : OPI PSRAM
    USB CDC On Boot: Enabled   (to see the log on the USB-C port)
    Serial Monitor : 115200 baud

  No extra libraries are needed.
*/

#include <WiFi.h>
#include <ETH.h>
#include <SPI.h>

// ---------------------------------------------------------------------
// CHANGE THESE
// ---------------------------------------------------------------------
#define AP_SSID        "Waveshare-Router"   // WiFi name people will see
#define AP_PASSWORD    "CHANGE_ME"       // at least 8 characters
#define AP_CHANNEL     6                    // 1, 6 or 11 are the usual choices
#define AP_MAX_CLIENTS 8                    // 1..10

// Network handed out to WiFi devices. Only change this if your wired
// network already uses 192.168.4.x (the two sides must be different).
IPAddress apIP(192, 168, 4, 1);
IPAddress apMask(255, 255, 255, 0);
IPAddress apLeaseStart(192, 168, 4, 2);

// DNS server given to WiFi devices. If your wired network blocks public
// DNS (some offices do), put your own DNS server's address here instead.
IPAddress apDNS(8, 8, 8, 8);

// ---------------------------------------------------------------------
// Board wiring (fixed on the ESP32-S3-POE-ETH-8DI-8DO, do not change)
// ---------------------------------------------------------------------
#define W5500_INT   12
#define W5500_MOSI  13
#define W5500_MISO  14
#define W5500_SCLK  15
#define W5500_CS    16
#define W5500_RST   39
#define W5500_ADDR  1
#define RGB_LED_PIN 38

static volatile bool ethHasIP = false;

// Blue only, so it looks the same whatever the LED's colour order is.
static void led(uint8_t brightness) {
  rgbLedWrite(RGB_LED_PIN, 0, 0, brightness);
}

static void onNetworkEvent(arduino_event_id_t event, arduino_event_info_t info) {
  switch (event) {
    case ARDUINO_EVENT_ETH_START:
      ETH.setHostname("waveshare-router");
      Serial.println("[ETH] started");
      break;

    case ARDUINO_EVENT_ETH_CONNECTED:
      Serial.println("[ETH] cable connected, asking for an address...");
      break;

    case ARDUINO_EVENT_ETH_GOT_IP:
      Serial.print("[ETH] online. IP ");
      Serial.print(ETH.localIP());
      Serial.print("  gateway ");
      Serial.print(ETH.gatewayIP());
      Serial.printf("  %u Mbps %s duplex\n", ETH.linkSpeed(), ETH.fullDuplex() ? "full" : "half");
      ethHasIP = true;
      WiFi.AP.enableNAPT(true);          // start sharing the internet
      Serial.println("[NAT] sharing internet over WiFi");
      break;

    case ARDUINO_EVENT_ETH_LOST_IP:
    case ARDUINO_EVENT_ETH_DISCONNECTED:
    case ARDUINO_EVENT_ETH_STOP:
      if (ethHasIP) {
        ethHasIP = false;
        WiFi.AP.enableNAPT(false);
      }
      Serial.println("[ETH] offline (cable unplugged or no address)");
      break;

    case ARDUINO_EVENT_WIFI_AP_START:
      Serial.printf("[WiFi] hotspot \"%s\" is up at ", AP_SSID);
      Serial.println(WiFi.AP.localIP());
      break;

    case ARDUINO_EVENT_WIFI_AP_STACONNECTED:
      Serial.printf("[WiFi] device joined  (%u connected)\n", WiFi.softAPgetStationNum());
      break;

    case ARDUINO_EVENT_WIFI_AP_STADISCONNECTED:
      Serial.printf("[WiFi] device left    (%u connected)\n", WiFi.softAPgetStationNum());
      break;

    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nEthernet -> WiFi router starting");

  led(0);
  Network.onEvent(onNetworkEvent);

  // 1) WiFi hotspot (the LAN side)
  WiFi.AP.begin();
  WiFi.AP.config(apIP, apIP, apMask, apLeaseStart, apDNS);
  WiFi.AP.create(AP_SSID, AP_PASSWORD, AP_CHANNEL, 0, AP_MAX_CLIENTS);
  if (!WiFi.AP.waitStatusBits(ESP_NETIF_STARTED_BIT, 2000)) {
    Serial.println("[WiFi] hotspot failed to start. Is the password at least 8 characters?");
  }
  delay(100);

  // 2) Wired Ethernet (the internet side), W5500 on SPI
  SPI.begin(W5500_SCLK, W5500_MISO, W5500_MOSI);
  if (!ETH.begin(ETH_PHY_W5500, W5500_ADDR, W5500_CS, W5500_INT, W5500_RST, SPI)) {
    Serial.println("[ETH] W5500 did not respond");
  }
}

void loop() {
  // Status light: solid blue = internet is being shared,
  //               blinking blue = hotspot is up but no Ethernet internet.
  static bool blink = false;
  blink = !blink;
  led(ethHasIP ? 40 : (blink ? 40 : 0));
  delay(500);
}
