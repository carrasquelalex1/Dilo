"""Léxico de Dilo: convierte texto fuente en una lista de tokens.

Dilo no distingue mayúsculas ni tildes en las palabras clave:
«ES MAYOR QUE», «es mayor que» y «es más que» valen lo mismo.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .errores import ErrorSintaxis


def normalizar(texto: str) -> str:
    """Quita tildes y pasa a minúsculas (para comparar palabras clave)."""
    descompuesto = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")
    return sin_tildes.lower()


@dataclass(frozen=True)
class Token:
    tipo: str  # NUMERO, TEXTO, NOMBRE, OP, COMPARACION, PALABRA:*, FIN_ARCHIVO
    valor: str
    linea: int


PALABRAS_RESERVADAS = {
    "sea": "PALABRA:sea",
    "variable": "PALABRA:variable",
    "constante": "PALABRA:constante",
    "si": "PALABRA:si",
    "sino": "PALABRA:sino",
    "entonces": "PALABRA:entonces",
    "fin": "PALABRA:fin",
    "mientras": "PALABRA:mientras",
    "hacer": "PALABRA:hacer",
    "para": "PALABRA:para",
    "cada": "PALABRA:cada",
    "en": "PALABRA:en",
    "repetir": "PALABRA:repetir",
    "veces": "PALABRA:veces",
    "decir": "PALABRA:decir",
    "mostrar": "PALABRA:decir",
    "imprimir": "PALABRA:decir",
    "funcion": "PALABRA:funcion",
    "devolver": "PALABRA:devolver",
    "regresar": "PALABRA:devolver",
    "y": "PALABRA:y",
    "o": "PALABRA:o",
    "no": "PALABRA:no",
    "verdadero": "PALABRA:verdadero",
    "falso": "PALABRA:falso",
    "romper": "PALABRA:romper",
    "continuar": "PALABRA:continuar",
}

# Frases de comparación en español (sin tildes, en minúsculas).
FRASES_COMPARACION = {
    "es igual a": "eq",
    "es igual que": "eq",
    "es lo mismo que": "eq",
    "es igual": "eq",
    "es diferente de": "ne",
    "es distinto de": "ne",
    "es diferente que": "ne",
    "es distinto que": "ne",
    "es mayor o igual que": "ge",
    "es mayor o igual a": "ge",
    "es menor o igual que": "le",
    "es menor o igual a": "le",
    "es mayor que": "gt",
    "es mas que": "gt",
    "es mayor a": "gt",
    "es menor que": "lt",
    "es menos que": "lt",
    "es menor a": "lt",
    "es mayor": "gt",
    "es mas": "gt",
    "es menor": "lt",
    "es menos": "lt",
}

_OPERADORES = (
    "==", "!=", ">=", "<=",
    "=", ">", "<", "+", "-", "*", "/",
    "(", ")", "[", "]", "{", "}", ":", ",",
)

_NUMERO = re.compile(r"\d+(?:\.\d+)?")


def tokenizar(fuente: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    linea = 1
    n = len(fuente)
    while i < n:
        c = fuente[i]
        if c == "\n":
            linea += 1
            i += 1
            continue
        if c.isspace():
            i += 1
            continue
        if c == "#" or fuente.startswith("//", i):
            while i < n and fuente[i] != "\n":
                i += 1
            continue
        if c in "\"'":
            linea_inicio = linea
            valor, i, linea = _leer_cadena(fuente, i, linea)
            tokens.append(Token("TEXTO", valor, linea_inicio))
            continue
        if c.isdigit():
            m = _NUMERO.match(fuente, i)
            tokens.append(Token("NUMERO", m.group(), linea))
            i = m.end()
            continue
        if c.isalpha() or c == "_":
            inicio = i
            while i < n and (fuente[i].isalnum() or fuente[i] == "_"):
                i += 1
            palabra = fuente[inicio:i]
            norm = normalizar(palabra)
            if norm in PALABRAS_RESERVADAS:
                tokens.append(Token(PALABRAS_RESERVADAS[norm], palabra, linea))
            else:
                tokens.append(Token("NOMBRE", palabra, linea))
            continue
        for op in _OPERADORES:
            if fuente.startswith(op, i):
                tokens.append(Token("OP", op, linea))
                i += len(op)
                break
        else:
            raise ErrorSintaxis(f"No entiendo el carácter «{c}»", linea)
    tokens.append(Token("FIN_ARCHIVO", "", linea))
    return _unir_comparaciones(tokens)


def _leer_cadena(fuente: str, i: int, linea: int) -> tuple[str, int, int]:
    quote = fuente[i]
    linea_inicio = linea
    i += 1
    parte: list[str] = []
    mapa = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}
    while i < len(fuente):
        c = fuente[i]
        if c == "\\":
            if i + 1 >= len(fuente):
                break
            sig = fuente[i + 1]
            if sig == "\n":
                linea += 1
            parte.append(mapa.get(sig, sig))
            i += 2
            continue
        if c == quote:
            return "".join(parte), i + 1, linea
        if c == "\n":
            linea += 1
        parte.append(c)
        i += 1
    raise ErrorSintaxis("Falta la comilla de cierre del texto", linea_inicio)


_LARGO_MAX_FRASE = max(len(frase.split()) for frase in FRASES_COMPARACION)
_TIPOS_FRASE = ("NOMBRE", "PALABRA:o")


def _termina_operando(tok: Token) -> bool:
    """¿Este token puede ser el final de un operando (para detectar «x es …»)?."""
    if tok.tipo in ("NOMBRE", "NUMERO", "TEXTO", "PALABRA:verdadero", "PALABRA:falso"):
        return True
    return tok.tipo == "OP" and tok.valor in (")", "]")


def _unir_comparaciones(tokens: list[Token]) -> list[Token]:
    """Convierte «es mayor que», «es igual a», etc. en un token COMPARACION."""
    resultado: list[Token] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.tipo == "NOMBRE" and normalizar(tok.valor) == "es":
            frase_encontrada = None
            largo_usado = 0
            for largo in range(_LARGO_MAX_FRASE, 0, -1):
                if i + largo > len(tokens):
                    continue
                grupo = tokens[i : i + largo]
                # «es mayor O igual que»: la «o» es palabra reservada, pero
                # forma parte de la frase de comparación.
                if any(t.tipo not in _TIPOS_FRASE for t in grupo):
                    continue
                frase = " ".join(normalizar(t.valor) for t in grupo)
                if frase in FRASES_COMPARACION:
                    frase_encontrada = FRASES_COMPARACION[frase]
                    largo_usado = largo
                    break
            if frase_encontrada is None:
                previo = tokens[i - 1] if i > 0 else None
                siguiente = tokens[i + 1] if i + 1 < len(tokens) else None
                parece_operando = siguiente is not None and (
                    siguiente.tipo in ("NOMBRE", "NUMERO", "TEXTO")
                    or siguiente.tipo
                    in ("PALABRA:verdadero", "PALABRA:falso", "PALABRA:no")
                    or (siguiente.tipo == "OP" and siguiente.valor in ("(", "[", "-"))
                )
                # Solo es una comparación incompleta si «es» va entre operandos
                # («x es 5»). Si no, es el nombre de una variable («decir es - 1»).
                if not (previo is not None and _termina_operando(previo) and parece_operando):
                    resultado.append(tok)
                    i += 1
                    continue
                raise ErrorSintaxis(
                    "No entiendo «es» solo. Usa una comparación como "
                    "«es mayor que», «es igual a» o «es diferente de».",
                    tok.linea,
                )
            resultado.append(Token("COMPARACION", frase_encontrada, tok.linea))
            i += largo_usado
            continue
        resultado.append(tok)
        i += 1
    return resultado