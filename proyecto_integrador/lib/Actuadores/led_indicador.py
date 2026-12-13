from machine import Pin
from Actuadores.actuador_base import ActuadorBase


class LedIndicador(ActuadorBase):
    """LED con tres estados: encendido, apagado o parpadeando (sin bloquear)."""

    def __init__(self, pin, id_nodo="LED", periodo_ms=500):
        super().__init__(id_nodo, periodo_ms)
        self._pin = Pin(pin, Pin.OUT)
        self._parpadeando = False

    @property
    def parpadeando(self):
        return self._parpadeando

    def iniciar(self):
        self.apagar()
        self._activar()

    def encender(self):
        self._parpadeando = False
        self._encendido = True
        self.aplicar_salida()

    def apagar(self):
        self._parpadeando = False
        self._encendido = False
        self.aplicar_salida()

    def parpadear(self):
        self._parpadeando = True

    def aplicar_salida(self):
        self._pin.value(1 if self._encendido else 0)

    def _ejecutar(self):
        # Cada vencimiento del intervalo es un "tic" del parpadeo.
        if self._parpadeando:
            self._encendido = not self._encendido
            self.aplicar_salida()

    def imprimir_serie(self):
        estado = "parpadeando" if self._parpadeando else ("on" if self._encendido else "off")
        print("[{}] {}".format(self._id, estado))
