from machine import ADC
from Sensores.sensor_base import SensorBase
from SistemaControl.escala_uv import nivel_uv
from SistemaControl.filtro_media_movil import FiltroMediaMovil


class SensorUV(SensorBase):
    """Módulo UV GUVA-S12SD en un pin ADC de la Pico (GP26 = ADC0).

    Conexión: VCC -> 3V3, GND -> GND, SIG -> GP26.
    """

    VREF_MV = 3300        # referencia del ADC de la Pico
    MUESTRAS = 16         # sobremuestreo por lectura (el ADC de la Pico tiende a tener ruido)
    MV_SATURADO = 3200    # arriba de esto algo está mal (corto / cable)

    def __init__(self, pin=26, intervalo_ms=200, ventana=10,
                 mv_por_indice=100.0, id_nodo="UV"):
        super().__init__(id_nodo, intervalo_ms)
        self._adc = ADC(pin)
        self._filtro = FiltroMediaMovil(ventana)
        self._mv_por_indice = float(mv_por_indice)
        self._offset_mv = 0.0

    # ---------- get / set ----------
    @property
    def milivoltios(self):
        """mV filtrados y sin offset (None si aún no hay lectura)."""
        return self._filtro.promedio

    @property
    def indice(self):
        """Índice UV filtrado (UVI ≈ mV / 100)."""
        mv = self._filtro.promedio
        return None if mv is None else mv / self._mv_por_indice

    @property
    def nivel(self):
        return nivel_uv(self.indice)

    @property
    def offset_mv(self):
        return self._offset_mv

    @offset_mv.setter
    def offset_mv(self, mv):
        """mV que da el sensor tapado (oscuridad total); se resta a cada lectura."""
        if mv < 0:
            raise ValueError("El offset no puede ser negativo.")
        self._offset_mv = float(mv)

    @property
    def factor(self):
        return self._mv_por_indice

    @factor.setter
    def factor(self, mv_por_indice):
        if mv_por_indice <= 0:
            raise ValueError("El factor debe ser positivo.")
        self._mv_por_indice = float(mv_por_indice)

    # ---------- nodo ----------
    def iniciar(self):
        self._filtro.reiniciar()
        self._activar()

    def leer(self):
        acum = 0
        for _ in range(self.MUESTRAS):
            acum += self._adc.read_u16()
        crudo = acum / self.MUESTRAS / 65535 * self.VREF_MV
        if crudo > self.MV_SATURADO:
            return False
        self._filtro.agregar(max(0.0, crudo - self._offset_mv))
        return True

    def imprimir_serie(self):
        if not self._valido:
            print("[{}] sin lectura (errores={})".format(self._id, self._errores))
            return
        print("[{}] {:.0f} mV  Indice={:.1f} ({})".format(
            self._id, self.milivoltios, self.indice, self.nivel))
