from abc import ABC, abstractmethod
import time


class IndicadorGPS(ABC):
    """Clase base para LEDs indicadores del estado del GPS."""

    def __init__(self, pin: int, nombre: str) -> None:
        self._pin = pin
        self._nombre = nombre
        self._encendido = False
        self.pin = pin  # Valida el pin al inicializar

    @property
    def pin(self) -> int:
        return self._pin

    @pin.setter
    def pin(self, valor: int) -> None:
        if not isinstance(valor, int) or valor < 0:
            raise ValueError("El número de pin debe ser un entero mayor o igual a 0.")
        self._pin = valor

    @property
    def encendido(self) -> bool:
        return self._encendido

    def _establecer_salida(self, estado: bool) -> None:
        """Simula o aplica el estado físico al pin configurado."""
        self._encendido = bool(estado)
        estado_texto = "ENCENDIDO (HIGH)" if self._encendido else "APAGADO (LOW)"
        print(f"[{self._nombre} | Pin {self._pin}] -> {estado_texto}")

    @abstractmethod
    def actualizar(self, gps_calibrado: bool) -> None:
        """Actualiza el LED según si el GPS ya cuenta con fix/calibración válida."""
        raise NotImplementedError


class LedSinConexion(IndicadorGPS):
    """LED que permanece activo mientras el GPS aún no conecta / no tiene fix."""

    def __init__(self, pin: int, nombre: str = "LED_SIN_CONEXION") -> None:
        super().__init__(pin=pin, nombre=nombre)

    def actualizar(self, gps_calibrado: bool) -> None:
        self._establecer_salida(not gps_calibrado)


class LedCalibrado(IndicadorGPS):
    """LED que se enciende cuando el GPS ya calibró / obtuvo fix válido."""

    def __init__(self, pin: int, nombre: str = "LED_CALIBRADO") -> None:
        super().__init__(pin=pin, nombre=nombre)

    def actualizar(self, gps_calibrado: bool) -> None:
        self._establecer_salida(gps_calibrado)


class GestorIndicadoresGPS:
    """Coordina el conjunto de LEDs indicadores del GPS."""

    def __init__(self, indicadores: list[IndicadorGPS]) -> None:
        self._indicadores = indicadores

    def reportar_estado(self, gps_calibrado: bool) -> None:
        estado_str = "CALIBRADO / FIX VÁLIDO" if gps_calibrado else "SIN CONEXIÓN / BUSCANDO"
        print(f"\n--- Estado GPS: {estado_str} ---")
        for indicador in self._indicadores:
            indicador.actualizar(gps_calibrado)



if __name__ == "__main__":
    led_rojo = LedSinConexion(pin=14, nombre="LED_ROJO_SIN_FIX")
    led_verde = LedCalibrado(pin=15, nombre="LED_VERDE_CALIBRADO")

    gestor = GestorIndicadoresGPS([led_rojo, led_verde])

    # Simulación: primeros ciclos sin fix y luego calibrado
    for ciclo in range(6):
        tiene_fix = ciclo >= 3
        gestor.reportar_estado(tiene_fix)
        time.sleep(0.5)