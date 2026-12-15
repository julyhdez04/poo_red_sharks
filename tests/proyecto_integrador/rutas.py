"""Agrega al sys.path las carpetas del proyecto integrador para poder probarlo en la PC.

El firmware usa `time.ticks_ms()` y `time.ticks_diff()` (MicroPython). Aquí se
emulan con `time.monotonic()` para correr las clases sin la Pico.
"""
import sys
import time
from pathlib import Path

PROYECTO = Path(__file__).resolve().parents[2] / "proyecto_integrador"

for carpeta in (PROYECTO / "lib", PROYECTO / "src" / "dashboard"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))

if not hasattr(time, "ticks_ms"):
    time.ticks_ms = lambda: int(time.monotonic() * 1000)
    time.ticks_diff = lambda a, b: a - b
    time.sleep_ms = lambda ms: time.sleep(ms / 1000)
