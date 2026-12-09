# lib/

Clases del proyecto (todas heredan de `NodoIoT`, excepto las de apoyo).

| Archivo | Clase | Rol |
| :--- | :--- | :--- |
| `nodo_iot.py` | `NodoIoT` | Superclase abstracta: `iniciar()`, `actualizar()` (no bloqueante), `imprimir_serie()` |
| `sensor_base.py` | `SensorBase` | Abstracta de sensores: `leer()`, conteo de errores, validez |
| `actuador_base.py` | `ActuadorBase` | Abstracta de salidas: `aplicar_salida()` |
| `sensor_bme280.py` | `SensorBME280` | Temperatura, presión, humedad (usa el driver `bme280.py`) |
| `sensor_gps.py` | `SensorGPS` | GPS NEO6VM2 (usa el lector `gps.py`) |
| `sensor_uv.py` | `SensorUV` | GUVA-S12SD en GP26 (ADC0) |
| `led_indicador.py` | `LedIndicador` | LED encendido / apagado / parpadeo sin bloquear |
| `filtro_media_movil.py` | `FiltroMediaMovil` | Media móvil de ventana fija |
| `escala_uv.py` | — | Escala de la OMS (`nivel_uv`) |
| `paquete.py` | `PaqueteSensores` | Formato del paquete LoRa (TX y RX comparten el código) |
| `estacion.py` | `EstacionMeteorologica` | Clase principal: recorre los nodos y transmite |
| `bme280.py`, `gps.py`, `sx127x.py` | — | Drivers de bajo nivel |
