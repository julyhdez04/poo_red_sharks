"""Dashboard HMI de supervisión de la estación meteorológica (Tkinter + POO).

Estructura de clases:
    TarjetaMedida    valor grande + barra de nivel + detalle
    GraficaLinea     gráfica de los últimos datos dibujada sobre un Canvas
    DashboardHMI     ventana principal: la GUI completa vive encapsulada aquí
Los datos llegan desde un hilo secundario (lector_serie.py) por una queue.Queue,
así la ventana nunca se congela esperando al puerto serie.
"""
import queue
import time
import tkinter as tk
from collections import deque
from tkinter import filedialog, messagebox, scrolledtext, ttk

from alarmas import ALARMA, INFO, GestorAlarmas
from lector_serie import LectorSerie, LectorSimulado, listar_puertos
from telemetria import ParserTelemetria

COLORES_UV = {"bajo": "#16a34a", "moderado": "#ca8a04", "alto": "#ea580c",
              "muy alto": "#dc2626", "extremo": "#9333ea"}
COLOR_OK = "#16a34a"
COLOR_AVISO = "#d97706"
COLOR_APAGADO = "#9ca3af"
COLOR_SECUNDARIO = "#6b7280"


class TarjetaMedida(ttk.LabelFrame):
    """Etiqueta con el valor actual, una barra de nivel y una línea de detalle."""

    def __init__(self, padre, titulo, unidad, minimo, maximo, decimales=1):
        super().__init__(padre, text=titulo, padding=10)
        # ENCAPSULAMIENTO: la configuración de la tarjeta es privada
        self._unidad = unidad
        self._minimo = minimo
        self._maximo = maximo
        self._decimales = decimales

        self._valor = tk.StringVar(value="--")
        self._detalle = tk.StringVar(value=" ")
        self._etiqueta = ttk.Label(self, textvariable=self._valor,
                                   font=("TkDefaultFont", 22, "bold"))
        self._etiqueta.pack(anchor="w")
        self._barra = ttk.Progressbar(self, maximum=maximo - minimo, mode="determinate")
        self._barra.pack(fill="x", pady=(6, 4))
        ttk.Label(self, textvariable=self._detalle, foreground=COLOR_SECUNDARIO,
                  justify="left").pack(anchor="w")

    def actualizar(self, valor, detalle=" ", color=None):
        if valor is None:
            self._valor.set("--")
            self._barra["value"] = 0
        else:
            self._valor.set("{:.{d}f} {}".format(valor, self._unidad, d=self._decimales))
            acotado = min(max(valor, self._minimo), self._maximo)
            self._barra["value"] = acotado - self._minimo
        self._detalle.set(detalle or " ")
        self._etiqueta.configure(foreground=color or "")


class GraficaLinea(tk.Canvas):
    """Gráfica sencilla de los últimos N datos (el más nuevo queda a la derecha)."""

    def __init__(self, padre, titulo, color, maximo_puntos=120):
        super().__init__(padre, height=150, bg="white", highlightthickness=1,
                         highlightbackground="#d1d5db")
        self._titulo = titulo
        self._color = color
        self._maximo_puntos = maximo_puntos
        self._datos = deque(maxlen=maximo_puntos)
        self.bind("<Configure>", lambda _evento: self._dibujar())

    def agregar(self, valor):
        self._datos.append(valor)
        self._dibujar()

    def limpiar(self):
        self._datos.clear()
        self._dibujar()

    def _dibujar(self):
        self.delete("all")
        ancho, alto = self.winfo_width(), self.winfo_height()
        if ancho < 80 or alto < 60:             # la ventana aún no se ha dibujado
            return
        self.create_text(8, 7, anchor="nw", text=self._titulo, fill="#374151",
                         font=("TkDefaultFont", 9, "bold"))
        if len(self._datos) < 2:
            self.create_text(ancho / 2, alto / 2, text="Esperando datos…", fill="#9ca3af")
            return

        minimo, maximo = min(self._datos), max(self._datos)
        if maximo - minimo < 0.2:               # evita dividir entre cero con datos planos
            minimo, maximo = minimo - 0.1, maximo + 0.1
        izq, der, arriba, abajo = 50, ancho - 10, 28, alto - 12

        for i in range(4):
            y = arriba + (abajo - arriba) * i / 3
            self.create_line(izq, y, der, y, fill="#e5e7eb")
            self.create_text(izq - 5, y, anchor="e", fill=COLOR_SECUNDARIO,
                             text="{:.1f}".format(maximo - (maximo - minimo) * i / 3),
                             font=("TkDefaultFont", 8))

        paso = (der - izq) / (self._maximo_puntos - 1)
        n = len(self._datos)
        puntos = []
        for i, valor in enumerate(self._datos):
            puntos.append(der - paso * (n - 1 - i))
            puntos.append(abajo - (abajo - arriba) * (valor - minimo) / (maximo - minimo))
        self.create_line(*puntos, fill=self._color, width=2)


class DashboardHMI:
    """Ventana principal del dashboard. Toda la GUI está encapsulada en esta clase."""

    PERIODO_COLA_MS = 100
    PERIODO_ENLACE_MS = 1000
    MAX_LINEAS_BITACORA = 1000
    BAUDIOS = ("9600", "57600", "115200")

    def __init__(self, demo=False):
        self._raiz = tk.Tk()
        self._raiz.title("Estación meteorológica LoRa — Dashboard HMI")
        self._raiz.geometry("1120x820")
        self._raiz.minsize(960, 720)

        # Comunicación con los hilos lectores
        self._cola = queue.Queue()
        self._lector = None
        self._lector_saliente = None

        # Lógica de datos
        self._parser = ParserTelemetria()
        self._alarmas = GestorAlarmas()
        self._ultima_lectura = None
        self._ultimo_paquete = None

        self._construir_estilos()
        self._construir_barra_conexion()
        self._construir_tarjetas()
        self._construir_graficas()
        self._construir_bitacora()

        self._raiz.protocol("WM_DELETE_WINDOW", self._cerrar)
        self._raiz.after(self.PERIODO_COLA_MS, self._procesar_cola)
        self._raiz.after(self.PERIODO_ENLACE_MS, self._revisar_enlace)
        self._actualizar_puertos()
        self._actualizar_botones()
        self._registrar("Dashboard listo. Elige el puerto de la Pico receptora y presiona Conectar.",
                        "sistema")
        if demo:
            self._raiz.after(300, self._iniciar_demo)

    def ejecutar(self):
        self._raiz.mainloop()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _construir_estilos(self):
        estilo = ttk.Style()
        if "clam" in estilo.theme_names():
            estilo.theme_use("clam")
        estilo.configure("TLabelframe.Label", font=("TkDefaultFont", 10, "bold"))

    def _construir_barra_conexion(self):
        ttk.Label(self._raiz, text="Estación meteorológica con telemetría LoRa",
                  font=("TkDefaultFont", 15, "bold")).pack(anchor="w", padx=12, pady=(10, 0))

        barra = ttk.Frame(self._raiz, padding=(12, 8, 12, 4))
        barra.pack(fill="x")

        ttk.Label(barra, text="Puerto:").pack(side="left")
        self._puerto = tk.StringVar()
        self._combo_puerto = ttk.Combobox(barra, textvariable=self._puerto, width=18)
        self._combo_puerto.pack(side="left", padx=(4, 2))
        ttk.Button(barra, text="↻", width=3,
                   command=self._actualizar_puertos).pack(side="left", padx=(0, 10))

        ttk.Label(barra, text="Baudios:").pack(side="left")
        self._baudios = tk.StringVar(value="115200")
        ttk.Combobox(barra, textvariable=self._baudios, values=self.BAUDIOS, width=8,
                     state="readonly").pack(side="left", padx=(4, 10))

        self._boton_conectar = ttk.Button(barra, text="Conectar", command=self._alternar_conexion)
        self._boton_conectar.pack(side="left")
        self._boton_demo = ttk.Button(barra, text="Modo demo", command=self._alternar_demo)
        self._boton_demo.pack(side="left", padx=6)

        self._estado = tk.StringVar(value="Desconectado")
        ttk.Label(barra, textvariable=self._estado).pack(side="right")
        self._punto = ttk.Label(barra, text="●", foreground=COLOR_APAGADO,
                                font=("TkDefaultFont", 14))
        self._punto.pack(side="right", padx=(0, 4))

    def _construir_tarjetas(self):
        cuadro = ttk.Frame(self._raiz, padding=(12, 4, 12, 0))
        cuadro.pack(fill="x")
        for columna in range(4):
            cuadro.columnconfigure(columna, weight=1, uniform="tarjeta")

        self._tarjeta_t = TarjetaMedida(cuadro, "Temperatura", "°C", -10, 50, 2)
        self._tarjeta_p = TarjetaMedida(cuadro, "Presión", "hPa", 700, 1100, 2)
        self._tarjeta_h = TarjetaMedida(cuadro, "Humedad", "%", 0, 100, 1)
        self._tarjeta_alt = TarjetaMedida(cuadro, "Altitud (barométrica)", "m", 0, 3000, 0)
        for columna, tarjeta in enumerate((self._tarjeta_t, self._tarjeta_p,
                                           self._tarjeta_h, self._tarjeta_alt)):
            tarjeta.grid(row=0, column=columna, sticky="nsew", padx=4, pady=4)

        self._tarjeta_uv = TarjetaMedida(cuadro, "Índice UV", "", 0, 12, 1)
        self._tarjeta_uv.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)

        gps = ttk.LabelFrame(cuadro, text="GPS", padding=10)
        gps.grid(row=1, column=1, columnspan=2, sticky="nsew", padx=4, pady=4)
        self._gps_estado = tk.StringVar(value="--")
        self._gps_posicion = tk.StringVar(value="Sin posición")
        self._gps_detalle = tk.StringVar(value="Altitud GPS: -- · Satélites: -- · Hora: --")
        self._gps_etiqueta = ttk.Label(gps, textvariable=self._gps_estado,
                                       font=("TkDefaultFont", 16, "bold"))
        self._gps_etiqueta.pack(anchor="w")
        ttk.Label(gps, textvariable=self._gps_posicion,
                  font=("TkDefaultFont", 12)).pack(anchor="w", pady=(6, 2))
        ttk.Label(gps, textvariable=self._gps_detalle,
                  foreground=COLOR_SECUNDARIO).pack(anchor="w")

        self._tarjeta_enlace = TarjetaMedida(cuadro, "Enlace LoRa (RSSI)", "dBm", -140, -30, 0)
        self._tarjeta_enlace.grid(row=1, column=3, sticky="nsew", padx=4, pady=4)
        self._actualizar_tarjeta_enlace()

    def _construir_graficas(self):
        cuadro = ttk.Frame(self._raiz, padding=(12, 4, 12, 0))
        cuadro.pack(fill="x")
        for columna in range(3):
            cuadro.columnconfigure(columna, weight=1, uniform="grafica")
        self._graf_t = GraficaLinea(cuadro, "Temperatura (°C)", "#e4572e")
        self._graf_p = GraficaLinea(cuadro, "Presión (hPa)", "#2e86de")
        self._graf_h = GraficaLinea(cuadro, "Humedad (%)", "#14b8a6")
        for columna, grafica in enumerate((self._graf_t, self._graf_p, self._graf_h)):
            grafica.grid(row=0, column=columna, sticky="nsew", padx=4, pady=4)

    def _construir_bitacora(self):
        marco = ttk.LabelFrame(self._raiz, text="Bitácora de eventos y alarmas", padding=8)
        marco.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        barra = ttk.Frame(marco)
        barra.pack(fill="x")
        self._mostrar_cruda = tk.BooleanVar(value=False)
        ttk.Checkbutton(barra, text="Mostrar también las líneas crudas del puerto",
                        variable=self._mostrar_cruda).pack(side="left")
        ttk.Button(barra, text="Guardar…", command=self._guardar_bitacora).pack(side="right")
        ttk.Button(barra, text="Limpiar", command=self._limpiar_bitacora).pack(side="right", padx=6)

        self._texto = scrolledtext.ScrolledText(marco, height=9, wrap="word", state="disabled",
                                                font=("TkFixedFont", 9))
        self._texto.pack(fill="both", expand=True, pady=(6, 0))
        self._texto.tag_configure(ALARMA, foreground="#b91c1c", font=("TkFixedFont", 9, "bold"))
        self._texto.tag_configure(INFO, foreground="#1d4ed8")
        self._texto.tag_configure("raw", foreground=COLOR_SECUNDARIO)
        self._texto.tag_configure("sistema", foreground="#374151")

    # ------------------------------------------------------------------
    # Conexión
    # ------------------------------------------------------------------
    def _actualizar_puertos(self):
        puertos = listar_puertos()
        self._combo_puerto.configure(values=puertos)
        if puertos and self._puerto.get() not in puertos:
            self._puerto.set(puertos[0])

    def _actualizar_botones(self):
        activo = self._lector is not None
        es_demo = isinstance(self._lector, LectorSimulado)
        self._boton_conectar.configure(
            text="Desconectar" if activo and not es_demo else "Conectar",
            state="disabled" if es_demo else "normal")
        self._boton_demo.configure(
            text="Detener demo" if es_demo else "Modo demo",
            state="disabled" if activo and not es_demo else "normal")

    def _alternar_conexion(self):
        if self._lector is not None:
            self._detener_lector("Desconectado por el usuario")
            return
        puerto = self._puerto.get().strip()
        if not puerto:
            messagebox.showwarning("Sin puerto", "Elige o escribe el puerto de la Pico receptora.")
            return
        self._iniciar_lector(LectorSerie(self._cola, puerto, int(self._baudios.get())))

    def _alternar_demo(self):
        if self._lector is not None:
            self._detener_lector("Demo detenido")
        else:
            self._iniciar_demo()

    def _iniciar_demo(self):
        if self._lector is None:
            self._iniciar_lector(LectorSimulado(self._cola))

    def _iniciar_lector(self, lector):
        # Si el hilo anterior aún está cerrando el puerto, se le da un momento
        if self._lector_saliente is not None and self._lector_saliente.is_alive():
            self._lector_saliente.join(timeout=1.0)
        self._parser.reiniciar_contadores()
        self._alarmas.reiniciar()
        self._ultima_lectura = None
        self._ultimo_paquete = None
        self._limpiar_valores()
        self._lector = lector
        self._lector.start()
        self._poner_estado("Conectando…", COLOR_AVISO)
        self._actualizar_botones()

    def _detener_lector(self, motivo):
        if self._lector is None:
            return
        self._lector.detener()
        self._lector_saliente = self._lector
        self._lector = None                   # los mensajes que falten de ese hilo se descartan
        self._poner_estado("Desconectado", COLOR_APAGADO)
        self._registrar(motivo, INFO)
        self._actualizar_botones()

    def _poner_estado(self, texto, color):
        self._estado.set(texto)
        self._punto.configure(foreground=color)

    # ------------------------------------------------------------------
    # Datos que llegan de los hilos
    # ------------------------------------------------------------------
    def _procesar_cola(self):
        try:
            for _ in range(300):                # tope por vuelta para no acaparar la GUI
                origen, tipo, texto = self._cola.get_nowait()
                if origen is self._lector:      # ignora a lectores que ya se detuvieron
                    self._atender(tipo, texto)
        except queue.Empty:
            pass
        self._raiz.after(self.PERIODO_COLA_MS, self._procesar_cola)

    def _atender(self, tipo, texto):
        if tipo == "conectado":
            self._poner_estado(texto, COLOR_OK)
            self._registrar("Conectado: " + texto, INFO)
        elif tipo == "linea":
            self._atender_linea(texto)
        elif tipo == "error":
            self._registrar("Error de comunicación: " + texto, ALARMA)
        elif tipo == "cerrado":                 # el hilo terminó por su cuenta (error o cable)
            self._lector_saliente = self._lector
            self._lector = None
            self._poner_estado("Desconectado", COLOR_APAGADO)
            self._registrar("Conexión cerrada", INFO)
            self._actualizar_botones()

    def _atender_linea(self, texto):
        reconocida, lectura = self._parser.procesar_linea(texto)
        if not reconocida:
            # Mensajes del firmware que no son telemetría (arranque, paquetes inválidos)
            etiqueta = ALARMA if texto.lower().startswith("paquete invalido") else "sistema"
            self._registrar(texto, etiqueta)
        elif self._mostrar_cruda.get() and texto.strip():
            self._registrar(texto, "raw")

        if lectura is not None:
            self._mostrar_lectura(lectura)

    def _mostrar_lectura(self, lectura):
        self._ultima_lectura = lectura
        self._ultimo_paquete = lectura.instante

        self._tarjeta_t.actualizar(lectura.temperatura)
        self._tarjeta_p.actualizar(lectura.presion)
        self._tarjeta_h.actualizar(lectura.humedad)
        altitud = lectura.altitud_barometrica
        self._tarjeta_alt.actualizar(altitud, "Estimada con la presión")

        if lectura.uv_presente and lectura.uv_indice is not None:
            nivel = lectura.nivel_uv
            detalle = "Riesgo: {}".format(nivel)
            if lectura.uv_mv is not None:
                detalle += " · {:.0f} mV".format(lectura.uv_mv)
            self._tarjeta_uv.actualizar(lectura.uv_indice, detalle, COLORES_UV.get(nivel))
        else:
            self._tarjeta_uv.actualizar(None, "Sin lectura de UV")

        if lectura.fix and lectura.latitud is not None:
            self._gps_estado.set("Fix obtenido")
            self._gps_etiqueta.configure(foreground=COLOR_OK)
            self._gps_posicion.set("{:.6f}, {:.6f}".format(lectura.latitud, lectura.longitud))
        else:
            self._gps_estado.set("Buscando señal…")
            self._gps_etiqueta.configure(foreground=COLOR_AVISO)
            self._gps_posicion.set("Sin posición")
        self._gps_detalle.set("Altitud GPS: {} · Satélites: {} · Hora: {}".format(
            "--" if lectura.altitud_gps is None else "{:.1f} m".format(lectura.altitud_gps),
            lectura.satelites, lectura.hora or "--"))

        self._graf_t.agregar(lectura.temperatura)
        self._graf_p.agregar(lectura.presion)
        self._graf_h.agregar(lectura.humedad)
        self._actualizar_tarjeta_enlace()

        self._registrar("Paquete #{}  {}".format(self._parser.lecturas, lectura.resumen()), "sistema")
        for severidad, mensaje in self._alarmas.evaluar(lectura):
            self._registrar(mensaje, severidad)

    def _limpiar_valores(self):
        for tarjeta in (self._tarjeta_t, self._tarjeta_p, self._tarjeta_h,
                        self._tarjeta_alt, self._tarjeta_uv):
            tarjeta.actualizar(None)
        for grafica in (self._graf_t, self._graf_p, self._graf_h):
            grafica.limpiar()
        self._gps_estado.set("--")
        self._gps_etiqueta.configure(foreground="")
        self._gps_posicion.set("Sin posición")
        self._gps_detalle.set("Altitud GPS: -- · Satélites: -- · Hora: --")
        self._actualizar_tarjeta_enlace()

    def _actualizar_tarjeta_enlace(self):
        lectura = self._ultima_lectura
        rssi = None if lectura is None else lectura.rssi
        snr = "--" if lectura is None or lectura.snr is None else "{:.1f} dB".format(lectura.snr)
        hace = "--" if self._ultimo_paquete is None else "{:.0f} s".format(
            time.time() - self._ultimo_paquete)
        self._tarjeta_enlace.actualizar(
            rssi, "SNR: {}\nPaquetes: {} · Inválidos: {}\nÚltimo hace: {}".format(
                snr, self._parser.lecturas, self._parser.invalidos, hace))

    def _revisar_enlace(self):
        if self._lector is not None and self._ultimo_paquete is not None:
            aviso = self._alarmas.revisar_enlace(time.time() - self._ultimo_paquete)
            if aviso is not None:
                self._registrar(aviso[1], aviso[0])
        self._actualizar_tarjeta_enlace()
        self._raiz.after(self.PERIODO_ENLACE_MS, self._revisar_enlace)

    # ------------------------------------------------------------------
    # Bitácora
    # ------------------------------------------------------------------
    def _registrar(self, mensaje, etiqueta="sistema"):
        marca = time.strftime("%H:%M:%S")
        self._texto.configure(state="normal")
        self._texto.insert("end", "[{}] {}\n".format(marca, mensaje), etiqueta)
        total = int(self._texto.index("end-1c").split(".")[0])
        if total > self.MAX_LINEAS_BITACORA:
            self._texto.delete("1.0", "{}.0".format(total - self.MAX_LINEAS_BITACORA))
        self._texto.configure(state="disabled")
        self._texto.see("end")

    def _limpiar_bitacora(self):
        self._texto.configure(state="normal")
        self._texto.delete("1.0", "end")
        self._texto.configure(state="disabled")

    def _guardar_bitacora(self):
        ruta = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Texto", "*.txt")],
            initialfile=time.strftime("bitacora_%Y%m%d_%H%M%S.txt"))
        if ruta:
            with open(ruta, "w", encoding="utf-8") as archivo:
                archivo.write(self._texto.get("1.0", "end"))

    # ------------------------------------------------------------------
    def _cerrar(self):
        if self._lector is not None:
            self._lector.detener()
        self._raiz.destroy()
