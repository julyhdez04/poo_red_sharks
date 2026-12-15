from SistemaControl.nodo_iot import NodoIoT
from SistemaControl.paquete import PaqueteSensores
from SistemaControl.escala_uv import nivel_uv


class ReceptorLoRa(NodoIoT):
    """Nodo de la estación terrena: escucha el radio LoRa, valida cada trama
    y la imprime por el puerto serie con el formato que leen el panel web
    y el dashboard de Tkinter.

    Hereda de NodoIoT, así que la estación lo trata igual que a un sensor:
    iniciar(), actualizar() e imprimir_serie().
    """

    def __init__(self, lora, intervalo_ms=10, id_nodo="LORA_RX"):
        super().__init__(id_nodo, intervalo_ms)
        #COMPOSICIÓN: el receptor "tiene un" radio SX127x (inyección de dependencias)
        self._lora = lora
        #ENCAPSULAMIENTO: último paquete válido y contadores del enlace
        self._paquete = None
        self._rssi = None
        self._snr = None
        self._recibidos = 0
        self._invalidos = 0
        print("[{}] creado (sondeo cada {} ms)".format(id_nodo, intervalo_ms))

    # ---------- get (solo lectura) ----------
    @property
    def paquete(self):
        return self._paquete

    @property
    def rssi(self):
        return self._rssi

    @property
    def snr(self):
        return self._snr

    @property
    def recibidos(self):
        return self._recibidos

    @property
    def invalidos(self):
        return self._invalidos

    # ---------- interfaz de NodoIoT (POLIMORFISMO) ----------
    def iniciar(self):
        self._lora.escuchar()
        self._activar()
        print("Receptor LoRa listo, esperando datos...")

    def _ejecutar(self):
        """Una consulta al radio. Si llegó una trama válida, la imprime."""
        r = self._lora.recibir()
        if r is None:
            return

        datos, rssi, snr = r
        try:
            texto = datos.decode()
        except Exception:
            self._invalidos += 1
            print("Paquete invalido:", datos)
            return

        paquete = PaqueteSensores.desde_texto(texto)
        if paquete is None:
            self._invalidos += 1
            print("Paquete invalido:", texto)
            return

        self._paquete = paquete
        self._rssi = rssi
        self._snr = snr
        self._recibidos += 1
        self.imprimir_serie()

    def imprimir_serie(self):
        pq = self._paquete
        if pq is None:
            print("[{}] sin paquetes".format(self._id))
            return

        # Mismo formato que leen el panel HTML y el dashboard de Tkinter
        print("-" * 30)
        print("Temperatura: {:.2f} °C".format(pq.t))
        print("Presión:     {:.2f} hPa".format(pq.p))
        print("Humedad:     {:.1f} %".format(pq.h))

        if pq.fix and pq.lat is not None and pq.lon is not None:
            print("GPS: lat {:.6f}, lon {:.6f}".format(pq.lat, pq.lon))
            print("     alt {} m, satélites {}, {}".format(
                "{:.1f}".format(pq.alt) if pq.alt is not None else "None",
                pq.sats, pq.hora or "--"))
        else:
            print("GPS: buscando señal... satélites: {}".format(pq.sats))

        if pq.uv_presente:
            if pq.uv_idx is not None:
                print("Índice UV: {:.1f} ({})".format(pq.uv_idx, nivel_uv(pq.uv_idx)))
            else:
                print("Índice UV: sin lectura")

        print("LoRa RSSI {} dBm, SNR {} dB".format(self._rssi, self._snr))
