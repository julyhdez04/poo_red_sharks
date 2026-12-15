import time
from SistemaControl.paquete import PaqueteSensores


class EstacionMeteorologica:
    """Clase principal: guarda los nodos, los recorre en cada ciclo y transmite."""

    def __init__(self, bme, gps, uv, lora, intervalo_tx_ms=3000):
        self._bme = bme
        self._gps = gps
        self._uv = uv
        self._lora = lora
        self._intervalo_tx_ms = intervalo_tx_ms
        self._ultimo_tx = time.ticks_ms()

        self._nodos = [bme, gps, uv]

    def iniciar(self):
        for nodo in self._nodos:
            nodo.iniciar()
        self._ultimo_tx = time.ticks_ms()

    def ciclo(self):
        """Una vuelta del bucle principal. No bloquea."""
        for nodo in self._nodos:
            nodo.actualizar()

        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, self._ultimo_tx) >= self._intervalo_tx_ms:
            self._ultimo_tx = ahora
            self._transmitir()

    def _transmitir(self):
        if not self._bme.valido:
            print("BME280 sin lectura válida, no se transmite")
            return
        texto = PaqueteSensores.desde_sensores(
            self._bme, self._gps, self._uv).a_texto()
        ok = self._lora.enviar(texto.encode())
        print("TX", "ok" if ok else "FALLÓ", texto)
