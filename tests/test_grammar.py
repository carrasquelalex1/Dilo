"""Pruebas de conformidad con la gramática formal (GRAMMAR.md)."""

import io
import unittest

from dilo.errores import ErrorDilo
from dilo.interpreter import Interprete
from dilo.parser import parsear

VALIDAS = [
    # declaracion / asignacion
    "sea x = 1",
    "variable x = 1",
    "sea constante PI = 3.14",
    "variable constante SALUDO = 'hola'",
    "sea x = 1\nx = 2",
    "sea a = [1, 2]\na[0] = 9",
    'sea d = {"k": 1}\nd["k"] = 2',
    "sea funcion f(a, b) devolver a + b fin",
    "funcion f() decir 1 fin",
    # bloques y cierres compuestos
    'si 1 < 2 entonces decir "s" fin',
    'si 1 < 2 entonces decir "s" sino decir "n" fin si',
    'mientras falso hacer decir 1 fin mientras',
    'para cada n en [1, 2] hacer decir n fin para',
    'repetir 2 veces hacer decir 1 fin repetir',
    # control de flujo
    "sea funcion f() devolver fin",
    "sea funcion g()\n    devolver\n    decir 1\nfin",
    'decir "a"',
    'mostrar "a"',
    'imprimir "a"',
    "mientras falso hacer romper fin",
    "mientras falso hacer continuar fin",
    "2 + 2",
    # expresiones y precedencia
    "decir 1 + 2 * 3",
    "decir -2 * 3",
    "decir no falso y verdadero",
    "decir 1 < 2 < 3",
    "decir 3 es mayor o igual que 2 o falso",
    "decir (1 + 2) * 3",
    "decir [1, 2, 3][1:3]",
    "decir [1, 2, 3][:2]",
    "decir [1, 2, 3][1:]",
    "decir [1, 2, 3][:]",
    "decir [1, 2][0]",
    'decir {"a": 1}["a"]',
    "decir (1)",
    "decir ['hola', 'mundo']",
    'decir {"k": [1, 2]}',
]

INVALIDAS = [
    ("si verdadero entonces fin", "cuerpo del «si»"),
    ("si verdadero entonces decir 1", "Falta «fin»"),
    ("si verdadero entonces decir 1\nfin mientras", "expresión está incompleta"),
    ("mientras falso hacer fin", "cuerpo del «mientras»"),
    ("para cada n en [1] hacer fin", "cuerpo del «para cada»"),
    ("repetir 1 veces hacer fin", "cuerpo del «repetir»"),
    ("sea funcion f(a, a) devolver a fin", "repetido"),
    ("sea a = [1]\na[1:2] = [9]", "rebanada"),
    ("decir (1 + 2", "Esperaba"),
    ("decir 1 +", "expresión está incompleta"),
]

# Casos con salida esperada (semántica de las producciones principales).
SALIDAS = {
    "decir 1 + 2 * 3": "7\n",
    "decir no falso y verdadero": "verdadero\n",
    "decir 1 < 2 < 3": "verdadero\n",
    'si 1 < 2 entonces decir "s" sino decir "n" fin': "s\n",
    'para cada n en [1, 2] hacer decir n fin para': "1\n2\n",
    'repetir 2 veces hacer decir 1 fin repetir': "1\n1\n",
    "sea funcion f(a, b) devolver a + b fin\ndecir f(2, 3)": "5\n",
    "decir [1, 2, 3][1:3]": "[2, 3]\n",
    'decir {"k": [1, 2]}["k"][0]': "1\n",
    'mostrar "a"\nimprimir "b"': "a\nb\n",
}


class TestGramatica(unittest.TestCase):
    def test_producciones_validas_se_parsean(self):
        for codigo in VALIDAS:
            with self.subTest(codigo=codigo):
                parsear(codigo)

    def test_ejemplos_del_repo_son_conformes(self):
        from pathlib import Path

        raiz = Path(__file__).resolve().parent.parent
        for archivo in sorted((raiz / "examples").glob("*.dilo")):
            with self.subTest(archivo=archivo.name):
                parsear(archivo.read_text(encoding="utf-8"))

    def test_producciones_invalidas_se_rechazan(self):
        for codigo, mensaje in INVALIDAS:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErrorDilo) as ctx:
                    parsear(codigo)
                if mensaje != "@sincronizar":
                    self.assertIn(mensaje, str(ctx.exception))

    def test_semantica_de_producciones_principales(self):
        for codigo, esperado in SALIDAS.items():
            with self.subTest(codigo=codigo):
                salida = io.StringIO()
                Interprete(salida=salida).ejecutar(parsear(codigo))
                self.assertEqual(salida.getvalue(), esperado)


if __name__ == "__main__":
    unittest.main()
