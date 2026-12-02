from machine import ADC
import time

# Escala de la OMS: (índice máximo del nivel, nombre)
NIVELES = ((2, "bajo"), (5, "moderado"), (7, "alto"), (10, "muy alto"))


class GUVA:
    """Módulo UV GUVA-S12SD en un pin ADC de la Pico (GP26 = ADC0).

    Conexión: VCC -> 3V3, GND -> GND, SIG -> GP26.
    Llama a update() seguido en el bucle: no bloquea, solo mide cuando
    ya pasó el intervalo.
    """

    VREF_MV = 3300        # referencia del ADC de la Pico
    MUESTRAS = 16         # sobremuestreo por lectura (la Pico es ruidosa)
    MV_SATURADO = 3200    # arriba de esto algo está mal (corto / cable)
    FALLAS_MAX = 5

    def __init__(self, pin=26, intervalo_ms=200, ventana=10, mv_por_indice=100.0):
        self._adc = ADC(pin)
        self._intervalo = intervalo_ms
        self._ventana = ventana
        self._mv_por_indice = mv_por_indice
        self._offset_mv = 0.0
        self._buf = []
        self._ultimo = time.ticks_ms()
        self._errores = 0
        self.mv = None        # milivolts filtrados (ya sin offset)
        self.valido = False

    # ---------- get / set ----------
    @property
    def indice(self):
        """Índice UV filtrado (UVI ≈ mV / 100) o None si no hay lectura."""
        if self.mv is None:
            return None
        return self.mv / self._mv_por_indice

    @property
    def nivel(self):
        i = self.indice
        if i is None:
            return None
        n = int(i)
        for tope, nombre in NIVELES:
            if n <= tope:
                return nombre
        return "extremo"

    @property
    def errores(self):
        return self._errores

    def set_offset(self, mv):
        """mV que da el sensor tapado (oscuridad total). Se resta a cada lectura."""
        self._offset_mv = max(0.0, float(mv))

    def set_factor(self, mv_por_indice):
        if mv_por_indice > 0:
            self._mv_por_indice = float(mv_por_indice)

    # ---------- lectura ----------
    def _medir_mv(self):
        acum = 0
        for _ in range(self.MUESTRAS):
            acum += self._adc.read_u16()
        return acum / self.MUESTRAS / 65535 * self.VREF_MV

    def update(self):
        if time.ticks_diff(time.ticks_ms(), self._ultimo) < self._intervalo:
            return
        self._ultimo = time.ticks_ms()

        crudo = self._medir_mv()
        if crudo > self.MV_SATURADO:
            self._errores += 1
            if self._errores >= self.FALLAS_MAX:
                self.valido = False
            return

        self._errores = 0
        self._buf.append(max(0.0, crudo - self._offset_mv))
        if len(self._buf) > self._ventana:
            self._buf.pop(0)
        self.mv = sum(self._buf) / len(self._buf)
        self.valido = True
