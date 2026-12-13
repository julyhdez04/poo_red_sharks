class PaqueteSensores:
    """Paquete que viaja por LoRa. Un solo lugar define el formato (TX y RX).

    Texto: t;p;h;fix;lat;lon;alt;sats;hora;uv_mv;uv_idx   (11 campos)
    (el firmware anterior mandaba solo los primeros 9)
    """

    def __init__(self, t, p, h, fix, lat, lon, alt, sats, hora,
                 uv_mv=None, uv_idx=None, uv_presente=True):
        self.t = t
        self.p = p
        self.h = h
        self.fix = fix
        self.lat = lat
        self.lon = lon
        self.alt = alt
        self.sats = sats
        self.hora = hora
        self.uv_mv = uv_mv
        self.uv_idx = uv_idx
        self.uv_presente = uv_presente

    @classmethod
    def desde_sensores(cls, bme, gps, uv):
        con_fix = gps.tiene_fix
        return cls(
            bme.temperatura, bme.presion, bme.humedad,
            con_fix,
            gps.latitud if con_fix else None,
            gps.longitud if con_fix else None,
            gps.altitud if con_fix else None,
            gps.satelites, gps.hora,
            uv.milivoltios if uv.valido else None,
            uv.indice if uv.valido else None)

    def a_texto(self):
        lat = "{:.6f}".format(self.lat) if self.lat is not None else ""
        lon = "{:.6f}".format(self.lon) if self.lon is not None else ""
        alt = "{:.1f}".format(self.alt) if self.alt is not None else ""
        uv_mv = "{:.0f}".format(self.uv_mv) if self.uv_mv is not None else ""
        uv_idx = "{:.1f}".format(self.uv_idx) if self.uv_idx is not None else ""
        return "{:.2f};{:.2f};{:.1f};{};{};{};{};{};{};{};{}".format(
            self.t, self.p, self.h, 1 if self.fix else 0, lat, lon, alt,
            self.sats, self.hora or "", uv_mv, uv_idx)

    @classmethod
    def desde_texto(cls, texto):
        """Devuelve un PaqueteSensores, o None si el texto no es válido."""
        c = texto.split(";")
        if len(c) not in (9, 11):
            return None
        try:
            t, p, h = float(c[0]), float(c[1]), float(c[2])
            fix = c[3] == "1"
            lat = float(c[4]) if c[4] else None
            lon = float(c[5]) if c[5] else None
            alt = float(c[6]) if c[6] else None
            sats = int(c[7])
            uv_mv = float(c[9]) if len(c) == 11 and c[9] else None
            uv_idx = float(c[10]) if len(c) == 11 and c[10] else None
        except ValueError:
            return None
        return cls(t, p, h, fix, lat, lon, alt, sats, c[8] or None,
                   uv_mv, uv_idx, uv_presente=(len(c) == 11))
