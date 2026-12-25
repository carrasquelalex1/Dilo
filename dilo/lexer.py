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
_PALABRA = re.compile(r"[^\W\d_]+", re.UNICODE)

# Las frases de comparación se reconocen en el texto fuente, antes de tokenizar
# palabra por palabra, para que «o» dentro de «es mayor o igual que» no se
# confunda con el operador lógico. Ordenadas de más larga a más corta.
_FRASES_POR_INICIO: dict[str, list[tuple[tuple[str, ...], str]]] = {}
for _frase, _op in FRASES_COMPARACION.items():
    _palabras = tuple(_frase.split())
    _FRASES_POR_INICIO.setdefault(_palabras[0], []).append((_palabras, _op))
for _candidatas in _FRASES_POR_INICIO.values():
    _candidatas.sort(key=lambda item: len(item[0]), reverse=True)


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
            if c.isalpha():
                frase = _leer_frase_comparacion(fuente, i)
                if frase is not None:
                    op, i = frase
                    tokens.append(Token("COMPARACION", op, linea))
                    continue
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
    return tokens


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


def _palabra_en(fuente: str, pos: int) -> tuple[str, int] | None:
    """Lee una palabra completa (sin tildes ni mayúsculas) y su fin, o None."""
    m = _PALABRA.match(fuente, pos)
    if m is None:
        return None
    fin = m.end()
    if fin < len(fuente) and (fuente[fin].isalnum() or fuente[fin] == "_"):
        return None  # era prefijo de un identificador más largo
    return m.group(), fin


def _leer_frase_comparacion(fuente: str, i: int) -> tuple[str, int] | None:
    """Reconoce «es mayor o igual que», «es igual a», etc. directamente en el texto.

    Consume palabras completas en la misma línea (sin cruzar saltos de línea),
    ignorando mayúsculas y tildes. Devuelve (operador, posición_final) o None.
    """
    primera = _palabra_en(fuente, i)
    if primera is None:
        return None
    candidatas = _FRASES_POR_INICIO.get(normalizar(primera[0]))
    if not candidatas:
        return None
    n = len(fuente)
    for palabras, op in candidatas:
        pos = i
        for esperada in palabras:
            while pos < n and fuente[pos] in " \t\r":
                pos += 1
            palabra = _palabra_en(fuente, pos)
            if palabra is None or normalizar(palabra[0]) != esperada:
                break
            pos = palabra[1]
        else:
            # «es igual» no debe casar dentro de «es igual aito».
            if pos < n and (fuente[pos].isalnum() or fuente[pos] == "_"):
                continue
            return op, pos
    return None