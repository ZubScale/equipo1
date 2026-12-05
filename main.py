#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Maqueta de la antecámara - Equipo 1: puertas e interbloqueo físico.

En la Raspberry:     python3 main.py
En una PC (sin GPIO): python3 main.py --simulado
"""
import argparse
import sys
import threading
import time

import config
from audio import Bocina, BocinaMuda
from interbloqueo import Antecamara, registrar
from teclado import Teclado

ALIAS = {
    "exterior": "exterior", "ext": "exterior", "e": "exterior", "1": "exterior",
    "interior": "interior", "int": "interior", "i": "interior", "2": "interior",
}

AYUDA = """
Ciclo con botones: botón 1 (exterior) o 2 (interior) + clave de 4 dígitos.

Comandos de consola (puerta = exterior | interior, o ext | int):
  estado               estado de puertas, PIR y alarma
  autorizar <puerta>   orden simulada de AUTORIZACIÓN (sin clave)
  rechazar <puerta>    orden simulada de RECHAZO
  cerrar <puerta>      cierre manual (mantenimiento)
  atorar <puerta>      simula servo atorado -> estado DESCONOCIDO -> alarma
  forzar <puerta>      simula puerta abierta a mano (con la otra abierta -> alarma)
  reset                sale de la alarma y regresa ambas puertas a 0°
  boton <1-4>          presiona un botón desde la consola
  pir <1|0>            (solo --simulado) presencia sí / no en la antecámara
  ayuda                muestra esta ayuda
  salir                cierra el programa
""".rstrip()


def _puerta(args):
    if not args or args[0].lower() not in ALIAS:
        print("Indique la puerta: exterior | interior")
        return None
    return ALIAS[args[0].lower()]


def ejecutar(linea, sistema, teclado, hw, simulado):
    """Ejecuta un comando de consola. Devuelve False si hay que salir."""
    partes = linea.strip().split()
    if not partes:
        return True
    comando, args = partes[0].lower(), partes[1:]

    if comando in ("salir", "exit", "q"):
        return False
    if comando in ("ayuda", "help", "?"):
        print(AYUDA)
    elif comando == "estado":
        print(sistema.estado())
    elif comando in ("autorizar", "rechazar"):
        puerta = _puerta(args)
        if puerta:
            registrar(f"Orden simulada: {comando.upper()} puerta {puerta}")
            resultado = sistema.solicitar_apertura(puerta, comando == "autorizar")
            registrar(f"Resultado: {resultado}")
    elif comando == "cerrar":
        puerta = _puerta(args)
        if puerta:
            sistema.cerrar(puerta)
    elif comando == "atorar":
        puerta = _puerta(args)
        if puerta:
            sistema.simular_atasco(puerta)
    elif comando == "forzar":
        puerta = _puerta(args)
        if puerta:
            sistema.simular_forzada(puerta)
    elif comando == "reset":
        sistema.reset()
    elif comando == "boton":
        if args and args[0].isdigit():
            teclado.pulsar(int(args[0]))
        else:
            print("Uso: boton <1-4>")
    elif comando == "pir":
        if not simulado:
            print("En la Raspberry el PIR es el sensor real; 'pir' solo funciona con --simulado.")
        elif args and args[0] in ("1", "0", "on", "off", "si", "no"):
            hw.pir = args[0] in ("1", "on", "si")
        else:
            print("Uso: pir 1|0")
    else:
        print(f"Comando desconocido: {comando}. Escriba 'ayuda'.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Maqueta de la antecámara (Equipo 1)")
    parser.add_argument("--simulado", action="store_true",
                        help="corre sin Raspberry: GPIO y bocina simulados")
    opciones = parser.parse_args()

    # Antes de tocar el hardware: una configuración mal escrita no debe arrancar.
    try:
        config.validar()
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    if opciones.simulado:
        from hardware import HardwareSimulado
        hw = HardwareSimulado(mostrar=True)
        bocina = BocinaMuda(mostrar=True)
    else:
        from hardware import HardwareReal
        hw = HardwareReal()
        bocina = Bocina()

    sistema = Antecamara(hw, bocina)

    def al_completar(puerta, clave):
        resultado = sistema.solicitar_con_clave(puerta, clave)
        registrar(f"Resultado: {resultado}")

    teclado = Teclado(al_completar, registrar, bocina=bocina)

    print("=" * 60)
    print(" ANTECÁMARA - Equipo 1: puertas e interbloqueo"
          + ("  [SIMULADO]" if opciones.simulado else ""))
    print("=" * 60)
    sistema.iniciar()

    # Los botones abren la puerta en su propio hilo para no frenar la consola.
    hw.iniciar_botones(
        lambda n: threading.Thread(target=teclado.pulsar, args=(n,), daemon=True).start())

    def vigilar_teclado():
        while True:
            teclado.revisar()
            time.sleep(0.5)
    threading.Thread(target=vigilar_teclado, daemon=True).start()

    print(AYUDA)
    print(sistema.estado())
    try:
        while True:
            try:
                linea = input("> ")
            except EOFError:
                break
            if not ejecutar(linea, sistema, teclado, hw, opciones.simulado):
                break
    except KeyboardInterrupt:
        print()
    finally:
        registrar("Cerrando: regresando puertas a 0° y apagando salidas...")
        sistema.detener()
        for nombre in sistema.puertas:
            sistema.puertas[nombre].destrabar()
            sistema.puertas[nombre].cerrar()
        hw.limpiar()
        registrar("Programa terminado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
