import logging
import threading
import time
from queue import Queue
from flask import Flask, request, render_template, jsonify
from pid import PID
import math
import random
from filters import Filter                          # Import the Filter class
import subprocess                                   # Para el apagado y prendido de la raspi

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

from ServoESC import ServoESC
from mpu6050 import MPU6050
from adc import ADC


# Para medir el tiempo de ejecucion
import datetime
system_start_time = datetime.datetime.now()

# Voy a hacer que sea ejecutable en otros entornos aparte de la Raspberry Pi
# Para testing, y para que no se rompa si algo del hardware falla

# Hardware status tracking
hardware_status = {
    "gpio": False,
    "motors": False,
    "pigpio": False,
    "mpu6050": False,
    "adc": False
}

try:
    import RPi.GPIO as GPIO
    import pigpio
    Hardware = True
    hardware_status["gpio"] = True
except:
    Hardware = False
    hardware_status["gpio"] = False

try:
    escMDI = ServoESC(pin=12)
    escMDD = ServoESC(pin=19)
    escMS = ServoESC(pin=13)
    escMaux = ServoESC(pin=18)
    hardware_status["motors"] = True
except Exception as e:
    hardware_status["motors"] = False
    #print(f"Error inicializando motores: {e}")

try:
    pi = pigpio.pi()
    if not pi.connected:
        hardware_status["pigpio"] = False
        #print("Error: No se pudo conectar a pigpio")
    else:
        hardware_status["pigpio"] = True
except Exception as e:
    hardware_status["pigpio"] = False
    #print(f"Error pigpio: {e}")

try:
    mpu = MPU6050(pi)
    mpu.calibrate()
    hardware_status["mpu6050"] = True
except Exception as e:
    hardware_status["mpu6050"] = False
    #print(f"Error inicializando MPU6050: {e}")

try:
    adc = ADC(pi, cs_pin=8, vref=5)
    hardware_status["adc"] = True
except Exception as e:
    hardware_status["adc"] = False
    #print(f"Error inicializando ADC: {e}")

try:
    OUTPUT_PINS = [5, 6, 16, 26]
    for pin in OUTPUT_PINS:
        GPIO.setup(pin, GPIO.OUT)
        GPIO.output(pin, GPIO.LOW)
except:
    pass

# Flask app
app = Flask(__name__)

# Shared resources
gamepad_data_queue = Queue()
prof_lock = threading.Lock()
pid_lock = threading.Lock()

# Gamepad state
gamepad_state = {
    "left_joystick": {"x": 0, "y": 0},
    "right_joystick": {"x": 0, "y": 0},
    "buttons": {
        "A": False, "B": False, "X": False, "Y": False,
        "LB": False, "RB": False,
        "Back": False, "Start": False,
        "LS": False, "RS": False
    },
    "triggers": {"LT": 0.0, "RT": 0.0},
    "dpad": {"Up": False, "Down": False, "Left": False, "Right": False}
}

# Sensor and PID setup
pid_active = False
set_prof = 0          

#Esta profundiada realmente deberia ser la profundiad acual cuando inicializo el PID, por lo que deberia                      
#De definir la profundidad en el set point del objeto PID al crear al hacer toggle del PID
prof_act = 5
pid_prof = PID(0, 0, 0, 0, 0)

pid_mode = 'estabilizar'  # Modo inicial


def reboot_raspberry():
    """Reinicia la Raspberry Pi."""
    try:
        print("Comando de reboot enviado.")
        subprocess.run(["sudo", "reboot"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error al intentar reiniciar: {e}")

def shutdown_raspberry():
    """Apaga la Raspberry Pi de forma segura."""
    try:
        print("Comando de apagado enviado.")
        subprocess.run(["sudo", "shutdown", "-h", "now"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error al intentar apagar: {e}")

def read_depth_sensor():
    """Lee profundidad del sensor de presión. Retorna 0 si ADC no está disponible."""
    if not hardware_status.get("adc") or 'adc' not in globals():
        logging.warning("ADC no disponible para read_depth_sensor")
        return 0
    
    try:
        voltage = adc.convert_to_voltage(adc.read_channel(0))
        # Formula del sensor: Vout = 5*(0.009P + 0.04)
        p_kpa = ((voltage/5.0) - 0.04)/0.009
        
        # Ajustar a rango valido del sensor (0-100 kPa)
        p_kpa = max(0.0, min(p_kpa, 100.0))
        
        # Conversiones
        p_atm = p_kpa / 101.325  # 1 atm = 101.325 kPa
        profundidad = p_kpa / 9.81  # 1m agua = 9.81 kPa
        return profundidad
    except Exception as e:
        logging.error(f"Error al leer sensor de profundidad: {e}")
        return 0

# Nuevo cache compartido para lecturas rápidas desde la página
# Siempre leo en backend y cuando solicita mando el último valor en vez de leer en el momento
cached_data = {
    'pitch': 0.0,
    'roll': 0.0,
    'depth': 0.0,
    'adc_channels': {f'channel_{i}': 0.0 for i in range(8)},
    'motores': {
        'motor1': 0, 'motor2': 0, 'motor3': 0, 'motor4': 0
    }
}

# Web routes
@app.route('/')
def index():
    return render_template('index.html')


# Agregar nueva ruta para obtener uptime del sistema
@app.route('/system_uptime')
def get_system_uptime():
    elapsed = datetime.datetime.now() - system_start_time
    hours = int(elapsed.total_seconds() // 3600)
    minutes = int((elapsed.total_seconds() % 3600) // 60)
    seconds = int(elapsed.total_seconds() % 60)
    
    return jsonify({
        'uptime': f"{hours:02d}:{minutes:02d}:{seconds:02d}",
        'total_seconds': int(elapsed.total_seconds())
    })

# Agregar nueva ruta para obtener estado del hardware
@app.route('/hardware_status')
def get_hardware_status():
    return jsonify(hardware_status)

@app.route("/gamepad_data", methods=["POST"])
def handle_gamepad_data():
    data = request.get_json()
    if data:
        gamepad_state.update(data)
        gamepad_data_queue.put(data)
    return jsonify({"status": "success"})

@app.route("/system_comand", methods=["POST"])
def  system_comand_control():
    global left_filter
    global right_filter 
    global depth_filter 
    global aux_filter 
    global OUTPUT_PINS
    data = request.get_json()    #Espero que me llegue reboot, o shutdown
    
    if not data:
        return jsonify({"error": "No valid JSON received"}), 400
    
    logging.info(f"Comando del sistema recibido: {data}")
    
    #Apago salidas digitales [reles] antes de apagar
    if hardware_status.get("gpio"):
        try:
            for pin in OUTPUT_PINS:
                GPIO.setup(pin, GPIO.OUT)
                GPIO.output(pin, GPIO.LOW)
        except Exception as e:
            logging.error(f"Error apagando GPIO: {e}")
    
    #Apago los motores [Punto medio] para evitar picos de corriente que puedan romper el motor, loopeo dentro de 0 con los filtros
    
    i = 0
    while i<10:
        output_speedRF = right_filter.update(0)
        output_speedLF = left_filter.update(0)
        output_speedMS = depth_filter.update(0)
        output_speedMaux = aux_filter.update(0)
        
        escMS.set_speed(output_speedMS)
        escMDI.set_speed(output_speedLF)
        escMDD.set_speed(output_speedRF)
        escMaux.set_speed(output_speedMaux)
        time.sleep(0.1)                   #Para dar un momento a asentar al motor al apagar
        i = i+1
        
    if data == "shutdown":
        shutdown_raspberry()
    elif data == "reboot":
        reboot_raspberry()


@app.route("/update_pid", methods=["POST"])
def update_pid():
    kp = 0 # 
    ki = 0 #
    kd = 0 #
    try:
        with pid_lock:
            kp = float(request.form.get("kp", kp))
            ki = float(request.form.get("ki", ki))
            kd = float(request.form.get("kd", kd))
            pid_prof.set_ks(kp, ki, kd)
        return jsonify({"status": "success", "kp": kp, "ki": ki, "kd": kd})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/read_all")
def read_all_channels():
    try:
        return jsonify(cached_data['adc_channels']) # Retorna los valores cacheados
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_all_data')
def get_all_data():
    try:
        result = {
            # Devuelve los datos cacheados
            'pitch': cached_data['pitch'],
            'roll': cached_data['roll'],
            'depth': cached_data['depth'],
            'motores': cached_data['motores'],
            'connected': True,
            'hardware_status': hardware_status
        }
        return jsonify(result)
    except Exception as e:
        logging.error(f"Error en get_all_data: {e}")
        return jsonify({'error': str(e), 'connected': False}), 500

@app.route("/toggle", methods=["POST"])
def toggle_pin():
    try:
        if not hardware_status.get("gpio"):
            return jsonify({"error": "GPIO no disponible"}), 503
        
        data = request.json
        pin = data.get("pin")
        if pin not in OUTPUT_PINS:
            return jsonify({"error": "Invalid pin"}), 400
        
        current_state = GPIO.input(pin)
        new_state = GPIO.HIGH if current_state == GPIO.LOW else GPIO.LOW
        GPIO.output(pin, new_state)
        logging.info(f"GPIO {pin} toggled to {'ON' if new_state == GPIO.HIGH else 'OFF'}")
        return jsonify({"pin": pin, "state": "on" if new_state == GPIO.HIGH else "off"})
    except Exception as e:
        logging.error(f"Error en toggle_pin: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/toggle_pid', methods=['POST'])
def toggle_pid():
    global pid_active, pid_prof, set_prof
    if pid_active:
        pid_prof.reset()
    else:
        if pid_mode == 'estabilizar':
            set_prof = prof_act  # Establecer la profundidad actual como objetivo
        # En modo profundidad, set_prof ya esta establecido
    pid_active = not pid_active
    return jsonify({'status': 'on' if pid_active else 'off'})


# Modo pid, estabilidad o de ir a profundidad
@app.route('/set_pid_mode', methods=['POST'])
def set_pid_mode():
    global pid_mode
    pid_mode = request.form.get('mode')
    return jsonify({'status': pid_mode.capitalize()})

# Set depth
@app.route('/set_depth', methods=['POST'])
def set_depth():
    global set_prof
    try:
        depth = float(request.form.get('depth'))
        with pid_lock:
            set_prof = depth
        return jsonify({'status': f'Profundidad {depth}m'})
    except ValueError:
        return jsonify({'error': 'Invalid depth value'}), 400
        
        
        
#Constante de escalado motores, para que vayan hasta el __%
MOTORS_PROP = 0.75 #Pero lo puedo limitar en el filtro

#Definicion de filtros
left_filter = Filter(alpha=0.5, max_delta=1.5, min_value=-75, max_value=75, dead_zone=1)
right_filter = Filter(alpha=0.5, max_delta=1.5, min_value=-75, max_value=75, dead_zone=1)
depth_filter = Filter(alpha=0.5, max_delta=1.5, min_value=-75, max_value=75, dead_zone=1)

aux_filter = Filter(alpha=0.5, max_delta=1.5, min_value=-95, max_value=95, dead_zone=1)


# Thread functions

# Thread que actualiza ADC y profundidad periódicamente (usa prof_lock si es necesario)
# Actualiza cada 100 ms el ADC y la profundidad actual
def sensor_update_thread():
    """
    Thread único que actualiza todos los sensores.
    - MPU: cada 20ms (~50 Hz)
    - ADC + Profundidad: cada 5 ciclos (100ms)
    - Motores: cada 5 ciclos (100ms)
    """
    global prof_act, cached_data
    
    mpu_counter = 0
    adc_counter = 0
    
    while True:
        try:
            # ========== MPU: cada 20ms ==========
            if hardware_status.get("mpu6050"):
                try:
                    mpu.update_accel_gyro()
                    angles = mpu.get_angles()
                    cached_data['pitch'] = angles.get('pitch', cached_data['pitch'])
                    cached_data['roll'] = angles.get('roll', cached_data['roll'])
                except Exception as e:
                    logging.debug(f"MPU read error: {e}")
            
            # ========== ADC + Profundidad: cada 5 ciclos (100ms) ==========
            if adc_counter % 5 == 0:
                if hardware_status.get("adc") and 'adc' in globals():
                    try:
                        # Leer todos los canales ADC
                        for i in range(8):
                            v = adc.convert_to_voltage(adc.read_channel(i))
                            cached_data['adc_channels'][f'channel_{i}'] = v
                        
                        # Leer profundidad (está en channel_0)
                        prof = read_depth_sensor()
                        with prof_lock:
                            prof_act = prof
                        cached_data['depth'] = prof
                    except Exception as e:
                        logging.error(f"ADC/Depth read error: {e}")
            
            # ========== Motores: cada 5 ciclos (100ms) ==========
            if adc_counter % 5 == 0:
                cached_data['motores'] = {
                    'motor1': left_filter.value,
                    'motor2': right_filter.value,
                    'motor3': depth_filter.value,
                    'motor4': aux_filter.value
                }
            
            # Incrementar contadores
            adc_counter += 1
            
        except Exception as e:
            logging.error(f"sensor_update_thread error: {e}")
        
        # Dormir 20ms (base común para ambas actualizaciones)
        time.sleep(0.02)

def gamepad_processing_thread():
    while True:
        try:
            data = gamepad_data_queue.get()
            gamepad_state.update(data)
        except Exception as e:
            logging.error(f"Gamepad error: {e}")

def motor_control_thread():
    while True:
        try:
            # Copiar estado del gamepad (sin usar mutex deprecated)
            current_state = gamepad_state.copy()
            
            #Escalo
            lx = current_state["left_joystick"]["x"]*0.25
            ly = current_state["left_joystick"]["y"]*0.25

            left_target = ly + lx
            right_target = ly - lx

            max_abs = max(abs(left_target), abs(right_target))
            if max_abs > 1.0:
                left_target /= max_abs
                right_target /= max_abs

            left_motor = left_filter.update(left_target * 100)
            right_motor = right_filter.update(right_target * 100)
            
            escMDI.set_speed(left_motor)
            escMDD.set_speed(right_motor)

            LT = current_state["triggers"]["LT"]*0.25
            RT = current_state["triggers"]["RT"]*0.25
            
            if not pid_active:
                #if math.sqrt(LT**2 + RT**2) > 0.001:
                target_speed = (-LT if LT > RT else RT) * 100
                output_speed = depth_filter.update(target_speed)
                escMS.set_speed(output_speed)
                
            rx = current_state['right_joystick']['x']
            if abs(rx) > 0.7:
                #stepper.step(50 if rx > 0 else -50)
                #escMauxvalue = rx
                out_cam = aux_filter.update(-rx*100)    #El menso para que no sean controles invertidos
                print(out_cam)
                escMaux.set_speed(out_cam)
                
            time.sleep(0.02)
        except Exception as e:
            #logging.error(f"Motor control error: {e}")
            pass

def pid_act():
    global prof_act
    while True:
        if pid_active:
            try:
                with pid_lock, prof_lock:
                    prof_act = read_depth_sensor() 
                    if pid_mode == 'estabilizar':
                        pid_prof.set_sp(set_prof) # Mantiene la profundidad actual
                    else: # modo profundidad
                        pid_prof.set_sp(set_prof) # Usa el setpoint establecido
                    pid_prof.set_actualvalue(prof_act)
                    output = pid_prof.get_output()

                velocidad = max(min(output, 100), -100)

                # Transicion suave a la superficie
                if set_prof == 0 and abs(prof_act) < 0.1:
                    velocidad = velocidad * 0.5  # Reducir velocidad a la mitad
                    if abs(velocidad) < 5:  # Detener si la velocidad es muy baja
                        velocidad = 0

                target_speed = velocidad
                output_speed = depth_filter.update(target_speed)
                escMS.set_speed(output_speed)

            except Exception as e:
                logging.error(f"PID error: {e}")
        time.sleep(0.05)
        
        
def start_threads():
    threads = [
        threading.Thread(target=gamepad_processing_thread, daemon=True),
        threading.Thread(target=motor_control_thread, daemon=True),
        threading.Thread(target=pid_act, daemon=True),
        threading.Thread(target=sensor_update_thread, daemon=True),
    ]
    for t in threads:
        t.start()


if __name__ == "__main__":
    start_threads()
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)