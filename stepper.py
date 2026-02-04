try:
    import RPi.GPIO as GPIO
except:
    pass

import time

class StepperMotor:
    def __init__(self, motor_pins, step_delay=0.002):
        self.motor_pins = motor_pins
        self.step_delay = step_delay

        # Configurar pines como salida
        GPIO.setmode(GPIO.BCM)                                    #Uso nominacion GPIO
        GPIO.setup(self.motor_pins, GPIO.OUT, initial=GPIO.LOW)
        
        # Secuencia de pasos para 28BYJ-48 (4 pasos por vuelta completa del rotor interno)

        self.step_sequence = [
            [1,0,0,0],
            [1,1,0,0],
            [0,1,0,0],
            [0,1,1,0],
            [0,0,1,0],
            [0,0,1,1],
            [0,0,0,1],
            [1,0,0,1]
        ]


        """         
        self.step_sequence = [
            [1, 0, 0, 0],
            [0, 1, 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1]
        ]
        """

    def step(self, steps):
        direction = 1 if steps > 0 else -1
        steps = abs(steps)
        
        step_index = 0
        sequence = self.step_sequence if direction == 1 else list(reversed(self.step_sequence))
        
        for _ in range(steps):
            pattern = sequence[step_index % len(sequence)]
            for pin, value in zip(self.motor_pins, pattern):
                GPIO.output(pin, value)
            time.sleep(self.step_delay)
            step_index += 1
            
    def cleanup(self):
        GPIO.output(self.motor_pins, GPIO.LOW)
        GPIO.cleanup()
"""
# Definir pines segun la ubicacion fisica en la Raspberry Pi 4B
motor_pins = [4, 17, 27, 22]  # IN1, IN2, IN3, IN4

# Crear el objeto motor
stepper = StepperMotor(motor_pins)

try:
    while True:
        a = int(input("Giro: "))
        print(a)
        if a>0:
            print("Girando en sentido horario " + str(a))
        else:
            print("Girando en sentido antihorario " + str(a))
        stepper.step(a)  # Giro de 360 en una direccion
        time.sleep(0.5)
        
        #print("Girando en sentido horario")
        #stepper.step(50)  # Giro de 360 en la otra direccion
        #time.sleep(0.5)

except KeyboardInterrupt:
    print("\nDeteniendo motor y limpiando GPIO.")
    stepper.cleanup()
"""