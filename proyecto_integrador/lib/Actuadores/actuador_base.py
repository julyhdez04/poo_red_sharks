from SistemaControl.nodo_iot import NodoIoT


class ActuadorBase(NodoIoT):

    def __init__(self, id_nodo, intervalo_ms):
        super().__init__(id_nodo, intervalo_ms)
        self._encendido = False

    @property
    def encendido(self):
        return self._encendido

    def aplicar_salida(self):
        """Escribe en el hardware el estado actual."""
        raise NotImplementedError("aplicar_salida() lo define cada subclase")

    def _ejecutar(self):
        self.aplicar_salida()
