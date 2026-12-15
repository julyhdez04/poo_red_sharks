from machine import Pin, I2C, UART, SPI
import time

from config_hardware import (
    I2C_ID, PIN_I2C_SDA, PIN_I2C_SCL, I2C_FREQ,
    UART_ID, PIN_GPS_TX, PIN_GPS_RX, GPS_BAUDRATE,
    SPI_ID, SPI_BAUDRATE, PIN_SPI_SCK, PIN_SPI_MOSI, PIN_SPI_MISO,
    PIN_LORA_CS, PIN_LORA_RST,
    PIN_SENSOR_UV, PIN_LED_ROJO, PIN_LED_VERDE,
    INTERVALO_MS, OFFSET_UV_MV, USAR_LEDS
)

from Sensores.gps import GPS
from Sensores.sensor_bme280 import SensorBME280
from Sensores.sensor_gps import SensorGPS
from Sensores.sensor_uv import SensorUV
from Actuadores.sx127x import SX127x
from Actuadores.led_indicador import LedIndicador
from SistemaControl.estacion import EstacionMeteorologica


#Flujo de arranque de cualquier nodo
class Aplicacion:
    """Esqueleto de la aplicación. Las subclases deciden qué hardware
    y qué estación construyen."""

    def __init__(self, pausa_ms=10):
        #ENCAPSULAMIENTO
        self._pausa_ms = pausa_ms
        self._estacion = None
        self._lora = None

    #Cada clase utiliza lo siguiente
    def _crear_hardware(self):
        raise NotImplementedError("_crear_hardware() lo define cada subclase")

    def _crear_estacion(self):
        raise NotImplementedError("_crear_estacion() lo define cada subclase")

    #El orden es fijo, siendo los pasos hechos por la subclase
    def iniciar(self):
        self._crear_hardware()
        self._estacion = self._crear_estacion()
        self._estacion.iniciar()

    def ejecutar(self):
        self.iniciar()
        while True:
            self._estacion.ciclo()   
            time.sleep_ms(self._pausa_ms)

    #Reuso de clase para los mismo LoRa
    def _crear_lora(self):
        spi = SPI(SPI_ID, baudrate=SPI_BAUDRATE, polarity=0, phase=0,
                  sck=Pin(PIN_SPI_SCK), mosi=Pin(PIN_SPI_MOSI), miso=Pin(PIN_SPI_MISO))
        lora = SX127x(spi, cs=Pin(PIN_LORA_CS, Pin.OUT), rst=Pin(PIN_LORA_RST, Pin.OUT))
        print("LoRa listo")
        return lora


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