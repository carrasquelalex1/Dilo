# Dilo

![Pruebas](https://github.com/carrasquelalex1/Dilo/actions/workflows/tests.yml/badge.svg)

**Dilo** es un lenguaje de programación con **gramática controlada en español**.
Escribes instrucciones en español con una sintaxis fija y sin ambigüedad, y Dilo
lo ejecuta:

```dilo
sea caso = 20

si caso es mayor que 19 entonces
    decir "caso vale " + caso
sino
    decir "caso no es mayor que 19"
fin
```

> **Estado: v0.3.5 (pre-alpha).** Es un prototipo funcional hecho para aprender y
> divertirse. La gramática crecerá con cada versión; puede cambiar sin aviso.

## Características

- 🔤 **Palabras en español**: `sea`, `variable`, `constante`, `si`, `sino`, `entonces`,
  `mientras`, `para cada … en …`, `repetir … veces`, `romper`, `continuar`, `hacer`,
  `decir`, `funcion`, `devolver`, `fin`, `y`, `o`, `no`, `verdadero`, `falso`.
- 🧠 **Sin tildes ni mayúsculas obligatorias**: `ES MAYOR QUE`, `es mayor que` y
  `es más que` valen lo mismo.
- ⚖️ **Comparaciones naturales**: `es mayor que`, `es menor que`, `es igual a`,
  `es diferente de`, `es mayor o igual que`… (también `>`, `<`, `>=`, `<=`, `==`, `!=`).
- 🛡️ **Constantes de verdad**: al declararlas y al leerlas se copian listas y
  diccionarios anidados, así que ningún alias ni parámetro puede mutarlas.
- 🐞 **Errores en español con número de línea**:
  `✗ No conozco la variable «caso» (línea 3)`.
- 🩺 **Diagnósticos que ayudan**: sugerencias cuando te equivocas de nombre
  (`✗ No conozco la variable «csao». ¿Quisiste decir «caso»?`), el fragmento del
  código marcado cuando ejecutas un archivo, bloques vacíos detectados al instante,
  y ningún traceback de Python: la recursión infinita se detiene con un mensaje claro.
- ⚡ **Cortocircuito de verdad**: en `x != 0 y 10 / x > 2`, si `x` es 0 no se evalúa
  la división.
- 🗂️ **Diccionarios y rebanadas**: `{"nombre": "Ana", "edad": 34}`, `texto[0:4]`,
  `lista[1:3]`, con `claves`, `valores` y `tiene`.
- 🛑 **Límites explícitos**: condiciones y lógica exigen `verdadero`/`falso`,
  `+` no mezcla tipos en silencio y los bucles infinitos se cortan con un
  mensaje claro.
- 🪶 **Cero dependencias**: solo Python 3.10+.

## Instalación

```bash
git clone https://github.com/carrasquelalex1/Dilo.git
cd Dilo
pip install -e .        # deja el comando `dilo` disponible
```

Sin instalar, también funciona así:

```bash
python -m dilo run examples/caso.dilo
```

## Uso

```bash
dilo run examples/caso.dilo   # ejecuta un archivo
dilo check examples/caso.dilo # valida sintaxis y estructura sin ejecutar
dilo examples/hola.dilo       # atajo: archivo directo
dilo repl                     # intérprete interactivo
dilo --version
```

`dilo check` detecta errores de sintaxis, uso de `devolver`/`romper`/
`continuar` fuera de lugar y violaciones de constantes, sin correr el programa.
La gramática formal está en [GRAMMAR.md](GRAMMAR.md).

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

## Gramática

Resumen de sintaxis; la especificación formal en EBNF está en
[GRAMMAR.md](GRAMMAR.md).

| Construcción | Ejemplo |
|---|---|
| Variable | `sea caso = 20` o `variable caso = 20` · reasignar: `caso = 21` |
| Constante | `sea constante PI = 3.14` (también `variable constante …`; no puede cambiar) |
| Condición | `si caso es mayor que 19 entonces … sino … fin` |
| Bucle | `mientras cuenta <= 5 hacer … fin` |
| Para cada | `para cada fruta en frutas hacer … fin` (también sobre textos) |
| Repetir | `repetir 3 veces hacer … fin` |
| Lista | `sea frutas = ["pera", "manzana"]` · acceso `frutas[0]` · asignar `frutas[0] = "uvas"` |
| Diccionario | `sea persona = {"nombre": "Ana", "edad": 34}` · `persona["nombre"]` · `persona["ciudad"] = "Maracay"` (claves: textos) |
| Rebanada | `texto[0:4]`, `texto[:4]`, `texto[5:]`, `texto[:]`, `lista[1:3]` (devuelve copia) |
| Romper / continuar | `romper` sale del bucle actual · `continuar` salta a la siguiente vuelta |
| Decir | `decir "hola"` (alias: `mostrar`, `imprimir`) |
| Función | `sea funcion doble(n) devolver n * 2 fin` (también `funcion …` a secas) |
| Booleanos | `verdadero`, `falso`, `y`, `o`, `no` |
| Comparaciones | `es mayor que`, `es menor o igual que`, `es diferente de`… y también se encadenan: `1 < x < 10` |
| Aritmética | `+  -  *  /` solo con números; `+` también une dos textos (`/` siempre da decimal; se imprime entero si es entero) |
| Texto | `"asdf"` o `'asdf'`; para juntar texto con otro valor, usa `texto(x)`: `"total: " + texto(5)` |
| Comentarios | `# …` o `// …` |
| Builtins | `longitud` (textos, listas y diccionarios), `claves`, `valores`, `tiene`, `absoluto`, `redondear`, `mayusculas`, `minusculas`, `texto` |

En una **condición**, `=` significa «igual a» (como en `si caso = 20`).
Para asignar fuera de una condición usa `sea` o `nombre = valor` al inicio de línea.

### Alcance de las variables

- `sea x = …` **declara** `x` en el bloque o función actual (si ya existía ahí, la
  reemplaza; dentro de una función no toca la `x` de afuera).
- `x = …` **cambia** la variable donde ya exista (busca en el bloque actual y luego
  hacia afuera); si no existe, la crea ahí. Por eso un acumulador dentro de
  `para cada` o de una función sí modifica el `total` de afuera.
- La variable de `para cada x en …` es temporal: existe durante el bucle y al
  terminar se restaura la que hubiera afuera (si existía). El cuerpo del bucle
  comparte el entorno, igual que `si`, `mientras` y `repetir`.
- Una constante no se puede reasignar ni modificar por índice (`lista[0] = …`).
  Además, al declararla y cada vez que se lee se copian las listas y
  diccionarios anidados: si la pasas a otra variable o a una función, los
  cambios hechos ahí no la afectan. En un ámbito interno (función, parámetro o
  bucle) puedes usar el mismo nombre para una variable local; la constante de
  afuera no cambia.
- Las funciones se pueden definir y llamar dentro de otras funciones (ven las
  variables del lugar donde se crearon).

### Tipos y límites

- `si`, `mientras`, `no`, `y` y `o` exigen `verdadero` o `falso`: un número o un
  texto vacío ya no cuentan como verdadero.
- `+` solo suma números o une textos; mezclarlos da error. Para formar frases
  con números u otros valores, convierte primero con `texto(valor)`.
- Cada ejecución tiene un tope de 100.000 instrucciones
  (`LIMITE_PASOS` en `dilo/interpreter.py`): si se supera, Dilo se detiene con
  «Demasiadas instrucciones (¿un bucle no termina?)» en vez de colgarse.

## Ejemplos

En `examples/`:

- `hola.dilo` — el clásico.
- `caso.dilo` — el ejemplo que originó el lenguaje.
- `contador.dilo` — bucle `mientras`.
- `factorial.dilo` — recursión con `funcion`/`devolver`.
- `constantes.dilo` — `sea constante`, `variable` y `sea funcion`.
- `listas.dilo` — listas, `para cada`, `repetir` y builtins.
- `diccionario.dilo` — diccionarios, claves, `tiene` y recorrido.
- `rebanadas.dilo` — rebanar textos y listas.
- `romper_continuar.dilo` — salir de un bucle y saltar vueltas.

## Pruebas

```bash
python -m unittest discover -s tests -v
ruff check dilo tests
```

La suite incluye pruebas de conformidad con la gramática
(`tests/test_grammar.py`), del chequeo estático (`tests/test_check.py`) y de
propiedad/fuzz con semilla fija (`tests/test_fuzz.py`): ninguna entrada debe
filtrar una excepción cruda de Python.

## Roadmap (ideas)

- [x] Listas y `para cada`
- [x] `repetir … veces`
- [x] Más builtins (`absoluto`, `redondear`, `mayusculas`…)
- [x] Comparaciones encadenadas (`1 < x < 10`)
- [x] Diccionarios y rebanar textos/listas (`texto[1:3]`)
- [x] `romper` y `continuar` en los bucles
- [ ] Más builtins de textos (`dividir`, `unir`, `reemplazar`)
- [ ] Modo «frase libre»: escribir español natural y mostrar la traducción formal
      antes de ejecutar (con confirmación)
- [ ] Archivos con `importar`
- [ ] Compilador a Python/JavaScript

## Licencia

[MIT](LICENSE) — hecho con ❤️ y español.