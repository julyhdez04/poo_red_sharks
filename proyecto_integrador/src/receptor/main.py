from machine import Pin, SPI
import time

# Configuración global de pines
from config_hardware import (
    SPI_ID, SPI_BAUDRATE, PIN_SPI_SCK, PIN_SPI_MOSI, PIN_SPI_MISO,
    PIN_LORA_CS, PIN_LORA_RST
)

# Módulos POO desacoplados
from Actuadores.sx127x import SX127x
from SistemaControl.paquete import PaqueteSensores
from SistemaControl.escala_uv import nivel_uv

# ---------- LoRa Ra-02 por SPI0 ----------
spi = SPI(SPI_ID, baudrate=SPI_BAUDRATE, polarity=0, phase=0,
          sck=Pin(PIN_SPI_SCK), mosi=Pin(PIN_SPI_MOSI), miso=Pin(PIN_SPI_MISO))
lora = SX127x(spi, cs=Pin(PIN_LORA_CS, Pin.OUT), rst=Pin(PIN_LORA_RST, Pin.OUT))
lora.escuchar()
print("Receptor LoRa listo, esperando datos...")


def mostrar(pq, rssi, snr):
    # Mismo formato que lee el panel HTML
    print("-" * 30)
    print("Temperatura: {:.2f} °C".format(pq.t))
    print("Presión:     {:.2f} hPa".format(pq.p))
    print("Humedad:     {:.1f} %".format(pq.h))

    if pq.fix and pq.lat is not None and pq.lon is not None:
        print("GPS: lat {:.6f}, lon {:.6f}".format(pq.lat, pq.lon))
        print("     alt {} m, satélites {}, {}".format(
            "{:.1f}".format(pq.alt) if pq.alt is not None else "None",
            pq.sats, pq.hora or "--"))
    else:
        print("GPS: buscando señal... satélites: {}".format(pq.sats))

    if pq.uv_presente:
        if pq.uv_idx is not None:
            print("Índice UV: {:.1f} ({})".format(pq.uv_idx, nivel_uv(pq.uv_idx)))
        else:
            print("Índice UV: sin lectura")

    print("LoRa RSSI {} dBm, SNR {} dB".format(rssi, snr))


# ---------- Bucle principal ----------
while True:
    r = lora.recibir()
    if r is None:
        time.sleep_ms(10)
        continue

    datos, rssi, snr = r
    try:
        texto = datos.decode()
    except Exception:
        print("Paquete invalido:", datos)
        continue

    paquete = PaqueteSensores.desde_texto(texto)
    if paquete is None:
        print("Paquete invalido:", texto)
        continue

    mostrar(paquete, rssi, snr)
