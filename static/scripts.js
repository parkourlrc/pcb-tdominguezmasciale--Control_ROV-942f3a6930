
    let gamepadIndex = null;

    // Evento para detectar cuando se conecta un gamepad
    window.addEventListener("gamepadconnected", (event) => {
        gamepadIndex = event.gamepad.index;
        document.getElementById("gamepad-status").innerText = `Gamepad conectado`;
        console.log("Gamepad conectado:", event.gamepad);
    });

    // Evento para detectar cuando se desconecta un gamepad
    window.addEventListener("gamepaddisconnected", () => {
        gamepadIndex = null;
        document.getElementById("gamepad-status").innerText = "Gamepad desconectado.";
        console.log("Gamepad desconectado.");
    });
    
    // Estado anterior del D-Pad (inicializado como todo falso)
    let lastDpadState = {
        Up: false,
        Down: false,
        Left: false,
        Right: false
    };
    
    // Funcion para actualizar el estado del gamepad
    function updateGamepadStatus() {
        if (gamepadIndex !== null) {
            const gamepad = navigator.getGamepads()[gamepadIndex];
            if (gamepad) {
                const leftJoystick = {
                    x: parseFloat(gamepad.axes[0].toFixed(2)),
                    y: parseFloat(gamepad.axes[1].toFixed(2)),
                };
                const rightJoystick = {
                    x: parseFloat(gamepad.axes[2].toFixed(2)),
                    y: parseFloat(gamepad.axes[3].toFixed(2)),
                };

                const buttons = {
                    A: gamepad.buttons[0].pressed,
                    B: gamepad.buttons[1].pressed,
                    X: gamepad.buttons[2].pressed,
                    Y: gamepad.buttons[3].pressed,
                    LB: gamepad.buttons[4].pressed,
                    RB: gamepad.buttons[5].pressed,
                };

                const triggers = {
                    LT: parseFloat(gamepad.buttons[6].value.toFixed(2)),
                    RT: parseFloat(gamepad.buttons[7].value.toFixed(2)),
                };

                const dpad = {
                    Up: gamepad.buttons[12].pressed,
                    Down: gamepad.buttons[13].pressed,
                    Left: gamepad.buttons[14].pressed,
                    Right: gamepad.buttons[15].pressed,
                };

                // Control de GPIO con el D-Pad
                if (dpad.Up && !lastDpadState.Up) togglePin(5); // GPIO 5 ON
               

                if (dpad.Down && !lastDpadState.Down) togglePin(6)

                if (dpad.Left && !lastDpadState.Left) togglePin(16)

                if (dpad.Right && !lastDpadState.Right) togglePin(26)

                // Actualizar el estado anterior del D-Pad
                lastDpadState = { ...dpad };

      
                // Actualizar HTML con los valores separados
                document.getElementById("joystick-status").textContent =
                    `Izq: (${leftJoystick.x}, ${leftJoystick.y}), Der: (${rightJoystick.x}, ${rightJoystick.y})`;

                document.getElementById("button-status").textContent =
                    `A: ${buttons.A}, B: ${buttons.B}, X: ${buttons.X}, Y: ${buttons.Y}, ` +
                    `LB: ${buttons.LB}, RB: ${buttons.RB}`;

                document.getElementById("trigger-status").textContent =
                    `LT: ${triggers.LT}, RT: ${triggers.RT}`;

                document.getElementById("dpad-status").textContent =
                    `Up: ${dpad.Up}, Down: ${dpad.Down}, Left: ${dpad.Left}, Right: ${dpad.Right}`;

                // Enviar datos al servidor
                fetch("/gamepad_data", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        left_joystick: leftJoystick,
                        right_joystick: rightJoystick,
                        buttons: buttons,
                        triggers: triggers,
                        dpad: dpad,
                    }),
                })
                    .then((response) => response.json())
                    .then((data) => {
                        console.log("Datos enviados exitosamente:", data);
                    })
                    .catch((error) =>
                        console.error("Error enviando datos del gamepad:", error.message)
                    );
            }
        }
    }

    // Verificar el estado del gamepad cada 100ms
    setInterval(updateGamepadStatus, 100);


document.getElementById('update-pid').addEventListener('click', () => {
    const button = document.getElementById('update-pid');
    const statusElement = document.getElementById('pid-update-status');
    
    button.disabled = true;
    statusElement.textContent = "Actualizando...";
    statusElement.className = 'status-message visible';

    const formData = new FormData(document.getElementById('pid-form'));
    
    fetch('/update_pid', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        statusElement.textContent = data.status === 'success' 
            ? 'Parametros actualizados!' 
            : 'Error: ' + data.message;
            
        statusElement.classList.add(data.status === 'success' ? 'status-success' : 'status-error');
    })
    .catch(error => {
        statusElement.textContent = 'Error de conexion';
        statusElement.classList.add('status-error');
    })
    .finally(() => {
        button.disabled = false;
        setTimeout(() => {
            statusElement.className = 'status-message';
        }, 3000);
    });
});


    // Toggle para mostrar/ocultar controles PID
    function togglePidVisibility() {
        const pidControls = document.getElementById('pid-controls-container');
        const toggleButton = document.getElementById('toggle-pid-controls');
        
        pidControls.classList.toggle('collapsed');
        
        // Cambiar texto del boton
        if (pidControls.classList.contains('collapsed')) {
            toggleButton.textContent = 'Mostrar Controles PID';
        } else {
            toggleButton.textContent = 'Ocultar Controles PID';
        }
    }



    async function updateReadings() {
        try {
            const response = await fetch("/read_all");
            const data = await response.json();

            if (data.error) {
                document.getElementById("error").innerText = data.error;
            } else {
                for (let channel in data) {
                    const element = document.getElementById(channel);
                    if (element) {
                        element.innerText = `${data[channel].toFixed(3)} V`;
                    }
                }
            }
        } catch (error) {
            console.error("Error al obtener las lecturas:", error);
        }
    }

    // Actualizar cada segundo
    setInterval(updateReadings, 1000);



// Actualizar funcion togglePin para LEDs y botones
async function togglePin(pin) {
    try {
        const response = await fetch('/toggle', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({pin: pin})
        });

        const result = await response.json();
        const statusLed = document.getElementById(`gpio-${pin}-status`); // Obtener el LED
        const button = document.getElementById(`gpio-${pin}`);          // Obtener el boton

        if(result.state === 'on') {
            statusLed.classList.add('active');
            statusLed.style.boxShadow = '0 0 10px #00ff00';
            button.classList.add('active'); // Agregar clase 'active' al boton
        } else {
            statusLed.classList.remove('active');
            statusLed.style.boxShadow = 'none';
            button.classList.remove('active'); // Remover clase 'active' al boton
        }

    } catch(error) {
        console.error("Error:", error);
    }
}


    // Funcion para hacer toggle del PID
    function togglePid() {
        fetch('/toggle_pid', { method: 'POST' })
            .then(response => response.json())
            .then(data => {
      
                const pidStatusText = document.getElementById('pid-status-value');
                const toggleButton = document.getElementById('toggle-pid');
                if (data.status === 'on') {
                    pidStatusText.textContent = 'PID Prendido';
                    pidStatusText.className = 'pid-on';
                    toggleButton.textContent = 'Apagar PID';
                } else {
                    pidStatusText.textContent = 'PID Apagado';
                    pidStatusText.className = 'pid-off';
                    toggleButton.textContent = 'Prender PID'; 
                    
                }
            })
            .catch(error => console.error('Error:', error));
    }

    // Gestionar el estado del PID cuando se usa el gamepad
    let yButtonPressStart = null;
    const PRESS_DURATION = 2000; // Duracion en milisegundos para el boton Y

    function checkGamepadPidToggle() {
        if (gamepadIndex !== null) {
            const gamepad = navigator.getGamepads()[gamepadIndex];
            if (gamepad) {
                const buttons = {
                    Y: gamepad.buttons[3].pressed,
                };

                if (buttons.Y) {
                    if (yButtonPressStart === null) {
                        yButtonPressStart = performance.now();
                    } else if (performance.now() - yButtonPressStart >= PRESS_DURATION) {
                        togglePid(); // Activar o desactivar PID
                        yButtonPressStart = null;
                    }
                } else {
                    yButtonPressStart = null;
                }
            }
        }
    }

    setInterval(checkGamepadPidToggle, 100);



// Variables
let data = []; // Array para almacenar las lecturas
let timer = null;

// Elementos DOM
const startBtn = document.getElementById('start-btn');
const stopBtn = document.getElementById('stop-btn');
const downloadBtn = document.getElementById('download-btn');
const clearBtn = document.getElementById('clear-btn');
const dataCountEl = document.getElementById('data-count'); // Nuevo elemento para mostrar la cantidad de datos
const samplingIntervalInput = document.getElementById('sampling-interval');

// Funcion para obtener lecturas del ADC
async function fetchReadings() {
    try {
        const response = await fetch('/read_all');
        const readings = await response.json();
        if (readings.error) throw new Error(readings.error);

        // Agregar timestamp y almacenar en el array
        const timestamp = new Date().toISOString();
        data.push({ timestamp, ...readings });

        // Actualizar la UI con la cantidad de datos
        dataCountEl.textContent = `Datos recopilados: ${data.length}`;
    } catch (error) {
        console.error('Error al obtener lecturas:', error);
        dataCountEl.textContent = 'Error al obtener lecturas.';
    }
}

// Iniciar la recopilacion de datos
startBtn.addEventListener('click', () => {
    const interval = parseFloat(samplingIntervalInput.value);
    if (isNaN(interval) || interval < 0.1 || interval > 60) {
        alert('Por favor, introduce un intervalo valido (0.1 - 60 segundos).');
        return;
    }

    // Configurar el temporizador
    timer = setInterval(fetchReadings, interval * 1000);
    startBtn.disabled = true;
    stopBtn.disabled = false;
    downloadBtn.disabled = true;
    clearBtn.disabled = true;
});

// Detener la recopilacion de datos
stopBtn.addEventListener('click', () => {
    clearInterval(timer);
    timer = null;
    startBtn.disabled = false;
    stopBtn.disabled = true;
    downloadBtn.disabled = data.length === 0;
    clearBtn.disabled = data.length === 0;
});

// Descargar los datos como CSV
downloadBtn.addEventListener('click', () => {
    if (data.length === 0) {
        alert('No hay datos para descargar.');
        return;
    }

    // Crear contenido CSV
    const csvHeader = 'Timestamp,ch0,ch1,ch2,ch3,ch4,ch5,ch6,ch7\n';
    const csvRows = data.map(row => {
        const { timestamp, ...channels } = row;
        return [timestamp, ...Object.values(channels)].join(',');
    }).join('\n');
    const csvContent = csvHeader + csvRows;

    // Crear enlace de descarga
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'adc_readings.csv';
    a.click();
    URL.revokeObjectURL(url);

});

// Limpiar los datos almacenados
clearBtn.addEventListener('click', () => {
    data = [];
    dataCountEl.textContent = 'Datos recopilados: 0';
    clearBtn.disabled = true;
    downloadBtn.disabled = true;
});



// CAPTURA DE IMAGEN
const captureBtn = document.getElementById('capture-btn');
const canvas = document.getElementById('capture-canvas');
const videoFeed = document.getElementById('camera-feed');

// Solucion CORS - Agregar atributo crossOrigin
videoFeed.crossOrigin = "Anonymous";

captureBtn.addEventListener('click', () => {
    try {
        canvas.width = videoFeed.naturalWidth;
        canvas.height = videoFeed.naturalHeight;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(videoFeed, 0, 0);
        
        const link = document.createElement('a');
        link.download = `captura-${Date.now()}.jpg`;
        link.href = canvas.toDataURL('image/jpeg');
        link.click();
    } catch (error) {
        console.error('Error en captura:', error);
        alert('Error al capturar. Verifica CORS o conexion de camara.');
    }
});

// GRABACION DE VIDEO
const recordBtn = document.getElementById('record-btn');
const stopRecordBtn = document.getElementById('stop-record-btn');
let mediaRecorder;
let recordedChunks = [];
let isRecording = false;

function startCanvasCapture() {
    canvas.width = videoFeed.naturalWidth;
    canvas.height = videoFeed.naturalHeight;
    const ctx = canvas.getContext('2d');
    
    function drawFrame() {
        ctx.drawImage(videoFeed, 0, 0);
        if (isRecording) requestAnimationFrame(drawFrame);
    }
    drawFrame();
}

recordBtn.addEventListener('click', () => {
    if (!isRecording) {
        isRecording = true;
        startCanvasCapture();
        
        const stream = canvas.captureStream(30);
        mediaRecorder = new MediaRecorder(stream, {
            mimeType: 'video/webm;codecs=vp9'
        });

        mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) recordedChunks.push(e.data);
        };

        mediaRecorder.onstop = () => {
            const blob = new Blob(recordedChunks, { type: 'video/webm' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `grabacion-${Date.now()}.webm`;
            a.click();
            recordedChunks = [];
        };

        mediaRecorder.start();
        recordBtn.disabled = true;
        stopRecordBtn.disabled = false;
    }
});

stopRecordBtn.addEventListener('click', () => {
    if (isRecording) {
        isRecording = false;
        mediaRecorder.stop();
        recordBtn.disabled = false;
        stopRecordBtn.disabled = true;
    }
});



/* 1) Obtener uptime una vez y luego actualizar localmente cada segundo */
let serverStartSeconds = null;
async function initUptime() {
    try {
        const r = await fetch('/system_uptime');
        const d = await r.json();
        // guardar total_seconds y usar contador local
        serverStartSeconds = d.total_seconds;
        document.getElementById('system-timer').textContent = d.uptime;
        // incrementar localmente cada segundo sin pedir al servidor
        setInterval(() => {
            serverStartSeconds += 1;
            const hours = Math.floor(serverStartSeconds/3600).toString().padStart(2,'0');
            const minutes = Math.floor((serverStartSeconds%3600)/60).toString().padStart(2,'0');
            const seconds = (serverStartSeconds%60).toString().padStart(2,'0');
            document.getElementById('system-timer').textContent = `${hours}:${minutes}:${seconds}`;
        }, 1000);
    } catch (e) {
        console.error('No se pudo obtener uptime inicial:', e);
    }
}
initUptime();

/* 2) Reducir frecuencia de updateAllData (ej. 100-200ms) */
function updateAllData() {
    fetch('/get_all_data')
        .then(response => response.json())
        .then(data => {
            if (!data.error && data.connected) {
                actualizarBarraVertical('pitch-barra', 'pitch-valor', data.pitch, -90, 90);
                actualizarBarraVertical('roll-barra', 'roll-valor', data.roll, -90, 90);
                actualizarBarraVertical('profundidad-barra', 'profundidad-valor', data.depth, 0, 10);
                actualizarBarraVertical('motor1-barra', 'motor1-valor', data.motores.motor1, -100, 100);
                actualizarBarraVertical('motor2-barra', 'motor2-valor', data.motores.motor2, -100, 100);
                actualizarBarraVertical('motor3-barra', 'motor3-valor', data.motores.motor3, -100, 100);
                actualizarBarraVertical('motor4-barra', 'motor4-valor', data.motores.motor4, -100, 100);
            }
        })
        .catch(error => console.error('Error obteniendo datos:', error));
}


function actualizarBarraVertical(idBarra, idValor, valor, min, max) {
    const barra = document.getElementById(idBarra);
    const relleno = barra.querySelector('.relleno');
    const valorElemento = document.getElementById(idValor);

    let porcentaje;
    if (min < 0 && max > 0) { // Rango +/- (pitch, roll, motores)
        porcentaje = (valor / (max - min)) * 100;
        relleno.style.height = Math.abs(porcentaje) + '%';
        relleno.style.top = porcentaje < 0 ? '50%' : 'auto';
        relleno.style.bottom = porcentaje >= 0 ? '50%' : 'auto';
    } else { // Rango positivo (profundidad)
        porcentaje = ((valor - min) / (max - min)) * 100; // Corregido para rangos positivos
        relleno.style.height = porcentaje + '%';
        relleno.style.top = 'auto';
        relleno.style.bottom = '0';
    }
    valorElemento.textContent = valor.toFixed(2);
}

// Llamar cada 100-200ms en vez de 50ms
setInterval(updateAllData, 500);
updateAllData();


const pidModeSelect = document.getElementById('pid-mode');
const depthInputContainer = document.getElementById('depth-input-container');
const desiredDepthInput = document.getElementById('desired-depth');

pidModeSelect.addEventListener('change', () => {
    const mode = pidModeSelect.value;
    fetch('/set_pid_mode', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: `mode=${mode}`
    })
        .then(response => response.json())
        .then(data => {
            depthInputContainer.style.display = mode === 'profundidad' ? 'block' : 'none';
        })
        .catch(error => console.error('Error:', error));
});

desiredDepthInput.addEventListener('change', () => {
    if (pidModeSelect.value === 'profundidad') {
        fetch('/set_depth', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: `depth=${desiredDepthInput.value}`
        })
            .then(response => response.json())
            .then(data => console.log(data.status))
            .catch(error => console.error('Error:', error));
    }
});

    pidModeSelect.addEventListener('change', function() {
        if (this.value === 'profundidad') {
            depthInputContainer.style.display = 'flex';
        } else {
            depthInputContainer.style.display = 'none';
        }
    });


function system_comand(comando) {
  fetch('/system_comand', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(comando)
  })
  .then(response => {
    if (!response.ok) {
      return response.text().then(text => { throw new Error('Error en la solicitud: ' + response.status + ' ' + text) });
    }
    return response.text();
  })
  .then(data => {
    console.log('Respuesta del servidor:', data);
    alert('Comando "' + comando + '" enviado.');
    // Opcional: Puedes actualizar la interfaz de usuario aqui si es necesario
  })
  .catch(error => {
    console.error('Error al enviar el comando:', error);
    alert('Error al enviar el comando "' + comando + '": ' + error);
  });
}


let serverConnectionActive = false; // Rastrear si el servidor responde

// Verificar conexión con el servidor (cada 2 segundos)
setInterval(() => {
    fetch('/hardware_status', { 
        method: 'GET',
        cache: 'no-cache'
    })
    .then(response => {
        if (response.ok) {
            serverConnectionActive = true;
            updateWebConnectionStatus(true);
        } else {
            serverConnectionActive = false;
            updateWebConnectionStatus(false);
        }
    })
    .catch(error => {
        serverConnectionActive = false;
        updateWebConnectionStatus(false);
    });
}, 2000);

// Actualizar indicador de conexión WEB
function updateWebConnectionStatus(isConnected) {
    const indicator = document.getElementById('web-connection-indicator');
    const text = document.getElementById('web-connection-text');
    
    if (isConnected) {
        indicator.className = 'status-indicator connected';
        text.textContent = 'Conectado a servidor';
    } else {
        indicator.className = 'status-indicator error';
        text.textContent = 'Desconectado del servidor';
    }
}

// Verificar estado del HARDWARE (cada 3 segundos)
async function updateHardwareStatus() {
    try {
        const response = await fetch('/hardware_status');
        const hardwareStatus = await response.json();
        
        const indicator = document.getElementById('hardware-indicator');
        const text = document.getElementById('hardware-text');
        const errorsContainer = document.getElementById('hardware-errors');
        
        // Detectar hardware faltante
        const missingHardware = [];
        if (!hardwareStatus.gpio) missingHardware.push('GPIO');
        if (!hardwareStatus.motors) missingHardware.push('Motores (ESC)');
        if (!hardwareStatus.pigpio) missingHardware.push('Pigpio');
        if (!hardwareStatus.mpu6050) missingHardware.push('MPU6050 (IMU)');
        if (!hardwareStatus.adc) missingHardware.push('ADC');
        
        // Actualizar indicador de HARDWARE
        if (missingHardware.length === 0) {
            indicator.className = 'status-indicator connected';
            text.textContent = 'Todo el hardware conectado';
            errorsContainer.classList.remove('show');
        } else {
            indicator.className = 'status-indicator error';
            text.textContent = `⚠️ ${missingHardware.length} componente(s) faltante(s)`;
            
            // Mostrar detalles de errores
            errorsContainer.innerHTML = '<h4>Hardware Faltante:</h4>';
            missingHardware.forEach(item => {
                const div = document.createElement('div');
                div.className = 'hardware-error-item';
                div.textContent = `⚠️ ${item}`;
                errorsContainer.appendChild(div);
            });
            errorsContainer.classList.add('show');
        }
    } catch (error) {
        // Si no se puede conectar, mostrar error
        const indicator = document.getElementById('hardware-indicator');
        const text = document.getElementById('hardware-text');
        indicator.className = 'status-indicator error';
        text.textContent = 'Error verificando hardware';
    }
}

// Actualizar hardware cada 3 segundos
setInterval(updateHardwareStatus, 3000);
updateHardwareStatus(); // Llamada inicial
