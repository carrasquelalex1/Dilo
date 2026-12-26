"""CLI de Dilo: `dilo run`, `dilo check`, `dilo repl`, `dilo archivo.dilo`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .checker import verificar
from .errores import ErrorDilo
from .interpreter import Interprete, _a_texto
from .lexer import normalizar, tokenizar
from .parser import parsear

SALIR = {"salir", "adios", "adeios", "chao", "hasta_luego", "exit", "quit"}


def _leer_fuente(ruta: str) -> str | None:
    """Lee un archivo de Dilo; imprime el error en español y devuelve None."""
    archivo = Path(ruta)
    if not archivo.exists():
        print(f"✗ No encuentro el archivo «{ruta}»", file=sys.stderr)
        return None
    if archivo.is_dir():
        print(f"✗ «{ruta}» es un directorio, no un archivo de Dilo", file=sys.stderr)
        return None
    try:
        return archivo.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(
            f"✗ No puedo leer «{ruta}»: el archivo no es texto UTF-8 válido",
            file=sys.stderr,
        )
        return None
    except OSError as error:
        detalle = error.strerror or str(error)
        print(f"✗ No puedo leer «{ruta}»: {detalle}", file=sys.stderr)
        return None


def _ejecutar_archivo(ruta: str) -> int:
    fuente = _leer_fuente(ruta)
    if fuente is None:
        return 1
    interprete = Interprete()
    try:
        interprete.ejecutar(parsear(fuente))
    except ErrorDilo as error:
        _mostrar_error(fuente, error)
        return 1
    except KeyboardInterrupt:
        print("\n✗ Interrumpido", file=sys.stderr)
        return 130
    return 0


def _chequear_archivo(ruta: str) -> int:
    """Valida sintaxis y estructura sin ejecutar el programa."""
    fuente = _leer_fuente(ruta)
    if fuente is None:
        return 1
    try:
        programa = parsear(fuente)
    except ErrorDilo as error:
        _mostrar_error(fuente, error)
        return 1
    diagnosticos = verificar(programa)
    if diagnosticos:
        for error in diagnosticos:
            _mostrar_error(fuente, error)
        print(f"✗ {len(diagnosticos)} problema(s) estático(s) en «{ruta}»", file=sys.stderr)
        return 1
    print(
        f"✓ «{ruta}»: sintaxis y estructura correctas "
        f"({len(programa.sentencias)} sentencia(s))"
    )
    return 0


def _mostrar_error(fuente: str, error: ErrorDilo) -> None:
    """Muestra el error y, si hay línea, el fragmento del código con un marcador."""
    print(f"✗ {error}", file=sys.stderr)
    if error.linea is None:
        return
    lineas = fuente.splitlines()
    if not (1 <= error.linea <= len(lineas)):
        return
    texto = lineas[error.linea - 1].expandtabs(4)
    sin_espacios = texto.rstrip()
    sangria = len(sin_espacios) - len(sin_espacios.lstrip())
    cuerpo = sin_espacios[sangria:]
    prefijo = "  " + str(error.linea) + " | "
    print(prefijo + texto, file=sys.stderr)
    marcador = " " * sangria + "^" * max(1, len(cuerpo))
    print(" " * len(prefijo) + marcador, file=sys.stderr)


def _falta_fin(fuente: str) -> bool:
    """¿El fragmento abre bloques (si/mientras/funcion) sin cerrar con «fin»?"""
    try:
        tokens = tokenizar(fuente)
    except ErrorDilo:
        return False
    aperturas = (
        "PALABRA:si",
        "PALABRA:mientras",
        "PALABRA:funcion",
        "PALABRA:para",
        "PALABRA:repetir",
    )
    apertura = 0
    for i, t in enumerate(tokens):
        if t.tipo not in aperturas:
            continue
        # «fin si», «fin mientras»… en la misma línea cierran, no abren.
        if (
            i > 0
            and tokens[i - 1].tipo == "PALABRA:fin"
            and tokens[i - 1].linea == t.linea
        ):
            continue
        apertura += 1
    cierre = sum(1 for t in tokens if t.tipo == "PALABRA:fin")
    return apertura > cierre


def _repl() -> int:
    print(f"Dilo {__version__} — escribe «salir» para terminar")
    interprete = Interprete()
    buffer: list[str] = []
    while True:
        try:
            linea = input("dilo> " if not buffer else "   ... ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not buffer and normalizar(linea.strip()) in SALIR:
            break
        buffer.append(linea)
        fuente = "\n".join(buffer)
        try:
            valor = interprete.ejecutar(parsear(fuente))
            buffer = []
            if valor is not None:
                print(_a_texto(valor))
        except ErrorDilo as error:
            if _falta_fin(fuente):
                continue  # bloque sin cerrar: seguir leyendo líneas
            print(f"✗ {error}")
            buffer = []
        except KeyboardInterrupt:
            print("\n✗ Interrumpido")
            buffer = []
        except Exception as error:  # noqa: BLE001
            print(f"✗ Error inesperado: {error}")
            buffer = []
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # Sin subcomando: si el primer argumento es un archivo, ejecútalo.
    if argv and argv[0] not in ("run", "check", "repl", "--version", "-h", "--help"):
        return _ejecutar_archivo(argv[0])

    parser = argparse.ArgumentParser(
        prog="dilo", description="Dilo — programa con gramática controlada en español"
    )
    parser.add_argument("--version", action="version", version=f"Dilo {__version__}")
    subparsers = parser.add_subparsers(dest="comando")
    run = subparsers.add_parser("run", help="ejecuta un archivo .dilo")
    run.add_argument("archivo")
    check = subparsers.add_parser("check", help="valida un archivo sin ejecutarlo")
    check.add_argument("archivo")
    subparsers.add_parser("repl", help="intérprete interactivo")

    args = parser.parse_args(argv)
    if args.comando == "run":
        return _ejecutar_archivo(args.archivo)
    if args.comando == "check":
        return _chequear_archivo(args.archivo)
    if args.comando == "repl":
        return _repl()
    return _repl()


if __name__ == "__main__":
    raise SystemExit(main())