from machine import Pin, I2C, UART, SPI
import time

# Configuración global de pines
from config_hardware import (
    I2C_ID, PIN_I2C_SDA, PIN_I2C_SCL, I2C_FREQ,
    UART_ID, PIN_GPS_TX, PIN_GPS_RX, GPS_BAUDRATE,
    SPI_ID, SPI_BAUDRATE, PIN_SPI_SCK, PIN_SPI_MOSI, PIN_SPI_MISO,
    PIN_LORA_CS, PIN_LORA_RST,
    PIN_SENSOR_UV, PIN_LED_ROJO, PIN_LED_VERDE,
    INTERVALO_MS, OFFSET_UV_MV, USAR_LEDS
)

# Módulos POO desacoplados
from Sensores.gps import GPS
from Sensores.sensor_bme280 import SensorBME280
from Sensores.sensor_gps import SensorGPS
from Sensores.sensor_uv import SensorUV
from Actuadores.sx127x import SX127x
from Actuadores.led_indicador import LedIndicador
from SistemaControl.estacion import EstacionMeteorologica

# ---------- Hardware ----------
i2c = I2C(I2C_ID, sda=Pin(PIN_I2C_SDA), scl=Pin(PIN_I2C_SCL), freq=I2C_FREQ)

# LoRa Ra-02 por SPI0
spi = SPI(SPI_ID, baudrate=SPI_BAUDRATE, polarity=0, phase=0,
          sck=Pin(PIN_SPI_SCK), mosi=Pin(PIN_SPI_MOSI), miso=Pin(PIN_SPI_MISO))
lora = SX127x(spi, cs=Pin(PIN_LORA_CS, Pin.OUT), rst=Pin(PIN_LORA_RST, Pin.OUT))
print("LoRa listo")

# ---------- Nodos ----------
bme = SensorBME280(i2c)
gps = SensorGPS(GPS(UART(UART_ID, baudrate=GPS_BAUDRATE, tx=Pin(PIN_GPS_TX), rx=Pin(PIN_GPS_RX))))
uv = SensorUV(PIN_SENSOR_UV)
uv.offset_mv = OFFSET_UV_MV

led_rojo = LedIndicador(PIN_LED_ROJO, "LED_ROJO") if USAR_LEDS else None
led_verde = LedIndicador(PIN_LED_VERDE, "LED_VERDE") if USAR_LEDS else None

# ---------- Estación ----------
estacion = EstacionMeteorologica(bme, gps, uv, lora, INTERVALO_MS,
                                 led_rojo, led_verde)
estacion.iniciar()

while True:
    estacion.ciclo()
    time.sleep_ms(10)
