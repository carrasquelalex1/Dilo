"""Pruebas del chequeo estático (`dilo check`) y del verificador."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from dilo.checker import verificar
from dilo.parser import parsear

RAIZ = Path(__file__).resolve().parent.parent


def diagnosticos(codigo: str) -> list[str]:
    return [str(e) for e in verificar(parsear(codigo))]


def cli(*argumentos, entrada=None):
    return subprocess.run(
        [sys.executable, "-m", "dilo.cli", *argumentos],
        input=entrada,
        capture_output=True,
        text=True,
        cwd=RAIZ,
        timeout=30,
        check=False,
    )


class TestChequeoEstatico(unittest.TestCase):
    def test_ejemplos_del_repo_pasan_sin_diagnosticos(self):
        for archivo in sorted((RAIZ / "examples").glob("*.dilo")):
            with self.subTest(archivo=archivo.name):
                self.assertEqual(verificar(parsear(archivo.read_text())), [])

    def test_control_de_flujo_fuera_de_lugar(self):
        casos = [
            ("devolver 1", "«devolver» solo funciona dentro de una función"),
            ("romper", "«romper» solo funciona dentro de un bucle"),
            ("continuar", "«continuar» solo funciona dentro de un bucle"),
            (
                "sea funcion f() romper fin",
                "«romper» solo funciona dentro de un bucle",
            ),
            (
                "mientras falso hacer\ndevolver 1\nfin",
                "«devolver» solo funciona dentro de una función",
            ),
            (
                "para cada n en [1] hacer\nsea funcion f() romper fin\nfin",
                "«romper» solo funciona dentro de un bucle",
            ),
        ]
        for codigo, mensaje in casos:
            with self.subTest(codigo=codigo):
                self.assertIn(mensaje, " | ".join(diagnosticos(codigo)))

    def test_violaciones_de_constantes(self):
        casos = [
            ("sea constante X = 1\nX = 2", "«X» es constante y no puede cambiar"),
            ("sea constante X = 1\nsea X = 2", "«X» es constante y no puede cambiar"),
            (
                "sea constante X = [1]\nX[0] = 9",
                "«X» es constante y no puede cambiar",
            ),
            (
                "sea constante X = 1\nsi verdadero entonces\n  X = 2\nfin",
                "«X» es constante y no puede cambiar",
            ),
            (
                "sea constante X = 1\nsea funcion f()\n  X = 2\nfin",
                "«X» es constante y no puede cambiar",
            ),
            (
                "sea constante X = 1\nsea constante X = 2",
                "ya fue declarada como constante",
            ),
            # «si» comparte entorno: «sea» ahí no puede ocultar una constante
            # del mismo ámbito (igual que en ejecución).
            (
                "sea constante PI = 3\nsi verdadero entonces\n  sea PI = 4\nfin",
                "«PI» es constante y no puede cambiar",
            ),
        ]
        for codigo, mensaje in casos:
            with self.subTest(codigo=codigo):
                self.assertIn(mensaje, " | ".join(diagnosticos(codigo)))

    def test_sombreado_legal_no_genera_diagnosticos(self):
        casos = [
            "sea constante PI = 3\nsea funcion f(PI) devolver PI fin",
            "sea constante PI = 3\nsea funcion g()\n  sea PI = 5\n  devolver PI\nfin",
            "sea constante PI = 3\npara cada PI en [7, 8] hacer decir PI fin\ndecir PI",
        ]
        for codigo in casos:
            with self.subTest(codigo=codigo):
                self.assertEqual(diagnosticos(codigo), [])

    def test_cli_check_archivos_validos_e_invalidos(self):
        with tempfile.TemporaryDirectory() as tmp:
            bueno = Path(tmp) / "bueno.dilo"
            bueno.write_text("sea x = 1\ndecir x + 2\n", encoding="utf-8")
            r = cli("check", str(bueno))
            self.assertEqual(r.returncode, 0)
            self.assertIn("✓", r.stdout)

            malo = Path(tmp) / "malo.dilo"
            malo.write_text("sea x = 1\ndecir csao +\n", encoding="utf-8")
            r = cli("check", str(malo))
            self.assertEqual(r.returncode, 1)
            self.assertIn("✗", r.stderr)
            self.assertIn("expresión está incompleta", r.stderr)
            self.assertIn("línea", r.stderr)

            estatico = Path(tmp) / "estatico.dilo"
            estatico.write_text("romper\ndecir 1\n", encoding="utf-8")
            r = cli("check", str(estatico))
            self.assertEqual(r.returncode, 1)
            self.assertIn("«romper»", r.stderr)
            self.assertIn("línea 1", r.stderr)

            r = cli("check", str(Path(tmp)))
            self.assertEqual(r.returncode, 1)
            self.assertIn("directorio", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_cli_ayuda_muestra_check(self):
        r = cli("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("check", r.stdout)


if __name__ == "__main__":
    unittest.main()
