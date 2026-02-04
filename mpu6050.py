try:
    import pigpio
except:
    pass


import math
import time

class MPU6050:
    def __init__(self, pi, i2c_bus=1, address=0x68):
        """
        Inicializa el sensor MPU6050 usando pigpio para I2C.
        
        :param pi: Objeto pigpio.pi() compartido
        :param i2c_bus: Bus I2C (1 por defecto)
        :param address: Direccion I2C (0x68)
        """
        self.pi = pi
        if not self.pi.connected:
            raise RuntimeError("Error: pigpio no conectado")
        
        self.address = address
        self.handle = self.pi.i2c_open(i2c_bus, address)
        self._setup_sensor()

        self.accel_offsets = {'x': 0, 'y': 0, 'z': 0}
        self.gyro_offsets = {'x': 0, 'y': 0, 'z': 0}

    def _setup_sensor(self):
        """ Configura registros del sensor """
        self.pi.i2c_write_byte_data(self.handle, 0x6B, 0x00)  #Quitar modo sleep
        self.pi.i2c_write_byte_data(self.handle, 0x1C, 0x00)  #Rango +-2g
        self.pi.i2c_write_byte_data(self.handle, 0x1B, 0x00)  #Rango +-250 s

    def _read_16bit(self, reg):
        """ Lee valor de 16 bits con signo desde registro """
        _, data = self.pi.i2c_read_i2c_block_data(self.handle, reg, 2)
        value = (data[0] << 8) | data[1]
        return value if value < 0x8000 else value - 0x10000

    def update_accel_gyro(self):
        """ Actualiza lecturas del acelerometro y giroscopio """
        self.accel_x = self._read_16bit(0x3B) - self.accel_offsets['x']
        self.accel_y = self._read_16bit(0x3D) - self.accel_offsets['y']
        self.accel_z = self._read_16bit(0x3F) - self.accel_offsets['z']
        
        self.gyro_x = self._read_16bit(0x43) - self.gyro_offsets['x']
        self.gyro_y = self._read_16bit(0x45) - self.gyro_offsets['y']
        self.gyro_z = self._read_16bit(0x47) - self.gyro_offsets['z']

    def calibrate(self, samples=100):
        """ Calibracion automatica """
        print("Calibrando... Mantenga quieto el sensor")
        accel_sum = {'x':0, 'y':0, 'z':0}
        gyro_sum = {'x':0, 'y':0, 'z':0}

        for _ in range(samples):
            self.update_accel_gyro()
            accel_sum['x'] += self.accel_x
            accel_sum['y'] += self.accel_y
            accel_sum['z'] += self.accel_z
            gyro_sum['x'] += self.gyro_x
            gyro_sum['y'] += self.gyro_y
            gyro_sum['z'] += self.gyro_z
            time.sleep(0.05)

        self.accel_offsets['x'] = accel_sum['x'] // samples
        self.accel_offsets['y'] = accel_sum['y'] // samples
        self.accel_offsets['z'] = (accel_sum['z'] // samples) - 16384  # Ajuste 1g

        self.gyro_offsets['x'] = gyro_sum['x'] // samples
        self.gyro_offsets['y'] = gyro_sum['y'] // samples
        self.gyro_offsets['z'] = gyro_sum['z'] // samples

    def get_acceleration_g(self):
        """ Retorna aceleracion en g """
        return (self.accel_x/16384.0, 
                self.accel_y/16384.0, 
                self.accel_z/16384.0)

    def get_rotation(self):
        """ Retorna velocidad angular en s """
        return (self.gyro_x/131.0,
                self.gyro_y/131.0,
                self.gyro_z/131.0)

    def get_angles(self):
        """ Calcula angulos de inclinacion """
        roll = math.degrees(math.atan2(self.accel_y, math.sqrt(self.accel_x**2 + self.accel_z**2)))
        pitch = math.degrees(math.atan2(-self.accel_x, math.sqrt(self.accel_y**2 + self.accel_z**2)))
        return {'roll': roll, 'pitch': pitch}

    def close(self):
        """ Cierra conexion I2C """
        self.pi.i2c_close(self.handle)

"""
# Ejemplo de uso:

pi = pigpio.pi()
mpu = MPU6050(pi)

# Realiza la calibracion
mpu.calibrate()

try:
    while True:
        mpu.update_accel_gyro()
        acceleration = mpu.get_acceleration_g()
        rotation = mpu.get_rotation()
        angles = mpu.get_angles()

        print("Aceleracion (g):", acceleration)
        print("Rotacion (grados/seg):", rotation)
        print("Angulos (roll, pitch):", angles)
        print("-" * 40)
        time.sleep(1)
except KeyboardInterrupt:
    print("Programa terminado.")
finally:
    mpu.close()
    pi.stop()
 """