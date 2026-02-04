
try:
    from gpiozero import Servo
    from gpiozero.pins.pigpio import PiGPIOFactory
except:
    pass

class ServoESC:
    def __init__(self, pin, min_pulse_width=0.5, max_pulse_width=2.5):
        """
        Inicializa el control de un servo o ESC utilizando gpiozero y pigpio.
        
        Args:
            pin (int): Pin GPIO donde esta conectado el servo/ESC.
            min_pulse_width (float): Ancho de pulso minimo en milisegundos.
            max_pulse_width (float): Ancho de pulso maximo en milisegundos.
        """
        factory = PiGPIOFactory()  # Usar pigpio para control preciso del PWM
        self.esc = Servo(
            pin,
            min_pulse_width=min_pulse_width / 1000,  # Convertir a segundos
            max_pulse_width=max_pulse_width / 1000,  # Convertir a segundos
            pin_factory=factory
        )

    def set_speed(self, speed):
        """
        Configura la velocidad del ESC.
        
        Args:
            speed (int): Velocidad en el rango de -100 a 100.
        """
        if -100 <= speed <= 100:
            self.esc.value = speed / 100  # Normalizar al rango -1 a 1
        else:
            raise ValueError("La velocidad debe estar en el rango de -100 a 100.")

    def stop(self):
        """
        Detiene el ESC/servo (lleva al punto neutro).
        """
        self.esc.mid()

    def cleanup(self):
        """
        Libera los recursos del GPIO (aunque gpiozero lo maneja automaticamente).
        """
        self.esc.value = None  # Deshabilitar el pin


        
"""
def map_joystick_to_motors(lx, ly):
    Maps joystick inputs to motor speeds.
    
    Args:
        lx (float): Horizontal input (-1 to 1, left-right).
        ly (float): Vertical input (-1 to 1, forward-backward).
    
    Returns:
        tuple: Normalized motor speeds for the left and right motors.

    # Calculate motor speeds based on joystick position
    left_motor = ly + lx    # Left motor speed (forward + left tilt)
    right_motor = ly - lx   # Right motor speed (forward - left tilt)

    # Normalize the motor speeds if they exceed the range [-1, 1]
    max_abs = max(abs(left_motor), abs(right_motor))  # Find the maximum absolute value
    if max_abs > 1:
        left_motor /= max_abs
        right_motor /= max_abs  # Scale both motor speeds

    return left_motor, right_motor

escIzq = ServoESC(pin=18)
escDer = ServoESC(pin=19)

try:
    while True:
        lx = float(input("Entrada jostick izquierdo lx  :"))
        ly = float(input("Entrada jostick izquierdo ly  :"))
        left_motor_speed, right_motor_speed = map_joystick_to_motors(lx, ly)
        
        escIzq.set_speed(left_motor_speed*100)
        escDer.set_speed(right_motor_speed*100)
    
        esc.set_speed(0)
        time.sleep(2)
        j = -100
        while j <= 100:  # Condicion para iterar de -100 a 100
            esc.set_speed(j)
            j += 2  # Incrementa j
            time.sleep(0.25)
      
except KeyboardInterrupt:
    print("Stopping...")
    escIzq.cleanup()
    escDer.cleanup()"""