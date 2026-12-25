"""Pruebas de propiedad y fuzz con semilla fija (sin dependencias externas).

Invariante central: ninguna entrada, por absurda que sea, debe filtrar una
excepción cruda de Python; todo fallo debe ser un ErrorDilo en español.
"""

import io
import random
import unittest

from dilo.errores import ErrorDilo
from dilo.interpreter import Interprete
from dilo.lexer import FRASES_COMPARACION, tokenizar
from dilo.parser import parsear

_PALABRAS = [
    "sea", "variable", "constante", "funcion", "si", "sino", "entonces", "fin",
    "fin si", "fin mientras", "fin funcion", "hacer", "en", "cada", "decir",
    "devolver", "romper", "continuar", "y", "o", "no", "verdadero", "falso",
    "es mayor que", "es mayor o igual que", "es menor o igual a", "es igual a",
    "x", "y", "z", "es", "1", "2", "3.5", '"hola"', "'mundo'",
    "+", "-", "*", "/", "(", ")", "[", "]", "{", "}", ":", ",", "=", "==",
    "!=", ">", "<", ">=", "<=", "# comentario", "\n", "\n", "  ", "\t",
]

# Sin construcciones de bucle: evita programas no terminantes al ejecutar.
_SIN_BUCLES = [
    p
    for p in _PALABRAS
    if not any(k in p for k in ("mientras", "repetir", "para", "cada"))
]


class TestFuzz(unittest.TestCase):
    def test_frases_en_variantes_de_caso_y_espaciado(self):
        for frase, op in FRASES_COMPARACION.items():
            for variante in (frase, frase.upper(), frase.replace(" ", "   \t ")):
                with self.subTest(frase=frase, variante=variante):
                    tokens = tokenizar(variante)
                    self.assertEqual(
                        [(t.tipo, t.valor) for t in tokens],
                        [("COMPARACION", op), ("FIN_ARCHIVO", "")],
                    )

    def test_sufijos_no_son_consumidos_por_una_frase(self):
        # «es menor a2» puede dar «es menor» + «a2», pero nunca debe casar
        # «es menor a» y dejar «2» suelto, ni absorber «a2» en la frase.
        for frase in FRASES_COMPARACION:
            for sufijo in ("2", "_x", "ito"):
                texto = frase.replace(" ", "\t") + sufijo
                with self.subTest(texto=texto):
                    tokens = tokenizar(texto)
                    self.assertTrue(
                        any(t.tipo == "NOMBRE" and sufijo in t.valor for t in tokens),
                        tokens,
                    )

    def test_sopa_aleatoria_no_filtra_excepciones_de_python(self):
        rng = random.Random(20261225)
        for caso in range(250):
            fuente = " ".join(
                rng.choice(_SIN_BUCLES) for _ in range(rng.randint(1, 18))
            )
            with self.subTest(caso=caso, fuente=fuente[:80]):
                try:
                    Interprete(salida=io.StringIO()).ejecutar(parsear(fuente))
                except ErrorDilo:
                    pass

    def test_sopa_con_bucles_no_filtra_excepciones_al_parsear(self):
        rng = random.Random(20261226)
        for caso in range(200):
            fuente = " ".join(
                rng.choice(_PALABRAS) for _ in range(rng.randint(1, 20))
            )
            with self.subTest(caso=caso, fuente=fuente[:80]):
                try:
                    parsear(fuente)
                except ErrorDilo:
                    pass


if __name__ == "__main__":
    unittest.main()
