from machine import Pin, I2C, UART

from config_hardware import (
    I2C_ID, PIN_I2C_SDA, PIN_I2C_SCL, I2C_FREQ,
    UART_ID, PIN_GPS_TX, PIN_GPS_RX, GPS_BAUDRATE,
    PIN_SENSOR_UV, PIN_LED_ROJO, PIN_LED_VERDE,
    INTERVALO_MS, OFFSET_UV_MV, USAR_LEDS
)

from Sensores.gps import GPS
from Sensores.sensor_bme280 import SensorBME280
from Sensores.sensor_gps import SensorGPS
from Sensores.sensor_uv import SensorUV
from Actuadores.led_indicador import LedIndicador
from SistemaControl.aplicacion import Aplicacion
from SistemaControl.estacion import EstacionMeteorologica


#CLASE HIJA: transmisor
class AppTransmisor(Aplicacion):

    def __init__(self):
        super().__init__()             # Constructor del padre
        self._i2c = None
        self._bme = None
        self._gps = None
        self._uv = None
        self._led_rojo = None
        self._led_verde = None

    #Sobreescribe los datos del trasmisor y los actualiza
    def _crear_hardware(self):
        self._i2c = I2C(I2C_ID, sda=Pin(PIN_I2C_SDA), scl=Pin(PIN_I2C_SCL), freq=I2C_FREQ)
        self._lora = self._crear_lora()

        #INSTANCIACIÓN DE OBJETOS y COMPOSICIÓN
        self._bme = SensorBME280(self._i2c)
        self._gps = SensorGPS(GPS(UART(UART_ID, baudrate=GPS_BAUDRATE,
                                       tx=Pin(PIN_GPS_TX), rx=Pin(PIN_GPS_RX))))
        self._uv = SensorUV(PIN_SENSOR_UV)
        self._uv.offset_mv = OFFSET_UV_MV

        #Dos objetos de la misma clase con distinto estado
        if USAR_LEDS:
            self._led_rojo = LedIndicador(PIN_LED_ROJO, "LED_ROJO")
            self._led_verde = LedIndicador(PIN_LED_VERDE, "LED_VERDE")

    #Sobreescribe los datos e inyecta las dependencias
    def _crear_estacion(self):
        return EstacionMeteorologica(self._bme, self._gps, self._uv, self._lora,
                                     INTERVALO_MS, self._led_rojo, self._led_verde)


#Entrada
app = AppTransmisor()
app.ejecutar()
