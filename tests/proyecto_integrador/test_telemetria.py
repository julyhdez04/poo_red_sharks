"""Pruebas del analizador de telemetría y de las alarmas del dashboard."""
import unittest

import rutas  # noqa: F401  (configura sys.path)

from alarmas import ALARMA, INFO, GestorAlarmas
from telemetria import ParserTelemetria

BLOQUE_PICO = """\
------------------------------
Temperatura: 24.80 °C
Presión:     848.60 hPa
Humedad:     61.2 %
GPS: lat 19.543210, lon -96.910000
     alt 1428.0 m, satélites 7, 16:12:30 UTC
Índice UV: 3.3 (moderado)
LoRa RSSI -80 dBm, SNR 9.5 dB"""

BLOQUE_NANO = """\
------------------------------
Temperatura: 24.80 °C
Presión:     848.60 hPa
Humedad:     61.2 %
UV:          indice 3.3 (330 mV)
GPS: buscando señal... satélites: 3
LoRa RSSI -101 dBm, SNR 5.00 dB"""

LINEA_TX = "TX ok 24.80;848.60;61.2;1;19.543210;-96.910000;1428.0;7;16:12:30 UTC;330;3.3"


def lecturas_de(texto):
    parser = ParserTelemetria()
    return parser, [lec for linea in texto.splitlines()
                    for _, lec in [parser.procesar_linea(linea)] if lec is not None]


class PruebasParser(unittest.TestCase):

    def test_bloque_del_receptor_pico(self):
        parser, lecturas = lecturas_de(BLOQUE_PICO)
        self.assertEqual(len(lecturas), 1)
        lec = lecturas[0]
        self.assertAlmostEqual(lec.temperatura, 24.8)
        self.assertTrue(lec.fix)
        self.assertEqual(lec.satelites, 7)
        self.assertEqual(lec.nivel_uv, "moderado")
        self.assertEqual(lec.rssi, -80)
        self.assertEqual(parser.lecturas, 1)

    def test_bloque_del_receptor_nano(self):
        _, lecturas = lecturas_de(BLOQUE_NANO)
        lec = lecturas[0]
        self.assertFalse(lec.fix)
        self.assertEqual(lec.satelites, 3)
        self.assertAlmostEqual(lec.uv_indice, 3.3)
        self.assertAlmostEqual(lec.uv_mv, 330)

    def test_linea_tx_del_transmisor(self):
        _, lecturas = lecturas_de(LINEA_TX)
        self.assertEqual(len(lecturas), 1)
        self.assertAlmostEqual(lecturas[0].presion, 848.6)
        self.assertIsNone(lecturas[0].rssi)

    def test_dos_bloques_seguidos_no_se_mezclan(self):
        # el segundo bloque no trae UV: no debe heredar el UV del primero
        segundo = BLOQUE_PICO.replace("Índice UV: 3.3 (moderado)\n", "")
        _, lecturas = lecturas_de(BLOQUE_PICO + "\n" + segundo)
        self.assertEqual(len(lecturas), 2)
        self.assertTrue(lecturas[0].uv_presente)
        self.assertFalse(lecturas[1].uv_presente)

    def test_uv_sin_lectura(self):
        texto = BLOQUE_PICO.replace("Índice UV: 3.3 (moderado)", "Índice UV: sin lectura")
        lec = lecturas_de(texto)[1][0]
        self.assertTrue(lec.uv_presente)
        self.assertIsNone(lec.uv_indice)

    def test_bloque_incompleto_se_descarta(self):
        texto = "------------------------------\nTemperatura: 24.80 °C\nLoRa RSSI -80 dBm, SNR 9.5 dB"
        parser, lecturas = lecturas_de(texto)
        self.assertEqual(lecturas, [])
        self.assertEqual(parser.lecturas, 0)

    def test_paquete_invalido_se_cuenta_y_no_es_telemetria(self):
        parser = ParserTelemetria()
        reconocida, lectura = parser.procesar_linea("Paquete invalido: hola")
        self.assertFalse(reconocida)
        self.assertIsNone(lectura)
        self.assertEqual(parser.invalidos, 1)

    def test_lineas_ajenas_no_son_telemetria(self):
        parser = ParserTelemetria()
        self.assertEqual(parser.procesar_linea("[LORA_RX] creado (sondeo cada 10 ms)"), (False, None))

    def test_altitud_barometrica(self):
        lec = lecturas_de(BLOQUE_PICO)[1][0]
        # 44330 * (1 - (848.6 / 1013.25) ** 0.1903) = 1471 m (misma fórmula que SensorBME280)
        self.assertAlmostEqual(lec.altitud_barometrica, 1471, delta=1)


class PruebasAlarmas(unittest.TestCase):

    def _lectura(self, bloque=BLOQUE_PICO, **cambios):
        texto = bloque
        for viejo, nuevo in cambios.items():
            texto = texto.replace(viejo.replace("_", " "), nuevo)
        return lecturas_de(texto)[1][0]

    def test_primer_fix_es_informativo(self):
        avisos = GestorAlarmas().evaluar(self._lectura())
        self.assertIn((INFO, "GPS con fix (7 satélites)"), avisos)

    def test_perder_el_fix_es_alarma(self):
        gestor = GestorAlarmas()
        gestor.evaluar(self._lectura())
        avisos = gestor.evaluar(self._lectura(BLOQUE_NANO))
        self.assertIn((ALARMA, "GPS perdió el fix"), avisos)

    def test_uv_alto_avisa_una_sola_vez(self):
        gestor = GestorAlarmas()
        alto = BLOQUE_PICO.replace("Índice UV: 3.3 (moderado)", "Índice UV: 6.5 (alto)")
        primero = gestor.evaluar(lecturas_de(alto)[1][0])
        segundo = gestor.evaluar(lecturas_de(alto)[1][0])
        self.assertTrue(any(sev == ALARMA and "UV" in msg for sev, msg in primero))
        self.assertFalse(any("UV" in msg for _, msg in segundo))

    def test_senal_debil(self):
        debil = BLOQUE_PICO.replace("RSSI -80", "RSSI -115")
        avisos = GestorAlarmas().evaluar(lecturas_de(debil)[1][0])
        self.assertTrue(any(sev == ALARMA and "débil" in msg for sev, msg in avisos))

    def test_enlace_caido_y_restablecido(self):
        gestor = GestorAlarmas()
        self.assertIsNone(gestor.revisar_enlace(5))
        aviso = gestor.revisar_enlace(12)
        self.assertEqual(aviso[0], ALARMA)
        self.assertIsNone(gestor.revisar_enlace(15))      # no repite el aviso
        avisos = gestor.evaluar(self._lectura())
        self.assertIn((INFO, "Enlace LoRa restablecido"), avisos)


if __name__ == "__main__":
    unittest.main()
