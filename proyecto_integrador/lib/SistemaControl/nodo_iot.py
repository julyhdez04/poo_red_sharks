import time


class NodoIoT:
    """ Da a todos los nodos la misma interfaz: iniciar(), actualizar() e
        imprimir_serie(). actualizar(), llama a _ejecutar() cuando ya pasó 
        el intervalo del nodo.
    """

    def __init__(self, id_nodo, intervalo_ms):
        self._id = id_nodo
        self._intervalo_ms = 1
        self.intervalo_ms = intervalo_ms      # pasa por el setter (valida)
        self._activo = False
        self._ultimo = time.ticks_ms()
        print("[{}] instancia creada ({}), intervalo {} ms".format(
            self._id, type(self).__name__, self._intervalo_ms))

    # ---------- get / set ----------
    @property
    def id(self):
        return self._id

    @property
    def activo(self):
        return self._activo

    @property
    def intervalo_ms(self):
        return self._intervalo_ms

    @intervalo_ms.setter
    def intervalo_ms(self, valor):
        if not isinstance(valor, int) or isinstance(valor, bool) or valor < 1:
            raise ValueError("El intervalo debe ser un entero de al menos 1 ms.")
        self._intervalo_ms = valor

    # ---------- interfaz abstracta ----------
    def iniciar(self):
        raise NotImplementedError("iniciar() lo define cada subclase")

    def imprimir_serie(self):
        raise NotImplementedError("imprimir_serie() lo define cada subclase")

    def _ejecutar(self):
        raise NotImplementedError("_ejecutar() lo define cada subclase")

    # ---------- servicio común ----------
    def _activar(self):
        self._activo = True
        self._ultimo = time.ticks_ms()

    def actualizar(self):
        """Llamar seguido en el bucle. Devuelve True si hubo ejecución."""
        if not self._activo:
            return False
        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, self._ultimo) < self._intervalo_ms:
            return False
        self._ultimo = ahora
        self._ejecutar()
        return True
