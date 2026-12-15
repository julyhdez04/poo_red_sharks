# Estación Meteorológica Automatizada con Telemetría LoRa

**Proyecto Integrador · EE Programación Orientada a Objetos**  
**Universidad Veracruzana · Equipo: POO Red Sharks**

Sistema embebido de monitoreo atmosférico y geolocalización diseñado bajo el paradigma de Programación Orientada a Objetos (POO). Opera mediante dos nodos inalámbricos basados en **Raspberry Pi Pico (RP2040)** con enlace de radiofrecuencia **LoRa (SX1278)** y visualización en tiempo real a través de una interfaz web serial.

---

## 1. Justificación de Plataforma Tecnológica

Aunque la plantilla base del curso contempla el uso de microcontroladores ESP32, este proyecto se desarrolla en vinculación con una iniciativa de investigación externa de la **Universidad Nacional Autónoma de México (UNAM)**, la cual estandariza su instrumentación de campo en la arquitectura **Raspberry Pi Pico (RP2040)** bajo **MicroPython**. 

Esta elección garantiza compatibilidad directa de hardware y protocolos de telemetría con los módulos de la UNAM, manteniendo íntegramente el diseño modular, la abstracción de hardware y el polimorfismo exigidos por la experiencia educativa.

---

## 2. Arquitectura de Software y Estructura del Repositorio

El firmware aplica un diseño desacoplado en tres capas: definición centralizada de pines (`include/`), librerías reutilizables organizadas por dominio funcional (`lib/`) y lógica de aplicación por nodo (`src/`).

    proyecto_integrador/
    ├── docs/                           # Expediente técnico del proyecto
    │   ├── reporte_etapa1.pdf          # Planteamiento y arquitectura inicial
    │   ├── reporte_etapa2.pdf          # Desarrollo de nodos y pruebas de integración
    │   └── reporte_final_consolidado.pdf
    ├── diagrams/                       # Diagramas arquitectónicos definitivos
    │   ├── uml_clases_final.png        # Diagrama de clases UML
    │   └── esquematico_pcb.png         # Diagrama esquemático de conexiones
    ├── include/                        # Configuración global de hardware
    │   └── config_hardware.py          # Definición centralizada de pines y constantes
    ├── lib/                            # Módulos POO reutilizables y desacoplados
    │   ├── SistemaControl/             # Lógica central, nodos base y tramas
    │   │   ├── nodo_iot.py             # Superclase abstracta base con temporización no bloqueante
    │   │   ├── estacion.py             # Orquestador principal de la estación transmisora
    │   │   ├── estacion_terrena.py     # Orquestador principal de la estación receptora
    │   │   ├── receptor_lora.py        # Nodo que recibe, valida e imprime las tramas LoRa
    │   │   ├── aplicacion.py           # Clase base del arranque (la heredan transmisor y receptor)
    │   │   ├── paquete.py              # Serialización y deserialización de tramas LoRa
    │   │   ├── filtro_media_movil.py   # Filtro digital de suavizado para lecturas analógicas
    │   │   └── escala_uv.py            # Clasificación normativa de riesgo por índice UV
    │   ├── Sensores/                   # Abstracción y drivers de transductores
    │   │   ├── sensor_base.py          # Clase base con gestión y conteo de fallas
    │   │   ├── sensor_bme280.py        # Wrapper POO de temperatura, presión y humedad
    │   │   ├── sensor_gps.py           # Wrapper POO de posicionamiento satelital
    │   │   ├── sensor_uv.py            # Lectura filtrada de radiación ultravioleta
    │   │   ├── bme280.py               # Driver I²C de bajo nivel para BME280
    │   │   └── gps.py                  # Parser de sentencias NMEA ($GPGGA/$GNGGA)
    │   └── Actuadores/                 # Salidas físicas y comunicación inalámbrica
    │       ├── actuador_base.py        # Clase base para dispositivos de salida
    │       ├── led_indicador.py        # Control de estados visuales (fijo, apagado, parpadeo)
    │       └── sx127x.py               # Driver SPI para transceptor LoRa Ra-02
    ├── src/                            # Firmware principal e interfaz de usuario
    │   ├── transmisor/
    │   │   └── main.py                 # Firmware del nodo remoto (adquisición y envío LoRa)
    │   ├── receptor/
    │   │   └── main.py                 # Firmware de estación terrena (recepción y salida serial)
    │   ├── dashboard/                  # Dashboard HMI de supervisión en la PC (Tkinter + pyserial)
    │   │   ├── main.py                 # Punto de entrada (--demo = datos simulados)
    │   │   ├── dashboard_hmi.py        # class DashboardHMI: ventana, tarjetas, gráficas y bitácora
    │   │   ├── lector_serie.py         # Hilos lectores (threading.Thread): puerto serie y simulador
    │   │   ├── telemetria.py           # Analizador de la salida del receptor y objeto Lectura
    │   │   └── alarmas.py              # Reglas de alarma (fix GPS, UV, enlace, temperatura)
    │   └── interfaz/
    │       └── panal_principal.html    # Panel web de monitoreo en tiempo real (Web Serial API)
    ├── requirements.txt                # Especificaciones de firmware MicroPython y entorno
    └── README.md                       # Manual de usuario, arquitectura y guía de instalación



### Jerarquía de Clases (POO)
* **`NodoIoT` (`SistemaControl/nodo_iot.py`):** Superclase abstracta que implementa un planificador cooperativo no bloqueante mediante `time.ticks_ms()` y `time.ticks_diff()`.
* **`SensorBase` y `ActuadorBase`:** Clases intermedias que estandarizan los métodos `iniciar()`, `actualizar()`, `leer()` y `aplicar_salida()`, aplicando polimorfismo sobre dispositivos con interfaces físicas heterogéneas (I²C, UART, SPI, ADC y GPIO).

---

## 3. Definición de Hardware y Mapa de Pines (RP2040)

Todos los pines están centralizados en [`include/config_hardware.py`](include/config_hardware.py).

### Nodo Transmisor (Estación Meteorológica)
| Componente | Función | Interfaz | Pines Raspberry Pi Pico |
| :--- | :--- | :--- | :---: |
| **BME280** | Temperatura (°C), presión (hPa) y humedad (%) | I²C 0 (`0x76`/`0x77`) | `GP4` (SDA) · `GP5` (SCL) |
| **GY-NEO6MV2** | Latitud, longitud, altitud, satélites y hora UTC | UART 0 (9600 bps) | `GP0` (TX) · `GP1` (RX) |
| **GUVA-S12SD** | Radiación solar e índice UV filtrado | Analógica (ADC0) | `GP26` (SIG) |
| **LoRa Ra-02 (SX1278)** | Transmisión inalámbrica de telemetría | SPI 0 | `GP18` (SCK) · `GP19` (MOSI) · `GP16` (MISO) · `GP17` (CS) · `GP20` (RST) |

### Nodo Receptor (Estación Terrena)
| Componente | Función | Interfaz | Pines Raspberry Pi Pico |
| :--- | :--- | :--- | :---: |
| **LoRa Ra-02 (SX1278)** | Recepción de paquetes y medición de RSSI / SNR | SPI 0 | `GP18` (SCK) · `GP19` (MOSI) · `GP16` (MISO) · `GP17` (CS) · `GP20` (RST) |
| **LED Rojo** | Indicador de búsqueda/pérdida de señal GPS | Salida Digital | `GP14` |
| **LED Verde** | Indicador de sincronización GPS válida (*fix*) | Salida Digital | `GP15` |

---

## 4. Guía de Instalación y Despliegue

### Requisitos previos
* Dos tarjetas **Raspberry Pi Pico (RP2040)** flasheadas con **MicroPython v1.23.0** o superior (ver [`requirements.txt`](requirements.txt)).
* **Thonny IDE** (v4.1+) o herramienta CLI `mpremote`.
* Navegador **Google Chrome** o **Microsoft Edge** (con soporte para *Web Serial API*).

### Pasos de carga en los microcontroladores
1. Conecta la **Raspberry Pi Pico Transmisora** por USB y ábrela en Thonny IDE.
2. Sube a la raíz de la memoria flash de la placa los siguientes directorios y archivos:
   * Carpeta `lib/Sensores/`
   * Carpeta `lib/Actuadores/`
   * Carpeta `lib/SistemaControl/`
   * Archivo `include/config_hardware.py` (colocado en la raíz o en `/lib` de la placa)
   * Archivo `src/transmisor/main.py` (en la raíz de la placa)
3. Repite el procedimiento en la **Raspberry Pi Pico Receptora**, subiendo `lib/Actuadores/`, `lib/SistemaControl/`, `config_hardware.py` y el archivo `src/receptor/main.py` en la raíz.

---

## 5. Manual de Usuario

1. **Encendido de estación remota:** Alimenta el nodo transmisor. Comenzará a transmitir paquetes LoRa cada `3000 ms`; el transmisor no lleva LEDs.
2. **Conexión en tierra:** Conecta la Raspberry Pi Pico receptora al puerto USB de la computadora (asegúrate de cerrar Thonny IDE para liberar el puerto COM/serial). Los LEDs del receptor indican el estado del GPS del transmisor: **LED rojo** fijo mientras no hay posición válida, **LED verde** fijo cuando el último paquete trae *fix*, y ambos apagados si pasan 10 s sin recibir paquetes.
3. **Visualización en tiempo real:**
   * Abre el archivo [`src/interfaz/panal_principal.html`](src/interfaz/panal_principal.html) en Chrome o Edge.
   * Haz clic en el botón **Conectar Puerto Serie** y selecciona el dispositivo USB de la Raspberry Pi Pico a `115200` baudios.
   * El panel desplegará en tiempo real temperatura, presión, humedad, coordenadas GPS, índice UV y calidad del enlace RF (RSSI y SNR).

---

## 6. Dashboard de Supervisión en la PC (Tkinter)

Además del panel web, la estación terrena se supervisa desde una aplicación de escritorio en **Python + Tkinter** (`src/dashboard/`), programada con POO.

### Requisitos y ejecución
* Python 3.8 o superior con Tkinter (viene incluido; en Linux: `sudo apt install python3-tk`).
* `pip install -r requirements.txt` (instala `pyserial`).

```bash
python src/dashboard/main.py          # conecta con la Pico receptora
python src/dashboard/main.py --demo   # datos simulados, sin hardware (útil para ensayar)
```

1. Conecta la Pico **receptora** por USB y cierra Thonny (solo un programa puede usar el puerto).
2. En el dashboard elige el puerto (`COMx` en Windows, `/dev/ttyACM0` en Linux) a `115200` baudios y presiona **Conectar**.
3. Las tarjetas muestran temperatura, presión, humedad, altitud, índice UV (con color por nivel de riesgo), estado del GPS y calidad del enlace LoRa (RSSI, SNR, paquetes recibidos e inválidos). Las gráficas guardan las últimas 120 lecturas.
4. La **bitácora** registra cada paquete, los mensajes del firmware y las alarmas (GPS sin fix, UV alto, temperatura alta, señal débil, enlace caído). Se puede limpiar o guardar en un `.txt`.

### Arquitectura
| Clase | Archivo | Responsabilidad |
| :--- | :--- | :--- |
| `DashboardHMI` | `dashboard_hmi.py` | Toda la interfaz gráfica encapsulada; vacía la cola de datos con `after()`. |
| `TarjetaMedida`, `GraficaLinea` | `dashboard_hmi.py` | Componentes visuales reutilizables. |
| `LectorBase` → `LectorSerie` / `LectorSimulado` | `lector_serie.py` | Hilos (`threading.Thread`) que leen el puerto sin congelar la ventana. Polimorfismo: la interfaz los trata igual. |
| `ParserTelemetria`, `Lectura` | `telemetria.py` | Convierte las líneas que imprime el receptor en objetos. Reutiliza `PaqueteSensores` y `nivel_uv` del firmware. |
| `GestorAlarmas` | `alarmas.py` | Genera avisos solo cuando algo cambia. |

### Pruebas en la PC
Desde la raíz del repositorio:

```bash
python -m unittest discover -s tests/proyecto_integrador -v
```
Incluyen un radio LoRa falso: comprueban que lo que imprime el receptor lo entiende el dashboard.
