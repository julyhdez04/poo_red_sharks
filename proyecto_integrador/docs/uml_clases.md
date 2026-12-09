# Diagrama de clases

```mermaid
classDiagram
    class NodoIoT {
        <<abstract>>
        #str _id
        #int _intervalo_ms
        #bool _activo
        #int _ultimo
        +id str
        +activo bool
        +intervalo_ms int
        +iniciar()* void
        +imprimir_serie()* void
        #_ejecutar()* void
        +actualizar() bool
    }

    class SensorBase {
        <<abstract>>
        #int _errores
        #bool _valido
        +errores int
        +valido bool
        +leer()* bool
    }

    class ActuadorBase {
        <<abstract>>
        #bool _encendido
        +encendido bool
        +aplicar_salida()* void
    }

    class SensorBME280 {
        -I2C _i2c
        -BME280 _driver
        -float _temperatura
        -float _presion
        -float _humedad
        +temperatura float
        +presion float
        +humedad float
        +altitud_barometrica float
    }

    class SensorGPS {
        -GPS _gps
        +tiene_fix bool
        +latitud float
        +longitud float
        +altitud float
        +satelites int
        +hora str
    }

    class SensorUV {
        -ADC _adc
        -FiltroMediaMovil _filtro
        -float _mv_por_indice
        -float _offset_mv
        +milivoltios float
        +indice float
        +nivel str
        +offset_mv float
        +factor float
    }

    class LedIndicador {
        -Pin _pin
        -bool _parpadeando
        +encender() void
        +apagar() void
        +parpadear() void
    }

    class FiltroMediaMovil {
        -int _ventana
        -list _buf
        +promedio float
        +agregar(float) void
        +reiniciar() void
    }

    class PaqueteSensores {
        +desde_sensores(bme, gps, uv)$ PaqueteSensores
        +desde_texto(str)$ PaqueteSensores
        +a_texto() str
    }

    class EstacionMeteorologica {
        -list _nodos
        -SX127x _lora
        +iniciar() void
        +ciclo() void
        -_actualizar_indicadores() void
        -_transmitir() void
    }

    NodoIoT <|-- SensorBase
    NodoIoT <|-- ActuadorBase
    SensorBase <|-- SensorBME280
    SensorBase <|-- SensorGPS
    SensorBase <|-- SensorUV
    ActuadorBase <|-- LedIndicador
    SensorUV *-- FiltroMediaMovil
    EstacionMeteorologica o-- NodoIoT
    EstacionMeteorologica ..> PaqueteSensores
```
