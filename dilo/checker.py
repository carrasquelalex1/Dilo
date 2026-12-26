"""Chequeo estático de Dilo: errores detectables sin ejecutar el programa.

Complementa al intérprete: no sustituye la ejecución (Dilo es dinámico), pero
detecta errores de estructura y de constantes que siempre fallarían al correr.
"""

from __future__ import annotations

from . import parser as p
from .errores import ErrorEjecucion


def verificar(programa: p.Programa) -> list[ErrorEjecucion]:
    """Devuelve diagnósticos en español con número de línea (vacía = OK)."""
    diagnosticos: list[ErrorEjecucion] = []

    def revisar_bloque(
        sentencias: list,
        *,
        en_funcion: bool,
        en_bucle: bool,
        constantes: set[str],   # constantes visibles (propias + heredadas)
        propias: set[str],      # constantes declaradas en ESTE ámbito
    ) -> None:
        for nodo in sentencias:
            if isinstance(nodo, p.Asignacion):
                if nodo.declarar or nodo.constante:
                    if nodo.nombre in propias:
                        mensaje = (
                            f"«{nodo.nombre}» ya fue declarada como constante"
                            if nodo.constante
                            else f"«{nodo.nombre}» es constante y no puede cambiar"
                        )
                        diagnosticos.append(ErrorEjecucion(mensaje, nodo.linea))
                    elif nodo.constante:
                        constantes.add(nodo.nombre)
                        propias.add(nodo.nombre)
                    else:
                        # «sea» en este ámbito oculta una constante exterior.
                        constantes.discard(nodo.nombre)
                        propias.discard(nodo.nombre)
                elif nodo.nombre in constantes:
                    diagnosticos.append(
                        ErrorEjecucion(
                            f"«{nodo.nombre}» es constante y no puede cambiar",
                            nodo.linea,
                        )
                    )
            elif isinstance(nodo, p.AsignacionIndice):
                raiz = nodo.objeto.nombre if isinstance(nodo.objeto, p.Variable) else None
                if raiz is not None and raiz in constantes:
                    diagnosticos.append(
                        ErrorEjecucion(
                            f"«{raiz}» es constante y no puede cambiar", nodo.linea
                        )
                    )
            elif isinstance(nodo, p.Funcion):
                if nodo.nombre in propias:
                    diagnosticos.append(
                        ErrorEjecucion(
                            f"«{nodo.nombre}» es constante y no puede cambiar",
                            nodo.linea,
                        )
                    )
                revisar_bloque(
                    nodo.cuerpo,
                    en_funcion=True,
                    en_bucle=False,
                    constantes=constantes - set(nodo.parametros),
                    propias=set(),
                )
            elif isinstance(nodo, p.ParaCada):
                # La variable del bucle oculta una constante del mismo ámbito
                # solo durante el bucle; al salir se restaura.
                era_constante = nodo.nombre in constantes
                era_propia = nodo.nombre in propias
                constantes.discard(nodo.nombre)
                propias.discard(nodo.nombre)
                revisar_bloque(
                    nodo.cuerpo,
                    en_funcion=en_funcion,
                    en_bucle=True,
                    constantes=constantes,
                    propias=propias,
                )
                if era_constante:
                    constantes.add(nodo.nombre)
                if era_propia:
                    propias.add(nodo.nombre)
            elif isinstance(nodo, (p.Mientras, p.Repetir)):
                revisar_bloque(
                    nodo.cuerpo,
                    en_funcion=en_funcion,
                    en_bucle=True,
                    constantes=constantes,
                    propias=propias,
                )
            elif isinstance(nodo, p.Si):
                revisar_bloque(
                    nodo.entonces,
                    en_funcion=en_funcion,
                    en_bucle=en_bucle,
                    constantes=constantes,
                    propias=propias,
                )
                if nodo.sino is not None:
                    revisar_bloque(
                        nodo.sino,
                        en_funcion=en_funcion,
                        en_bucle=en_bucle,
                        constantes=constantes,
                        propias=propias,
                    )
            elif isinstance(nodo, p.Devolver) and not en_funcion:
                diagnosticos.append(
                    ErrorEjecucion(
                        "«devolver» solo funciona dentro de una función", nodo.linea
                    )
                )
            elif isinstance(nodo, p.Romper) and not en_bucle:
                diagnosticos.append(
                    ErrorEjecucion("«romper» solo funciona dentro de un bucle", nodo.linea)
                )
            elif isinstance(nodo, p.Continuar) and not en_bucle:
                diagnosticos.append(
                    ErrorEjecucion(
                        "«continuar» solo funciona dentro de un bucle", nodo.linea
                    )
                )

    revisar_bloque(
        programa.sentencias,
        en_funcion=False,
        en_bucle=False,
        constantes=set(),
        propias=set(),
    )
    return diagnosticos
