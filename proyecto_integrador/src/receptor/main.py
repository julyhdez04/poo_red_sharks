from SistemaControl.aplicacion import Aplicacion
from SistemaControl.estacion_terrena import EstacionTerrena
from SistemaControl.receptor_lora import ReceptorLoRa


#CLASE HIJA: receptor (estación terrena)
class AppReceptor(Aplicacion):

    def __init__(self):
        super().__init__()             # Constructor del padre

    #Sobreescribe: el receptor solo necesita el radio LoRa
    def _crear_hardware(self):
        self._lora = self._crear_lora()       # método heredado, el mismo que usa el transmisor

    #Sobreescribe e inyecta las dependencias
    def _crear_estacion(self):
        return EstacionTerrena(ReceptorLoRa(self._lora))


#Entrada
app = AppReceptor()
app.ejecutar()
