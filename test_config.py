#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pruebas de la validación de config.py.
    python3 -m unittest -v test_config
"""
import copy
import unittest

import config

CAMPOS = ("BOTONES", "BOTON_PUERTA", "PIR", "LED_VERDE", "LED_ROJO", "BUZZER",
          "SERVOS", "CLAVES_VALIDAS", "LONGITUD_CLAVE", "ANGULO_CERRADA", "ANGULO_ABIERTA")


class ValidacionConfig(unittest.TestCase):
    def setUp(self):
        self._original = {c: copy.deepcopy(getattr(config, c)) for c in CAMPOS}

    def tearDown(self):
        for campo, valor in self._original.items():
            setattr(config, campo, valor)

    def assertError(self, texto):
        errores = config.errores_configuracion()
        self.assertTrue(any(texto in e for e in errores), errores)
        with self.assertRaises(ValueError):
            config.validar()

    def test_configuracion_del_repo_es_valida(self):
        self.assertEqual(config.errores_configuracion(), [])
        config.validar()

    def test_pin_duplicado(self):
        config.LED_ROJO = config.LED_VERDE
        self.assertError("mismo GPIO")

    def test_pin_fuera_de_rango(self):
        config.PIR = 40
        self.assertError("entre 0 y 27")

    def test_clave_con_digito_sin_boton(self):
        config.CLAVES_VALIDAS["exterior"] = {"5678"}
        self.assertError("solo puede usar")

    def test_clave_de_longitud_incorrecta(self):
        config.CLAVES_VALIDAS["interior"] = {"123"}
        self.assertError("debe tener 4")

    def test_puerta_sin_claves(self):
        del config.CLAVES_VALIDAS["interior"]
        self.assertError("CLAVES_VALIDAS")

    def test_boton_de_puerta_inexistente(self):
        config.BOTON_PUERTA[9] = "exterior"
        self.assertError("no está en BOTONES")

    def test_angulos_iguales(self):
        config.ANGULO_ABIERTA = config.ANGULO_CERRADA
        self.assertError("no pueden ser iguales")

    def test_angulo_fuera_de_rango(self):
        config.ANGULO_ABIERTA = 200
        self.assertError("entre 0 y 180")


if __name__ == "__main__":
    unittest.main(verbosity=2)
