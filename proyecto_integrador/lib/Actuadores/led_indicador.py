from machine import Pin
from Actuadores.actuador_base import ActuadorBase

# La herencia multinivel se maneja: LedIndicador → ActuadorBase → NodoIoT
class LedIndicador(ActuadorBase):

    def __init__(self, pin, id_nodo="LED", periodo_ms=500):
        super().__init__(id_nodo, periodo_ms)      # Herencia: reutiliza el constructor del padre
        # Composición: el LED "tiene un" objeto Pin
        # Encapsulamiento: atributos privados/protegidos
        self._pin = Pin(pin, Pin.OUT)
        self._parpadeando = False

    @property                                      # Propiedad (getter)
    def parpadeando(self):
        return self._parpadeando

    def iniciar(self):
        self.apagar()
        self._activar()                            # Método heredado de NodoIoT (reuso de código)

    # Métodos Públicos = interfaz de la clase (abstracción: el usuario no toca el pin)
    def encender(self):
        self._parpadeando = False
        self._encendido = True                     # Atributo heredado de ActuadorBase
        self.aplicar_salida()

    def apagar(self):
        self._parpadeando = False
        self._encendido = False
        self.aplicar_salida()

    def parpadear(self):
        self._parpadeando = True

    # Poliformismo (sobrescritura): implementación concreta del método abstracto del padre
    def aplicar_salida(self):
        self._pin.value(1 if self._encendido else 0)

    # Poliformismo (sobrescritura): cambia el comportamiento heredado de ActuadorBase._ejecutar
    def _ejecutar(self):
        if self._parpadeando:
            self._encendido = not self._encendido
            self.aplicar_salida()

    # Poliformismo
    def imprimir_serie(self):
        estado = "parpadeando" if self._parpadeando else ("on" if self._encendido else "off")
        print("[{}] {}".format(self._id, estado))   # >>> _id heredado de NodoIoT