from SistemaControl.nodo_iot import NodoIoT


class SensorBase(NodoIoT):
    """Lectura periódica + control de fallas."""
    
    FALLAS_MAX = 5

    def __init__(self, id_nodo, intervalo_ms):
        super().__init__(id_nodo, intervalo_ms)
        self._errores = 0
        self._valido = False

    @property
    def errores(self):
        return self._errores

    @property
    def valido(self):
        """True si el sensor ya midió bien y no acumula fallas seguidas."""
        return self._valido

    def leer(self):
        """Cada sensor mide aquí. Devuelve True si la lectura es válida."""
        raise NotImplementedError("leer() lo define cada subclase")

    def _ejecutar(self):
        try:
            ok = self.leer()
        except OSError:           #ejemplo: el BME280 deja de contestar por I2C
            ok = False
        if ok:
            self._errores = 0
            self._valido = True
        else:
            self._errores += 1
            if self._errores >= self.FALLAS_MAX:
                self._valido = False
