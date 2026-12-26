"""Pruebas de Dilo (unittest, sin dependencias externas)."""

import io
import unittest

from dilo.errores import ErrorDilo
from dilo.interpreter import Interprete
from dilo.lexer import FRASES_COMPARACION, tokenizar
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
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir "total: " + 5')
        self.assertIn("No puedo usar «+» con texto y número", str(ctx.exception))
        self.assertEqual(ejecutar('decir "total: " + texto(5)'), "total: 5\n")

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

    # --- v0.2: listas, bucles y builtins ----------------------------
    def test_lista_literal_y_decir(self):
        self.assertEqual(ejecutar("sea lista = [1, 2, 3]\ndecir lista"), "[1, 2, 3]\n")

    def test_lista_indice_lectura(self):
        self.assertEqual(ejecutar("sea lista = [10, 20, 30]\ndecir lista[1]"), "20\n")

    def test_lista_indice_escritura(self):
        codigo = "sea lista = [10, 20, 30]\nlista[0] = 99\ndecir lista[0]"
        self.assertEqual(ejecutar(codigo), "99\n")

    def test_longitud_lista(self):
        self.assertEqual(ejecutar("decir longitud([1, 2, 2026])"), "3\n")

    def test_para_cada_lista(self):
        codigo = "para cada numero en [1, 2, 3] hacer decir numero fin"
        self.assertEqual(ejecutar(codigo), "1\n2\n3\n")

    def test_para_cada_texto(self):
        codigo = 'para cada letra en "sol" hacer decir letra fin'
        self.assertEqual(ejecutar(codigo), "s\no\nl\n")

    def test_repetir_veces(self):
        codigo = 'repetir 3 veces hacer decir "hey" fin'
        self.assertEqual(ejecutar(codigo), "hey\nhey\nhey\n")

    def test_absoluto(self):
        self.assertEqual(ejecutar("decir absoluto(-5)"), "5\n")

    def test_redondear(self):
        self.assertEqual(ejecutar("decir redondear(3.7)"), "4\n")

    def test_mayusculas_minusculas(self):
        self.assertEqual(ejecutar('decir mayusculas("hola")'), "HOLA\n")
        self.assertEqual(ejecutar('decir minusculas("HOLA")'), "hola\n")

    def test_indice_fuera_de_rango(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir [1, 2][5]")
        self.assertIn("fuera de rango", str(ctx.exception))

    def test_repetir_negativo(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('repetir -1 veces hacer decir "x" fin')
        self.assertIn("negativo", str(ctx.exception))

    def test_para_cada_no_iterable(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("para cada x en 5 hacer decir x fin")
        self.assertIn("para cada", str(ctx.exception))

    # --- v0.2.1: robustez y diagnósticos -----------------------------
    def test_llamada_como_sentencia(self):
        codigo = 'sea funcion saludar() decir "hola" fin\nsaludar()'
        self.assertEqual(ejecutar(codigo), "hola\n")

    def test_ejecutar_devuelve_ultima_expresion(self):
        interprete = Interprete(salida=io.StringIO())
        valor = interprete.ejecutar(parsear("sea x = 4\nx * 2"))
        self.assertEqual(valor, 8)

    def test_sugerencia_de_variable(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea caso = 20\ndecir csao")
        self.assertIn("¿Quisiste decir «caso»?", str(ctx.exception))

    def test_sugerencia_de_funcion(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea funcion doble(n) devolver n * 2 fin\ndecir dobble(2)")
        self.assertIn("¿Quisiste decir «doble»?", str(ctx.exception))

    def test_bloque_vacio_si(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("si verdadero entonces fin")
        self.assertIn("Falta el cuerpo", str(ctx.exception))

    def test_bloque_vacio_repetir(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("repetir 2 veces hacer fin")
        self.assertIn("Falta el cuerpo", str(ctx.exception))

    def test_bloque_vacio_funcion(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea funcion vacia() fin")
        self.assertIn("Falta el cuerpo", str(ctx.exception))

    def test_expresion_incompleta(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir")
        self.assertIn("incompleta", str(ctx.exception))

    def test_lista_anidada(self):
        self.assertEqual(ejecutar("sea m = [[1, 2], [3, 4]]\ndecir m[1][0]"), "3\n")

    def test_expresion_suelta_como_sentencia(self):
        interprete = Interprete(salida=io.StringIO())
        valor = interprete.ejecutar(parsear("20 + 2"))
        self.assertEqual(valor, 22)

    # --- v0.2.2: consolidación --------------------------------------
    def test_acumulador_en_para_cada(self):
        codigo = (
            "sea total = 0\n"
            "para cada n en [1, 2, 3] hacer\n"
            "    total = total + n\n"
            "fin\n"
            "decir total"
        )
        self.assertEqual(ejecutar(codigo), "6\n")

    def test_asignacion_modifica_variable_exterior(self):
        codigo = (
            "sea total = 0\n"
            "sea funcion sumar(n) total = total + n fin\n"
            "sumar(5)\n"
            "decir total"
        )
        self.assertEqual(ejecutar(codigo), "5\n")

    def test_sea_dentro_de_funcion_es_local(self):
        codigo = (
            "sea x = 1\n"
            "sea funcion f() sea x = 2 devolver x fin\n"
            "decir f()\n"
            "decir x"
        )
        self.assertEqual(ejecutar(codigo), "2\n1\n")

    def test_variable_local_no_se_filtra(self):
        codigo = "sea funcion f() sea oculta = 1 fin\nf()\ndecir oculta"
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar(codigo)
        self.assertIn("No conozco la variable", str(ctx.exception))

    def test_cortocircuito_y(self):
        codigo = (
            "sea x = 0\n"
            'si x != 0 y 10 / x > 2 entonces decir "mal" sino decir "ok" fin'
        )
        self.assertEqual(ejecutar(codigo), "ok\n")

    def test_cortocircuito_o(self):
        codigo = 'si verdadero o 1 / 0 = 0 entonces decir "ok" fin'
        self.assertEqual(ejecutar(codigo), "ok\n")

    def test_recursion_profunda_amable(self):
        codigo = "sea funcion f(n) devolver f(n + 1) fin\ndecir f(0)"
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar(codigo)
        self.assertIn("recursión", str(ctx.exception))

    def test_imprimir_lista_con_textos_y_booleanos(self):
        codigo = 'decir ["pera", "manzana", verdadero, 3]'
        self.assertEqual(ejecutar(codigo), '["pera", "manzana", verdadero, 3]\n')

    def test_imprimir_lista_anidada(self):
        codigo = 'decir [1, ["a", falso], 2]'
        self.assertEqual(ejecutar(codigo), '[1, ["a", falso], 2]\n')

    def test_tipo_lista_en_espanol(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir [1] + [2]")
        self.assertIn("lista y lista", str(ctx.exception))

    def test_funcion_anidada(self):
        codigo = (
            "sea funcion externa()\n"
            "  sea funcion interna() devolver 7 fin\n"
            "  devolver interna()\n"
            "fin\n"
            "decir externa()"
        )
        self.assertEqual(ejecutar(codigo), "7\n")

    def test_parametro_repetido(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea funcion suma(a, a) devolver a fin")
        self.assertIn("repetido", str(ctx.exception))

    def test_constante_lista_no_se_modifica(self):
        codigo = "sea constante lista = [1, 2]\nlista[0] = 9"
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar(codigo)
        self.assertIn("constante", str(ctx.exception))

    def test_comparacion_encadenada(self):
        self.assertEqual(ejecutar("decir 1 < 2 < 3"), "verdadero\n")
        self.assertEqual(ejecutar("decir 1 < 3 < 2"), "falso\n")
        self.assertEqual(ejecutar("decir 2 = 2 = 2"), "verdadero\n")
        self.assertEqual(ejecutar("decir 1 es menor que 2 es menor que 3"), "verdadero\n")

    def test_comparacion_encadenada_no_evalua_de_mas(self):
        codigo = (
            "sea funcion traza() decir \"se evaluo\" devolver 3 fin\n"
            "decir 5 < 2 < traza()"
        )
        self.assertEqual(ejecutar(codigo), "falso\n")

    def test_builtin_sombreado_local_no_lo_rompe(self):
        codigo = (
            "sea funcion f()\n"
            "  sea longitud = 5\n"
            "  devolver longitud\n"
            "fin\n"
            "decir f()\n"
            'decir longitud("hola")'
        )
        self.assertEqual(ejecutar(codigo), "5\n4\n")

    def test_sugerencia_de_builtin(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir longiud([1])")
        self.assertIn("¿Quisiste decir «longitud»?", str(ctx.exception))

    # --- v0.3: diccionarios, rebanadas, romper/continuar -------------
    def test_diccionario_literal_y_decir(self):
        self.assertEqual(
            ejecutar('decir {"nombre": "Ana", "edad": 34}'),
            '{"nombre": "Ana", "edad": 34}\n',
        )

    def test_diccionario_lectura_escritura(self):
        codigo = (
            'sea d = {"a": 1}\n'
            'd["b"] = 2\n'
            'd["a"] = 9\n'
            'decir d["a"]\n'
            'decir d["b"]'
        )
        self.assertEqual(ejecutar(codigo), "9\n2\n")

    def test_diccionario_vacio(self):
        self.assertEqual(ejecutar("sea d = {}\ndecir longitud(d)"), "0\n")

    def test_diccionario_clave_inexistente(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir {"a": 1}["b"]')
        self.assertIn("La clave «b» no está en el diccionario", str(ctx.exception))

    def test_diccionario_clave_no_texto(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir {1: "uno"}')
        self.assertIn("deben ser textos", str(ctx.exception))

    def test_diccionario_indice_no_texto(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir {"a": 1}[0]')
        self.assertIn("claves de un diccionario son textos", str(ctx.exception))

    def test_longitud_diccionario(self):
        self.assertEqual(ejecutar('decir longitud({"a": 1, "b": 2})'), "2\n")

    def test_para_cada_diccionario(self):
        self.assertEqual(
            ejecutar('para cada k en {"x": 1, "y": 2} hacer decir k fin'),
            "x\ny\n",
        )

    def test_claves_valores_tiene(self):
        codigo = (
            'sea d = {"a": 1, "b": 2}\n'
            "decir claves(d)\n"
            "decir valores(d)\n"
            'decir tiene(d, "a")\n'
            'decir tiene(d, "z")'
        )
        self.assertEqual(ejecutar(codigo), '["a", "b"]\n[1, 2]\nverdadero\nfalso\n')

    def test_tiene_errores(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir tiene([1], "a")')
        self.assertIn("diccionario", str(ctx.exception))

    def test_igualdad_diccionarios_y_listas_estricta(self):
        self.assertEqual(ejecutar('decir {"a": 1} = {"a": 1}'), "verdadero\n")
        self.assertEqual(ejecutar('decir {"a": 1} = {"a": 2}'), "falso\n")
        self.assertEqual(ejecutar("decir [verdadero] = [1]"), "falso\n")

    def test_rebanada_texto(self):
        self.assertEqual(ejecutar('decir "hola mundo"[0:4]'), "hola\n")
        self.assertEqual(ejecutar('decir "hola mundo"[:4]'), "hola\n")
        self.assertEqual(ejecutar('decir "hola mundo"[5:]'), "mundo\n")
        self.assertEqual(ejecutar('decir "hola"[1:100]'), "ola\n")

    def test_rebanada_lista(self):
        self.assertEqual(ejecutar("decir [10, 20, 30, 40][1:3]"), "[20, 30]\n")

    def test_rebanada_copia_no_alias(self):
        codigo = (
            "sea a = [1, 2, 3]\n"
            "sea b = a[0:2]\n"
            "b[0] = 9\n"
            "decir a\n"
            "decir b"
        )
        self.assertEqual(ejecutar(codigo), "[1, 2, 3]\n[9, 2]\n")

    def test_rebanada_limite_negativo(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir "hola"[-1:]')
        self.assertIn("negativos", str(ctx.exception))

    def test_rebanada_limite_no_entero(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir "hola"[1.5:]')
        self.assertIn("números enteros", str(ctx.exception))

    def test_rebanada_no_rebanable(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir 5[0:1]")
        self.assertIn("No se puede rebanar", str(ctx.exception))

    def test_no_se_asigna_a_rebanada(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('sea t = "hola"\nt[0:2] = "x"')
        self.assertIn("rebanada", str(ctx.exception))

    def test_romper_en_mientras(self):
        codigo = (
            "sea n = 0\n"
            "mientras verdadero hacer\n"
            "  n = n + 1\n"
            "  si n = 3 entonces romper fin\n"
            "fin\n"
            "decir n"
        )
        self.assertEqual(ejecutar(codigo), "3\n")

    def test_romper_en_para_cada_y_repetir(self):
        self.assertEqual(
            ejecutar(
                "para cada n en [1, 2, 3, 4] hacer "
                "si n = 3 entonces romper fin decir n fin"
            ),
            "1\n2\n",
        )
        self.assertEqual(
            ejecutar('repetir 5 veces hacer decir "x" romper fin'),
            "x\n",
        )

    def test_continuar_en_para_cada(self):
        codigo = (
            "para cada n en [1, 2, 3, 4] hacer\n"
            "  si n = 2 entonces continuar fin\n"
            "  decir n\n"
            "fin"
        )
        self.assertEqual(ejecutar(codigo), "1\n3\n4\n")

    def test_continuar_en_mientras(self):
        codigo = (
            "sea i = 0\n"
            "mientras i < 4 hacer\n"
            "  i = i + 1\n"
            "  si i = 2 entonces continuar fin\n"
            "  decir i\n"
            "fin"
        )
        self.assertEqual(ejecutar(codigo), "1\n3\n4\n")

    def test_romper_solo_rompe_bucle_interno(self):
        codigo = (
            "para cada a en [1, 2] hacer\n"
            "  para cada b en [1, 2, 3] hacer\n"
            "    si b = 2 entonces romper fin\n"
            "    decir a * 10 + b\n"
            "  fin\n"
            "fin"
        )
        self.assertEqual(ejecutar(codigo), "11\n21\n")

    def test_romper_fuera_de_bucle(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("romper")
        self.assertIn("solo funciona dentro de un bucle", str(ctx.exception))

    def test_continuar_fuera_de_bucle(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("continuar")
        self.assertIn("solo funciona dentro de un bucle", str(ctx.exception))

    def test_romper_en_funcion_no_rompe_bucle_ajeno(self):
        codigo = (
            "sea funcion f() romper fin\n"
            "mientras verdadero hacer\n"
            "  f()\n"
            "fin"
        )
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar(codigo)
        self.assertIn("solo funciona dentro de un bucle", str(ctx.exception))

    def test_constante_diccionario_no_se_modifica(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('sea constante d = {"a": 1}\nd["a"] = 2')
        self.assertIn("constante", str(ctx.exception))

    # --- v0.3.1: cierres «fin si» y variable «es» ---------------------
    def test_fin_si_misma_linea(self):
        self.assertEqual(ejecutar('si 1 < 2 entonces decir "x" fin si'), "x\n")

    def test_fin_mientras(self):
        codigo = "sea i = 0\nmientras i < 2 hacer decir i i = i + 1 fin mientras"
        self.assertEqual(ejecutar(codigo), "0\n1\n")

    def test_fin_funcion(self):
        codigo = "sea funcion f() devolver 1 fin funcion\ndecir f()"
        self.assertEqual(ejecutar(codigo), "1\n")

    def test_fin_para_y_fin_repetir(self):
        self.assertEqual(
            ejecutar('para cada n en [1] hacer decir n fin para'), "1\n"
        )
        self.assertEqual(
            ejecutar('repetir 1 veces hacer decir "x" fin repetir'), "x\n"
        )

    def test_fin_no_confunde_nuevo_si_en_otro_renglon(self):
        codigo = (
            "si 1 < 2 entonces\n"
            "    decir \"a\"\n"
            "fin\n"
            "si 2 < 3 entonces\n"
            "    decir \"b\"\n"
            "fin"
        )
        self.assertEqual(ejecutar(codigo), "a\nb\n")

    def test_sino_con_fin_si(self):
        codigo = 'si falso entonces decir "a" sino decir "b" fin si'
        self.assertEqual(ejecutar(codigo), "b\n")

    def test_variable_llamada_es(self):
        self.assertEqual(ejecutar("sea es = 1\ndecir es + 1"), "2\n")

    def test_es_solo_con_operando_sigue_diendo_mensaje(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea x = 5\nsi x es 5 entonces decir \"ok\" fin")
        self.assertIn("comparación", str(ctx.exception))

    # --- v0.3.2: hallazgos de auditoría -------------------------------
    def test_comparaciones_mayor_menor_o_igual(self):
        self.assertEqual(ejecutar("decir 3 es mayor o igual que 2"), "verdadero\n")
        self.assertEqual(ejecutar("decir 2 es mayor o igual que 3"), "falso\n")
        self.assertEqual(ejecutar("decir 2 es menor o igual que 2"), "verdadero\n")
        self.assertEqual(ejecutar("decir 7 es menor o igual a 6"), "falso\n")
        self.assertEqual(ejecutar("decir 3 es mayor que 2 o falso"), "verdadero\n")

    def test_division_entera_sirve_como_indice_y_rebanada(self):
        self.assertEqual(ejecutar("sea a = [10, 20, 30]\ndecir a[4 / 2]"), "30\n")
        self.assertEqual(ejecutar('decir "hola"[4 / 2:]'), "la\n")
        self.assertEqual(ejecutar("decir [10, 20, 30][1:6 / 2]"), "[20, 30]\n")
        self.assertEqual(
            ejecutar('repetir 6 / 2 veces hacer decir "x" fin'), "x\nx\nx\n"
        )

    def test_division_no_entera_sigue_siendo_error(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("decir [1, 2, 3][3 / 2]")
        self.assertIn("número entero", str(ctx.exception))
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir "hola"[1.5:]')
        self.assertIn("números enteros", str(ctx.exception))
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("repetir 1.5 veces hacer decir 1 fin")
        self.assertIn("entero", str(ctx.exception))

    def test_sea_dentro_de_para_cada_persiste_como_en_otros_bloques(self):
        codigo = "para cada x en [1, 2, 3] hacer sea z = x fin\ndecir z"
        self.assertEqual(ejecutar(codigo), "3\n")

    def test_variable_de_para_cada_es_temporal(self):
        codigo = (
            "sea x = 10\n"
            "para cada x en [1, 2] hacer decir x fin\n"
            "decir x"
        )
        self.assertEqual(ejecutar(codigo), "1\n2\n10\n")

    def test_para_cada_sin_variable_previa_no_deja_residuo(self):
        codigo = "para cada elem en [1, 2] hacer decir elem fin\ndecir elem"
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar(codigo)
        self.assertIn("No conozco la variable «elem»", str(ctx.exception))

    def test_constante_se_puede_sombrear_en_parametro(self):
        codigo = (
            "sea constante PI = 1\n"
            "sea funcion f(PI) devolver PI * 10 fin\n"
            "decir f(2)\n"
            "decir PI"
        )
        self.assertEqual(ejecutar(codigo), "20\n1\n")

    def test_constante_se_puede_sombrear_con_sea_local(self):
        codigo = (
            "sea constante PI = 1\n"
            "sea funcion g() sea PI = 5 devolver PI fin\n"
            "decir g()\n"
            "decir PI"
        )
        self.assertEqual(ejecutar(codigo), "5\n1\n")

    def test_constante_se_puede_sombrear_en_para_cada(self):
        codigo = (
            "sea constante PI = 3\n"
            "para cada PI en [7, 8] hacer decir PI fin\n"
            "decir PI"
        )
        self.assertEqual(ejecutar(codigo), "7\n8\n3\n")

    def test_asignacion_sin_sea_si_choca_con_constante_externa(self):
        codigo = (
            "sea constante PI = 1\n"
            "sea funcion h() PI = 2 fin\n"
            "h()"
        )
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar(codigo)
        self.assertIn("constante", str(ctx.exception))

    def test_es_variable_con_menos_indice_y_llamada(self):
        self.assertEqual(ejecutar("sea es = 3\ndecir es - 1"), "2\n")
        self.assertEqual(ejecutar("sea es = [9]\ndecir es[0]"), "9\n")
        self.assertEqual(
            ejecutar("sea funcion es(n) devolver n * 2 fin\ndecir es(2)"), "4\n"
        )

    def test_devolver_sin_valor_seguido_de_otra_sentencia(self):
        codigo = (
            "sea funcion f()\n"
            "    devolver\n"
            "    decir \"no\"\n"
            "fin\n"
            "decir f()\n"
            "f()"
        )
        self.assertEqual(ejecutar(codigo), "nada\n")

    def test_salto_de_linea_escapado_cuenta_bien_las_lineas(self):
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar('decir "hola\\\nmundo"\ndecir csao')
        self.assertEqual(ctx.exception.linea, 3)

    # --- v0.3.3: frases en el léxico y constantes profundas ----------
    def test_todas_las_frases_de_comparacion_se_reconocen(self):
        for frase, op in FRASES_COMPARACION.items():
            with self.subTest(frase=frase):
                tokens = tokenizar(frase)
                self.assertEqual(len(tokens), 2)
                self.assertEqual(tokens[0].tipo, "COMPARACION")
                self.assertEqual(tokens[0].valor, op)
                self.assertEqual(tokens[1].tipo, "FIN_ARCHIVO")

    def test_frases_ignoran_mayusculas_tildes_y_espacios(self):
        self.assertEqual(ejecutar("decir 3 ES MAYOR O IGUAL A 2"), "verdadero\n")
        self.assertEqual(ejecutar("decir 3 es  mayor\t o  igual   que  3"), "verdadero\n")
        self.assertEqual(ejecutar("decir 2 es MenOr O IgUaL qUe 3"), "verdadero\n")
        self.assertEqual(ejecutar("decir 3 es mayor o igual que 2 o falso"), "verdadero\n")

    def test_frases_no_matean_prefijos_de_identificadores(self):
        self.assertEqual(
            [t.tipo for t in tokenizar("es mayoria")],
            ["NOMBRE", "NOMBRE", "FIN_ARCHIVO"],
        )
        self.assertEqual([t.tipo for t in tokenizar("es_mayor")], ["NOMBRE", "FIN_ARCHIVO"])
        self.assertEqual(
            [t.tipo for t in tokenizar("es mayor2")],
            ["NOMBRE", "NOMBRE", "FIN_ARCHIVO"],
        )

    def test_frase_de_comparacion_no_cruza_saltos_de_linea(self):
        # «es mayor o igual que» no se parte entre líneas: solo casa el
        # prefijo «es mayor», que sí es frase válida por sí sola.
        tokens = tokenizar("decir 2 es mayor o igual\nque 1")
        self.assertEqual([t.valor for t in tokens if t.tipo == "COMPARACION"], ["gt"])

    def test_es_como_variable_en_condicion_y_comparacion_incompleta(self):
        self.assertEqual(
            ejecutar('sea es = 3\nsi es = 3 entonces decir "si" fin'), "si\n"
        )
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea x = 5\nsi x es 5 entonces decir \"ok\" fin")
        self.assertIn("comparación", str(ctx.exception))

    def test_constante_profunda_no_se_muta_por_alias(self):
        codigo = (
            "sea constante a = [1, 2]\n"
            "sea b = a\n"
            "b[0] = 9\n"
            "decir a\n"
            "decir b"
        )
        self.assertEqual(ejecutar(codigo), "[1, 2]\n[9, 2]\n")

    def test_constante_congela_copia_de_origen_mutable(self):
        codigo = (
            "sea x = [1, 2]\n"
            "sea constante a = x\n"
            "x[0] = 9\n"
            "decir a\n"
            "decir x"
        )
        self.assertEqual(ejecutar(codigo), "[1, 2]\n[9, 2]\n")

    def test_constante_diccionario_anidado_protegido(self):
        codigo = (
            'sea constante d = {"k": [1]}\n'
            "sea b = d\n"
            'b["k"][0] = 9\n'
            "decir d\n"
            "decir b"
        )
        self.assertEqual(ejecutar(codigo), '{"k": [1]}\n{"k": [9]}\n')

    def test_constante_protegida_al_pasarla_a_funcion(self):
        codigo = (
            "sea constante a = [1, 2]\n"
            "sea funcion f(v) v[0] = 7 devolver v fin\n"
            "decir f(a)\n"
            "decir a"
        )
        self.assertEqual(ejecutar(codigo), "[7, 2]\n[1, 2]\n")

    def test_constante_protegida_en_para_cada_y_bloqueo_directo(self):
        codigo = (
            "sea constante a = [1, 2]\n"
            "para cada elem en a hacer elem = 0 fin\n"
            "decir a"
        )
        self.assertEqual(ejecutar(codigo), "[1, 2]\n")
        with self.assertRaises(ErrorDilo) as ctx:
            ejecutar("sea constante a = [1, 2]\na[0] = 9")
        self.assertIn("constante", str(ctx.exception))

    # --- v0.3.5: tipos estrictos y límite de pasos --------------------
    def test_suma_estricta(self):
        self.assertEqual(ejecutar("decir 2 + 3"), "5\n")
        self.assertEqual(ejecutar('decir "hola " + "mundo"'), "hola mundo\n")
        for codigo, mensaje in [
            ('decir "a" + 1', "texto y número"),
            ('decir 1 + "a"', "número y texto"),
            ('decir "a" + verdadero', "verdadero/falso"),
        ]:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErrorDilo) as ctx:
                    ejecutar(codigo)
                self.assertIn(mensaje, str(ctx.exception))

    def test_builtin_texto_convierte_cualquier_valor(self):
        self.assertEqual(ejecutar("decir texto(42)"), "42\n")
        self.assertEqual(ejecutar("decir texto(verdadero)"), "verdadero\n")
        self.assertEqual(ejecutar("decir texto([1, 'a'])"), '[1, "a"]\n')
        self.assertEqual(ejecutar('decir "d: " + texto({"k": 1})'), 'd: {"k": 1}\n')
        codigo = (
            "sea funcion f() devolver fin\n"
            'decir "val: " + texto(f())'
        )
        self.assertEqual(ejecutar(codigo), "val: nada\n")

    def test_condiciones_y_logica_exigen_booleanos(self):
        casos = [
            ("si 1 entonces decir 1 fin", "«si» necesita verdadero o falso, no número"),
            ('si "hola" entonces decir 1 fin', "«si» necesita verdadero o falso, no texto"),
            ('mientras [1] hacer romper fin', "«mientras» necesita verdadero o falso, no lista"),
            ("decir no 5", "«no» necesita verdadero o falso, no número"),
            ("decir 1 y verdadero", "«y» necesita verdadero o falso, no número"),
            ('decir falso o "hola"', "«o» necesita verdadero o falso, no texto"),
        ]
        for codigo, mensaje in casos:
            with self.subTest(codigo=codigo):
                with self.assertRaises(ErrorDilo) as ctx:
                    ejecutar(codigo)
                self.assertIn(mensaje, str(ctx.exception))

    def test_limite_de_pasos_corta_bucle_infinito(self):
        import dilo.interpreter as mod

        anterior = mod.LIMITE_PASOS
        mod.LIMITE_PASOS = 200
        try:
            with self.assertRaises(ErrorDilo) as ctx:
                ejecutar("sea x = 0\nmientras verdadero hacer x = x + 1 fin")
            self.assertIn("Demasiadas instrucciones", str(ctx.exception))
            # El contador se reinicia en cada ejecución (REPL).
            salida = io.StringIO()
            interprete = Interprete(salida=salida)
            interprete.ejecutar(parsear("decir 1"))
            interprete.ejecutar(parsear("decir 2"))
            self.assertEqual(salida.getvalue(), "1\n2\n")
        finally:
            mod.LIMITE_PASOS = anterior


if __name__ == "__main__":
    unittest.main()