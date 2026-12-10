import time
from SistemaControl.paquete import PaqueteSensores


class EstacionMeteorologica:
    """Clase principal: guarda los nodos, los recorre en cada ciclo y transmite."""

    def __init__(self, bme, gps, uv, lora, intervalo_tx_ms=3000,
                 led_rojo=None, led_verde=None):
        self._bme = bme
        self._gps = gps
        self._uv = uv
        self._lora = lora
        self._intervalo_tx_ms = intervalo_tx_ms
        self._led_rojo = led_rojo
        self._led_verde = led_verde
        self._ultimo_tx = time.ticks_ms()

        self._nodos = [bme, gps, uv]
        if led_rojo is not None and led_verde is not None:
            self._nodos.append(led_rojo)
            self._nodos.append(led_verde)

    def iniciar(self):
        for nodo in self._nodos:
            nodo.iniciar()
        self._ultimo_tx = time.ticks_ms()

    def ciclo(self):
        """Una vuelta del bucle principal. No bloquea."""
        for nodo in self._nodos:
            nodo.actualizar()
        self._actualizar_indicadores()

        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, self._ultimo_tx) >= self._intervalo_tx_ms:
            self._ultimo_tx = ahora
            self._transmitir()

    def _actualizar_indicadores(self):
        if self._led_rojo is None or self._led_verde is None:
            return
        if self._gps.tiene_fix:
            self._led_verde.encender()
            self._led_rojo.apagar()
        else:
            self._led_verde.apagar()
            self._led_rojo.parpadear()

    def _transmitir(self):
        if not self._bme.valido:
            print("BME280 sin lectura válida, no se transmite")
            return
        texto = PaqueteSensores.desde_sensores(
            self._bme, self._gps, self._uv).a_texto()
        ok = self._lora.enviar(texto.encode())
        print("TX", "ok" if ok else "FALLÓ", texto)
