# include/config_hardware.py
# Configuración global de hardware y parámetros de red - Raspberry Pi Pico

# --- Bus I2C (Sensor BME280) ---
I2C_ID = 0
PIN_I2C_SDA = 4
PIN_I2C_SCL = 5
I2C_FREQ = 100000

# --- Bus UART (Módulo GPS) ---
UART_ID = 0
PIN_GPS_TX = 0
PIN_GPS_RX = 1
GPS_BAUDRATE = 9600

# --- Bus SPI (Transceptor LoRa Ra-02 SX1278) ---
SPI_ID = 0
SPI_BAUDRATE = 1000000
PIN_SPI_SCK = 18
PIN_SPI_MOSI = 19
PIN_SPI_MISO = 16
PIN_LORA_CS = 17
PIN_LORA_RST = 20

# --- Sensores Analógicos y Actuadores ---
PIN_SENSOR_UV = 26          # ADC0 (GP26)
PIN_LED_ROJO = 14           # GP14
PIN_LED_VERDE = 15          # GP15

# --- Parámetros de Operación ---
INTERVALO_MS = 3000
OFFSET_UV_MV = 0            # mV con el sensor tapado
USAR_LEDS = True
