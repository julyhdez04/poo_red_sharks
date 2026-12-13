# Práctica 2: Sistema Modular de Nodos IoT

**Herencia, polimorfismo y encapsulamiento en Python**

| | |
| :--- | :--- |
| **Equipo** | POO Red Sharks |
| **Experiencia Educativa** | Temas Selectos de IIE II (IEDI 18005) |
| **Institución** | Facultad de Instrumentación Electrónica, Universidad Veracruzana |
| **Fecha de entrega** | 07/11/2026 |
| **Repositorio** | https://github.com/julyhdez04/poo_red_sharks |

---

## Resumen

Se desarrolló un sistema modular de nodos IoT simulado en Python, aplicando los tres pilares de la Programación Orientada a Objetos: herencia, polimorfismo y encapsulamiento. El sistema modela una red de dispositivos (dos sensores y un actuador) que se gestiona desde una interfaz HMI en consola, sin requerir hardware físico. El reporte completo se encuentra en [`docs/Reporte_Evidencias_P2.md`](docs/Reporte_Evidencias_P2.md).

## Tabla de contenido

1. [Objetivos](#1-objetivos)
2. [Estructura del repositorio](#2-estructura-del-repositorio)
3. [Diseño del sistema](#3-diseño-del-sistema)
4. [Implementación](#4-implementación)
5. [Requisitos y ejecución](#5-requisitos-y-ejecución)
6. [Resultados](#6-resultados)
7. [Conclusiones](#7-conclusiones)
8. [Referencias](#8-referencias)
9. [Autores](#9-autores)

---

## 1. Objetivos

**General.** Desarrollar un sistema modular de nodos IoT en Python empleando herencia, polimorfismo y encapsulamiento para simular la gestión y comunicación de múltiples dispositivos sin hardware físico.

**Específicos.**

* Diseñar una superclase base `NodoIoT` que centralice los atributos y comportamientos comunes.
* Implementar las subclases `NodoSensor` y `NodoActuador` con encapsulamiento y *setters* con validación.
* Ejecutar un bucle polimórfico sobre una colección heterogénea de objetos, sin condicionales por tipo.

## 2. Estructura del repositorio

```
practica-02/
├── src/
│   ├── nodo_iot.py        # Superclase NodoIoT
│   ├── nodos_hijos.py     # Subclases NodoSensor y NodoActuador
│   └── main.py            # Script principal (HMI en consola)
├── docs/
│   ├── capturas/          # Evidencias de ejecución
│   ├── Diagrama_Clases_UML_P2.png
│   └── Reporte_Evidencias_P2.md
└── README.md
```

## 3. Diseño del sistema

El diseño parte de un diagrama de clases UML que modela la herencia hacia la superclase `NodoIoT`.

![Diagrama de clases UML de la Práctica 2](docs/Diagrama_Clases_UML_P2.png)

### 3.1. Clases del sistema

| Clase | Rol | Atributos principales | Métodos principales |
| :--- | :--- | :--- | :--- |
| `NodoIoT` | Superclase | `id_dispositivo`, `ip`, `ubicacion`, `conectado` | `conectar()`, `enviar_telemetria()` |
| `NodoSensor` | Subclase | `magnitud`, `unidad`, `__rango_min`, `__rango_max`, `__lectura`, `__limite_alerta` | `leer()`, `enviar_telemetria()` |
| `NodoActuador` | Subclase | `tipo`, `__estado_activo`, `__potencia_pwm` | `encender()`, `apagar()`, `enviar_telemetria()` |

### 3.2. Encapsulamiento

El estado sensible de cada subclase es privado (prefijo `__`) y solo se modifica mediante *setters* que validan el dato:

| Clase | Atributo privado | Setter | `TypeError` | `ValueError` |
| :--- | :--- | :--- | :--- | :--- |
| `NodoSensor` | `__limite_alerta` | `limite_alerta` | Valores no numéricos, booleanos, `NaN` o infinito | Fuera de `rango_min`–`rango_max` |
| `NodoActuador` | `__potencia_pwm` | `potencia_pwm` | Valores no enteros o booleanos | Fuera de 0–100 |

El estado del actuador (`__estado_activo`) no tiene setter: solo cambia con `encender()` y `apagar()`.

## 4. Implementación

* **Herencia.** Las subclases reutilizan el constructor del padre con `super().__init__(id_dispositivo, ip, ubicacion)`, por lo que no repiten los atributos compartidos ni el método `conectar()`.
* **Polimorfismo.** Cada subclase sobrescribe `enviar_telemetria()`. El script principal lo invoca de forma uniforme sobre una lista mixta:

```python
red_iot = [sensor_temp, actuador_ventilador, sensor_luz]

for dispositivo in red_iot:
    dispositivo.enviar_telemetria()
```

* **Script principal.** Los `if/elif` de `main.py` dependen de la opción del menú elegida por el usuario, no del tipo de dispositivo.

El código fuente completo se encuentra en la carpeta [`src/`](src/).

## 5. Requisitos y ejecución

**Requisitos:** Python 3.x. No se usan librerías externas (solo `math` y `random` de la biblioteca estándar).

```bash
cd practica-02/src
python main.py
```

**Menú del HMI:**

| Opción | Acción |
| :--- | :--- |
| 1 | Conectar todos los nodos |
| 2 | Telemetría de toda la red |
| 3 | Cambiar límite de alerta de un sensor |
| 4 | Encender un actuador |
| 5 | Apagar un actuador |
| 0 | Salir |

## 6. Resultados

La ejecución del HMI confirma el comportamiento de los tres pilares:

* **Herencia:** la opción 1 conecta los tres nodos con el mismo método `conectar()`, definido una sola vez en `NodoIoT`.
* **Encapsulamiento:** un límite de 500 para un sensor de −10 a 60 °C es rechazado por el setter, igual que una potencia de 150 % en el ventilador; el estado del objeto no cambia. Leer `sensor.__limite_alerta` desde fuera de la clase produce un `AttributeError`.
* **Polimorfismo:** la opción 2 muestra tres salidas distintas con la misma llamada a `enviar_telemetria()`, sin condicionales por tipo. Las lecturas de los sensores son aleatorias dentro de su rango.

Las capturas de consola se encuentran en [`docs/capturas/`](docs/capturas/).

## 7. Conclusiones

* La herencia permitió centralizar el comportamiento común y evitar repetir código en cada tipo de nodo.
* El polimorfismo permitió iterar objetos de distintas clases sin condicionales, lo que simplifica el código.
* El encapsulamiento con *setters* validados evita estados inválidos y concentra las reglas en un solo lugar.
* El diagrama UML previo facilitó visualizar la jerarquía y sienta las bases para integrar hardware real en la siguiente práctica.

## 8. Referencias

* Python Software Foundation. (s. f.). *Built-in Functions: property*. Python 3 Documentation. https://docs.python.org/3/library/functions.html#property
* Python Software Foundation. (s. f.). *Built-in Functions: super*. Python 3 Documentation. https://docs.python.org/3/library/functions.html#super
* Python Software Foundation. (s. f.). *Classes*. The Python Tutorial. https://docs.python.org/3/tutorial/classes.html
* Material del curso, Práctica 2: Sistema Modular de Nodos IoT (Eminus, Universidad Veracruzana).

## 9. Autores

| Nombre | Matrícula UV | GitHub |
| :--- | :--- | :--- |
| Castillo Acosta Josué Marcelo | `S23013913` | [@Pinging78](https://github.com/Pinging78) |
| Hernández Hernández Juliana | `S23013963` | [@julyhdez04](https://github.com/julyhdez04) |
| Gil Martínez Daniel Alberto | `S23013953` | [@Mushi0w0](https://github.com/Mushi0w0) |
| Navarro Hernández Hugo Jesús | `S23013957` | [@Hiukilll](https://github.com/Hiukilll) |

Ver también [AUTHORS.md](../AUTHORS.md).
