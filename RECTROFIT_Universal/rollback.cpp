// RECTROFIT Universal U2.7 - OTA rollback suraksha
// Arduino core (esp32-hal-misc.c) me ye weak function hai jo false deta hai = naya OTA code boot hote hi "pakka".
// Hum true dete hain: naya code tab tak "pakka" nahi jab tak 2 min theek na chale (RECTROFIT_Universal.ino -> cldLoop ->
// esp_ota_mark_app_valid_cancel_rollback). Usse pehle crash / restart = bootloader apne aap purana code chalata hai.
// (.ino me nahi rakha: Arduino ka preprocessor extern "C" function ko bigaad deta hai)
extern "C" bool verifyRollbackLater() { return true; }
