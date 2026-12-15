# POO Red Sharks — Universidad Veracruzana
## **Reporte del Proyecto Integrador — Programación Orientada a Objetos**
### **EE: Temas Selectos de IIE II (Código: IEDI 18005)**
**Facultad de Instrumentación Electrónica — Universidad Veracruzana**

---

### **Información General del Equipo**

*   **Número de Práctica / Etapa:** Proyecto Integrador — [Etapa final]
*   **Título del Proyecto:** Estación Meteorológica Automatizada con Raspberry Pi Pico 2 y API
*   **Fecha de Entrega:** 14/12/2026
*   **Enlace al Repositorio de GitHub:** <https://github.com/julyhdez04/poo_red_sharks.git>
*   **Repositorio de la API (servidor y panel):** <https://github.com/SNPAIX/API-SENSOR-UNAM.git>

| Nombre Completo del Integrante | Matrícula UV | Usuario de GitHub |
| :--- | :--- | :--- |
| Castillo Acosta Josué Marcelo | `S23013913` | @Pinging78 |
| Hernández Hernández Juliana | `S23013963` | @julyhdez04 |
| Gil Martínez Daniel Alberto | `S23013953` | @Mushi0w0 |
| Navarro Hernández Hugo Jesús | `S23013957` | @Hiukilll |

---

### **Sección 1: Mapeo de Abstracción (Hardware ➔ POO)**

La estación usa una **Raspberry Pi Pico** (microcontrolador RP2040) programada en MicroPython, con tres sensores: un **BME280** (temperatura, humedad y presión)  un módulo GPS NEO6VM2 y un sensor UV analógico. Dos LED, uno rojo y uno verde, indican si el GPS ya tiene posición válida.  Cada 3 segundos la estación envía sus lecturas, como un paquete de texto, por un enlace LoRa a un nodo receptor, que decodifica el paquete y lo envia en formato JSON, a la API del repositorio `API-SENSOR-UNAM`, que las guarda y las muestra en un panel web.

Cada componente de hardware se representa como una clase que hereda de la superclase abstracta `NodoIoT`. El transmisor se arma con una clase de aplicación (`AppTransmisor`, hija de `Aplicacion`) que crea el hardware y la estación.

#### **1.1. Diagrama de Clases UML**

![Diagrama de clases UML](uml_clases_final.png)
  
*   **Firmware (herencia):** `NodoIoT` es la superclase abstracta. De ella heredan `SensorBase` (abstracta, de la que heredan `SensorBME280`, `SensorGPS` y `SensorUV`), `ActuadorBase` (abstracta, de la que hereda `LedIndicador`) y `ReceptorLoRa`. Aparte, `AppTransmisor` y `AppReceptor` heredan de `Aplicacion`.
*   **Firmware (relaciones):** `SensorBME280` compone un driver `BME280` y `SensorUV` compone un `FiltroMediaMovil`. `SensorGPS` agrega un `GPS`, que hereda del driver `LectorNMEA`. `EstacionMeteorologica` agrega tres sensores, dos `LedIndicador` y el `SX127x`, y usa `PaqueteSensores` (`a_texto`). `ReceptorLoRa` agrega el `SX127x` y usa `PaqueteSensores` (`desde_texto`). `EstacionTerrena` agrega al `ReceptorLoRa`. Cada aplicación crea su estación (composición).
*   **Dashboard:** `DashboardHMI` compone las `TarjetaMedida` (una o más, heredan de `ttk.LabelFrame`), tres `GraficaLinea` (heredan de `tk.Canvas`), el `ParserTelemetria` y el `GestorAlarmas`, y agrega un `LectorBase` (heredado de `threading.Thread`) que puede ser `LectorSerie` o `LectorSimulado`. `ParserTelemetria` crea objetos `Lectura`, que contienen un `PaqueteSensores` y usan `escala_uv`.

#### **1.2. Conexiones de Hardware (Raspberry Pi Pico)**

| Componente | Interfaz | Pines de la Pico | Notas |
| :--- | :--- | :--- | :--- |
| **BME280** | I²C0, 100 kHz | SDA = GP4 · SCL = GP5 | Alimentado a 3.3 V. Con SDO a tierra, su dirección I²C es `0x76`. |
| **NEO6VM2** (GPS) | UART0, 9600 baudios | TX de la Pico = GP0 · RX de la Pico = GP1 | Cruzar TX con RX. El módulo acepta 3–5 V; los GPIO de la Pico son de 3.3 V. |
| **Ra-02** (LoRa, SX1278) | SPI0, 1 MHz | SCK = GP18 · MOSI = GP19 · MISO = GP16 · CS = GP17 · RST = GP20 | Frecuencia de 433 MHz. Se alimenta a 3.3 V. |
| **Sensor UV** (GUVA-S12SD) | Analógica (ADC0) | GP26 | Se lee en mV y se corrige con `OFFSET_UV_MV` (mV con el sensor tapado). |
| **LED rojo** (330 Ω) | Digital | GP14 | Encendido o parpadeando: el GPS aún no tiene fix. |
| **LED verde** (330 Ω) | Digital | GP15 | Encendido: el GPS tiene fix y entrega posición válida. |
 
**Diagrama esquemático del transmisor.**
 
![Diagrama esquemático del transmisor](Esquematico_Transmisor_Etapa3.png)
 
El esquemático muestra la Raspberry Pi Pico 2 conectada al BME280 (I²C), al módulo GPS, al módulo LoRa Ra-02 (SPI), al sensor UV GUVA-S12SD (entrada analógica GP26) y a los dos LED con su resistencia de 330 Ω. Los módulos se alimentan con la salida de 3.3 V de la Pico.
 
**Diagrama esquemático del receptor (Raspberry Pi Pico 2).**
 
![Diagrama esquemático del receptor con Raspberry Pi Pico 2](Esquematico_Receptor_pi_pico2_Etapa3.png)
 
El receptor con Pico 2 usa el mismo módulo LoRa Ra-02 conectado por SPI0 con los mismos pines que el transmisor (SCK = GP18, MOSI = GP19, MISO = GP16, CS = GP17, RST = GP20), alimentado a 3.3 V. Solo lleva los dos LED indicadores (rojo en GP14 y verde en GP15), cada uno con su resistencia de 330 Ω a tierra.
 
**Diagrama esquemático del receptor (Arduino Nano).**
 
![Diagrama esquemático del receptor con Arduino Nano](Esquematico_Receptor_nano_Etapa3.png)
 
La variante con Arduino Nano conecta el Ra-02 por SPI (NSS, MOSI, MISO y SCK en los pines D10 a D13). Como el Nano trabaja con lógica de 5 V y el Ra-02 con 3.3 V, las líneas que van del Nano al módulo pasan por divisores de tensión (resistencias de 1 kΩ y 2 kΩ) y el módulo se alimenta con la salida de 3.3 V del Nano. También incluye el LED verde y el LED rojo con resistencias de 330 Ω.
 
*Los pines y parámetros de operación están centralizados en `config_hardware.py` (intervalo de transmisión de 3000 ms y uso de LED con `USAR_LEDS`).*
 
#### **1.3. Mapeo de Atributos (Características Físicas ➔ Variables de Clase)**

*   **Clase `SensorBME280`** (temperatura, humedad y presión por I²C):
    *   `direccionI2C` (`0x76`), `pinSDA` (GP4) y `pinSCL` (GP5): dirección del chip y pines del bus I²C al que está conectado. El chip se alimenta con 1.71 a 3.6 V.
    *   `temperatura`, `humedad`, `presion`: valores que entrega el sensor. La presión se guarda en hPa (el sensor la entrega en Pa y se divide entre 100). Precisión típica: ±0.5 °C, ±3 % HR y ±1 hPa.
    *   `calcularAltitud()` (privado): altitud barométrica estimada a partir de la presión, con 1013.25 hPa como presión de referencia al nivel del mar. Es el mismo criterio que usa el panel de la API.
*   **Clase `SensorGPS`** (módulo NEO6VM2, receptor tipo NEO-6M de u-blox):
    *   `pinRX`, `pinTX` y `baudios` (9600): parámetros del puerto serie por el que el módulo envía sus sentencias NMEA.
    *   `latitud`, `longitud`, `altitud`, `velocidad`: posición, altura sobre el nivel del mar y velocidad (km/h) decodificadas de las sentencias NMEA.
    *   `satelites` y `fixValido`: indican si el receptor ya tiene posición válida. Se usan para el LED rojo o el verde y para el campo `gps.fix` del JSON.
*   **Clase `LedIndicador`** (LED rojo y LED verde):
    *   `pin`: pin digital de la Pico conectado al LED, a través de una resistencia de 330 Ω.
    *   `encendido` y `parpadeando`: estado actual del LED.
*   **Clase `RelojNTP`**:
    *   `servidorNTP` (`pool.ntp.org`) y `desfaseSegundos` (−21600, o sea UTC−6): servidor y huso horario con los que se obtiene la hora local que se envía a la API.
*   **Clase `ClienteAPI`**:
    *   `ssid` y `url`: red WiFi y dirección del servidor (`http://132.248.26.212/api/sensores`) a donde se envían los datos.
*   **Clase `SX127x`** (driver LoRa del Ra-02, SX1278):
    *   `spi`, `cs` y `rst`: bus SPI y pines de selección y reinicio del módulo.
    *   Parámetros de radio: frecuencia de 433 MHz, factor de dispersión SF7, ancho de banda de 125 kHz, potencia de 17 dBm (PA_BOOST), preámbulo de 8, palabra de sincronía `0x12` y CRC activado.
*   **Clase `EstacionMeteorologica`**:
    *   `_bme`, `_gps`, `_uv`, `_lora`, `_led_rojo`, `_led_verde`: objetos que recibe en el constructor. `_nodos`: lista con los nodos que recorre en cada ciclo. `_intervalo_tx_ms` y `_ultimo_tx`: control del tiempo entre transmisiones.
*   **Clases `Aplicacion` y `AppTransmisor`**:
    *   `_pausa_ms`, `_estacion` y `_lora` (en `Aplicacion`); `_i2c`, `_bme`, `_gps`, `_uv`, `_led_rojo` y `_led_verde` (en `AppTransmisor`).
    
#### **1.4. Mapeo de Métodos (Acciones del Hardware ➔ Funciones miembro)**

*   **Clase `NodoIoT`** (interfaz común):
    *   `iniciar()`: configura el hardware de ese componente (bus, puerto serie, pin o conexión).
    *   `actualizar()`: se llama en cada vuelta del ciclo principal. Si el nodo está activo y ya pasó su intervalo, llama a `_ejecutar()`. Devuelve `True` si hubo ejecución y no usa una espera bloqueante.
    *   `imprimirSerie()`: envía al Monitor Serie (115200 baudios) el estado del objeto.
    *   `_ejecutar()`: acción periódica que define cada subclase.
*   **Clase `SensorBME280`**:
    *   `iniciar()`: abre el bus I²C en GP4/GP5 y comprueba que el chip responda en `0x76`. Si no responde, lo reporta por el Monitor Serie.
    *   `leer()`: pide temperatura, humedad y presión al sensor y marca la lectura como válida o suma un error.
*   **Clase `SensorGPS`**:
    *   `iniciar()`: abre el UART0 a 9600 baudios.
    *   `leer()`: pasa los bytes recibidos al decodificador NMEA y actualiza posición, altitud, velocidad, satélites y estado del fix.
    *   `tieneFix()`: indica si la posición es válida, es decir, si el GPS ya está calibrado.
*   **Clase `LedIndicador`**:
    *   `encender()`, `apagar()`, `parpadear()`: activan o desactivan físicamente el pin del LED.
*   **Clase `EstacionMeteorologica`**:
  *   `iniciar()`: inicia todos los nodos. `ciclo()`: una vuelta del bucle; actualiza los nodos, los indicadores y transmite cuando se cumple el intervalo.
    *   `actualizarIndicadores()`: enciende el LED verde y apaga el rojo si `tieneFix()` es verdadero; en caso contrario hace parpadear el rojo y apaga el verde.
  *   `_transmitir()`: arma el paquete y lo envía por LoRa; no transmite si el BME280 no tiene lectura válida.
*   **Clase `SensorUV`**:
    *   Lee el ADC, resta `offset_mv` y calcula el índice UV; si la lectura no es válida, `valido` es falso y el paquete lleva los campos de UV vacíos.
*   **Clase `SX127x`**:
    *   `__init__()`: reinicia el módulo, verifica que responda (si no, lanza `OSError` pidiendo revisar el cableado SPI) y configura la radio.
    *   `enviar(datos, timeout_ms)`: transmite y espera el fin de transmisión; devuelve `True` o `False` si se agotó el tiempo.
    *   `escuchar()` y `recibir()`: ponen el módulo en recepción continua y entregan `(bytes, rssi, snr)`, o `None` si no hay paquete o el CRC falló.
*   **Clase `PaqueteSensores`**:
    *   `desde_sensores(bme, gps, uv)`: arma el paquete con las lecturas; si no hay fix, no incluye posición.
    *   `a_texto()`: convierte el paquete al texto que se transmite.
    *   `desde_texto(texto)`: reconstruye el paquete en el receptor y devuelve `None` si el texto no es válido.
*   **Clases `Aplicacion` y `AppTransmisor`**:
    *   `Aplicacion.iniciar()` fija el orden de arranque (crear hardware, crear estación, iniciar estación) y `ejecutar()` repite `ciclo()` con una pausa de 10 ms. `_crear_lora()` crea el SPI y el SX127x y lo reutiliza cualquier nodo.
    *   `AppTransmisor._crear_hardware()` y `_crear_estacion()` sobrescriben los métodos del padre: crean I²C, LoRa, sensores y LED (si `USAR_LEDS`) e inyectan las dependencias en la estación.
    
#### **1.5. Enlace LoRa y Formato del Paquete**

La estación y el receptor se comunican por LoRa. El transmisor envía un paquete de texto cada 3 segundos y el receptor lo decodifica con la misma clase `PaqueteSensores`, de modo que el formato queda definido en un solo lugar.
 
| Elemento | Descripción |
| :--- | :--- |
| Transmisor (`main.py`, `AppTransmisor`) | Actualiza los nodos en cada ciclo y, cada `INTERVALO_MS` (3000 ms), arma un `PaqueteSensores` y lo envía por LoRa. Si el BME280 no tiene lectura válida, no transmite y lo avisa por el Monitor Serie. |
| Receptor (`main_1.py`) | Pone el SX1278 en escucha continua, recibe con `recibir()`, decodifica con `PaqueteSensores.desde_texto()` y muestra temperatura, presión, humedad, GPS, índice UV con su nivel, RSSI y SNR. Los paquetes con CRC erróneo o formato inválido se descartan. |
| Panel web (`panel_principal.html`) | Se conecta al puerto serie del receptor con Web Serial, lee las líneas con el formato que imprime `main_1.py` y las muestra en tarjetas, gráficas, posición GPS, trayectoria y registro serial. |
 
Formato del paquete que arma `PaqueteSensores.a_texto()` (11 campos separados por `;`):
 
```
t;p;h;fix;lat;lon;alt;sats;hora;uv_mv;uv_idx
24.80;848.60;61.2;1;19.543210;-96.910000;1428.0;7;16:12:30;512;3.4
```
 
| Campo | Contenido |
| :--- | :--- |
| `t`, `p`, `h` | Temperatura (°C, 2 decimales), presión (hPa, 2 decimales) y humedad (%, 1 decimal), desde `SensorBME280`. |
| `fix` | `1` si el GPS tiene posición válida, `0` si no. |
| `lat`, `lon`, `alt` | Latitud y longitud (6 decimales) y altitud (m, 1 decimal), desde `SensorGPS`. Vacíos si no hay fix. |
| `sats`, `hora` | Satélites y hora tomada del GPS. La hora queda vacía si no hay dato. |
| `uv_mv`, `uv_idx` | Lectura del sensor UV en mV y su índice (1 decimal), desde `SensorUV`. Vacíos si la lectura no es válida. |
---

### **Sección 2: El Registro de Errores ("Bug Log")**
 
| # | Falla Física o Lógica Detectada | Causa Raíz (Hardware / Software) | Solución Técnica Implementada en Código / Conexión |
| :--- | :--- | :--- | :--- |
| **1** | Problemas en las conexiones: el BME280, el GPS o el módulo LoRa dejaban de responder de forma intermitente o no entregaban datos al armar el circuito. | Falsos contactos en la protoboard y en los cables de conexión, y líneas TX/RX del GPS sin cruzar entre el módulo y la Pico. | Se revisaron y se aseguraron las conexiones, se cruzó TX con RX y se verificó la alimentación de 3.3 V y la tierra común.  En el código, el `SX127x` lanza un `OSError` si no detecta el módulo por SPI, y la estación no transmite si el BME280 no tiene lectura válida y lo avisa por el Monitor Serie. |
| **2** | Calibración del GPS: el módulo encontraba satélites, pero no llegaba a calibrarse (no obtenía fix) y el LED verde no encendía. | El receptor necesita señal de al menos cuatro satélites con buena calidad para calcular la posición, y en el arranque en frío puede tardar desde decenas de segundos hasta varios minutos. Además, contar satélites no es lo mismo que tener posición válida. | `SensorGPS.tieneFix()` se basa en la validez de la posición decodificada, no en el número de satélites. El LED rojo parpadea mientras no hay fix y el verde enciende solo cuando la posición es válida. Se dio tiempo de arranque al módulo y se mejoró la ubicación de la antena. |
| **3** | A veces el GPS no encontraba ningún satélite. | La antena no tenía vista despejada al cielo (interiores), o el módulo no recibía bien la alimentación o la comunicación serial con la Pico. | Se probó con la antena cerca de una ventana o en exterior, se verificó la velocidad de 9600 baudios y se confirmó en el Monitor Serie que llegaban sentencias NMEA. El estado "sin satélites" se muestra con el LED rojo y el campo `sats` del paquete en 0. |
 
---

### **Sección 3: Justificación del Diseño Orientado a Objetos**

1.  **Herencia y Reutilización de Código:**
    *   *Respuesta:* Sí. La superclase abstracta es `NodoIoT`. De ella heredan los sensores (`SensorBME280`, `SensorGPS` y `SensorUV`, a través de `SensorBase`) y `ActuadorBase`, de la que hereda `LedIndicador`. Las subclases reciben el identificador, el estado, el intervalo de actualización no bloqueante y su validación; con herencia estas partes se escriben una sola vez. También `AppTransmisor` hereda de `Aplicacion`, que fija el orden de arranque y el método `_crear_lora()` reutilizable. Además hay composición: `SensorGPS` contiene un objeto `GPS` y `EstacionMeteorologica` contiene los nodos y el radio.
 

2.  **Polimorfismo:**
    *   *Respuesta:* El método `leer()` se redefine en cada sensor. En `SensorBME280` consulta el bus I²C y en `SensorGPS` decodifica sentencias NMEA recibidas por UART. `EstacionMeteorologica` recorre un `vector<NodoIoT*>` y llama a `actualizar()` e `imprimirSerie()` sin saber qué componente es cada uno. Además, el BME280 y el GPS entregan altitud por principios distintos (presión barométrica y satélites), y ambos la exponen con un método del mismo tipo.

3.  **Encapsulamiento y Ocultamiento de Datos:**
        *   *Respuesta:* Los atributos internos llevan guion bajo (`_pin`, `_encendido`, `_parpadeando`, `_intervalo_ms`, `_activo`) y se consultan con propiedades de solo lectura (`id`, `activo`, `encendido`, `parpadeando`). El intervalo solo se cambia con el *setter* de `intervalo_ms`, que valida que sea un entero de al menos 1 ms, y `FiltroMediaMovil` valida que la ventana sea de al menos 1 muestra. Los pines y parámetros de hardware están centralizados en `config_hardware.py` y se inyectan en los objetos al crearlos, para que ningún otro módulo los cambie por error. Así los datos crudos del sensor no se modifican desde fuera de su clase.
---

### **Sección 4: Evidencias de Funcionamiento (Validación Dual)**

#### **4.1. Captura de Pantalla del panel web**

Las siguientes capturas muestran la salida del receptor LoRa y las dos interfaces que la leen por USB serial.
 
**Figura 1. Panel web conectado al receptor (datos reales).**
 
![Panel web conectado al receptor con datos reales](panel_web_datos_reales.jpg)
  
**Figura 2. Registro serial del receptor.**
 
![Registro serial del receptor](registro_serial_receptro.jpg)
 
**Figura 3. Dashboard de supervisión (Python + Tkinter).**
 
![Dashboard de supervisión en modo demo](dashboard_tkinter.jpg)
 
#### **4.2. Fotografía del Circuito Físico Armado**

**Figura 4. Etapa transmisora.**
 
![Etapa transmisora](etapa_transmisora.jpeg)
 
 
**Figura 5. Etapa receptora.**

![Etapa transmisora](etapa_receptora.jpeg)

 
#### **4.3. Enlace Directo al Video Demostrativo**

*   **Enlace de Visualización:** [https://youtu.be/U5MHjRoE27s]

