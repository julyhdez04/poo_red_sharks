"""Reglas de alarma del dashboard. Solo avisan cuando algo cambia, para no llenar la bitácora."""

ALARMA = "alarma"
INFO = "info"


class GestorAlarmas:
    """Recibe lecturas y devuelve los mensajes (severidad, texto) que hay que registrar."""

    TEMP_ALTA_C = 40.0
    RSSI_DEBIL_DBM = -110
    TIMEOUT_ENLACE_S = 10          # mismo valor que usa el receptor Nano
    NIVELES_UV_PELIGROSOS = ("alto", "muy alto", "extremo")

    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self._fix = None
        self._nivel_uv = None
        self._temp_alta = False
        self._rssi_debil = False
        self._enlace_caido = False

    def evaluar(self, lectura):
        """Compara la lectura nueva con el estado anterior y devuelve los avisos."""
        avisos = []

        if self._enlace_caido:
            self._enlace_caido = False
            avisos.append((INFO, "Enlace LoRa restablecido"))

        if lectura.fix != self._fix:
            if lectura.fix:
                avisos.append((INFO, "GPS con fix ({} satélites)".format(lectura.satelites)))
            elif self._fix is not None:
                avisos.append((ALARMA, "GPS perdió el fix"))
            self._fix = lectura.fix

        nivel = lectura.nivel_uv
        if nivel != self._nivel_uv:
            if nivel in self.NIVELES_UV_PELIGROSOS:
                avisos.append((ALARMA, "Índice UV {:.1f}: nivel {}".format(lectura.uv_indice, nivel)))
            elif self._nivel_uv in self.NIVELES_UV_PELIGROSOS:
                avisos.append((INFO, "Índice UV regresó a nivel {}".format(nivel)))
            self._nivel_uv = nivel

        alta = lectura.temperatura >= self.TEMP_ALTA_C
        if alta != self._temp_alta:
            if alta:
                avisos.append((ALARMA, "Temperatura alta: {:.1f} °C".format(lectura.temperatura)))
            else:
                avisos.append((INFO, "Temperatura normal: {:.1f} °C".format(lectura.temperatura)))
            self._temp_alta = alta

        if lectura.rssi is not None:
            debil = lectura.rssi <= self.RSSI_DEBIL_DBM
            if debil != self._rssi_debil:
                if debil:
                    avisos.append((ALARMA, "Señal LoRa débil: {:.0f} dBm".format(lectura.rssi)))
                else:
                    avisos.append((INFO, "Señal LoRa recuperada: {:.0f} dBm".format(lectura.rssi)))
                self._rssi_debil = debil

        return avisos

    def revisar_enlace(self, segundos_sin_paquete):
        """Se llama cada segundo. Avisa una sola vez cuando se pierde el enlace."""
        if segundos_sin_paquete > self.TIMEOUT_ENLACE_S and not self._enlace_caido:
            self._enlace_caido = True
            return (ALARMA, "Sin paquetes desde hace {:.0f} s".format(segundos_sin_paquete))
        return None
