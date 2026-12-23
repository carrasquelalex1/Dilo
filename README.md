# Dilo

**Dilo** es un lenguaje de programación en **lenguaje natural español**.
Escribes casi como hablas, y Dilo lo ejecuta:

```dilo
sea caso = 20

si caso es mayor que 19 entonces
    decir "caso vale " + caso
sino
    decir "caso no es mayor que 19"
fin
```

> **Estado: v0.1 (pre-alpha).** Es un prototipo funcional hecho para aprender y
> divertirse. La gramática crecerá con cada versión; puede cambiar sin aviso.

## Características

- 🔤 **Palabras en español**: `sea`, `variable`, `constante`, `si`, `sino`, `entonces`,
  `mientras`, `para cada … en …`, `repetir … veces`, `hacer`, `decir`, `funcion`,
  `devolver`, `fin`, `y`, `o`, `no`, `verdadero`, `falso`.
- 🧠 **Sin tildes ni mayúsculas obligatorias**: `ES MAYOR QUE`, `es mayor que` y
  `es más que` valen lo mismo.
- ⚖️ **Comparaciones naturales**: `es mayor que`, `es menor que`, `es igual a`,
  `es diferente de`, `es mayor o igual que`… (también `>`, `<`, `>=`, `<=`, `==`, `!=`).
- 🐞 **Errores en español con número de línea**:
  `✗ No conozco la variable «caso» (línea 3)`.
- 🩺 **Diagnósticos que ayudan**: sugerencias cuando te equivocas de nombre
  (`✗ No conozco la variable «csao». ¿Quisiste decir «caso»?`), el fragmento del
  código marcado cuando ejecutas un archivo, y bloques vacíos detectados al instante.
- 🪶 **Cero dependencias**: solo Python 3.10+.

## Instalación

```bash
git clone https://github.com/carrasquelalex1/Dilo.git
cd Dilo
pip install -e .        # deja el comando `dilo` disponible
```

Sin instalar, también funciona así:

```bash
python -m dilo.cli run examples/caso.dilo
```

## Uso

```bash
dilo run examples/caso.dilo   # ejecuta un archivo
dilo examples/hola.dilo       # atajo: archivo directo
dilo repl                     # intérprete interactivo
dilo --version
```

En el REPL puedes escribir bloques en varias líneas (te preguntará con `...`
hasta que cierres con `fin`) o todo en una sola línea:

```
dilo> sea caso = 20
dilo> 20 + 2
22
dilo> decir csao
✗ No conozco la variable «csao». ¿Quisiste decir «caso»? (línea 1)
dilo> salir
```

## Gramática v0

| Construcción | Ejemplo |
|---|---|
| Variable | `sea caso = 20` o `variable caso = 20` · reasignar: `caso = 21` |
| Constante | `sea constante PI = 3.14` (también `variable constante …`; no puede cambiar) |
| Condición | `si caso es mayor que 19 entonces … sino … fin` |
| Bucle | `mientras cuenta <= 5 hacer … fin` |
| Para cada | `para cada fruta en frutas hacer … fin` (también sobre textos) |
| Repetir | `repetir 3 veces hacer … fin` |
| Lista | `sea frutas = ["pera", "manzana"]` · acceso `frutas[0]` · asignar `frutas[0] = "uvas"` |
| Decir | `decir "hola"` (alias: `mostrar`, `imprimir`) |
| Función | `sea funcion doble(n) devolver n * 2 fin` (también `funcion …` a secas) |
| Booleanos | `verdadero`, `falso`, `y`, `o`, `no` |
| Aritmética | `+  -  *  /` (`/` siempre da decimal; se imprime entero si es entero) |
| Texto | `"asdf"` o `'asdf'`; `texto + número` concatena |
| Comentarios | `# …` o `// …` |
| Builtins | `longitud` (textos y listas), `absoluto`, `redondear`, `mayusculas`, `minusculas` |

En una **condición**, `=` significa «igual a» (como en `si caso = 20`).
Para asignar fuera de una condición usa `sea` o `nombre = valor` al inicio de línea.

## Ejemplos

En `examples/`:

- `hola.dilo` — el clásico.
- `caso.dilo` — el ejemplo que originó el lenguaje.
- `contador.dilo` — bucle `mientras`.
- `factorial.dilo` — recursión con `funcion`/`devolver`.
- `constantes.dilo` — `sea constante`, `variable` y `sea funcion`.
- `listas.dilo` — listas, `para cada`, `repetir` y builtins.

## Pruebas

```bash
python -m unittest discover -s tests -v
```

## Roadmap (ideas)

- [ ] Listas y `para cada`
- [ ] `mientras sea falso` / `repetir … veces`
- [ ] Más builtins (`absoluto`, `redondear`, `mayusculas`…)
- [ ] Modo «frase libre»: escribir español natural y mostrar la traducción formal
      antes de ejecutar (con confirmación)
- [ ] Archivos con `importar`
- [ ] Compilador a Python/JavaScript

## Licencia

[MIT](LICENSE) — hecho con ❤️ y español.