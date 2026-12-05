# Plan de pruebas — Equipo 1: maqueta, puertas e interbloqueo

**Equipo:** ____________________ **Fecha:** ____________ **Probó:** ____________________

## Preparación

- [ ] Maqueta armada según la tabla de conexiones del `README.md` (GND de la fuente de servos unido al de la Raspberry).
- [ ] Puerto serie desactivado (botones 1 y 2 en GPIO 14/15).
- [ ] `python3 audio.py exito` suena en la bocina USB.
- [ ] `python3 -m unittest -v test_interbloqueo` → 22 pruebas OK.
- [ ] `python3 main.py` arranca y ambas puertas van a 0°.
- [ ] Antecámara vacía y PIR en reposo antes de cada prueba.

Claves de prueba: **1234** y **4321**. Cualquier otra se rechaza.

## A. Funcionamiento normal

| ID | Prueba | Pasos | Resultado esperado | ✔ / ✘ | Observaciones |
| :--- | :--- | :--- | :--- | :---: | :--- |
| A1 | Arranque | Ejecutar `python3 main.py` | Ambos servos a 0°; consola “Sistema listo”; `estado` muestra ambas CERRADA 0° | | |
| A2 | Abrir exterior con clave válida | Botón 1 → 1, 2, 3, 4 | `exito.wav`, LED verde, servo 1 a 140°, consola “Puerta exterior ABIERTA” | | |
| A3 | Cierre por cruce (entrada) | Con A2, pasar la mano frente al PIR | “Cruce detectado”; a los 2 s servo 1 a 0°, LED verde apagado | | |
| A4 | Abrir interior con alguien dentro | Con el PIR detectando, botón 2 → 4, 3, 2, 1 | Servo 2 a 140°; consola “Antecámara con alguien” | | |
| A5 | Cierre por cruce (salida al laboratorio) | Con A4, dejar de moverse frente al PIR hasta que baje | Al bajar el PIR, a los 2 s servo 2 a 0° | | |
| A6 | Clave no válida | Botón 1 → 4, 4, 4, 4 | `error.wav`, LED rojo 2 s, la puerta no se mueve | | |
| A7 | Orden simulada de autorización | Consola: `autorizar ext` | Igual que A2 | | |
| A8 | Orden simulada de rechazo | Consola: `rechazar int` | Igual que A6, para la interior | | |
| A9 | Elegir puerta con botón 3 o 4 | Presionar botón 3, luego botón 4 | En cada uno: consola “primero elija puerta” y suena `error.wav` (no `exito.wav` ni `fallo.wav`); no se cuenta como dígito | | |
| A10 | Tiempo agotado | Botón 1 → 1, 2 y esperar 15 s | Consola “Tiempo agotado”; el siguiente botón empieza ciclo nuevo | | |

## B. Interbloqueo

| ID | Prueba | Pasos | Resultado esperado | ✔ / ✘ | Observaciones |
| :--- | :--- | :--- | :--- | :---: | :--- |
| B1 | Interior bloqueada con exterior abierta | Abrir exterior (A2) sin activar el PIR; botón 2 → 1, 2, 3, 4 | “BLOQUEADO: … la puerta exterior está ABIERTA”; `error.wav`, LED rojo; servo 2 no se mueve | | |
| B2 | Exterior bloqueada con interior abierta | Con el PIR detectando, abrir interior; botón 1 → 1, 2, 3, 4 | Igual que B1 al revés | | |
| B3 | Sin cruce no cierra | Abrir exterior y no pasar frente al PIR durante 1 min | La puerta sigue en 140°; la interior sigue bloqueada | | |
| B4 | Tras el cierre ya se puede abrir la otra | B3 + pasar frente al PIR; luego, con el PIR aún detectando, botón 2 + clave | La exterior cierra; después la interior abre | | |
| B5 | Orden simulada también respeta el interbloqueo | Con exterior abierta: `autorizar int` | BLOQUEADO_INTERBLOQUEO | | |
| B6 | Interior bloqueada sin presencia | Antecámara vacía (PIR en reposo), ambas cerradas: botón 2 → 4, 3, 2, 1 | “BLOQUEADO: la puerta interior solo abre si el PIR detecta a alguien…”; `error.wav`, LED rojo 2 s; servo 2 no se mueve | | |
| B7 | Sin presencia tampoco abre por consola | Antecámara vacía: `autorizar int` | BLOQUEADO_SIN_PRESENCIA; servo 2 no se mueve | | |
| B8 | Exterior no requiere presencia | Antecámara vacía: botón 1 → 1, 2, 3, 4 | La exterior abre normalmente | | |

## C. Condiciones anormales y alarma

| ID | Prueba | Pasos | Resultado esperado | ✔ / ✘ | Observaciones |
| :--- | :--- | :--- | :--- | :---: | :--- |
| C1 | Ambas puertas abiertas | Abrir exterior; consola `forzar int` | ALARMA “ambas puertas abiertas”: LED rojo y buzzer intermitentes, `fallo.wav`, LED verde apagado | | |
| C2 | Estado desconocido | Consola `atorar ext` | ALARMA “estado desconocido de la puerta exterior” | | |
| C3 | En alarma no se abre nada | Durante C1 o C2: botón 1 + 1234 y `autorizar int` | “ignorada: sistema en ALARMA”; ningún servo se mueve | | |
| C4 | En alarma no cierra sola | Durante C1, pasar frente al PIR | Las puertas no se mueven | | |
| C5 | Reset | Durante la alarma: `reset` | Ambos servos a 0°, LED rojo y buzzer apagados, “operación normal” | | |
| C6 | Operación tras el reset | Después de C5, con el PIR detectando: botón 2 + 4321 | La interior abre normalmente | | |
| C7 | Servo desconectado (opcional, real) | Desconectar la señal de un servo y hacer `reset` | El software no detecta la desconexión (sin retroalimentación); documentar el comportamiento observado | | |

## D. Señales físicas

| ID | Prueba | Resultado esperado | ✔ / ✘ | Observaciones |
| :--- | :--- | :--- | :---: | :--- |
| D1 | LED verde | Encendido solo mientras una puerta está abierta | | |
| D2 | LED rojo | 2 s en rechazo o bloqueo; intermitente en alarma | | |
| D3 | Buzzer | Solo suena en alarma, intermitente | | |
| D4 | Bocina | `exito.wav` al abrir, `error.wav` en rechazo/bloqueo, `fallo.wav` en alarma | | |
| D5 | Servos | 0° = cerrada y 140° = abierta físicamente en la maqueta, sin vibrar en reposo | | |

## Guion corto para la demostración

1. Arranque (A1).
2. Entrada completa: exterior con clave → cruce → cierre → interior con clave → cruce → cierre (A2–A5).
3. Rechazo por clave (A6).
4. Interbloqueo: exterior abierta, intento de abrir la interior (B1).
5. Alarma por ambas abiertas (C1), intento de abrir en alarma (C3) y `reset` (C5).
6. Alarma por estado desconocido (C2) y `reset`.

## Resultado

Pruebas aprobadas: ______ / 27  Firma: ____________________
