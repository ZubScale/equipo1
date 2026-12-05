# Diagramas de estados — Equipo 1

Se ven renderizados en GitHub, en VS Code (extensión *Markdown Preview Mermaid Support*) o pegándolos en <https://mermaid.live>.

## 1. Estado de una puerta (`puertas.py`)

Cada puerta (exterior e interior) tiene esta máquina. El estado se lleva por software con el último ángulo ordenado al servo.

```mermaid
stateDiagram-v2
    [*] --> DESCONOCIDO : arranque del programa

    DESCONOCIDO --> MOVIENDO : iniciar() / reset → servo a 0°
    CERRADA --> MOVIENDO : apertura autorizada → servo a 140°
    ABIERTA --> MOVIENDO : cruce en PIR + TIEMPO_PASO, o "cerrar" → servo a 0°

    MOVIENDO --> CERRADA : llegó a 0°
    MOVIENDO --> ABIERTA : llegó a 140°
    MOVIENDO --> DESCONOCIDO : el servo no respondió

    CERRADA --> DESCONOCIDO : "atorar" (simulación)
    ABIERTA --> DESCONOCIDO : "atorar" (simulación)
    CERRADA --> ABIERTA : "forzar" (abierta a mano, simulación)

    note right of DESCONOCIDO
        Siempre provoca ALARMA.
        Solo se sale regresando a 0°.
    end note
```

## 2. Estado del sistema (`interbloqueo.py`)

```mermaid
stateDiagram-v2
    [*] --> INICIANDO
    INICIANDO --> REPOSO : ambas puertas confirmadas a 0°
    INICIANDO --> ALARMA : alguna puerta no confirma 0°

    REPOSO --> EXTERIOR_ABIERTA : autorizado exterior (interior CERRADA)
    REPOSO --> INTERIOR_ABIERTA : autorizado interior (exterior CERRADA y PIR con presencia)
    REPOSO --> REPOSO : interior sin presencia en PIR → BLOQUEADO_SIN_PRESENCIA
    REPOSO --> REPOSO : rechazado → LED rojo + error.wav

    EXTERIOR_ABIERTA --> EXTERIOR_ABIERTA : solicitud interior → BLOQUEADO
    EXTERIOR_ABIERTA --> EXTERIOR_ABIERTA : sin cruce en PIR (no cierra)
    EXTERIOR_ABIERTA --> REPOSO : cruce en PIR + TIEMPO_PASO → exterior a 0°

    INTERIOR_ABIERTA --> INTERIOR_ABIERTA : solicitud exterior → BLOQUEADO
    INTERIOR_ABIERTA --> INTERIOR_ABIERTA : sin cruce en PIR (no cierra)
    INTERIOR_ABIERTA --> REPOSO : cruce en PIR + TIEMPO_PASO → interior a 0°

    REPOSO --> ALARMA : alguna puerta DESCONOCIDO
    EXTERIOR_ABIERTA --> ALARMA : interior abierta también, o DESCONOCIDO
    INTERIOR_ABIERTA --> ALARMA : exterior abierta también, o DESCONOCIDO

    ALARMA --> ALARMA : solicitudes ignoradas; LED rojo y buzzer intermitentes, fallo.wav
    ALARMA --> REPOSO : "reset" y ambas confirman 0°
    ALARMA --> ALARMA : "reset" pero alguna no confirma 0°
```

## 3. Ciclo de los botones (`teclado.py`)

```mermaid
stateDiagram-v2
    [*] --> ESPERANDO_PUERTA
    ESPERANDO_PUERTA --> ESPERANDO_PUERTA : botón 3 o 4 → "primero elija puerta" + error.wav
    ESPERANDO_PUERTA --> CAPTURANDO_CLAVE : botón 1 (exterior) o 2 (interior)

    CAPTURANDO_CLAVE --> CAPTURANDO_CLAVE : botón 1-4 (dígito 1, 2, 3)
    CAPTURANDO_CLAVE --> SOLICITUD : 4.º dígito
    CAPTURANDO_CLAVE --> ESPERANDO_PUERTA : 15 s sin presionar (tiempo agotado)

    SOLICITUD --> ESPERANDO_PUERTA : solicitar_con_clave(puerta, clave)
```

## 4. Secuencia de un paso completo por la antecámara

```mermaid
sequenceDiagram
    actor P as Persona
    participant B as Botones
    participant S as Interbloqueo
    participant E as Puerta exterior
    participant I as Puerta interior
    participant R as PIR

    P->>B: botón 1 + clave 1234
    B->>S: solicitar_con_clave(exterior, 1234)
    S->>I: ¿estado?
    I-->>S: CERRADA
    S->>E: abrir() → 140°
    Note over S: exito.wav + LED verde
    P->>R: entra a la antecámara
    R-->>S: presencia (cruce)
    S->>E: cerrar() → 0° tras TIEMPO_PASO
    P->>B: botón 2 + clave 1234
    B->>S: solicitar_con_clave(interior, 1234)
    S->>E: ¿estado?
    E-->>S: CERRADA
    S->>I: abrir() → 140°
    P->>R: pasa al laboratorio
    R-->>S: sin presencia (cruce)
    S->>I: cerrar() → 0° tras TIEMPO_PASO
```
