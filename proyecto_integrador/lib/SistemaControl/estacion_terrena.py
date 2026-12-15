import time


class EstacionTerrena:
    """Clase principal del receptor: guarda los nodos y los recorre en cada ciclo.

    Es el equivalente de EstacionMeteorologica para el lado de tierra. Como trabaja
    con una lista de NodoIoT, agregar otro nodo (una pantalla, un buzzer) no obliga
    a cambiar el ciclo.

    Indicadores: LED verde fijo si el último paquete traía fix GPS, LED rojo fijo si no;
    si pasan timeout_enlace_ms sin paquetes válidos se apagan los dos.
    """

    def __init__(self, receptor, led_rojo=None, led_verde=None, timeout_enlace_ms=10000):
        self._receptor = receptor
        self._led_rojo = led_rojo
        self._led_verde = led_verde
        self._timeout_enlace_ms = timeout_enlace_ms
        self._ultimo_paquete = time.ticks_ms()
        self._recibidos_vistos = 0
        self._hay_enlace = False

        self._nodos = [receptor]
        if led_rojo is not None and led_verde is not None:
            self._nodos.append(led_rojo)
            self._nodos.append(led_verde)

    @property
    def receptor(self):
        return self._receptor

    def iniciar(self):
        for nodo in self._nodos:
            nodo.iniciar()

    def ciclo(self):
        """Una vuelta del bucle principal. No bloquea."""
        for nodo in self._nodos:        # POLIMORFISMO: se llama igual a cualquier nodo
            nodo.actualizar()
        self._actualizar_indicadores()

    def _actualizar_indicadores(self):
        ahora = time.ticks_ms()

        # Llegó un paquete válido nuevo: se refresca el enlace y los LEDs
        if self._receptor.recibidos != self._recibidos_vistos:
            self._recibidos_vistos = self._receptor.recibidos
            self._ultimo_paquete = ahora
            self._hay_enlace = True
            self._leds_gps(self._receptor.paquete.fix)

        # Se perdió el enlace con el emisor: se apagan los LEDs
        elif self._hay_enlace and time.ticks_diff(ahora, self._ultimo_paquete) > self._timeout_enlace_ms:
            self._hay_enlace = False
            self._leds_apagados()
            print("Sin paquetes del emisor...")

    def _leds_gps(self, fix):
        if self._led_rojo is None or self._led_verde is None:
            return
        if fix:
            self._led_verde.encender()
            self._led_rojo.apagar()
        else:
            self._led_verde.apagar()
            self._led_rojo.encender()

    def _leds_apagados(self):
        if self._led_rojo is None or self._led_verde is None:
            return
        self._led_verde.apagar()
        self._led_rojo.apagar()
