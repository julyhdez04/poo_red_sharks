from SistemaControl.nodo_iot import NodoIoT

#CLASE ABSTRACTA (por convención) y HERENCIA: ActuadorBase hereda de NodoIoT
class ActuadorBase(NodoIoT):

    def __init__(self, id_nodo, intervalo_ms):
        #HERENCIA: super() llama al constructor de la clase padre
        super().__init__(id_nodo, intervalo_ms)
        #ENCAPSULAMIENTO: atributo protegido
        self._encendido = False

    #PROPIEDAD (@property): getter de solo lectura, protege _encendido
    @property
    def encendido(self):
        return self._encendido

    #MÉTODO ABSTRACTO: obliga a las subclases a implementarlo
    #(abstracción; se fuerza con NotImplementedError)
    def aplicar_salida(self):
        """Escribe en el hardware el estado actual."""
        raise NotImplementedError("aplicar_salida() lo define cada subclase")

    #SOBRESCRITURA (override) de _ejecutar() de NodoIoT
    #PATRÓN MÉTODO PLANTILLA: NodoIoT define cuándo se ejecuta, la subclase define qué hace
    def _ejecutar(self):
        self.aplicar_salida()