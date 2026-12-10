from Sensores.sensor_base import SensorBase


class SensorGPS(SensorBase):
    """GPS NEO6VM2. Envuelve al lector NMEA (gps.GPS) como un nodo más.

    Su intervalo es corto porque hay que vaciar el buffer del UART seguido.
    Se considera válido en cuanto llegan bytes del módulo.
    """

    def __init__(self, lector, intervalo_ms=10, id_nodo="GPS"):
        super().__init__(id_nodo, intervalo_ms)
        self._gps = lector

    @property
    def tiene_fix(self):
        return bool(self._gps.fix and self._gps.lat is not None)

    @property
    def latitud(self):
        return self._gps.lat

    @property
    def longitud(self):
        return self._gps.lon

    @property
    def altitud(self):
        return self._gps.alt

    @property
    def satelites(self):
        return self._gps.sats

    @property
    def hora(self):
        return self._gps.hora

    def iniciar(self):
        self._activar()

    def leer(self):
        self._gps.update()
        return self._gps.bytes_recibidos > 0

    def imprimir_serie(self):
        if self.tiene_fix:
            print("[{}] fix  {:.6f}, {:.6f}  sats={}".format(
                self._id, self.latitud, self.longitud, self.satelites))
        else:
            print("[{}] buscando señal  sats={}".format(self._id, self.satelites))
