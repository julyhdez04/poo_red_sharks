"""Pruebas del receptor (ReceptorLoRa + EstacionTerrena) con un radio falso.

Ejecutar desde la raíz del repositorio:
    python -m unittest discover -s tests/proyecto_integrador -v
"""
import contextlib
import io
import time
import unittest

import rutas  # noqa: F401  (configura sys.path y emula time.ticks_ms)

from SistemaControl.estacion_terrena import EstacionTerrena
from SistemaControl.nodo_iot import NodoIoT
from SistemaControl.receptor_lora import ReceptorLoRa
from telemetria import ParserTelemetria

TRAMA_CON_FIX = b"24.80;848.60;61.2;1;19.543210;-96.910000;1428.0;7;16:12:30 UTC;330;3.3"
TRAMA_SIN_FIX = b"22.10;850.00;70.0;0;;;;2;;;"


class LoraFalso:
    """Reemplaza al SX127x: entrega las tramas que se le indiquen."""

    def __init__(self, tramas=()):
        self._tramas = list(tramas)
        self.escuchando = False

    def escuchar(self):
        self.escuchando = True

    def recibir(self):
        return self._tramas.pop(0) if self._tramas else None


def capturar(funcion):
    """Ejecuta `funcion` y devuelve (resultado, texto que imprimió)."""
    salida = io.StringIO()
    with contextlib.redirect_stdout(salida):
        resultado = funcion()
    return resultado, salida.getvalue()


def crear_receptor(tramas=()):
    """Crea e inicia un ReceptorLoRa (intervalo de 1 ms) con un radio falso."""
    lora = LoraFalso(tramas)
    receptor, _ = capturar(lambda: ReceptorLoRa(lora, intervalo_ms=1))
    capturar(receptor.iniciar)
    return receptor, lora


def sondear(receptor):
    time.sleep(0.005)               # deja pasar el intervalo del nodo
    return receptor.actualizar()


class PruebasReceptor(unittest.TestCase):

    def test_es_un_nodo_iot(self):
        receptor, _ = crear_receptor()
        self.assertIsInstance(receptor, NodoIoT)

    def test_constructor_reporta_su_creacion(self):
        _, salida = capturar(lambda: ReceptorLoRa(LoraFalso(), id_nodo="LORA_RX"))
        self.assertIn("[LORA_RX] creado", salida)

    def test_iniciar_pone_el_radio_a_escuchar(self):
        receptor, lora = crear_receptor()
        self.assertTrue(lora.escuchando)
        self.assertTrue(receptor.activo)

    def test_paquete_valido_se_cuenta_y_se_imprime(self):
        receptor, _ = crear_receptor([(TRAMA_CON_FIX, -80, 9.5)])
        _, salida = capturar(lambda: sondear(receptor))
        self.assertEqual(receptor.recibidos, 1)
        self.assertEqual(receptor.invalidos, 0)
        self.assertIn("Temperatura: 24.80 °C", salida)
        self.assertIn("GPS: lat 19.543210, lon -96.910000", salida)
        self.assertIn("LoRa RSSI -80 dBm, SNR 9.5 dB", salida)

    def test_paquetes_invalidos_se_descartan(self):
        receptor, _ = crear_receptor([(b"esto no es una trama", -90, 1.0), (b"\xff\xfe", -90, 1.0)])
        _, salida = capturar(lambda: (sondear(receptor), sondear(receptor)))
        self.assertEqual(receptor.invalidos, 2)
        self.assertEqual(receptor.recibidos, 0)
        self.assertIn("Paquete invalido", salida)

    def test_sin_paquetes_no_imprime_nada(self):
        receptor, _ = crear_receptor()
        _, salida = capturar(lambda: sondear(receptor))
        self.assertEqual(salida, "")

    def test_estacion_recorre_sus_nodos_polimorficamente(self):
        receptor, _ = crear_receptor([(TRAMA_CON_FIX, -80, 9.5)])
        estacion = EstacionTerrena(receptor)
        time.sleep(0.005)
        capturar(estacion.ciclo)
        self.assertEqual(receptor.recibidos, 1)


class PruebasFirmwareContraDashboard(unittest.TestCase):
    """Lo que imprime el firmware debe entenderlo el analizador del dashboard."""

    def _lecturas_del_firmware(self, trama, rssi, snr):
        receptor, _ = crear_receptor([(trama, rssi, snr)])
        _, salida = capturar(lambda: sondear(receptor))
        parser = ParserTelemetria()
        resultados = [parser.procesar_linea(linea) for linea in salida.splitlines()]
        return [lectura for _, lectura in resultados if lectura is not None]

    def test_paquete_con_fix(self):
        lecturas = self._lecturas_del_firmware(TRAMA_CON_FIX, -80, 9.5)
        self.assertEqual(len(lecturas), 1)
        lec = lecturas[0]
        self.assertAlmostEqual(lec.temperatura, 24.80)
        self.assertAlmostEqual(lec.presion, 848.60)
        self.assertAlmostEqual(lec.humedad, 61.2)
        self.assertTrue(lec.fix)
        self.assertAlmostEqual(lec.latitud, 19.543210, places=6)
        self.assertAlmostEqual(lec.longitud, -96.910000, places=6)
        self.assertAlmostEqual(lec.altitud_gps, 1428.0)
        self.assertEqual(lec.satelites, 7)
        self.assertEqual(lec.hora, "16:12:30 UTC")
        self.assertAlmostEqual(lec.uv_indice, 3.3)
        self.assertEqual(lec.nivel_uv, "moderado")
        self.assertEqual(lec.rssi, -80)
        self.assertAlmostEqual(lec.snr, 9.5)

    def test_paquete_sin_fix(self):
        lec = self._lecturas_del_firmware(TRAMA_SIN_FIX, -95, 4.25)[0]
        self.assertFalse(lec.fix)
        self.assertIsNone(lec.latitud)
        self.assertEqual(lec.satelites, 2)
        self.assertIsNone(lec.uv_indice)
        self.assertEqual(lec.rssi, -95)


if __name__ == "__main__":
    unittest.main()
