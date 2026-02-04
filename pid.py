import time

class PID:
    """Clase PID para controlar el sistema con ganancias ajustables, calculo preciso del delta de tiempo y limites de salida."""

    def __init__(self, kp, ki, kd, actual_value, set_point, integral_limit=1000, derivative_filter=0.1, max_output=100, min_output=-100):
        # Inicialización de los parametros del controlador PID
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.set_point = set_point
        self.actual_value = actual_value
        self.error_act = set_point - actual_value
        self._integral = 0  # Inicializamos la integral como variable privada
        self._error_anterior = self.error_act  # Inicializamos el error anterior
        self.integral_limit = integral_limit  # Limite para la integral
        self.derivative_filter = derivative_filter  # Factor de suavizado para la derivada
        self.derivada_anterior = 0 #Para la derivada anterior y el filtro de primer orden
        self.last_time = time.time()  # Inicializamos el tiempo de la ultima llamada
        self.max_output = max_output
        self.min_output = min_output

    def set_ks(self, kp, ki, kd):
        """Actualiza las constantes Kp, Ki y Kd del controlador."""
        self.kp = kp
        self.ki = ki
        self.kd = kd

    def set_sp(self, set_point):
        """Actualiza el punto de referencia (set point) del controlador."""
        self.set_point = set_point

    def set_actualvalue(self, actual_value):
        """Actualiza el valor actual del sistema y recalcula el error."""
        self.actual_value = actual_value
        self._error_anterior = self.error_act  # Guardamos el error anterior antes de actualizar
        self.error_act = self.set_point - self.actual_value

    def get_output(self):
        """Calcula la salida del controlador PID y verifica los limites."""

        # Calcular delta_t
        current_time = time.time()
        delta_t = current_time - self.last_time
        self.last_time = current_time

        # Calculo de los terminos P, I y D
        P = self.kp * self.error_act
        I = self.ki * self._integrar(self.error_act, delta_t)
        D = self.kd * self._derivar(self.error_act, delta_t)

        # Calcular la salida del controlador
        output = P + I + D

        # Verificar los limites de salida
        if output > self.max_output:
            return self.max_output
        elif output < self.min_output:
            return self.min_output
        else:
            return output

    def _integrar(self, ErrAct, delta_t):
        self._integral += delta_t * ((self._error_anterior + ErrAct) / 2)
        # Limitar la integral para evitar el windup
        if self._integral > self.integral_limit:
            self._integral = self.integral_limit
        elif self._integral < -self.integral_limit:
            self._integral = -self.integral_limit
        return self._integral

    def _derivar(self, ErrAct, delta_t):
        """Calcula la derivada del error con un filtro para suavizarla."""
        if delta_t == 0:
            return self.derivada_anterior  # Evita la división por cero

        derivada_bruta = (ErrAct - self._error_anterior) / delta_t

        # Aplicar filtro de primer orden
        derivada = self.derivative_filter * derivada_bruta + (1 - self.derivative_filter) * self.derivada_anterior

        # Guardar el valor actual para la siguiente iteración
        self.derivada_anterior = derivada

        return derivada

    def reset(self):
        """Reinicia los valores del PID."""
        self._integral = 0
        self._error_anterior = 0
        self.derivada_anterior = 0
        self.error_act = self.set_point - self.actual_value
        self.last_time = time.time()  # Reiniciar el tiempo de la ultima llamada