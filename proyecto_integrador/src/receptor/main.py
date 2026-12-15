from config_hardware import PIN_LED_ROJO, PIN_LED_VERDE, USAR_LEDS
from Actuadores.led_indicador import LedIndicador
from SistemaControl.aplicacion import Aplicacion
from SistemaControl.estacion_terrena import EstacionTerrena
from SistemaControl.receptor_lora import ReceptorLoRa


#CLASE HIJA: receptor (estación terrena)
class AppReceptor(Aplicacion):

    def __init__(self):
        super().__init__()             # Constructor del padre
        self._led_rojo = None
        self._led_verde = None

    #Sobreescribe: el receptor necesita el radio LoRa y los LEDs de estado del GPS
    def _crear_hardware(self):
        self._lora = self._crear_lora()       # método heredado, el mismo que usa el transmisor

        #Dos objetos de la misma clase con distinto estado
        if USAR_LEDS:
            self._led_rojo = LedIndicador(PIN_LED_ROJO, "LED_ROJO")
            self._led_verde = LedIndicador(PIN_LED_VERDE, "LED_VERDE")

    #Sobreescribe e inyecta las dependencias
    def _crear_estacion(self):
        return EstacionTerrena(ReceptorLoRa(self._lora), self._led_rojo, self._led_verde)


#Entrada
app = AppReceptor()
app.ejecutar()
