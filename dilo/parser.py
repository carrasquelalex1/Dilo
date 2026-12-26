"""Analizador sintáctico de Dilo: tokens → AST.

Especificación formal (EBNF): ver GRAMMAR.md en la raíz del repositorio.

Gramática (simplificada):

    programa    := sentencia*
    sentencia   := ("sea" | "variable") ["constante"] ("funcion" ... | NOMBRE "=" expresion)
                 | NOMBRE "=" expresion                    (reasignación)
                 | expresion-indexable "=" expresion       (asignación a posición de lista)
                 | "si" o "entonces" bloque ["sino" bloque] "fin" ["si" en la misma línea]
                 | "mientras" o "hacer" bloque "fin" ["mientras" en la misma línea]
                 | "para" "cada" NOMBRE "en" o "hacer" bloque "fin" ["para" en la misma línea]
                 | "repetir" o "veces" "hacer" bloque "fin" ["repetir" en la misma línea]
                 | "funcion" NOMBRE "(" [NOMBRE {"," NOMBRE}] ")" bloque "fin" ["funcion" en la misma línea]
                 | "devolver" [o en la misma línea]
                 | "decir" o
                 | "romper"
                 | "continuar"
                 | o
    o           := y ("o" y)*
    y           := no ("y" no)*
    no          := "no" no | comparacion
    comparacion := suma ((COMPARACION | "==" | "!=" | ">" | ">=" | "<" | "<=") suma)*
    suma        := producto (("+" | "-") producto)*
    producto    := unario (("*" | "/") unario)*
    unario      := "-" unario | postfijo
    postfijo    := primario ("[" o "]" | "[" [o] ":" [o] "]")*
    primario    := NUMERO | TEXTO | "verdadero" | "falso"
                 | NOMBRE [ "(" [o {"," o}] ")" ]
                 | "(" o ")"
                 | "[" [o {"," o}] "]"
                 | "{" [o ":" o {"," o ":" o}] "}"
"""

from __future__ import annotations

from dataclasses import dataclass

from .errores import ErrorSintaxis
from .lexer import normalizar, tokenizar


@dataclass
class Numero:
    valor: float


@dataclass
class Texto:
    valor: str


@dataclass
class Booleano:
    valor: bool


@dataclass
class Variable:
    nombre: str
    linea: int


@dataclass
class Asignacion:
    nombre: str
    expresion: object
    linea: int
    constante: bool = False
    declarar: bool = False  # True con «sea»/«variable»; False en «x = …»


@dataclass
class Binaria:
    operador: str
    izquierda: object
    derecha: object
    linea: int


@dataclass
class ComparacionEncadenada:
    """`a < b < c`: operandos [a, b, c] y operadores [(op, linea), …]."""

    operandos: list
    operadores: list


@dataclass
class Unaria:
    operador: str
    expresion: object
    linea: int


@dataclass
class Llamada:
    nombre: str
    argumentos: list
    linea: int


@dataclass
class Decir:
    expresion: object
    linea: int


@dataclass
class Si:
    condicion: object
    entonces: list
    sino: list | None
    linea: int


@dataclass
class Mientras:
    condicion: object
    cuerpo: list
    linea: int


@dataclass
class Funcion:
    nombre: str
    parametros: list
    cuerpo: list
    linea: int


@dataclass
class Devolver:
    expresion: object | None
    linea: int


@dataclass
class Lista:
    elementos: list
    linea: int


@dataclass
class Diccionario:
    pares: list  # [(clave, valor), …]
    linea: int


@dataclass
class Rebanada:
    objeto: object
    inicio: object | None
    fin: object | None
    linea: int


@dataclass
class Indexacion:
    objeto: object
    indice: object
    linea: int


@dataclass
class AsignacionIndice:
    objeto: object
    indice: object
    valor: object
    linea: int


@dataclass
class ParaCada:
    nombre: str
    iterable: object
    cuerpo: list
    linea: int


@dataclass
class Repetir:
    veces: object
    cuerpo: list
    linea: int


@dataclass
class Romper:
    linea: int


@dataclass
class Continuar:
    linea: int


@dataclass
class Programa:
    sentencias: list


def _parece_operando(tok) -> bool:
    if tok is None:
        return False
    if tok.tipo in (
        "NOMBRE", "NUMERO", "TEXTO",
        "PALABRA:verdadero", "PALABRA:falso", "PALABRA:no",
    ):
        return True
    return tok.tipo == "OP" and tok.valor in ("(", "[", "-")


_OPS_COMPARACION = {
    "==": "==",
    "=": "==",
    "!=": "!=",
    ">": ">",
    ">=": ">=",
    "<": "<",
    "<=": "<=",
}

_COMPARACIONES = {"eq": "==", "ne": "!=", "gt": ">", "lt": "<", "ge": ">=", "le": "<="}


class Parser:
    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0

    # --- utilidades -------------------------------------------------
    def _actual(self):
        return self.tokens[self.pos]

    def _tipo(self) -> str:
        return self.tokens[self.pos].tipo

    def _valor(self) -> str:
        return self.tokens[self.pos].valor

    def _comer(self):
        tok = self._actual()
        self.pos += 1
        return tok

    def _esperar_op(self, valor: str):
        tok = self._actual()
        if tok.tipo != "OP" or tok.valor != valor:
            raise ErrorSintaxis(
                f"Esperaba «{valor}» pero encontré «{tok.valor or tok.tipo}»", tok.linea
            )
        self._comer()

    def _esperar_palabra(self, valor: str):
        tok = self._actual()
        objetivo = "PALABRA:" + normalizar(valor)
        if tok.tipo != objetivo:
            raise ErrorSintaxis(
                f"Esperaba «{valor}» pero encontré «{tok.valor or tok.tipo}»", tok.linea
            )
        self._comer()

    def _nombre_variable(self) -> str:
        tok = self._actual()
        if tok.tipo != "NOMBRE":
            raise ErrorSintaxis(
                f"Esperaba un nombre de variable pero encontré «{tok.valor or tok.tipo}»",
                tok.linea,
            )
        self._comer()
        return tok.valor

    # --- programa ---------------------------------------------------
    def analizar(self) -> Programa:
        sentencias = []
        while self._tipo() != "FIN_ARCHIVO":
            sentencias.append(self._sentencia())
        return Programa(sentencias)

    def _sentencia(self):
        tok = self._actual()
        tipo = tok.tipo
        if tipo in ("PALABRA:sea", "PALABRA:variable"):
            return self._declaracion(tok)
        if tipo == "PALABRA:si":
            return self._si()
        if tipo == "PALABRA:mientras":
            return self._mientras()
        if tipo == "PALABRA:funcion":
            return self._funcion()
        if tipo == "PALABRA:para":
            return self._para_cada()
        if tipo == "PALABRA:repetir":
            return self._repetir()
        if tipo == "PALABRA:romper":
            self._comer()
            return Romper(tok.linea)
        if tipo == "PALABRA:continuar":
            self._comer()
            return Continuar(tok.linea)
        if tipo == "PALABRA:devolver":
            self._comer()
            siguiente = self._actual()
            if (
                siguiente.tipo in ("PALABRA:fin", "PALABRA:sino", "FIN_ARCHIVO")
                or siguiente.linea > tok.linea
            ):
                return Devolver(None, tok.linea)
            return Devolver(self._expresion(), tok.linea)
        if tipo == "PALABRA:decir":
            self._comer()
            return Decir(self._expresion(), tok.linea)
        if tipo == "NOMBRE":
            return self._asignacion_o_expresion()
        if tipo in (
            "NUMERO",
            "TEXTO",
            "PALABRA:verdadero",
            "PALABRA:falso",
            "PALABRA:no",
        ) or (tipo == "OP" and tok.valor in ("(", "[", "{", "-")):
            return self._expresion()
        raise ErrorSintaxis(f"No entiendo «{tok.valor or tok.tipo}» aquí", tok.linea)

    def _declaracion(self, tok):
        """`sea`/`variable` [constante] NOMBRE = expr  ·  `sea funcion` …"""
        self._comer()  # sea / variable
        es_constante = False
        if self._tipo() == "PALABRA:constante":
            self._comer()
            es_constante = True
        if self._tipo() == "PALABRA:funcion":
            if es_constante:
                raise ErrorSintaxis("Una función no puede ser constante", tok.linea)
            return self._funcion(tok.linea)
        nombre = self._nombre_variable()
        self._esperar_op("=")
        return Asignacion(
            nombre, self._expresion(), tok.linea, constante=es_constante, declarar=True
        )

    def _asignacion_o_expresion(self):
        """`x = …`, `x[i] = …` o una expresión suelta."""
        tok = self._actual()
        guardar = self.pos
        expr = self._postfijo()
        if self._tipo() == "OP" and self._valor() == "=":
            self._comer()  # el "="
            valor = self._expresion()
            if isinstance(expr, Variable):
                return Asignacion(expr.nombre, valor, tok.linea)
            if isinstance(expr, Indexacion):
                return AsignacionIndice(expr.objeto, expr.indice, valor, tok.linea)
            if isinstance(expr, Rebanada):
                raise ErrorSintaxis("No se puede asignar a una rebanada", tok.linea)
            raise ErrorSintaxis("No se puede asignar a esto", tok.linea)
        self.pos = guardar  # no era asignación: era una expresión suelta
        return self._expresion()

    def _para_cada(self):
        tok = self._comer()  # para
        self._esperar_palabra("cada")
        nombre = self._nombre_variable()
        self._esperar_palabra("en")
        iterable = self._expresion()
        self._esperar_palabra("hacer")
        cuerpo = self._bloque(tok.linea)
        if not cuerpo:
            raise ErrorSintaxis(
                "Falta el cuerpo del «para cada» (no hay nada entre «hacer» y «fin»)",
                tok.linea,
            )
        self._cerrar_bloque("para", tok.linea)
        return ParaCada(nombre, iterable, cuerpo, tok.linea)

    def _repetir(self):
        tok = self._comer()  # repetir
        veces = self._expresion()
        self._esperar_palabra("veces")
        self._esperar_palabra("hacer")
        cuerpo = self._bloque(tok.linea)
        if not cuerpo:
            raise ErrorSintaxis(
                "Falta el cuerpo del «repetir» (no hay nada entre «hacer» y «fin»)",
                tok.linea,
            )
        self._cerrar_bloque("repetir", tok.linea)
        return Repetir(veces, cuerpo, tok.linea)

    def _si(self):
        tok = self._comer()  # si
        condicion = self._expresion()
        self._esperar_palabra("entonces")
        entonces = self._bloque(tok.linea)
        if not entonces:
            raise ErrorSintaxis(
                "Falta el cuerpo del «si» (no hay nada entre «entonces» y «fin»)",
                tok.linea,
            )
        sino = None
        if self._tipo() == "PALABRA:sino":
            self._comer()
            sino = self._bloque(tok.linea)
            if not sino:
                raise ErrorSintaxis(
                    "Falta el cuerpo del «sino» (no hay nada entre «sino» y «fin»)",
                    tok.linea,
                )
        self._cerrar_bloque("si", tok.linea)
        return Si(condicion, entonces, sino, tok.linea)

    def _mientras(self):
        tok = self._comer()  # mientras
        condicion = self._expresion()
        self._esperar_palabra("hacer")
        cuerpo = self._bloque(tok.linea)
        if not cuerpo:
            raise ErrorSintaxis(
                "Falta el cuerpo del «mientras» (no hay nada entre «hacer» y «fin»)",
                tok.linea,
            )
        self._cerrar_bloque("mientras", tok.linea)
        return Mientras(condicion, cuerpo, tok.linea)

    def _funcion(self, linea_inicio: int | None = None):
        tok = self._comer()  # funcion
        inicio = linea_inicio if linea_inicio is not None else tok.linea
        nombre = self._nombre_variable()
        self._esperar_op("(")
        parametros = []
        if self._tipo() != "OP" or self._valor() != ")":
            while True:
                parametros.append(self._nombre_variable())
                if self._tipo() == "OP" and self._valor() == ",":
                    self._comer()
                    continue
                break
        self._esperar_op(")")
        vistos = set()
        for parametro in parametros:
            if parametro in vistos:
                raise ErrorSintaxis(
                    f"El parámetro «{parametro}» está repetido en la función «{nombre}»",
                    inicio,
                )
            vistos.add(parametro)
        cuerpo = self._bloque(inicio)
        if not cuerpo:
            raise ErrorSintaxis(f"Falta el cuerpo de la función «{nombre}»", inicio)
        self._cerrar_bloque("funcion", inicio)
        return Funcion(nombre, parametros, cuerpo, inicio)

    def _bloque(self, linea_inicio: int) -> list:
        sentencias = []
        while self._tipo() not in ("PALABRA:sino", "PALABRA:fin", "FIN_ARCHIVO"):
            sentencias.append(self._sentencia())
        if self._tipo() == "FIN_ARCHIVO":
            raise ErrorSintaxis("Falta «fin» para cerrar el bloque", linea_inicio)
        return sentencias

    def _cerrar_bloque(self, palabra: str, linea_inicio: int):
        if self._tipo() != "PALABRA:fin":
            raise ErrorSintaxis("Falta «fin» para cerrar el bloque", linea_inicio)
        tok_fin = self._comer()
        # «fin si», «fin mientras», «fin funcion»… (opcional). Solo si la palabra
        # está en la MISMA línea del «fin»: si estuviera en otro renglón sería
        # el inicio de una nueva sentencia (ej. otro «si»).
        siguiente = self._actual()
        if siguiente.linea == tok_fin.linea and (
            siguiente.tipo == "PALABRA:" + palabra
            or (siguiente.tipo == "NOMBRE" and normalizar(siguiente.valor) == palabra)
        ):
            self._comer()

    # --- expresiones ------------------------------------------------
    def _expresion(self):
        return self._o()

    def _o(self):
        izq = self._y()
        while self._tipo() == "PALABRA:o":
            tok = self._comer()
            izq = Binaria("o", izq, self._y(), tok.linea)
        return izq

    def _y(self):
        izq = self._no()
        while self._tipo() == "PALABRA:y":
            tok = self._comer()
            izq = Binaria("y", izq, self._no(), tok.linea)
        return izq

    def _no(self):
        if self._tipo() == "PALABRA:no":
            tok = self._comer()
            return Unaria("no", self._no(), tok.linea)
        return self._comparacion()

    def _comparacion(self):
        izq = self._suma()
        # «x es 5»: «es» no formó frase de comparación. Solo avisamos si va
        # seguido de un operando, para no romper «es - 1» si «es» es variable.
        if (
            self._tipo() == "NOMBRE"
            and normalizar(self._valor()) == "es"
            and _parece_operando(
                self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None
            )
        ):
            raise ErrorSintaxis(
                "No entiendo «es» solo. Usa una comparación como "
                "«es mayor que», «es igual a» o «es diferente de».",
                self._actual().linea,
            )
        operandos = [izq]
        operadores = []
        while True:
            tok = self._actual()
            op = None
            if tok.tipo == "COMPARACION":
                op = _COMPARACIONES[tok.valor]
            elif tok.tipo == "OP" and tok.valor in _OPS_COMPARACION:
                op = _OPS_COMPARACION[tok.valor]
            if op is None:
                break
            self._comer()
            operadores.append((op, tok.linea))
            operandos.append(self._suma())
        if not operadores:
            return izq
        if len(operadores) == 1:
            op, linea = operadores[0]
            return Binaria(op, operandos[0], operandos[1], linea)
        return ComparacionEncadenada(operandos, operadores)

    def _suma(self):
        izq = self._producto()
        while self._tipo() == "OP" and self._valor() in ("+", "-"):
            tok = self._comer()
            izq = Binaria(tok.valor, izq, self._producto(), tok.linea)
        return izq

    def _producto(self):
        izq = self._unario()
        while self._tipo() == "OP" and self._valor() in ("*", "/"):
            tok = self._comer()
            izq = Binaria(tok.valor, izq, self._unario(), tok.linea)
        return izq

    def _unario(self):
        if self._tipo() == "OP" and self._valor() == "-":
            tok = self._comer()
            return Unaria("-", self._unario(), tok.linea)
        return self._postfijo()

    def _postfijo(self):
        expr = self._primario()
        while self._tipo() == "OP" and self._valor() == "[":
            tok = self._comer()  # [
            inicio = None
            fin = None
            es_rebanada = False
            if self._tipo() == "OP" and self._valor() == ":":
                es_rebanada = True
                self._comer()
                if not (self._tipo() == "OP" and self._valor() == "]"):
                    fin = self._expresion()
            else:
                primero = self._expresion()
                if self._tipo() == "OP" and self._valor() == ":":
                    es_rebanada = True
                    self._comer()
                    inicio = primero
                    if not (self._tipo() == "OP" and self._valor() == "]"):
                        fin = self._expresion()
                else:
                    inicio = primero
            self._esperar_op("]")
            if es_rebanada:
                expr = Rebanada(expr, inicio, fin, tok.linea)
            else:
                expr = Indexacion(expr, inicio, tok.linea)
        return expr

    def _primario(self):
        tok = self._actual()
        if tok.tipo == "NUMERO":
            self._comer()
            valor = float(tok.valor) if "." in tok.valor else int(tok.valor)
            return Numero(valor)
        if tok.tipo == "TEXTO":
            self._comer()
            return Texto(tok.valor)
        if tok.tipo == "PALABRA:verdadero":
            self._comer()
            return Booleano(True)
        if tok.tipo == "PALABRA:falso":
            self._comer()
            return Booleano(False)
        if tok.tipo == "NOMBRE":
            self._comer()
            if self._tipo() == "OP" and self._valor() == "(":
                self._comer()
                argumentos = []
                if self._tipo() != "OP" or self._valor() != ")":
                    while True:
                        argumentos.append(self._expresion())
                        if self._tipo() == "OP" and self._valor() == ",":
                            self._comer()
                            continue
                        break
                self._esperar_op(")")
                return Llamada(tok.valor, argumentos, tok.linea)
            return Variable(tok.valor, tok.linea)
        if tok.tipo == "OP" and tok.valor == "(":
            self._comer()
            expresion = self._expresion()
            self._esperar_op(")")
            return expresion
        if tok.tipo == "OP" and tok.valor == "[":
            self._comer()
            elementos = []
            if self._tipo() != "OP" or self._valor() != "]":
                while True:
                    elementos.append(self._expresion())
                    if self._tipo() == "OP" and self._valor() == ",":
                        self._comer()
                        continue
                    break
            self._esperar_op("]")
            return Lista(elementos, tok.linea)
        if tok.tipo == "OP" and tok.valor == "{":
            self._comer()
            pares = []
            if self._tipo() != "OP" or self._valor() != "}":
                while True:
                    clave = self._expresion()
                    self._esperar_op(":")
                    valor = self._expresion()
                    pares.append((clave, valor))
                    if self._tipo() == "OP" and self._valor() == ",":
                        self._comer()
                        continue
                    break
            self._esperar_op("}")
            return Diccionario(pares, tok.linea)
        if tok.tipo == "FIN_ARCHIVO":
            raise ErrorSintaxis("Aquí falta algo: la expresión está incompleta", tok.linea)
        raise ErrorSintaxis(
            f"No entiendo «{tok.valor or tok.tipo}» en una expresión", tok.linea
        )


def parsear(fuente: str) -> Programa:
    return Parser(tokenizar(fuente)).analizar()