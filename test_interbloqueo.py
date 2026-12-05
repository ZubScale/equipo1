#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pruebas automáticas del interbloqueo, sin Raspberry (hardware simulado).
    python3 -m unittest -v test_interbloqueo
"""
import unittest

import config
import interbloqueo as ib
from audio import BocinaMuda
from hardware import HardwareSimulado
from puertas import CERRADA, ABIERTA, DESCONOCIDO
from teclado import Teclado


class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def avanzar(self, s):
        self.t += s


class Base(unittest.TestCase):
    def setUp(self):
        self._mov = config.TIEMPO_MOVIMIENTO
        config.TIEMPO_MOVIMIENTO = 0
        self.reloj = Reloj()
        self.hw = HardwareSimulado()
        self.bocina = BocinaMuda()
        self.log = []
        self.s = ib.Antecamara(self.hw, self.bocina, log=self.log.append, reloj=self.reloj)
        self.s.iniciar(supervisor=False)
        self.ext = self.s.puertas["exterior"]
        self.int = self.s.puertas["interior"]

    def tearDown(self):
        config.TIEMPO_MOVIMIENTO = self._mov


class Arranque(Base):
    def test_arranque_cierra_ambas(self):
        self.assertEqual(self.ext.estado, CERRADA)
        self.assertEqual(self.int.estado, CERRADA)
        self.assertEqual(self.hw.angulos, {"exterior": 0, "interior": 0})
        self.assertIsNone(self.s.alarma)

    def test_arranque_con_servo_sin_respuesta_da_alarma(self):
        hw = HardwareSimulado()
        hw.servo_falla.add("interior")
        s = ib.Antecamara(hw, BocinaMuda(), log=lambda m: None, reloj=self.reloj)
        s.iniciar(supervisor=False)
        self.assertEqual(s.puertas["interior"].estado, DESCONOCIDO)
        self.assertIsNotNone(s.alarma)


class Interbloqueo(Base):
    def test_autorizado_abre_a_140(self):
        self.assertEqual(self.s.solicitar_apertura("exterior", True), ib.ABIERTO)
        self.assertEqual(self.ext.estado, ABIERTA)
        self.assertEqual(self.hw.angulos["exterior"], 140)
        self.assertIn("exito", self.bocina.historial)

    def test_rechazado_no_mueve(self):
        self.assertEqual(self.s.solicitar_apertura("exterior", False), ib.RECHAZADO)
        self.assertEqual(self.ext.estado, CERRADA)
        self.assertTrue(self.hw.rojo)
        self.assertIn("error", self.bocina.historial)

    def test_no_abre_si_la_otra_esta_abierta(self):
        self.s.solicitar_apertura("exterior", True)
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.BLOQUEADO)
        self.assertEqual(self.int.estado, CERRADA)
        self.assertEqual(self.hw.angulos["interior"], 0)

    def test_tras_cerrar_ya_se_puede_abrir_la_otra(self):
        self.s.solicitar_apertura("exterior", True)
        self.s.cerrar("exterior")
        self.hw.pir = True                                 # la interior requiere presencia
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.ABIERTO)


class CierrePorPir(Base):
    def test_sin_nadie_no_cierra(self):
        self.s.solicitar_apertura("exterior", True)
        self.reloj.avanzar(60)
        self.s.revisar()
        self.assertEqual(self.ext.estado, ABIERTA)
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.BLOQUEADO)

    def test_entra_alguien_y_cierra_tras_tiempo_de_paso(self):
        self.s.solicitar_apertura("exterior", True)
        self.hw.pir = True
        self.s.revisar()
        self.assertEqual(self.ext.estado, ABIERTA)        # aún dentro del tiempo de paso
        self.reloj.avanzar(config.TIEMPO_PASO)
        self.s.revisar()
        self.assertEqual(self.ext.estado, CERRADA)
        self.assertEqual(self.hw.angulos["exterior"], 0)

    def test_puerta_interior_cierra_cuando_la_persona_sale(self):
        self.hw.pir = True                                 # ya hay alguien en la antecámara
        self.s.revisar()
        self.s.solicitar_apertura("interior", True)
        self.reloj.avanzar(10)
        self.s.revisar()
        self.assertEqual(self.int.estado, ABIERTA)        # sigue ahí: no cierra
        self.hw.pir = False                                # cruzó al laboratorio
        self.s.revisar()
        self.reloj.avanzar(config.TIEMPO_PASO)
        self.s.revisar()
        self.assertEqual(self.int.estado, CERRADA)


class PresenciaPuertaInterior(Base):
    def test_interior_no_abre_sin_presencia(self):
        self.hw.pir = False
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.SIN_PRESENCIA)
        self.assertEqual(self.int.estado, CERRADA)
        self.assertEqual(self.hw.angulos["interior"], 0)
        self.assertTrue(self.hw.rojo)
        self.assertIn("error", self.bocina.historial)
        self.assertNotIn("exito", self.bocina.historial)

    def test_interior_no_abre_sin_presencia_con_clave_valida(self):
        self.hw.pir = False
        self.assertEqual(self.s.solicitar_con_clave("interior", "1234"), ib.SIN_PRESENCIA)
        self.assertEqual(self.int.estado, CERRADA)

    def test_interior_abre_con_presencia(self):
        self.hw.pir = True
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.ABIERTO)
        self.assertEqual(self.int.estado, ABIERTA)

    def test_exterior_no_requiere_presencia(self):
        self.hw.pir = False
        self.assertEqual(self.s.solicitar_apertura("exterior", True), ib.ABIERTO)

    def test_interbloqueo_tiene_prioridad_sobre_presencia(self):
        self.s.solicitar_apertura("exterior", True)
        self.hw.pir = False
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.BLOQUEADO)

    def test_rechazo_tiene_prioridad_sobre_presencia(self):
        self.hw.pir = False
        self.assertEqual(self.s.solicitar_apertura("interior", False), ib.RECHAZADO)

    def test_entrada_completa_exterior_cruce_interior(self):
        self.s.solicitar_apertura("exterior", True)
        self.hw.pir = True                                 # entra a la antecámara
        self.s.revisar()
        self.reloj.avanzar(config.TIEMPO_PASO)
        self.s.revisar()
        self.assertEqual(self.ext.estado, CERRADA)
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.ABIERTO)


class Alarmas(Base):
    def test_ambas_abiertas_da_alarma(self):
        self.s.solicitar_apertura("exterior", True)
        self.s.simular_forzada("interior")
        self.assertIn("ambas", self.s.alarma)
        self.assertTrue(self.hw.rojo and self.hw.sonando)
        self.assertIn("fallo", self.bocina.historial)

    def test_estado_desconocido_da_alarma(self):
        self.s.simular_atasco("interior")
        self.assertIn("desconocido", self.s.alarma)

    def test_en_alarma_no_abre_nada(self):
        self.s.simular_atasco("interior")
        self.assertEqual(self.s.solicitar_apertura("exterior", True), ib.EN_ALARMA)
        self.assertEqual(self.ext.estado, CERRADA)

    def test_en_alarma_no_cierra_solo(self):
        self.s.solicitar_apertura("exterior", True)
        self.s.simular_forzada("interior")
        self.hw.pir = True
        self.s.revisar()
        self.reloj.avanzar(10)
        self.s.revisar()
        self.assertEqual(self.ext.estado, ABIERTA)

    def test_reset_cierra_ambas_y_normaliza(self):
        self.s.solicitar_apertura("exterior", True)
        self.s.simular_forzada("interior")
        self.assertTrue(self.s.reset())
        self.assertIsNone(self.s.alarma)
        self.assertEqual((self.ext.estado, self.int.estado), (CERRADA, CERRADA))
        self.assertFalse(self.hw.rojo or self.hw.sonando)
        self.hw.pir = True                                 # la interior requiere presencia
        self.assertEqual(self.s.solicitar_apertura("interior", True), ib.ABIERTO)

    def test_reset_con_servo_sin_respuesta_sigue_en_alarma(self):
        self.hw.servo_falla.add("exterior")
        self.s.simular_atasco("exterior")
        self.assertFalse(self.s.reset())
        self.assertIsNotNone(self.s.alarma)

    def test_alarma_parpadea(self):
        self.s.simular_atasco("exterior")
        estados = []
        for _ in range(4):
            self.reloj.avanzar(config.ALARMA_PARPADEO)
            self.s.revisar()
            estados.append(self.hw.rojo)
        self.assertEqual(len(set(estados)), 2)


class Botones(Base):
    def setUp(self):
        super().setUp()
        self.resultados = []

        def completar(puerta, clave):
            self.resultados.append(self.s.solicitar_con_clave(puerta, clave))

        self.tec = Teclado(completar, log=lambda m: None, reloj=self.reloj,
                           bocina=self.bocina)

    def teclear(self, *botones):
        for b in botones:
            self.tec.pulsar(b)

    def test_boton_1_mas_clave_valida_abre_exterior(self):
        self.teclear(1, 1, 2, 3, 4)
        self.assertEqual(self.resultados, [ib.ABIERTO])
        self.assertEqual(self.ext.estado, ABIERTA)

    def test_boton_2_mas_clave_valida_abre_interior(self):
        self.hw.pir = True                                 # la interior requiere presencia
        self.teclear(2, 4, 3, 2, 1)
        self.assertEqual(self.int.estado, ABIERTA)

    def test_boton_2_sin_presencia_bloquea(self):
        self.hw.pir = False
        self.teclear(2, 4, 3, 2, 1)
        self.assertEqual(self.resultados, [ib.SIN_PRESENCIA])
        self.assertEqual(self.int.estado, CERRADA)

    def test_clave_invalida_rechaza(self):
        self.teclear(1, 4, 4, 4, 4)
        self.assertEqual(self.resultados, [ib.RECHAZADO])

    def test_botones_3_y_4_no_eligen_puerta(self):
        self.teclear(3, 4)
        self.assertEqual(self.resultados, [])
        self.teclear(1, 1, 2, 3, 4)
        self.assertEqual(self.resultados, [ib.ABIERTO])

    def test_tiempo_agotado_cancela_la_clave(self):
        self.teclear(1, 1, 2)
        self.reloj.avanzar(config.TIEMPO_CAPTURA + 1)
        self.teclear(3, 4)          # empieza un ciclo nuevo: 3 no elige puerta, 4 tampoco
        self.assertEqual(self.resultados, [])

    def test_interbloqueo_con_botones(self):
        self.teclear(1, 1, 2, 3, 4)
        self.teclear(2, 1, 2, 3, 4)
        self.assertEqual(self.resultados, [ib.ABIERTO, ib.BLOQUEADO])

    def test_boton_3_o_4_al_elegir_puerta_suena_error(self):
        self.teclear(3)
        self.assertEqual(self.bocina.historial, ["error"])
        self.teclear(4)
        self.assertEqual(self.bocina.historial, ["error", "error"])
        self.assertNotIn("exito", self.bocina.historial)
        self.assertNotIn("fallo", self.bocina.historial)

    def test_digitos_3_y_4_de_la_clave_no_suenan(self):
        self.teclear(1, 3, 4, 3)                    # puerta + 3 dígitos, aún sin clave completa
        self.assertEqual(self.bocina.historial, [])

    def test_elegir_puerta_valida_no_suena(self):
        self.teclear(1)
        self.assertEqual(self.bocina.historial, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
