# Escala de la OMS: (índice máximo del nivel, nombre)
NIVELES = ((2, "bajo"), (5, "moderado"), (7, "alto"), (10, "muy alto"))


def nivel_uv(indice):
    """Nombre del nivel de riesgo para un índice UV (None si no hay lectura)."""
    if indice is None:
        return None
    n = int(indice)
    for tope, nombre in NIVELES:
        if n <= tope:
            return nombre
    return "extremo"
