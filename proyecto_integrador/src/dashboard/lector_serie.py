"""Hilos que leen la telemetría sin congelar la interfaz de Tkinter.

La interfaz nunca toca el puerto: cada lector corre en su propio threading.Thread
y deja sus mensajes en una queue.Queue, que la interfaz vacía con after().
"""
import math
import threading

try:
    import serial
    from serial.tools import list_ports
except ImportError:                       # el modo demo funciona sin pyserial
    serial = None
    list_ports = None

from telemetria import nivel_uv


def listar_puertos():
    """Nombres de los puertos serie disponibles (vacío si falta pyserial)."""
    if list_ports is None:
        return []
    return [p.device for p in sorted(list_ports.comports())]


class LectorBase(threading.Thread):
    """Hilo secundario genérico. Las subclases deciden DE DÓNDE vienen las líneas.

    Mensajes que deja en la cola, como tuplas (lector, tipo, texto):
      "conectado"  el lector ya está recibiendo
      "linea"      una línea de texto de la estación
      "error"      algo falló (puerto ocupado, cable desconectado, etc.)
      "cerrado"    el hilo terminó (siempre es el último mensaje)
    """

    def __init__(self, cola):
        super().__init__(daemon=True)           # no impide cerrar el programa
        self._cola = cola
        self._detener = threading.Event()

    @property
    def detenido(self):
        return self._detener.is_set()

    def detener(self):
        self._detener.set()

    def _publicar(self, tipo, texto=""):
        self._cola.put((self, tipo, texto))

    #MÉTODO ABSTRACTO: cada subclase define su fuente de datos
    def _bucle(self):
        raise NotImplementedError("_bucle() lo define cada subclase")

    #MÉTODO PLANTILLA: el manejo de errores y el cierre son iguales para todos
    def run(self):
        try:
            self._bucle()
        except Exception as e:                  # noqa: BLE001
            self._publicar("error", str(e))
        finally:
            self._publicar("cerrado")


class LectorSerie(LectorBase):
    """Lee el puerto USB-serie de la Pico receptora con pyserial."""

    def __init__(self, cola, puerto, baudios=115200):
        super().__init__(cola)
        self._puerto = puerto
        self._baudios = baudios

    def _bucle(self):
        if serial is None:
            raise RuntimeError("Falta pyserial. Instálalo con: pip install pyserial")
        with serial.Serial(self._puerto, self._baudios, timeout=0.5) as ser:
            self._publicar("conectado", "{} @ {} baudios".format(self._puerto, self._baudios))
            while not self.detenido:
                bruto = ser.readline()          # regresa a los 0.5 s aunque no haya datos
                if bruto:
                    self._publicar("linea", bruto.decode("utf-8", "replace").rstrip("\r\n"))


class LectorSimulado(LectorBase):
    """Genera paquetes con el mismo formato que imprime el receptor.

    Sirve para probar el dashboard sin hardware y para ensayar la demostración.
    """

    def __init__(self, cola, periodo_s=2.0):
        super().__init__(cola)
        self._periodo_s = periodo_s

    def _bucle(self):
        self._publicar("conectado", "modo demo (datos simulados)")
        n = 0
        while not self.detenido:
            for linea in self._bloque(n):
                self._publicar("linea", linea)
            n += 1
            self._detener.wait(self._periodo_s)

    @staticmethod
    def _bloque(n):
        temp = 24.5 + 3.0 * math.sin(n / 8.0)
        pres = 848.6 + 1.5 * math.sin(n / 15.0)
        hum = 61.0 + 8.0 * math.sin(n / 11.0 + 1.0)
        uv = max(0.0, 5.5 + 4.0 * math.sin(n / 12.0))
        rssi = int(-82 + 6 * math.sin(n / 5.0))
        snr = 9.5 + 1.5 * math.sin(n / 7.0)
        sats = min(8, n // 2)

        lineas = ["-" * 30,
                  "Temperatura: {:.2f} °C".format(temp),
                  "Presión:     {:.2f} hPa".format(pres),
                  "Humedad:     {:.1f} %".format(hum)]
        if n >= 4:                              # los primeros paquetes simulan GPS sin señal
            seg = n * 2
            lineas.append("GPS: lat {:.6f}, lon {:.6f}".format(19.5432 + n * 0.00001, -96.9100))
            lineas.append("     alt {:.1f} m, satélites {}, 16:{:02d}:{:02d} UTC".format(
                1428.0, sats, (seg // 60) % 60, seg % 60))
        else:
            lineas.append("GPS: buscando señal... satélites: {}".format(sats))
        lineas.append("Índice UV: {:.1f} ({})".format(uv, nivel_uv(uv)))
        lineas.append("LoRa RSSI {} dBm, SNR {:.2f} dB".format(rssi, snr))
        return lineas
