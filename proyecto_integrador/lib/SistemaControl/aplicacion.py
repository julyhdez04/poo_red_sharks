from machine import Pin, SPI
import time

from config_hardware import (
    SPI_ID, SPI_BAUDRATE, PIN_SPI_SCK, PIN_SPI_MOSI, PIN_SPI_MISO,
    PIN_LORA_CS, PIN_LORA_RST
)
from Actuadores.sx127x import SX127x


#Flujo de arranque de cualquier nodo (transmisor o receptor)
class Aplicacion:
    """Esqueleto de la aplicación. Las subclases deciden qué hardware
    y qué estación construyen. Es compartida por transmisor y receptor."""

    def __init__(self, pausa_ms=10):
        #ENCAPSULAMIENTO
        self._pausa_ms = pausa_ms
        self._estacion = None
        self._lora = None

    #Cada clase utiliza lo siguiente (MÉTODOS ABSTRACTOS)
    def _crear_hardware(self):
        raise NotImplementedError("_crear_hardware() lo define cada subclase")

    def _crear_estacion(self):
        raise NotImplementedError("_crear_estacion() lo define cada subclase")

    #MÉTODO PLANTILLA: el orden es fijo, los pasos los hace la subclase
    def iniciar(self):
        self._crear_hardware()
        self._estacion = self._crear_estacion()
        self._estacion.iniciar()

    def ejecutar(self):
        self.iniciar()
        while True:
            self._estacion.ciclo()
            time.sleep_ms(self._pausa_ms)

    #Reuso de clase para el LoRa: lo usan el transmisor y el receptor
    def _crear_lora(self):
        spi = SPI(SPI_ID, baudrate=SPI_BAUDRATE, polarity=0, phase=0,
                  sck=Pin(PIN_SPI_SCK), mosi=Pin(PIN_SPI_MOSI), miso=Pin(PIN_SPI_MISO))
        lora = SX127x(spi, cs=Pin(PIN_LORA_CS, Pin.OUT), rst=Pin(PIN_LORA_RST, Pin.OUT))
        print("LoRa listo")
        return lora
