"""Pruebas de la CLI y el REPL (procesos reales)."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def correr(*argumentos, entrada=None):
    return subprocess.run(
        [sys.executable, "-m", "dilo.cli", *argumentos],
        input=entrada,
        capture_output=True,
        text=True,
        cwd=RAIZ,
        timeout=30,
        check=False,
    )


class TestCLI(unittest.TestCase):
    def test_run_archivo_valido(self):
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "hola.dilo"
            archivo.write_text('decir "hola"\n', encoding="utf-8")
            resultado = correr("run", str(archivo))
        self.assertEqual(resultado.returncode, 0)
        self.assertEqual(resultado.stdout, "hola\n")

    def test_run_archivo_inexistente(self):
        resultado = correr("run", "/tmp/no_existe_dilo_123.dilo")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("No encuentro el archivo", resultado.stderr)

    def test_run_error_muestra_fragmento_y_sugerencia(self):
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "fallo.dilo"
            archivo.write_text("sea caso = 20\ndecir csao\n", encoding="utf-8")
            resultado = correr("run", str(archivo))
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("¿Quisiste decir «caso»?", resultado.stderr)
        self.assertIn("2 | decir csao", resultado.stderr)
        self.assertIn("^", resultado.stderr)

    def test_run_recursion_profunda_sin_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "recursiva.dilo"
            archivo.write_text(
                "sea funcion f(n) devolver f(n + 1) fin\ndecir f(0)\n",
                encoding="utf-8",
            )
            resultado = correr("run", str(archivo))
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("recursión", resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)

    def test_run_directorio_sin_traceback(self):
        resultado = correr("run", str(RAIZ))
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("directorio", resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)

    def test_run_archivo_no_utf8_sin_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "malo.dilo"
            archivo.write_bytes(b"\xff\xfe\x00")
            resultado = correr("run", str(archivo))
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("UTF-8", resultado.stderr)
        self.assertNotIn("Traceback", resultado.stderr)

    def test_texto_multilinea_sin_cerrar_reporta_linea_inicial(self):
        with tempfile.TemporaryDirectory() as tmp:
            archivo = Path(tmp) / "roto.dilo"
            archivo.write_text('decir "hola\nmundo\n', encoding="utf-8")
            resultado = correr("run", str(archivo))
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("línea 1", resultado.stderr)

    def test_python_m_dilo(self):
        resultado = subprocess.run(
            [sys.executable, "-m", "dilo", "--version"],
            capture_output=True,
            text=True,
            cwd=RAIZ,
            timeout=30,
            check=False,
        )
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("Dilo", resultado.stdout)


class TestREPL(unittest.TestCase):
    def test_eco_de_expresiones(self):
        resultado = correr("repl", entrada="sea caso = 22\ncaso * 2\n20 + 2\nsalir\n")
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("44", resultado.stdout)
        self.assertIn("22", resultado.stdout)

    def test_bloque_multilinea(self):
        entrada = "para cada n en [1, 2] hacer\n    decir n * 10\nfin\nsalir\n"
        resultado = correr("repl", entrada=entrada)
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("10", resultado.stdout)
        self.assertIn("20", resultado.stdout)

    def test_error_no_termina_el_repl(self):
        resultado = correr("repl", entrada="decir csao\n2 + 2\nsalir\n")
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("✗", resultado.stdout)
        self.assertIn("4", resultado.stdout)

    def test_error_dentro_de_fin_si_no_atasca_el_repl(self):
        entrada = (
            "si verdadero entonces\n"
            "  decir csao\n"
            "fin si\n"
            'decir "despues"\n'
            "salir\n"
        )
        resultado = correr("repl", entrada=entrada)
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("✗", resultado.stdout)
        self.assertIn("despues", resultado.stdout)

    def test_errores_en_cierres_compuestos_no_atascan_el_repl(self):
        casos = [
            (
                "mientras verdadero hacer\n  decir csao\n  romper\nfin mientras\n",
                "fin mientras",
            ),
            ("para cada n en [1] hacer\n  decir csao\nfin para\n", "fin para"),
            ("repetir 1 veces hacer\n  decir csao\nfin repetir\n", "fin repetir"),
            ("sea funcion f()\n  decir csao\nfin funcion\nf()\n", "fin funcion"),
        ]
        for bloque, cierre in casos:
            with self.subTest(cierre=cierre):
                resultado = correr(
                    "repl", entrada=bloque + 'decir "recuperado"\nsalir\n'
                )
                self.assertEqual(resultado.returncode, 0)
                self.assertIn("✗", resultado.stdout)
                self.assertIn("recuperado", resultado.stdout)

    def test_repl_corta_bucle_infinito_y_recupera(self):
        entrada = (
            "mientras verdadero hacer x = 1 fin\n"
            'decir "recuperado"\n'
            "salir\n"
        )
        resultado = correr("repl", entrada=entrada)
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("Demasiadas instrucciones", resultado.stdout)
        self.assertIn("recuperado", resultado.stdout)

    def test_repl_recupera_estado_tras_error_y_bloque_abierto(self):
        entrada = (
            "sea x = 7\n"
            "si x es mayor que 5 entonces\n"
            "  decir csao\n"
            "fin si\n"
            "decir x + 1\n"
            "salir\n"
        )
        resultado = correr("repl", entrada=entrada)
        self.assertEqual(resultado.returncode, 0)
        self.assertIn("✗", resultado.stdout)
        self.assertIn("8", resultado.stdout)


if __name__ == "__main__":
    unittest.main()
