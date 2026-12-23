"""Errores de Dilo — mensajes en español con número de línea."""

from __future__ import annotations


class ErrorDilo(Exception):
    """Error base de Dilo. Siempre lleva mensaje en español."""

    def __init__(self, mensaje: str, linea: int | None = None):
        self.mensaje = mensaje
        self.linea = linea
        super().__init__(str(self))

    def __str__(self) -> str:
        if self.linea is not None:
            return f"{self.mensaje} (línea {self.linea})"
        return self.mensaje


class ErrorSintaxis(ErrorDilo):
    """El código no sigue la gramática de Dilo."""


class ErrorEjecucion(ErrorDilo):
    """El código es válido pero falló al ejecutarse."""


class VariableNoDefinida(ErrorEjecucion):
    def __init__(self, nombre: str, linea: int | None = None):
        super().__init__(f"No conozco la variable «{nombre}»", linea)


class ErrorDivision(ErrorEjecucion):
    def __init__(self, linea: int | None = None):
        super().__init__("No se puede dividir entre cero", linea)


class ErrorTipo(ErrorEjecucion):
    def __init__(self, mensaje: str, linea: int | None = None):
        super().__init__(mensaje, linea)


class Retorno(Exception):
    """Señal interna de `devolver`/`regresar`."""

    def __init__(self, valor):
        self.valor = valor
        super().__init__()


class RomperBucle(Exception):
    """Señal interna de `romper`."""

    def __init__(self, linea: int | None = None):
        self.linea = linea
        super().__init__()


class ContinuarBucle(Exception):
    """Señal interna de `continuar`."""

    def __init__(self, linea: int | None = None):
        self.linea = linea
        super().__init__()