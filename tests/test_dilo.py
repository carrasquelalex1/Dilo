"""Pruebas de Dilo (unittest, sin dependencias externas)."""

import io
import unittest
from contextlib import redirect_stdout

from dilo.errores import ErrorDilo
from dilo.interpreter import Interprete
from dilo.parser import parsear


def ejecutar(codigo: str) -> str:
    salida = io.StringIO()
    interprete = Interprete(salida=salida)
    interprete.ejecutar(parsear(codigo))
    return salida.getvalue()


class TestDilo(unittest.TestCase):
    def test_hola_mundo(self):
        self.assertEqual(ejecutar('decir "hola"'), "hola\n")

    def test_asignacion_y_aritmetica(self):
        self.assertEqual(ejecutar("sea x = 2\nsea z = 3\ndecir x + z"), "5\n")

    def test_si_sino(self):
        codigo = 'sea caso = 20\nsi caso es mayor que 19 entonces decir "si" sino decir "no" fin'
        self.assertEqual(ejecutar(codigo), "si\n")

    def test_comparacion_simbolo(self):
        self.assertEqual(ejecutar('si 20 > 19 entonces decir "mayor" fin'), "mayor\n")

    def test_igualdad_en_condicion(self):
        self.assertEqual(ejecutar('sea caso = 20\nsi caso = 20 entonces decir "ok" fin'), "ok\n")

    def test_mientras(self):
        codigo = "sea i = 0\nmientras i < 3 hacer decir i i = i + 1 fin"
        self.assertEqual(ejecutar(codigo), "0\n1\n2\n")

    def test_funcion(self):
        codigo = "funcion doble(n) devolver n * 2 fin\ndecir doble(21)"
        self.assertEqual(ejecutar(codigo), "42\n")

    def test_recursion(self):
        codigo = (
            "funcion factorial(n) si n <= 1 entonces devolver 1 fin "
            "devolver n * factorial(n - 1) fin\ndecir factorial(5)"
        )
        self.assertEqual(ejecutar(codigo), "120\n")

    def test_booleanos(self):
        self.assertEqual(ejecutar('si verdadero y no falso entonces decir "y" fin'), "y\n")

    def test_texto_y_numero(self):
        self.assertEqual(ejecutar('decir "total: " + 5'), "total: 5\n")

    def test_variable_no_definida(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir x")
        self.assertIn("No conozco la variable", str(ctx.exception))

    def test_division_por_cero(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir 1 / 0")
        self.assertIn("dividir entre cero", str(ctx.exception))

    def test_falta_fin(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('si 20 > 19 entonces decir "x"')
        self.assertIn("fin", str(ctx.exception))

    def test_longitud(self):
        self.assertEqual(ejecutar('decir longitud("hola")'), "4\n")

    def test_decimal_entero_se_imprime_entero(self):
        self.assertEqual(ejecutar("decir 10 / 2"), "5\n")

    def test_funcion_inexistente(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir miau(1)")
        self.assertIn("No conozco la función", str(ctx.exception))

    def test_comentarios(self):
        self.assertEqual(ejecutar('# esto es un comentario\ndecir "vale"'), "vale\n")

    def test_variable_palabra_reservada(self):
        self.assertEqual(ejecutar("variable x = 5\ndecir x"), "5\n")

    def test_constante(self):
        self.assertEqual(ejecutar("sea constante PI = 3.14\ndecir PI"), "3.14\n")

    def test_variable_constante(self):
        self.assertEqual(
            ejecutar('variable constante SALUDO = "hola"\ndecir SALUDO'), "hola\n"
        )

    def test_constante_no_puede_cambiar(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea constante PI = 3.14\nPI = 9")
        self.assertIn("constante", str(ctx.exception))

    def test_constante_no_se_reasignatura_con_sea(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea constante PI = 3.14\nsea PI = 9")
        self.assertIn("constante", str(ctx.exception))

    def test_sea_funcion(self):
        codigo = "sea funcion triple(n) devolver n * 3 fin\ndecir triple(4)"
        self.assertEqual(ejecutar(codigo), "12\n")

    def test_funcion_no_puede_ser_constante(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea constante funcion f() fin")
        self.assertIn("constante", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()