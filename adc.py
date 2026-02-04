try:
    import spidev
    import pigpio
except:
    pass

import time

class ADC:
    def __init__(self, pi, cs_pin, vref=5, spi_bus=0, spi_device=0, spi_speed=1000000):
        """
        Controlador MCP3208 via SPI.
        
        :param pi: Objeto pigpio.pi() compartido
        :param cs_pin: Pin GPIO para Chip Select
        :param vref: Voltaje de referencia (3.3V)
        :param spi_bus: Bus SPI (0)
        :param spi_device: Dispositivo SPI (0)
        :param spi_speed: Velocidad SPI (1MHz)
        """
        self.pi = pi
        self.vref = vref
        self.cs_pin = cs_pin
        
        self.spi = spidev.SpiDev()
        self.spi.open(spi_bus, spi_device)
        self.spi.max_speed_hz = spi_speed
        
        self.pi.set_mode(self.cs_pin, pigpio.OUTPUT)
        self.pi.write(self.cs_pin, 1)  # CS inactivo

    def read_channel(self, channel):
        """ Lee canal ADC (0-7) """
        if channel < 0 or channel > 7:
            raise ValueError("Canal debe ser 0-7")
        
        self.pi.write(self.cs_pin, 0)  # CS activo
        adc = self.spi.xfer2([6 | (channel >> 2), channel << 6, 0])
        self.pi.write(self.cs_pin, 1)  # CS inactivo
        return ((adc[1] & 0x0F) << 8) | adc[2]

    def convert_to_voltage(self, value):
        """ Convierte valor ADC a voltaje """
        return self.vref * (value / 4095)

    def close(self):
        """ Cierra conexion SPI """
        self.spi.close()

"""
# Ejemplo de uso:
pi = pigpio.pi()
adc = ADC(pi, cs_pin=8)

try:
    while True:
        for i in range(0,7):
            valor = adc.read_channel(i)
            print(i, adc.to_voltage(valor))
            time.sleep(1)
except KeyboardInterrupt:
    print("Programa terminado.")
finally:
    adc.close()
    pi.stop()
    
"""