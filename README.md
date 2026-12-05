# Equipo 1 — Maqueta, puertas e interbloqueo físico

Programa de consola para la maqueta de la antecámara del laboratorio. Coordina dos puertas (exterior e interior) movidas por servos, de modo que **nunca estén abiertas las dos a la vez**, y entra en **alarma** ante cualquier condición anormal.

Este equipo **no identifica usuarios**: la autorización es simulada con una clave fija de 4 dígitos (o con los comandos `autorizar` / `rechazar` de la consola).

## Contenido de la carpeta

| Archivo | Qué hace |
| :--- | :--- |
| `main.py` | Punto de entrada y consola de comandos |
| `interbloqueo.py` | Lógica del interbloqueo, cierre por PIR y alarma |
| `puertas.py` | Una puerta = un servo; lleva el estado (CERRADA, ABIERTA, MOVIENDO, DESCONOCIDO) |
| `teclado.py` | Ciclo de botones: elegir puerta + clave de 4 dígitos |
| `hardware.py` | GPIO real (Raspberry) y GPIO simulado (PC) |
| `audio.py` | Sonidos por la bocina USB con `aplay` |
| `config.py` | Pines, ángulos, claves y tiempos (todo lo calibrable) |
| `test_interbloqueo.py` | 22 pruebas automáticas sin hardware |
| `sounds/` | `exito.wav`, `error.wav`, `fallo.wav` (los mismos del proyecto) |
| `docs/diagrama_estados.md` | Máquinas de estado (puerta, sistema y botones) |
| `docs/plan_pruebas.md` | Casos de prueba para la demostración |

## Conexiones

Numeración: **pin físico** del conector de 40 pines y su **GPIO (BCM)**, que es lo que usa el código.

| Componente | Pin físico | GPIO | Otra conexión | Función en la maqueta |
| :--- | :---: | :---: | :--- | :--- |
| Botón 1 | 8 | 14 | GND | Elegir puerta **exterior** / dígito 1 |
| Botón 2 | 10 | 15 | GND | Elegir puerta **interior** / dígito 2 |
| Botón 3 | 12 | 18 | GND | Dígito 3 |
| Botón 4 | 15 | 22 | GND | Dígito 4 |
| Sensor PIR (OUT) | 13 | 27 | VCC a pin 2 (5 V), GND a pin 14 | Presencia dentro de la antecámara |
| LED verde (+330 Ω) | 16 | 23 | Cátodo a GND | Puerta abierta (paso autorizado) |
| LED rojo (+330 Ω) | 18 | 24 | Cátodo a GND | Rechazo / bloqueo (2 s) y parpadeo en alarma |
| Buzzer (+) | 22 | 25 | (−) a GND | Intermitente en alarma |
| Servo 1 (señal) | 37 | 26 | Rojo a 5 V externos, café a GND | Puerta **exterior** |
| Servo 2 (señal) | 33 | 13 | Rojo a 5 V externos, café a GND | Puerta **interior** |
| Bocina USB | USB | — | — | `exito.wav`, `error.wav`, `fallo.wav` |

> La cámara USB no se usa en este equipo.

### Cuidados con el armado

1. **Tierra común:** el GND de la fuente externa de 5 V de los servos **debe unirse** a un GND de la Raspberry. Sin eso los servos tiemblan o no se mueven.
2. **GPIO 14 y 15 (botones 1 y 2) son los pines del puerto serie (UART).** Si la consola serie está activa, esos botones no responden. Desactívala: `sudo raspi-config` → *Interface Options* → *Serial Port* → login shell **No**, hardware **No**, y reinicia.
3. **PIR HC-SR501:** pon el potenciómetro de *tiempo* al mínimo y el jumper en modo repetible (H). Si se queda varios segundos en alto, la puerta tarda en cerrar.
4. **Buzzer:** el código supone buzzer **activo** (suena con 3.3 V). Si el tuyo es pasivo (solo hace “clic”), pon `BUZZER_ACTIVO = False` en `config.py`.
5. Los botones usan la resistencia **pull-up interna**: no lleves resistencia externa ni 3.3 V al botón, solo GPIO ↔ botón ↔ GND.

## Instalación (Raspberry Pi 5)

```bash
# 1. Copiar la carpeta equipo1case a la Raspberry, por ejemplo en ~/equipo1case
cd ~/equipo1case

# 2. GPIO: en la Pi 5 RPi.GPIO no funciona; rpi-lgpio ofrece la misma API
sudo apt update
sudo apt install -y python3-rpi-lgpio alsa-utils
# (si ya tienes python3-rpi.gpio instalado, el apt lo reemplaza)

# 3. Probar la bocina USB
aplay -l                       # debe aparecer la bocina (ej. Jabra)
python3 audio.py exito
python3 audio.py fallo
```

Si la bocina no se llama “Jabra”, cambia `AUDIO_TARJETA` en `config.py` por parte del nombre que muestra `aplay -l`.

## Uso

```bash
python3 main.py              # en la Raspberry, con la maqueta conectada
python3 main.py --simulado   # en cualquier PC, sin hardware
python3 -m unittest -v test_interbloqueo   # pruebas automáticas
```

Al arrancar, las dos puertas se llevan a **0°** (su estado inicial es desconocido hasta hacerlo).

### Ciclo con los botones

1. Presiona **botón 1** (puerta exterior) o **botón 2** (puerta interior). Si presionas el 3 o el 4 en este paso, suena `error.wav` y el sistema sigue esperando que elijas puerta.
2. Teclea la **clave de 4 dígitos** con los botones 1 a 4 (claves de prueba: `1234` y `4321`, en `CLAVES_VALIDAS`).
3. Resultado en consola:
   - **Clave válida y la otra puerta cerrada** → `exito.wav`, LED verde, servo a 140°.
   - **Clave no válida** → `error.wav`, LED rojo 2 s.
   - **Clave válida pero la otra puerta no está cerrada** → bloqueo por interbloqueo: `error.wav`, LED rojo 2 s.
   - **Puerta interior con la antecámara vacía (PIR sin presencia)** → `BLOQUEADO_SIN_PRESENCIA`: `error.wav`, LED rojo 2 s, la puerta no se mueve.
4. La puerta abierta **se cierra sola (regresa a 0°)** cuando el PIR detecta el cruce de la persona y pasan `TIEMPO_PASO` segundos (2 s). **Si el PIR no detecta a nadie, la puerta no cierra** y la otra puerta sigue bloqueada.

Si pasan 15 s sin presionar nada a mitad de la clave, el ciclo se cancela.

### ¿Qué cuenta como “cruce”?

El PIR no distingue dirección, así que el sistema guarda cómo estaba el PIR al abrir y cierra cuando **cambia**:

| Situación | PIR al abrir | Se cierra cuando… |
| :--- | :--- | :--- |
| Alguien entra a la antecámara por la puerta exterior | sin presencia | el PIR detecta presencia |
| Alguien en la antecámara pasa al laboratorio por la interior | presencia | el PIR deja de detectar |

### Puerta interior: requiere presencia

La puerta interior **solo abre si el PIR detecta a alguien dentro de la antecámara** (`PUERTAS_REQUIEREN_PRESENCIA` en `config.py`). Sin presencia se bloquea **cualquier** apertura: botones, `autorizar int` y `solicitar_apertura()`. No hay excepción ni comando para saltarla.

> Consecuencia: con la antecámara vacía **no se puede salir del laboratorio** por la puerta interior.

Orden en que se revisa una solicitud: alarma → autorización → estado desconocido → interbloqueo → puerta ya abierta → **presencia** → abrir.

### Estado de cada puerta

Un servo de 3 cables **no informa su posición**, así que el estado se lleva por software con el último ángulo ordenado:

| Estado | Significado |
| :--- | :--- |
| `CERRADA` | Último ángulo confirmado 0° |
| `ABIERTA` | Último ángulo confirmado 140° |
| `MOVIENDO` | El servo está en camino (dura `TIEMPO_MOVIMIENTO`) |
| `DESCONOCIDO` | Al arrancar, si el servo falla a la mitad o si se simula un atasco. **Siempre provoca alarma.** |

Solo regresando la puerta a 0° vuelve a estar `CERRADA`.

### Alarma

Se activa si **ambas puertas están abiertas** o si **alguna está en estado desconocido**. En alarma:

- LED rojo y buzzer intermitentes, `fallo.wav` cada 8 s.
- No se abre ninguna puerta y no se cierran solas.
- Se sale escribiendo `reset`: regresa ambas puertas a 0°. Si alguna no confirma, sigue en alarma.

### Comandos de consola

| Comando | Qué hace |
| :--- | :--- |
| `estado` | Estado de las puertas, PIR y alarma |
| `autorizar exterior\|interior` | Orden simulada de autorización (sin clave) |
| `rechazar exterior\|interior` | Orden simulada de rechazo |
| `cerrar exterior\|interior` | Cierre manual (mantenimiento) |
| `atorar exterior\|interior` | Simula servo atorado → DESCONOCIDO → alarma |
| `forzar exterior\|interior` | Simula puerta abierta a mano (si la otra está abierta → alarma) |
| `reset` | Sale de la alarma y regresa ambas puertas a 0° |
| `boton 1-4` | Presiona un botón desde la consola |
| `pir 1\|0` | Solo con `--simulado`: presencia sí / no |
| `ayuda`, `salir` | Ayuda y salida (también Ctrl+C) |

Las puertas se pueden escribir abreviadas: `ext` / `int`.

## Calibración (`config.py`)

| Parámetro | Para qué |
| :--- | :--- |
| `ANGULO_CERRADA`, `ANGULO_ABIERTA` | 0° y 140° |
| `SERVO_DUTY_0`, `SERVO_DUTY_180` | Si el servo no llega a 0° o a 140° exactos (SG90 típico: 2.5 % y 12.5 %) |
| `TIEMPO_MOVIMIENTO` | Lo que tarda el servo en llegar (0.8 s) |
| `CLAVES_VALIDAS` | Claves simuladas por puerta |
| `PUERTAS_REQUIEREN_PRESENCIA` | Puertas que solo abren con presencia en el PIR (`{"interior"}`) |
| `TIEMPO_PASO` | Espera entre el cruce y el cierre |
| `TIEMPO_CAPTURA` | Tiempo máximo entre botones de la clave |

## Integración con los demás equipos

La entrada para el equipo de identificación es una sola función:

```python
sistema.solicitar_apertura("exterior", autorizado=True)   # o "interior", True/False
```

Regresa `ABIERTO`, `RECHAZADO`, `BLOQUEADO_INTERBLOQUEO`, `BLOQUEADO_SIN_PRESENCIA`, `BLOQUEADO_ALARMA`, `YA_ABIERTA` o `FALLA`. Cuando ellos integren, sustituyen la clave simulada por su resultado y el interbloqueo no cambia.
