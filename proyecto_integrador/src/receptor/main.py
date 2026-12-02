from machine import Pin, SPI
import time

from sx127x import SX127x

# ---------- LoRa Ra-02 por SPI0 (mismos pines que el transmisor) ----------
spi = SPI(0, baudrate=1000000, polarity=0, phase=0,
          sck=Pin(18), mosi=Pin(19), miso=Pin(16))
lora = SX127x(spi, cs=Pin(17, Pin.OUT), rst=Pin(20, Pin.OUT))
lora.escuchar()
print("Receptor LoRa listo, esperando datos...")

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

    # t;p;h;fix;lat;lon;alt;sats;hora;uv_mv;uv_idx  (11 campos; 9 = firmware anterior sin UV)
    c = texto.split(";")
    if len(c) not in (9, 11):
        print("Paquete invalido:", texto)
        continue

    # Mismo formato que lee el panel HTML
    print("-" * 30)
    print("Temperatura: {} °C".format(c[0]))
    print("Presión:     {} hPa".format(c[1]))
    print("Humedad:     {} %".format(c[2]))

    if c[3] == "1":
        print("GPS: lat {}, lon {}".format(c[4], c[5]))
        print("     alt {} m, satélites {}, {}".format(
            c[6] or "None", c[7], c[8] or "--"))
    else:
        print("GPS: buscando señal... satélites: {}".format(c[7]))

    if len(c) == 11 and c[10]:
        i = float(c[10])
        nivel = "bajo" if i < 3 else "moderado" if i < 6 else "alto" if i < 8 else "muy alto" if i < 11 else "extremo"
        print("Índice UV: {} ({})".format(c[10], nivel))
    elif len(c) == 11:
        print("Índice UV: sin lectura")

    print("LoRa RSSI {} dBm, SNR {} dB".format(rssi, snr))
