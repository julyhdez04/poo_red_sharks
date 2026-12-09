from machine import Pin, I2C, UART, SPI
import time

from gps import GPS
from sx127x import SX127x
from sensor_bme280 import SensorBME280
from sensor_gps import SensorGPS
from sensor_uv import SensorUV
from led_indicador import LedIndicador
from estacion import EstacionMeteorologica

INTERVALO_MS = 3000
OFFSET_UV_MV = 0     # mV con el sensor tapado; ajusta al calibrar
USAR_LEDS = True     # LED rojo GP14 / verde GP15 (pon False si no los tienes conectados)

# ---------- Hardware ----------
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100000)

# LoRa Ra-02 por SPI0
spi = SPI(0, baudrate=1000000, polarity=0, phase=0,
          sck=Pin(18), mosi=Pin(19), miso=Pin(16))
lora = SX127x(spi, cs=Pin(17, Pin.OUT), rst=Pin(20, Pin.OUT))
print("LoRa listo")

# ---------- Nodos ----------
bme = SensorBME280(i2c)
gps = SensorGPS(GPS(UART(0, baudrate=9600, tx=Pin(0), rx=Pin(1))))
uv = SensorUV(26)                      # SIG -> GP26 (ADC0)
uv.offset_mv = OFFSET_UV_MV

led_rojo = LedIndicador(14, "LED_ROJO") if USAR_LEDS else None
led_verde = LedIndicador(15, "LED_VERDE") if USAR_LEDS else None

# ---------- Estación ----------
estacion = EstacionMeteorologica(bme, gps, uv, lora, INTERVALO_MS,
                                 led_rojo, led_verde)
estacion.iniciar()

while True:
    estacion.ciclo()
    time.sleep_ms(10)
