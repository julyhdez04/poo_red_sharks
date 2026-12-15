# CLASE BASE ABSTRACTA: lector genérico de sentencias NMEA por UART

class LectorNMEA:
    """Lee un UART, acumula bytes y entrega líneas NMEA completas.
    Cada subclase decide QUÉ hacer con cada línea (_procesar)."""

    _MAX_BUFFER = 512   #atributo de CLASE (compartido por todos los objetos)

    def __init__(self, uart):
        #COMPOSICIÓN: el lector UART (inyección de dependencias)
        self._uart = uart
        #ENCAPSULAMIENTO: atributos privados por convención
        self._buffer = b""
        self._bytes_recibidos = 0

    @property
    def bytes_recibidos(self):
        return self._bytes_recibidos

    #MÉTODO ABSTRACTO: obliga a las subclases a implementarlo
    def _procesar(self, linea):
        raise NotImplementedError("_procesar() lo define cada subclase")

    #MÉTODO PLANTILLA: define el algoritmo fijo (leer -> separar -> procesar)
    #y delega el paso variable a _procesar() de la subclase (POLIMORFISMO)
    def update(self):
        """Acumula bytes y procesa solo líneas NMEA completas."""
        n = self._uart.any()
        if n:
            datos = self._uart.read(n)
            if datos:
                self._bytes_recibidos += len(datos)
                self._buffer += datos
        while b"\n" in self._buffer:
            linea, self._buffer = self._buffer.split(b"\n", 1)
            try:
                texto = linea.decode("ascii", "ignore").strip()
                if texto.startswith("$"):
                    self._procesar(texto)      # llamada polimórfica
            except Exception:
                pass                           # línea corrupta, se ignora
        if len(self._buffer) > self._MAX_BUFFER:
            self._buffer = b""

#CLASE HIJA: GPS (HERENCIA: GPS es un LectorNMEA)

class GPS(LectorNMEA):
    """Lector NMEA (GGA) por UART. Llama a update() seguido en el bucle."""

    def __init__(self, uart):
        super().__init__(uart)      #HERENCIA: reutiliza el constructor del padre
        #ENCAPSULAMIENTO: estado privado, se expone solo lectura con @property
        self._fix = False
        self._lat = None
        self._lon = None
        self._alt = None
        self._sats = 0
        self._hora = None

    #Propiedades de solo lectura (getters)
    @property
    def fix(self):
        return self._fix

    @property
    def lat(self):
        return self._lat

    @property
    def lon(self):
        return self._lon

    @property
    def alt(self):
        return self._alt

    @property
    def sats(self):
        return self._sats

    @property
    def hora(self):
        return self._hora

    #MÉTODO ESTÁTICO: pertenece a la clase pero no usa self ni estado.
    #Antes era una función suelta; ahora está dentro de la clase.
    @staticmethod
    def nmea_a_decimal(valor, hemisferio):
        if not valor:
            return None
        punto = valor.index(".")
        grados = int(valor[:punto - 2])
        minutos = float(valor[punto - 2:])
        dec = grados + minutos / 60
        if hemisferio in ("S", "W"):
            dec = -dec
        return dec

    #POLIMORFISMO (sobrescritura): implementa el método abstracto del padre
    def _procesar(self, linea):
        partes = linea.split(",")
        tipo = partes[0][3:]   # GGA, RMC, etc. (ignora GP/GN)
        if tipo == "GGA" and len(partes) > 9:
            self._fix = partes[6] not in ("", "0")
            self._sats = int(partes[7]) if partes[7] else 0
            if self._fix:
                self._lat = self.nmea_a_decimal(partes[2], partes[3])
                self._lon = self.nmea_a_decimal(partes[4], partes[5])
                self._alt = float(partes[9]) if partes[9] else None
            if partes[1]:
                t = partes[1]
                self._hora = "{}:{}:{} UTC".format(t[0:2], t[2:4], t[4:6])