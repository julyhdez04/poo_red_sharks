// Receptor LoRa (Ra-02, 433 MHz) para Arduino Nano, con LEDs indicadores de GPS
// Librería: "LoRa" de Sandeep Mistry (Administrador de bibliotecas)
//
// Ra-02  ->  Nano
// SCK    ->  D13   (con divisor de voltaje)
// MOSI   ->  D11   (con divisor de voltaje)
// MISO   ->  D12
// NSS    ->  D10   (con divisor de voltaje)
// RST    ->  D9    (con divisor de voltaje)
// DIO0   ->  D2
// 3.3V   ->  3.3V  (GND con GND)
//
// LEDs (cada uno con resistencia de 220 ohm en serie, cátodo a GND)
// LED verde (GPS con fix)  ->  D4
// LED rojo  (GPS sin fix)  ->  D5

#include <SPI.h>
#include <LoRa.h>

#define NSS_PIN  10
#define RST_PIN  9
#define DIO0_PIN 2

#define LED_FIX_PIN    4   // verde: GPS calibrado
#define LED_NOFIX_PIN  5   // rojo: GPS buscando señal

// Si pasan más de este tiempo sin paquetes válidos, se apagan ambos LEDs
const unsigned long TIMEOUT_ENLACE_MS = 10000;
unsigned long ultimoPaquete = 0;
bool hayEnlace = false;

void ledsGPS(bool fix) {
  digitalWrite(LED_FIX_PIN, fix ? HIGH : LOW);
  digitalWrite(LED_NOFIX_PIN, fix ? LOW : HIGH);
}

void ledsApagados() {
  digitalWrite(LED_FIX_PIN, LOW);
  digitalWrite(LED_NOFIX_PIN, LOW);
}

void setup() {
  Serial.begin(115200);

  pinMode(LED_FIX_PIN, OUTPUT);
  pinMode(LED_NOFIX_PIN, OUTPUT);
  ledsApagados();

  LoRa.setPins(NSS_PIN, RST_PIN, DIO0_PIN);

  if (!LoRa.begin(433E6)) {
    Serial.println(F("LoRa no inicia, revisa el cableado"));
    while (true);
  }
  // Mismos parametros que el emisor
  LoRa.setSpreadingFactor(7);
  LoRa.setSignalBandwidth(125E3);
  LoRa.setCodingRate4(5);
  LoRa.setPreambleLength(8);
  LoRa.setSyncWord(0x12);
  LoRa.enableCrc();

  Serial.println(F("Receptor LoRa listo, esperando datos..."));
}

void loop() {
  // Si se pierde el enlace con el emisor, apaga los LEDs
  if (hayEnlace && millis() - ultimoPaquete > TIMEOUT_ENLACE_MS) {
    hayEnlace = false;
    ledsApagados();
    Serial.println(F("Sin paquetes del emisor..."));
  }

  int tam = LoRa.parsePacket();
  if (!tam) return;

  String datos = "";
  while (LoRa.available()) datos += (char)LoRa.read();

  // Debe traer 11 campos separados por ';' (10 separadores)
  int separadores = 0;
  for (unsigned int i = 0; i < datos.length(); i++) {
    if (datos[i] == ';') separadores++;
  }
  if (separadores != 10) {
    Serial.print(F("Paquete invalido: "));
    Serial.println(datos);
    return;
  }

  // t;p;h;fix;lat;lon;alt;sats;hora;uv_mV;uv_indice
  String c[11];
  int ini = 0;
  for (int i = 0; i < 11; i++) {
    int fin = datos.indexOf(';', ini);
    if (fin < 0) fin = datos.length();
    c[i] = datos.substring(ini, fin);
    ini = fin + 1;
  }

  // Paquete válido: actualiza el estado del enlace y los LEDs
  ultimoPaquete = millis();
  hayEnlace = true;
  bool fix = (c[3] == "1");
  ledsGPS(fix);

  // Mismo formato que lee el panel HTML
  Serial.println(F("------------------------------"));
  Serial.print(F("Temperatura: ")); Serial.print(c[0]); Serial.println(F(" °C"));
  Serial.print(F("Presión:     ")); Serial.print(c[1]); Serial.println(F(" hPa"));
  Serial.print(F("Humedad:     ")); Serial.print(c[2]); Serial.println(F(" %"));
  Serial.print(F("UV:          indice ")); Serial.print(c[10]);
  Serial.print(F(" (")); Serial.print(c[9]); Serial.println(F(" mV)"));

  if (fix) {
    Serial.print(F("GPS: lat ")); Serial.print(c[4]);
    Serial.print(F(", lon "));    Serial.println(c[5]);
    Serial.print(F("     alt "));
    Serial.print(c[6].length() ? c[6] : String("None"));
    Serial.print(F(" m, satélites ")); Serial.print(c[7]);
    Serial.print(F(", "));
    Serial.println(c[8].length() ? c[8] : String("--"));
  } else {
    Serial.print(F("GPS: buscando señal... satélites: "));
    Serial.println(c[7]);
  }

  Serial.print(F("LoRa RSSI ")); Serial.print(LoRa.packetRssi());
  Serial.print(F(" dBm, SNR "));  Serial.print(LoRa.packetSnr());
  Serial.println(F(" dB"));
}
