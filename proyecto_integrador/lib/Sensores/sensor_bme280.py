from Sensores.bme280 import BME280
from Sensores.sensor_base import SensorBase


class SensorBME280(SensorBase):
    """Temperatura, presión y humedad. driver BME280."""

    def __init__(self, i2c, intervalo_ms=1000, id_nodo="BME280"):
        super().__init__(id_nodo, intervalo_ms)
        self._i2c = i2c
        self._driver = None
        self._temperatura = None
        self._presion = None
        self._humedad = None

    @property
    def temperatura(self):
        return self._temperatura

    @property
    def presion(self):
        return self._presion

    @property
    def humedad(self):
        return self._humedad

    @property
    def altitud_barometrica(self):
        """Altitud estimada a partir de la presión (nivel del mar = 1013.25 hPa)."""
        if self._presion is None:
            return None
        return 44330.0 * (1 - (self._presion / 1013.25) ** 0.1903)

    def iniciar(self):
        direcciones = self._i2c.scan()
        print("Dispositivos I2C:", [hex(x) for x in direcciones])
        if 0x76 in direcciones:
            addr = 0x76
        elif 0x77 in direcciones:
            addr = 0x77
        else:
            raise OSError("No se encontró el BME280, revisa SDA/SCL")
        self._driver = BME280(self._i2c, addr)
        self._activar()

    def leer(self):
        self._temperatura, self._presion, self._humedad = self._driver.read()
        return True

    def imprimir_serie(self):
        if not self._valido:
            print("[{}] sin lectura".format(self._id))
            return
        print("[{}] {:.2f} C  {:.2f} hPa  {:.1f} %".format(
            self._id, self._temperatura, self._presion, self._humedad))
