class FiltroMediaMovil:
    """Media móvil de ventana fija."""

    def __init__(self, ventana=10):
        if ventana < 1:
            raise ValueError("La ventana debe ser de al menos 1 muestra.")
        self._ventana = ventana
        self._buf = []

    @property
    def promedio(self):
        """Promedio de la ventana (None si todavía no hay muestras)."""
        if not self._buf:
            return None
        return sum(self._buf) / len(self._buf)

    @property
    def muestras(self):
        return len(self._buf)

    def agregar(self, valor):
        self._buf.append(valor)
        if len(self._buf) > self._ventana:
            self._buf.pop(0)

    def reiniciar(self):
        self._buf = []
