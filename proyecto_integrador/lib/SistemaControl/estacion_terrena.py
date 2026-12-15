class EstacionTerrena:
    """Clase principal del receptor: guarda los nodos y los recorre en cada ciclo.

    Es el equivalente de EstacionMeteorologica para el lado de tierra. Hoy solo
    tiene el ReceptorLoRa, pero como trabaja con una lista de NodoIoT, agregar
    otro nodo (un LED de enlace, una pantalla) no obliga a cambiar el ciclo.
    """

    def __init__(self, receptor):
        self._receptor = receptor
        self._nodos = [receptor]

    @property
    def receptor(self):
        return self._receptor

    def iniciar(self):
        for nodo in self._nodos:
            nodo.iniciar()

    def ciclo(self):
        """Una vuelta del bucle principal. No bloquea."""
        for nodo in self._nodos:        # POLIMORFISMO: se llama igual a cualquier nodo
            nodo.actualizar()
