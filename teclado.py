#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Captura del ciclo con los botones físicos:

  1. Primer botón: elige la puerta (1 = exterior, 2 = interior).
  2. Siguientes 4 botones: la clave (cada botón es un dígito del 1 al 4).

Al completar la clave se llama al_completar(puerta, clave). Si pasan
TIEMPO_CAPTURA segundos sin presionar nada, el ciclo se cancela.
Si al elegir puerta se presiona un botón que no es puerta (3 o 4),
suena error.wav en la bocina.
"""
import threading
import time

import config


class Teclado:
    def __init__(self, al_completar, log, reloj=time.monotonic, bocina=None):
        self.al_completar = al_completar
        self.log = log
        self.reloj = reloj
        self.bocina = bocina        # None = sin sonido (compatibilidad)
        self._candado = threading.Lock()
        self._puerta = None
        self._digitos = []
        self._ultimo = 0

    def _reiniciar(self):
        self._puerta = None
        self._digitos = []

    def pulsar(self, numero):
        if numero not in config.BOTONES:
            self.log(f"Botón {numero} no existe.")
            return
        completo = None
        with self._candado:
            self._cancelar_si_vencio()
            self._ultimo = self.reloj()

            if self._puerta is None:
                if numero in config.BOTON_PUERTA:
                    self._puerta = config.BOTON_PUERTA[numero]
                    self.log(f"Botón {numero}: puerta {self._puerta} seleccionada. "
                             f"Ingrese la clave de {config.LONGITUD_CLAVE} dígitos.")
                else:
                    self.log(f"Botón {numero}: primero elija puerta "
                             "(1 = exterior, 2 = interior).")
                    if self.bocina:
                        self.bocina.reproducir("error")
                return

            self._digitos.append(str(numero))
            n = len(self._digitos)
            self.log(f"Botón {numero}: dígito {n}/{config.LONGITUD_CLAVE} "
                     f"[{'*' * n}{'_' * (config.LONGITUD_CLAVE - n)}]")
            if n == config.LONGITUD_CLAVE:
                completo = (self._puerta, "".join(self._digitos))
                self._reiniciar()

        # Fuera del candado: abrir la puerta tarda y no debe frenar los botones.
        if completo:
            self.al_completar(*completo)

    def _cancelar_si_vencio(self):
        if self._puerta is not None and self.reloj() - self._ultimo > config.TIEMPO_CAPTURA:
            self.log(f"Tiempo agotado: se canceló la clave de la puerta {self._puerta}.")
            self._reiniciar()
            return True
        return False

    def revisar(self):
        """Se llama periódicamente para avisar del tiempo agotado aunque nadie presione."""
        with self._candado:
            self._cancelar_si_vencio()
