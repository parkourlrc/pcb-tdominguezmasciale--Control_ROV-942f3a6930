class Filter:
    def __init__(self, alpha=0.2, max_delta=0.1, min_value=-100, max_value=100, dead_zone=1):
        self.alpha = alpha
        self.max_delta = max_delta
        self.min_value = min_value
        self.max_value = max_value
        self.dead_zone = dead_zone
        self.value = 0.0

    def update(self, target):
        # Aplicar zona muerta
        if abs(target) < self.dead_zone:
            target = 0

        # Filtro de primer orden
        filtered = self.value + self.alpha * (target - self.value)

        # Limitador de tasa de cambio
        delta = filtered - self.value
        delta = max(-self.max_delta, min(delta, self.max_delta))
        self.value += delta

        # Limitar valor a rango permitido
        self.value = max(self.min_value, min(self.value, self.max_value))

        return self.value