"""Intérprete de Dilo: evalúa el AST producido por el parser."""

from __future__ import annotations

import sys
from dataclasses import dataclass

from .errores import (
    ErrorDivision,
    ErrorEjecucion,
    ErrorTipo,
    Retorno,
    VariableNoDefinida,
)
from .parser import (
    Asignacion,
    Binaria,
    Booleano,
    Decir,
    Devolver,
    Funcion,
    Llamada,
    Mientras,
    Numero,
    Programa,
    Si,
    Texto,
    Unaria,
    Variable,
)


@dataclass
class FuncionDef:
    nombre: str
    parametros: list
    cuerpo: list
    entorno: object


class Entorno:
    def __init__(self, padre: "Entorno | None" = None):
        self.valores: dict = {}
        self.constantes: set = set()
        self.padre = padre

    def obtener(self, nombre: str):
        if nombre in self.valores:
            return self.valores[nombre]
        if self.padre is not None:
            return self.padre.obtener(nombre)
        raise VariableNoDefinida(nombre)

    def asignar(self, nombre: str, valor) -> None:
        self.valores[nombre] = valor

    def marcar_constante(self, nombre: str) -> None:
        self.constantes.add(nombre)

    def es_constante(self, nombre: str) -> bool:
        if nombre in self.constantes:
            return True
        if self.padre is not None:
            return self.padre.es_constante(nombre)
        return False


def tipo_de(valor) -> str:
    if valor is None:
        return "nada"
    if isinstance(valor, bool):
        return "verdadero/falso"
    if isinstance(valor, (int, float)):
        return "número"
    if isinstance(valor, str):
        return "texto"
    if isinstance(valor, FuncionDef):
        return f"función «{valor.nombre}»"
    return type(valor).__name__


def _a_texto(valor) -> str:
    if valor is None:
        return "nada"
    if valor is True:
        return "verdadero"
    if valor is False:
        return "falso"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor)


def _verdadero(valor) -> bool:
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, (int, float)):
        return valor != 0
    if isinstance(valor, str):
        return len(valor) > 0
    return False


def _igual(izq, der) -> bool:
    if isinstance(izq, bool) != isinstance(der, bool):
        return False
    if isinstance(izq, str) != isinstance(der, str):
        return False
    if isinstance(izq, (int, float)) != isinstance(der, (int, float)):
        return False
    return izq == der


class Interprete:
    def __init__(self, salida=None):
        self.global_ = Entorno()
        self.salida = salida or sys.stdout
        self._registrar_nativos()

    # --- nativos ----------------------------------------------------
    def _registrar_nativos(self):
        def longitud(argumentos, linea):
            if len(argumentos) != 1:
                raise ErrorTipo("«longitud» necesita exactamente un texto", linea)
            if not isinstance(argumentos[0], str):
                raise ErrorTipo("«longitud» solo funciona con textos", linea)
            return len(argumentos[0])

        self.global_.asignar("longitud", longitud)

    # --- ejecutar ----------------------------------------------------
    def ejecutar(self, programa: Programa) -> None:
        try:
            for sentencia in programa.sentencias:
                self._ejecutar(sentencia, self.global_)
        except Retorno:
            raise ErrorEjecucion("«devolver» solo funciona dentro de una función") from None

    def _ejecutar(self, nodo, entorno: Entorno) -> None:
        if isinstance(nodo, Asignacion):
            if entorno.es_constante(nodo.nombre):
                if not nodo.constante:
                    raise ErrorEjecucion(
                        f"«{nodo.nombre}» es constante y no puede cambiar", nodo.linea
                    )
                raise ErrorEjecucion(
                    f"«{nodo.nombre}» ya fue declarada como constante", nodo.linea
                )
            valor = self._evaluar(nodo.expresion, entorno)
            entorno.asignar(nodo.nombre, valor)
            if nodo.constante:
                entorno.marcar_constante(nodo.nombre)
            return
        if isinstance(nodo, Decir):
            print(_a_texto(self._evaluar(nodo.expresion, entorno)), file=self.salida)
            return
        if isinstance(nodo, Si):
            Rama = nodo.entonces if _verdadero(self._evaluar(nodo.condicion, entorno)) else nodo.sino
            if Rama:
                for sentencia in Rama:
                    self._ejecutar(sentencia, entorno)
            return
        if isinstance(nodo, Mientras):
            while _verdadero(self._evaluar(nodo.condicion, entorno)):
                for sentencia in nodo.cuerpo:
                    self._ejecutar(sentencia, entorno)
            return
        if isinstance(nodo, Funcion):
            entorno.asignar(
                nodo.nombre,
                FuncionDef(nodo.nombre, nodo.parametros, nodo.cuerpo, entorno),
            )
            return
        if isinstance(nodo, Devolver):
            valor = self._evaluar(nodo.expresion, entorno) if nodo.expresion is not None else None
            raise Retorno(valor)
        raise ErrorEjecucion(f"No sé ejecutar «{type(nodo).__name__}»")

    # --- llamadas ----------------------------------------------------
    def _llamar(self, nombre: str, argumentos: list, linea: int):
        try:
            objetivo = self.global_.obtener(nombre)
        except VariableNoDefinida:
            raise ErrorEjecucion(f"No conozco la función «{nombre}»", linea) from None
        if isinstance(objetivo, FuncionDef):
            return self._ejecutar_funcion(objetivo, argumentos, linea)
        if callable(objetivo):
            return objetivo(argumentos, linea)
        raise ErrorTipo(f"«{nombre}» no es una función", linea)

    def _ejecutar_funcion(self, funcion: FuncionDef, argumentos: list, linea: int):
        if len(argumentos) != len(funcion.parametros):
            raise ErrorEjecucion(
                f"«{funcion.nombre}» necesita {len(funcion.parametros)} argumento(s) "
                f"pero recibió {len(argumentos)}",
                linea,
            )
        entorno = Entorno(padre=funcion.entorno)
        for parametro, valor in zip(funcion.parametros, argumentos):
            entorno.asignar(parametro, valor)
        try:
            for sentencia in funcion.cuerpo:
                self._ejecutar(sentencia, entorno)
        except Retorno as retorno:
            return retorno.valor
        return None

    # --- evaluar ----------------------------------------------------
    def _evaluar(self, nodo, entorno: Entorno):
        if isinstance(nodo, Numero):
            return nodo.valor
        if isinstance(nodo, Texto):
            return nodo.valor
        if isinstance(nodo, Booleano):
            return nodo.valor
        if isinstance(nodo, Variable):
            try:
                return entorno.obtener(nodo.nombre)
            except VariableNoDefinida:
                raise VariableNoDefinida(nodo.nombre, nodo.linea) from None
        if isinstance(nodo, Llamada):
            argumentos = [self._evaluar(a, entorno) for a in nodo.argumentos]
            return self._llamar(nodo.nombre, argumentos, nodo.linea)
        if isinstance(nodo, Unaria):
            valor = self._evaluar(nodo.expresion, entorno)
            if nodo.operador == "-":
                if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                    raise ErrorTipo("«-» necesita un número", nodo.linea)
                return -valor
            if nodo.operador == "no":
                return not _verdadero(valor)
            raise ErrorEjecucion(f"Operador «{nodo.operador}» no soportado", nodo.linea)
        if isinstance(nodo, Binaria):
            return self._binaria(nodo, entorno)
        raise ErrorEjecucion(f"No sé evaluar «{type(nodo).__name__}»")

    def _binaria(self, nodo: Binaria, entorno: Entorno):
        op = nodo.operador
        izq = self._evaluar(nodo.izquierda, entorno)
        der = self._evaluar(nodo.derecha, entorno)
        linea = nodo.linea

        if op == "y":
            return _verdadero(izq) and _verdadero(der)
        if op == "o":
            return _verdadero(izq) or _verdadero(der)

        if op == "==":
            return _igual(izq, der)
        if op == "!=":
            return not _igual(izq, der)
        if op in (">", "<", ">=", "<="):
            return self._comparar(op, izq, der, linea)

        if op == "+":
            if isinstance(izq, str) or isinstance(der, str):
                if isinstance(izq, bool) or isinstance(der, bool):
                    raise ErrorTipo("No puedo sumar textos con verdadero/falso", linea)
                return _a_texto(izq) + _a_texto(der)
            self._exigir_numeros(izq, der, op, linea)
            return izq + der
        if op in ("-", "*", "/"):
            self._exigir_numeros(izq, der, op, linea)
            if op == "/":
                if der == 0:
                    raise ErrorDivision(linea)
                return izq / der
            if op == "-":
                return izq - der
            return izq * der
        raise ErrorEjecucion(f"Operador «{op}» no soportado", linea)

    def _comparar(self, op: str, izq, der, linea: int) -> bool:
        if isinstance(izq, bool) or isinstance(der, bool):
            raise ErrorTipo(f"No puedo comparar verdadero/falso con «{op}»", linea)
        if isinstance(izq, str) and isinstance(der, str):
            raise ErrorTipo(
                f"No puedo comparar textos con «{op}» (usa «es igual a» o «es diferente de»)",
                linea,
            )
        if not (isinstance(izq, (int, float)) and isinstance(der, (int, float))):
            raise ErrorTipo(
                f"No puedo comparar {tipo_de(izq)} con {tipo_de(der)} con «{op}»", linea
            )
        if op == ">":
            return izq > der
        if op == "<":
            return izq < der
        if op == ">=":
            return izq >= der
        return izq <= der

    def _exigir_numeros(self, izq, der, op: str, linea: int) -> None:
        if isinstance(izq, bool) or isinstance(der, bool):
            raise ErrorTipo(f"No puedo usar «{op}» con verdadero/falso", linea)
        if not (isinstance(izq, (int, float)) and isinstance(der, (int, float))):
            raise ErrorTipo(
                f"No puedo usar «{op}» con {tipo_de(izq)} y {tipo_de(der)}", linea
            )