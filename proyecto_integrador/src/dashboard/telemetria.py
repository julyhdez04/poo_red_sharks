"""Modelo de datos y analizador de la telemetría de la estación meteorológica.

El receptor (Pico o Nano) imprime cada paquete LoRa como un bloque de texto.
ParserTelemetria lo convierte en un objeto Lectura. Se reutilizan PaqueteSensores
y nivel_uv del firmware (lib/), porque no dependen del módulo `machine`.
"""
import re
import sys
import time
from pathlib import Path

# proyecto_integrador/src/dashboard/telemetria.py  ->  proyecto_integrador/lib
_LIB = Path(__file__).resolve().parents[2] / "lib"
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))

from SistemaControl.paquete import PaqueteSensores  # noqa: E402
from SistemaControl.escala_uv import nivel_uv        # noqa: E402


class Lectura:
    """Una lectura completa de la estación remota más la calidad del enlace."""

    def __init__(self, paquete, rssi=None, snr=None, instante=None):
        self._paquete = paquete
        self._rssi = rssi
        self._snr = snr
        self._instante = instante if instante is not None else time.time()

    # ---------- propiedades de solo lectura ----------
    @property
    def temperatura(self):
        return self._paquete.t

    @property
    def presion(self):
        return self._paquete.p

    @property
    def humedad(self):
        return self._paquete.h

    @property
    def fix(self):
        return bool(self._paquete.fix)

    @property
    def latitud(self):
        return self._paquete.lat

    @property
    def longitud(self):
        return self._paquete.lon

    @property
    def altitud_gps(self):
        return self._paquete.alt

    @property
    def satelites(self):
        return self._paquete.sats

    @property
    def hora(self):
        return self._paquete.hora

    @property
    def uv_indice(self):
        return self._paquete.uv_idx

    @property
    def uv_mv(self):
        return self._paquete.uv_mv

    @property
    def uv_presente(self):
        return self._paquete.uv_presente

    @property
    def nivel_uv(self):
        return nivel_uv(self._paquete.uv_idx)

    @property
    def rssi(self):
        return self._rssi

    @property
    def snr(self):
        return self._snr

    @property
    def instante(self):
        return self._instante

    @property
    def altitud_barometrica(self):
        """Altitud estimada con la presión (nivel del mar = 1013.25 hPa)."""
        if not self._paquete.p:
            return None
        return 44330.0 * (1 - (self._paquete.p / 1013.25) ** 0.1903)

    def resumen(self):
        rf = ""
        if self._rssi is not None:
            rf = "  RSSI {:.0f} dBm".format(self._rssi)
        return "T={:.1f} °C  P={:.1f} hPa  H={:.0f} %{}".format(
            self.temperatura, self.presion, self.humedad, rf)


class ParserTelemetria:
    """Reconoce línea por línea la salida del receptor y arma objetos Lectura.

    Formatos que entiende:
      * Receptor Pico (ReceptorLoRa.imprimir_serie): bloque de varias líneas
        que cierra con "LoRa RSSI ... dBm, SNR ... dB".
      * Receptor Nano (receptor_nano.ino): mismo bloque, con la línea de UV distinta.
      * Transmisor conectado directo: línea "TX ok t;p;h;fix;lat;lon;alt;sats;hora;uv_mv;uv_idx".
    """

    _RE_SEP = re.compile(r"^-{5,}")
    _RE_T = re.compile(r"^Temperatura:\s*(-?[\d.]+)")
    _RE_P = re.compile(r"^Presi.n:\s*([\d.]+)")
    _RE_H = re.compile(r"^Humedad:\s*([\d.]+)")
    _RE_GPS = re.compile(r"^GPS:\s*lat\s*(-?[\d.]+),\s*lon\s*(-?[\d.]+)")
    _RE_ALT = re.compile(r"^alt\s*(\S+)\s*m,\s*sat\S*\s*(\d+),\s*(.+)$")
    _RE_SIN_FIX = re.compile(r"^GPS:\s*buscando.*:\s*(\d+)")
    _RE_UV = re.compile(r"^.ndice UV:\s*(-?[\d.]+)")
    _RE_UV_SIN = re.compile(r"^.ndice UV:\s*sin")
    _RE_UV_NANO = re.compile(r"^UV:\s*indice\s*(-?[\d.]+)\s*\((-?[\d.]+)\s*mV\)")
    _RE_RF = re.compile(r"^LoRa RSSI\s*(-?[\d.]+)\s*dBm,\s*SNR\s*(-?[\d.]+)")
    _RE_TX = re.compile(r"^TX\s+(ok|FALL\S*)\s+(.+)$", re.IGNORECASE)
    _RE_INVALIDO = re.compile(r"^Paquete invalido", re.IGNORECASE)

    def __init__(self):
        self._lecturas = 0
        self._invalidos = 0
        self._reiniciar_bloque()

    @property
    def lecturas(self):
        return self._lecturas

    @property
    def invalidos(self):
        return self._invalidos

    def reiniciar_contadores(self):
        self._lecturas = 0
        self._invalidos = 0
        self._reiniciar_bloque()

    def _reiniciar_bloque(self):
        self._b = {"t": None, "p": None, "h": None, "fix": False, "lat": None,
                   "lon": None, "alt": None, "sats": 0, "hora": None,
                   "uv_idx": None, "uv_mv": None, "uv_presente": False}

    def procesar_linea(self, linea):
        """Devuelve (reconocida, lectura).

        reconocida: True si la línea es parte de la telemetría (así la interfaz
        decide si la muestra o no en la bitácora).
        lectura: un objeto Lectura cuando la línea completó un paquete; si no, None.
        """
        linea = linea.strip()
        if not linea:
            return True, None

        m = self._RE_TX.match(linea)
        if m:
            paquete = PaqueteSensores.desde_texto(m.group(2))
            if paquete is None:
                return True, None
            self._lecturas += 1
            return True, Lectura(paquete)

        if self._RE_INVALIDO.match(linea):
            self._invalidos += 1
            return False, None

        if self._RE_SEP.match(linea):
            self._reiniciar_bloque()
            return True, None

        b = self._b
        m = self._RE_T.match(linea)
        if m:
            b["t"] = float(m.group(1))
            return True, None
        m = self._RE_P.match(linea)
        if m:
            b["p"] = float(m.group(1))
            return True, None
        m = self._RE_H.match(linea)
        if m:
            b["h"] = float(m.group(1))
            return True, None
        m = self._RE_GPS.match(linea)
        if m:
            b["fix"] = True
            b["lat"], b["lon"] = float(m.group(1)), float(m.group(2))
            return True, None
        m = self._RE_ALT.match(linea)
        if m:
            b["alt"] = None if m.group(1) == "None" else float(m.group(1))
            b["sats"] = int(m.group(2))
            b["hora"] = None if m.group(3) == "--" else m.group(3)
            return True, None
        m = self._RE_SIN_FIX.match(linea)
        if m:
            b["fix"] = False
            b["sats"] = int(m.group(1))
            return True, None
        if self._RE_UV_SIN.match(linea):
            b["uv_presente"] = True
            b["uv_idx"] = None
            return True, None
        m = self._RE_UV.match(linea)
        if m:
            b["uv_presente"] = True
            b["uv_idx"] = float(m.group(1))
            return True, None
        m = self._RE_UV_NANO.match(linea)
        if m:
            b["uv_presente"] = True
            b["uv_idx"] = float(m.group(1))
            b["uv_mv"] = float(m.group(2))
            return True, None

        m = self._RE_RF.match(linea)
        if m:
            return True, self._cerrar_bloque(float(m.group(1)), float(m.group(2)))

        return False, None

    def _cerrar_bloque(self, rssi, snr):
        b = self._b
        if b["t"] is None or b["p"] is None or b["h"] is None:
            self._reiniciar_bloque()
            return None
        paquete = PaqueteSensores(
            b["t"], b["p"], b["h"], b["fix"], b["lat"], b["lon"], b["alt"],
            b["sats"], b["hora"], b["uv_mv"], b["uv_idx"], b["uv_presente"])
        self._reiniciar_bloque()
        self._lecturas += 1
        return Lectura(paquete, rssi, snr)
