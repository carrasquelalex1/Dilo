"""Intérprete de Dilo: evalúa el AST producido por el parser."""

from __future__ import annotations

import sys
from dataclasses import dataclass

from .errores import (
    ContinuarBucle,
    ErrorDivision,
    ErrorEjecucion,
    ErrorTipo,
    Retorno,
    RomperBucle,
    VariableNoDefinida,
)
from .parser import (
    Asignacion,
    AsignacionIndice,
    Binaria,
    Booleano,
    ComparacionEncadenada,
    Continuar,
    Decir,
    Devolver,
    Diccionario,
    Funcion,
    Indexacion,
    Lista,
    Llamada,
    Mientras,
    Numero,
    ParaCada,
    Programa,
    Rebanada,
    Repetir,
    Romper,
    Si,
    Texto,
    Unaria,
    Variable,
)

# Nodos que son expresiones y pueden aparecer como sentencia suelta.
_NODOS_EXPRESION = (
    Numero,
    Texto,
    Booleano,
    Lista,
    Diccionario,
    Rebanada,
    Variable,
    Llamada,
    Binaria,
    ComparacionEncadenada,
    Unaria,
    Indexacion,
)


@dataclass
class FuncionDef:
    nombre: str
    parametros: list
    cuerpo: list
    entorno: object


class Entorno:
    def __init__(self, padre: Entorno | None = None):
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

    def buscar(self, nombre: str) -> Entorno | None:
        """Entorno más cercano (empezando por este) donde vive `nombre`."""
        if nombre in self.valores:
            return self
        if self.padre is not None:
            return self.padre.buscar(nombre)
        return None

    def marcar_constante(self, nombre: str) -> None:
        self.constantes.add(nombre)

    def es_constante(self, nombre: str) -> bool:
        if nombre in self.constantes:
            return True
        # Una variable local con el mismo nombre oculta a la constante de afuera.
        if nombre in self.valores:
            return False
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
    if isinstance(valor, list):
        return "lista"
    if isinstance(valor, dict):
        return "diccionario"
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
    if isinstance(valor, list):
        return "[" + ", ".join(_a_texto_elemento(e) for e in valor) + "]"
    if isinstance(valor, dict):
        return "{" + ", ".join(
            f"{_a_texto_elemento(k)}: {_a_texto_elemento(v)}" for k, v in valor.items()
        ) + "}"
    return str(valor)


def _a_texto_elemento(valor) -> str:
    """Como `_a_texto`, pero los textos dentro de una lista van entre comillas."""
    if isinstance(valor, str):
        escapado = (
            valor.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\t", "\\t")
        )
        return f'"{escapado}"'
    return _a_texto(valor)


def _exigir_booleano(valor, linea: int, contexto: str) -> bool:
    """Los contextos lógicos exigen verdadero/falso, sin verdades Python."""
    if not isinstance(valor, bool):
        raise ErrorTipo(
            f"{contexto} necesita verdadero o falso, no {tipo_de(valor)}", linea
        )
    return valor


def _igual(izq, der) -> bool:
    if isinstance(izq, bool) != isinstance(der, bool):
        return False
    if isinstance(izq, str) != isinstance(der, str):
        return False
    if isinstance(izq, (int, float)) != isinstance(der, (int, float)):
        return False
    if isinstance(izq, list) and isinstance(der, list):
        return len(izq) == len(der) and all(_igual(a, b) for a, b in zip(izq, der))
    if isinstance(izq, dict) and isinstance(der, dict):
        return izq.keys() == der.keys() and all(_igual(izq[k], der[k]) for k in izq)
    return izq == der


def _copia_profunda(valor):
    """Copia listas y diccionarios anidados; los escalares son inmutables."""
    if isinstance(valor, list):
        return [_copia_profunda(elemento) for elemento in valor]
    if isinstance(valor, dict):
        return {clave: _copia_profunda(v) for clave, v in valor.items()}
    return valor


def _como_entero(valor):
    """El entero exacto que representa `valor`, o None si no es entero.

    Acepta 4.0 (como los que produce «/») además de 4; rechaza 4.5 y booleanos.
    """
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    return None


def _distancia_edicion(a: str, b: str) -> int:
    """Distancia de Levenshtein (sin dependencias), para sugerir nombres."""
    if a == b:
        return 0
    previo = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i]
        for j, cb in enumerate(b, 1):
            costo = 0 if ca == cb else 1
            actual.append(min(previo[j] + 1, actual[j - 1] + 1, previo[j - 1] + costo))
        previo = actual
    return previo[-1]


# Tope de instrucciones por ejecución: corta bucles infinitos con un mensaje
# en español en vez de colgar el proceso.
LIMITE_PASOS = 100_000


class Interprete:
    def __init__(self, salida=None):
        self.global_ = Entorno()
        self.nativos: dict = {}
        self.salida = salida or sys.stdout
        self.pasos = 0
        self._registrar_nativos()

    # --- nativos ----------------------------------------------------
    def _registrar_nativos(self):
        def longitud(argumentos, linea):
            if len(argumentos) != 1:
                raise ErrorTipo("«longitud» necesita exactamente un argumento", linea)
            valor = argumentos[0]
            if isinstance(valor, (str, list, dict)):
                return len(valor)
            raise ErrorTipo(
                "«longitud» solo funciona con textos, listas y diccionarios", linea
            )

        def claves(argumentos, linea):
            return list(self._exigir_un_diccionario(argumentos, linea, "claves").keys())

        def valores(argumentos, linea):
            return list(
                self._exigir_un_diccionario(argumentos, linea, "valores").values()
            )

        def tiene(argumentos, linea):
            if len(argumentos) != 2 or not isinstance(argumentos[0], dict):
                raise ErrorTipo("«tiene» necesita un diccionario y una clave", linea)
            if not isinstance(argumentos[1], str):
                raise ErrorTipo("Las claves de un diccionario son textos", linea)
            return argumentos[1] in argumentos[0]

        def absoluto(argumentos, linea):
            self._exigir_un_numero(argumentos, linea, "absoluto")
            return abs(argumentos[0])

        def redondear(argumentos, linea):
            self._exigir_un_numero(argumentos, linea, "redondear")
            return round(argumentos[0])

        def mayusculas(argumentos, linea):
            self._exigir_un_texto(argumentos, linea, "mayusculas")
            return argumentos[0].upper()

        def minusculas(argumentos, linea):
            self._exigir_un_texto(argumentos, linea, "minusculas")
            return argumentos[0].lower()

        def texto(argumentos, linea):
            if len(argumentos) != 1:
                raise ErrorTipo("«texto» necesita exactamente un argumento", linea)
            return _a_texto(argumentos[0])

        self.nativos["texto"] = texto
        self.nativos["longitud"] = longitud
        self.nativos["claves"] = claves
        self.nativos["valores"] = valores
        self.nativos["tiene"] = tiene
        self.nativos["absoluto"] = absoluto
        self.nativos["redondear"] = redondear
        self.nativos["mayusculas"] = mayusculas
        self.nativos["minusculas"] = minusculas

    def _exigir_un_numero(self, argumentos, linea, nombre):
        if (
            len(argumentos) != 1
            or isinstance(argumentos[0], bool)
            or not isinstance(argumentos[0], (int, float))
        ):
            raise ErrorTipo(f"«{nombre}» necesita exactamente un número", linea)

    def _exigir_un_texto(self, argumentos, linea, nombre):
        if len(argumentos) != 1 or not isinstance(argumentos[0], str):
            raise ErrorTipo(f"«{nombre}» necesita exactamente un texto", linea)

    def _exigir_un_diccionario(self, argumentos, linea, nombre):
        if len(argumentos) != 1 or not isinstance(argumentos[0], dict):
            raise ErrorTipo(f"«{nombre}» necesita exactamente un diccionario", linea)
        return argumentos[0]

    # --- ejecutar ----------------------------------------------------
    def ejecutar(self, programa: Programa):
        """Ejecuta el programa. Devuelve el valor de la última expresión suelta."""
        self.pasos = 0
        ultimo = None
        try:
            for sentencia in programa.sentencias:
                valor = self._ejecutar(sentencia, self.global_)
                if valor is not None:
                    ultimo = valor
        except Retorno:
            raise ErrorEjecucion("«devolver» solo funciona dentro de una función") from None
        except RomperBucle as salto:
            raise ErrorEjecucion(
                "«romper» solo funciona dentro de un bucle", salto.linea
            ) from None
        except ContinuarBucle as salto:
            raise ErrorEjecucion(
                "«continuar» solo funciona dentro de un bucle", salto.linea
            ) from None
        except RecursionError:
            raise ErrorEjecucion(
                "Demasiada recursión (¿a tu función le falta el caso base?)"
            ) from None
        return ultimo

    def _ejecutar(self, nodo, entorno: Entorno):
        self.pasos += 1
        if self.pasos > LIMITE_PASOS:
            raise ErrorEjecucion(
                "Demasiadas instrucciones (¿un bucle no termina?)",
                getattr(nodo, "linea", None),
            )
        if isinstance(nodo, Asignacion):
            if nodo.declarar or nodo.constante:
                # «sea» declara aquí; puede ocultar una constante de un ámbito
                # exterior, pero no reemplazar una constante del mismo ámbito.
                if nodo.nombre in entorno.constantes:
                    if not nodo.constante:
                        raise ErrorEjecucion(
                            f"«{nodo.nombre}» es constante y no puede cambiar",
                            nodo.linea,
                        )
                    raise ErrorEjecucion(
                        f"«{nodo.nombre}» ya fue declarada como constante", nodo.linea
                    )
                valor = self._evaluar(nodo.expresion, entorno)
                if nodo.constante:
                    # Congelar al declarar: cambios posteriores en la variable
                    # de origen no pueden alterar la constante.
                    valor = _copia_profunda(valor)
                entorno.asignar(nodo.nombre, valor)
                if nodo.constante:
                    entorno.marcar_constante(nodo.nombre)
                return
            if entorno.es_constante(nodo.nombre):
                raise ErrorEjecucion(
                    f"«{nodo.nombre}» es constante y no puede cambiar", nodo.linea
                )
            valor = self._evaluar(nodo.expresion, entorno)
            # «x = …»: cambia la variable donde exista; si no, la crea aquí.
            destino = entorno.buscar(nodo.nombre) or entorno
            destino.asignar(nodo.nombre, valor)
            return
        if isinstance(nodo, AsignacionIndice):
            raiz = self._raiz_variable(nodo.objeto)
            if raiz is not None and entorno.es_constante(raiz.nombre):
                raise ErrorEjecucion(
                    f"«{raiz.nombre}» es constante y no puede cambiar", nodo.linea
                )
            objeto = self._evaluar(nodo.objeto, entorno)
            indice = self._evaluar(nodo.indice, entorno)
            valor = self._evaluar(nodo.valor, entorno)
            self._escribir_indice(objeto, indice, valor, nodo.linea)
            return
        if isinstance(nodo, Decir):
            print(_a_texto(self._evaluar(nodo.expresion, entorno)), file=self.salida)
            return
        if isinstance(nodo, Si):
            condicion = _exigir_booleano(
                self._evaluar(nodo.condicion, entorno), nodo.linea, "«si»"
            )
            Rama = nodo.entonces if condicion else nodo.sino
            if Rama:
                for sentencia in Rama:
                    self._ejecutar(sentencia, entorno)
            return
        if isinstance(nodo, Mientras):
            while _exigir_booleano(
                self._evaluar(nodo.condicion, entorno), nodo.linea, "«mientras»"
            ):
                try:
                    for sentencia in nodo.cuerpo:
                        self._ejecutar(sentencia, entorno)
                except RomperBucle:
                    break
                except ContinuarBucle:
                    continue
            return
        if isinstance(nodo, ParaCada):
            iterable = self._evaluar(nodo.iterable, entorno)
            if isinstance(iterable, str):
                elementos = list(iterable)
            elif isinstance(iterable, list):
                elementos = iterable
            elif isinstance(iterable, dict):
                elementos = list(iterable.keys())
            else:
                raise ErrorTipo(
                    "«para cada» necesita una lista, un texto o un diccionario, "
                    f"no {tipo_de(iterable)}",
                    nodo.linea,
                )
            # El cuerpo comparte el entorno (como en «si»/«mientras»/«repetir»);
            # la variable del bucle es temporal y se restaura al terminar.
            # Puede ocultar una constante del mismo ámbito durante el bucle.
            era_constante = nodo.nombre in entorno.constantes
            if era_constante:
                entorno.constantes.discard(nodo.nombre)
            tenia_valor = nodo.nombre in entorno.valores
            valor_previo = entorno.valores.get(nodo.nombre)
            try:
                for elemento in elementos:
                    entorno.asignar(nodo.nombre, elemento)
                    try:
                        for sentencia in nodo.cuerpo:
                            self._ejecutar(sentencia, entorno)
                    except RomperBucle:
                        break
                    except ContinuarBucle:
                        continue
            finally:
                if tenia_valor:
                    entorno.asignar(nodo.nombre, valor_previo)
                else:
                    entorno.valores.pop(nodo.nombre, None)
                if era_constante:
                    entorno.marcar_constante(nodo.nombre)
            return
        if isinstance(nodo, Repetir):
            veces = _como_entero(self._evaluar(nodo.veces, entorno))
            if veces is None:
                raise ErrorTipo("«repetir» necesita un número de veces entero", nodo.linea)
            if veces < 0:
                raise ErrorEjecucion(
                    "«repetir» no puede tener un número negativo de veces", nodo.linea
                )
            for _ in range(veces):
                try:
                    for sentencia in nodo.cuerpo:
                        self._ejecutar(sentencia, entorno)
                except RomperBucle:
                    break
                except ContinuarBucle:
                    continue
            return
        if isinstance(nodo, Romper):
            raise RomperBucle(nodo.linea)
        if isinstance(nodo, Continuar):
            raise ContinuarBucle(nodo.linea)
        if isinstance(nodo, Funcion):
            if nodo.nombre in entorno.constantes:
                raise ErrorEjecucion(
                    f"«{nodo.nombre}» es constante y no puede cambiar", nodo.linea
                )
            entorno.asignar(
                nodo.nombre,
                FuncionDef(nodo.nombre, nodo.parametros, nodo.cuerpo, entorno),
            )
            return
        if isinstance(nodo, Devolver):
            valor = self._evaluar(nodo.expresion, entorno) if nodo.expresion is not None else None
            raise Retorno(valor)
        if isinstance(nodo, _NODOS_EXPRESION):
            return self._evaluar(nodo, entorno)
        raise ErrorEjecucion(f"No sé ejecutar «{type(nodo).__name__}»")

    # --- llamadas ----------------------------------------------------
    def _llamar(self, nombre: str, argumentos: list, linea: int, entorno: Entorno):
        try:
            objetivo = entorno.obtener(nombre)
        except VariableNoDefinida:
            objetivo = self.nativos.get(nombre)
            if objetivo is None:
                raise ErrorEjecucion(
                    self._mensaje_nombre_desconocido(nombre, entorno, "función"), linea
                ) from None
        if isinstance(objetivo, FuncionDef):
            return self._ejecutar_funcion(objetivo, argumentos, linea)
        if callable(objetivo):
            return objetivo(argumentos, linea)
        raise ErrorTipo(f"«{nombre}» no es una función", linea)

    def _ejecutar_funcion(self, funcion: FuncionDef, argumentos: list, linea: int):
        if len(argumentos) != len(funcion.parametros):
            cuantos = len(funcion.parametros)
            unidad = "argumento" if cuantos == 1 else "argumentos"
            raise ErrorEjecucion(
                f"«{funcion.nombre}» necesita {cuantos} {unidad} "
                f"pero recibió {len(argumentos)}",
                linea,
            )
        entorno = Entorno(padre=funcion.entorno)
        for parametro, valor in zip(funcion.parametros, argumentos):
            # El parámetro es una variable local nueva: puede ocultar una
            # constante del ámbito donde se definió la función.
            entorno.asignar(parametro, valor)
        try:
            for sentencia in funcion.cuerpo:
                self._ejecutar(sentencia, entorno)
        except Retorno as retorno:
            return retorno.valor
        except RomperBucle as salto:
            raise ErrorEjecucion(
                "«romper» solo funciona dentro de un bucle", salto.linea
            ) from None
        except ContinuarBucle as salto:
            raise ErrorEjecucion(
                "«continuar» solo funciona dentro de un bucle", salto.linea
            ) from None
        return None

    # --- evaluar ----------------------------------------------------
    def _evaluar(self, nodo, entorno: Entorno):
        if isinstance(nodo, Numero):
            return nodo.valor
        if isinstance(nodo, Texto):
            return nodo.valor
        if isinstance(nodo, Booleano):
            return nodo.valor
        if isinstance(nodo, Lista):
            return [self._evaluar(e, entorno) for e in nodo.elementos]
        if isinstance(nodo, Diccionario):
            resultado = {}
            for nodo_clave, nodo_valor in nodo.pares:
                clave = self._evaluar(nodo_clave, entorno)
                if not isinstance(clave, str):
                    raise ErrorTipo(
                        "Las claves de un diccionario deben ser textos, "
                        f"no {tipo_de(clave)}",
                        nodo.linea,
                    )
                resultado[clave] = self._evaluar(nodo_valor, entorno)
            return resultado
        if isinstance(nodo, Variable):
            try:
                valor = entorno.obtener(nodo.nombre)
            except VariableNoDefinida:
                raise ErrorEjecucion(
                    self._mensaje_nombre_desconocido(nodo.nombre, entorno, "variable"),
                    nodo.linea,
                ) from None
            # Leer una constante entrega una copia: ningún alias puede mutarla.
            if entorno.es_constante(nodo.nombre):
                return _copia_profunda(valor)
            return valor
        if isinstance(nodo, Indexacion):
            objeto = self._evaluar(nodo.objeto, entorno)
            indice = self._evaluar(nodo.indice, entorno)
            return self._leer_indice(objeto, indice, nodo.linea)
        if isinstance(nodo, Rebanada):
            objeto = self._evaluar(nodo.objeto, entorno)
            inicio = (
                self._evaluar(nodo.inicio, entorno) if nodo.inicio is not None else None
            )
            fin = self._evaluar(nodo.fin, entorno) if nodo.fin is not None else None
            return self._rebanar(objeto, inicio, fin, nodo.linea)
        if isinstance(nodo, Llamada):
            argumentos = [self._evaluar(a, entorno) for a in nodo.argumentos]
            return self._llamar(nodo.nombre, argumentos, nodo.linea, entorno)
        if isinstance(nodo, Unaria):
            valor = self._evaluar(nodo.expresion, entorno)
            if nodo.operador == "-":
                if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                    raise ErrorTipo("«-» necesita un número", nodo.linea)
                return -valor
            if nodo.operador == "no":
                return not _exigir_booleano(valor, nodo.linea, "«no»")
            raise ErrorEjecucion(f"Operador «{nodo.operador}» no soportado", nodo.linea)
        if isinstance(nodo, Binaria):
            return self._binaria(nodo, entorno)
        if isinstance(nodo, ComparacionEncadenada):
            return self._comparacion_encadenada(nodo, entorno)
        raise ErrorEjecucion(f"No sé evaluar «{type(nodo).__name__}»")

    def _comparacion_encadenada(self, nodo: ComparacionEncadenada, entorno: Entorno):
        """`a < b < c` equivale a `a < b y b < c`, sin reevaluar `b`."""
        anterior = self._evaluar(nodo.operandos[0], entorno)
        for i, (op, linea) in enumerate(nodo.operadores):
            siguiente = self._evaluar(nodo.operandos[i + 1], entorno)
            if op == "==":
                resultado = _igual(anterior, siguiente)
            elif op == "!=":
                resultado = not _igual(anterior, siguiente)
            else:
                resultado = self._comparar(op, anterior, siguiente, linea)
            if not resultado:
                return False
            anterior = siguiente
        return True

    def _binaria(self, nodo: Binaria, entorno: Entorno):
        op = nodo.operador
        if op == "y":
            izq = _exigir_booleano(
                self._evaluar(nodo.izquierda, entorno), nodo.linea, "«y»"
            )
            if not izq:
                return False
            return _exigir_booleano(
                self._evaluar(nodo.derecha, entorno), nodo.linea, "«y»"
            )
        if op == "o":
            izq = _exigir_booleano(
                self._evaluar(nodo.izquierda, entorno), nodo.linea, "«o»"
            )
            if izq:
                return True
            return _exigir_booleano(
                self._evaluar(nodo.derecha, entorno), nodo.linea, "«o»"
            )

        izq = self._evaluar(nodo.izquierda, entorno)
        der = self._evaluar(nodo.derecha, entorno)
        linea = nodo.linea

        if op == "==":
            return _igual(izq, der)
        if op == "!=":
            return not _igual(izq, der)
        if op in (">", "<", ">=", "<="):
            return self._comparar(op, izq, der, linea)

        if op == "+":
            if isinstance(izq, bool) or isinstance(der, bool):
                raise ErrorTipo("No puedo usar «+» con verdadero/falso", linea)
            if isinstance(izq, str) and isinstance(der, str):
                return izq + der
            if isinstance(izq, (int, float)) and isinstance(der, (int, float)):
                return izq + der
            raise ErrorTipo(
                f"No puedo usar «+» con {tipo_de(izq)} y {tipo_de(der)}", linea
            )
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

    def _leer_indice(self, objeto, indice, linea: int):
        if isinstance(objeto, dict):
            if not isinstance(indice, str):
                raise ErrorTipo("Las claves de un diccionario son textos", linea)
            if indice not in objeto:
                raise ErrorEjecucion(
                    f"La clave «{indice}» no está en el diccionario", linea
                )
            return objeto[indice]
        indice = _como_entero(indice)
        if indice is None:
            raise ErrorTipo("El índice debe ser un número entero", linea)
        if isinstance(objeto, (list, str)):
            if indice < 0 or indice >= len(objeto):
                unidad = "elementos" if isinstance(objeto, list) else "letras"
                raise ErrorEjecucion(
                    f"El índice {indice} está fuera de rango (tiene {len(objeto)} {unidad})",
                    linea,
                )
            return objeto[indice]
        raise ErrorTipo(f"No se puede indexar {tipo_de(objeto)}", linea)

    def _escribir_indice(self, objeto, indice, valor, linea: int) -> None:
        if isinstance(objeto, dict):
            if not isinstance(indice, str):
                raise ErrorTipo("Las claves de un diccionario son textos", linea)
            objeto[indice] = valor
            return
        indice = _como_entero(indice)
        if indice is None:
            raise ErrorTipo("El índice debe ser un número entero", linea)
        if not isinstance(objeto, list):
            raise ErrorTipo(
                f"Solo se puede asignar a una posición de una lista "
                f"({tipo_de(objeto)} no es lista)",
                linea,
            )
        if indice < 0 or indice >= len(objeto):
            raise ErrorEjecucion(
                f"El índice {indice} está fuera de la lista (tiene {len(objeto)} elementos)",
                linea,
            )
        objeto[indice] = valor

    def _rebanar(self, objeto, inicio, fin, linea: int):
        if not isinstance(objeto, (str, list)):
            raise ErrorTipo(f"No se puede rebanar {tipo_de(objeto)}", linea)
        limites = []
        for limite in (inicio, fin):
            if limite is None:
                limites.append(None)
                continue
            convertido = _como_entero(limite)
            if convertido is None:
                raise ErrorTipo(
                    "Los límites de una rebanada deben ser números enteros", linea
                )
            limites.append(convertido)
        inicio, fin = limites
        if (inicio is not None and inicio < 0) or (fin is not None and fin < 0):
            raise ErrorEjecucion(
                "Los límites de una rebanada no pueden ser negativos", linea
            )
        a = 0 if inicio is None else inicio
        b = len(objeto) if fin is None else fin
        return objeto[a:b]

    # --- nombres desconocidos con sugerencia -------------------------
    def _raiz_variable(self, nodo):
        """Variable base de una expresión indexada: `lista[0][1]` → `lista`."""
        while isinstance(nodo, Indexacion):
            nodo = nodo.objeto
        return nodo if isinstance(nodo, Variable) else None

    def _mensaje_nombre_desconocido(self, nombre: str, entorno: Entorno, tipo: str) -> str:
        mensaje = f"No conozco la {tipo} «{nombre}»"
        sugerencia = self._sugerir_nombre(nombre, entorno, tipo)
        if sugerencia is not None:
            mensaje += f". ¿Quisiste decir «{sugerencia}»?"
        return mensaje

    def _sugerir_nombre(self, nombre: str, entorno: Entorno, tipo: str = ""):
        candidatos: set = set()
        actual = entorno
        while actual is not None:
            candidatos.update(actual.valores)
            actual = actual.padre
        if tipo == "función":
            candidatos.update(self.nativos)
        mejor = None
        mejor_d = None
        for candidato in sorted(candidatos):
            d = _distancia_edicion(nombre, candidato)
            if mejor_d is None or d < mejor_d:
                mejor, mejor_d = candidato, d
        if mejor is not None and mejor_d <= 2 and mejor_d < max(len(nombre), len(mejor)):
            return mejor
        return None