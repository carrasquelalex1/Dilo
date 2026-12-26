# Gramática formal de Dilo (v0.3.4)

Especificación de referencia del lenguaje. Todo programa válido en Dilo debe
poder derivarse de `programa` y todo programa derivable debe ser aceptado por
`dilo/lexer.py` + `dilo/parser.py`. Las pruebas de conformidad viven en
`tests/test_grammar.py`.

## 1. Nivel léxico

Las palabras clave **no distinguen mayúsculas ni tildes**: se normalizan con
NFD (se eliminan marcas diacríticas) y se pasan a minúsculas. Los nombres de
variables e identificadores se conservan tal como se escribieron.

| Elemento | Regla |
|---|---|
| Espacios | Espacios, tabuladores y saltos de línea se ignoran fuera de textos |
| Comentario | `#` o `//` hasta el fin de línea |
| Texto | `"…"` o `'…'`; escapes `\n`, `\t`, `\\`, `\"`, `\'`. Un `\` seguido de salto de línea continúa el texto y cuenta esa línea |
| Número | `[0-9]+ ("." [0-9]+)?` |
| Identificador | `[A-Za-z_][A-Za-z0-9_]*` (letras Unicode; `isalnum()`/`_`) |
| Operadores | `== != >= <= = > < + - * / ( ) [ ] { } : ,` |
| Frases de comparación | Una sola palabra clave léxica `COMPARACION`, reconocida en el texto fuente (ver §3) |
| Palabras reservadas | `sea variable constante si sino entonces fin mientras hacer para cada en repetir veces decir mostrar imprimir funcion devolver regresar y o no verdadero falso romper continuar` |

`mostrar` e `imprimir` son aliases léxicos de `decir`; `regresar` lo es de
`devolver`; `variable` lo es de `sea`.

## 2. Sintaxis (EBNF)

```ebnf
programa     := sentencia* ;

sentencia    := declaracion
              | asignacion
              | "si" expresion "entonces" bloque [ "sino" bloque ] cierre["si"]
              | "mientras" expresion "hacer" bloque cierre["mientras"]
              | "para" "cada" NOMBRE "en" expresion "hacer" bloque cierre["para"]
              | "repetir" expresion "veces" "hacer" bloque cierre["repetir"]
              | "devolver" [ expresion ]
              | ("decir" | "mostrar" | "imprimir") expresion
              | "romper"
              | "continuar"
              | expresion ;

declaracion  := ("sea" | "variable") "constante" NOMBRE "=" expresion
              | ("sea" | "variable") "funcion" NOMBRE "(" [ NOMBRE { "," NOMBRE } ] ")" bloque cierre["funcion"]
              | ("sea" | "variable") NOMBRE "=" expresion ;

asignacion   := NOMBRE "=" expresion
              | indexable "=" expresion ;

indexable    := postfijo ;   (* solo Variable, Indexación o Rebanada;
                                asignar a Rebanada o a otro nodo es ErrorSintaxis *)

bloque       := sentencia+ ;  (* no puede quedar vacío *)

cierre[P]    := "fin" [ P ] ; (* P debe estar en la MISMA línea que "fin" *)

expresion    := o ;
o            := y { "o" y } ;
y            := no { "y" no } ;
no           := "no" no | comparacion ;
comparacion  := suma { ( COMPARACION | "==" | "!=" | ">" | ">=" | "<" | "<=" ) suma } ;
suma         := producto { ( "+" | "-" ) producto } ;
producto     := unario { ( "*" | "/" ) unario } ;
unario       := "-" unario | postfijo ;
postfijo     := primario { "[" expresion "]" | "[" [ expresion ] ":" [ expresion ] "]" } ;
primario     := NUMERO
              | TEXTO
              | "verdadero" | "falso"
              | NOMBRE [ "(" [ expresion { "," expresion } ] ")" ]
              | "(" expresion ")"
              | "[" [ expresion { "," expresion } ] "]"
              | "{" [ expresion ":" expresion { "," expresion ":" expresion } ] "}" ;
```

Notas de la gramática:

- `devolver` sin expresión se usa si el siguiente token está en otra línea o
  es `fin`, `sino` o fin de archivo; en la misma línea con un operando, la
  expresión es obligatoria.
- Todas las comparaciones pueden encadenarse (`1 < x < 10`), evaluadas con
  cortocircuito.
- Las claves de un diccionario deben evaluarse a texto (error de tipo en
  ejecución si no).
- El cierre opcional (`fin si`, `fin mientras`, `fin funcion`, `fin para`,
  `fin repetir`) solo es válido cuando la palabra sigue a `fin` en la misma
  línea; si no, se toma como inicio de un nuevo bloque.

## 3. Frases de comparación

Reconocidas como un único token `COMPARACION` antes de tokenizar palabra por
palabra: se consumen palabras completas en la misma línea, con
mayúsculas/tildes/espacios arbitrarios, eligiendo siempre la frase más larga.
Ninguna frase puede casar dentro de un identificador más largo (`es mayoria`,
`es_mayor`, `es mayor2` no son frases).

| Frase | Operador |
|---|---|
| `es igual a`, `es igual que`, `es lo mismo que`, `es igual` | `eq` |
| `es diferente de`, `es distinto de`, `es diferente que`, `es distinto que` | `ne` |
| `es mayor o igual que`, `es mayor o igual a` | `ge` |
| `es menor o igual que`, `es menor o igual a` | `le` |
| `es mayor que`, `es mas que`, `es mayor a`, `es mayor`, `es mas` | `gt` |
| `es menor que`, `es menos que`, `es menor a`, `es menor`, `es menos` | `lt` |

## 4. Semántica que la gramática no expresa

- **Alcance**: `sea`/`variable` declara en el ámbito actual; `x =` modifica la
  variable más cercana o la crea en el ámbito actual. `si`, `mientras`,
  `repetir` y `para cada` comparten entorno; `funcion` crea uno nuevo que ve
  el de su definición. La variable de `para cada` es temporal y se restaura al
  salir.
- **Constantes**: `sea constante` prohíbe reasignación y escritura por índice;
  al declararlas y al leerlas se copian listas y diccionarios anidados, así
  que ningún alias puede mutarlas. Pueden sombrearse en ámbitos internos.
- **Tipos y valores**: tipado dinámico con operaciones de tipos cerrados. `+`
  suma dos números o une dos textos; mezclarlos o usar `verdadero`/`falso` da
  `ErrorTipo`. `si`, `mientras`, `no`, `y` y `o` exigen `verdadero` o `falso`
  (sin «verdades» de Python como `5` o `"hola"`); `y`/`o` mantienen
  cortocircuito.
  `/` devuelve decimal (se imprime entero si es entero) y los enteros exactos
  de división sirven como índice, límite de rebanada y número de `repetir`.
  Los índices son 0-based y las rebanadas no admiten límites negativos; las
  claves de diccionario son textos.
- **Nativos** (sombreables localmente): `longitud`, `claves`, `valores`,
  `tiene`, `absoluto`, `redondear`, `mayusculas`, `minusculas`, `texto`
  (convierte cualquier valor a texto de Dilo, p. ej. `"total: " + texto(5)`).
- **Errores y límites**: siempre en español con número de línea; sin tracebacks
  de Python (la recursión excesiva se convierte en «Demasiada recursión»).
  Cada ejecución permite como máximo `LIMITE_PASOS` (100.000) instrucciones;
  superarlo produce «Demasiadas instrucciones (¿un bucle no termina?)».
- **`dilo check`**: valida sintaxis y errores estáticos seguros (uso de
  `devolver`/`romper`/`continuar` fuera de lugar y violaciones de constantes)
  sin ejecutar el programa. No sustituye a la ejecución: Dilo no tiene
  análisis de tipos ni resolución estática completa de nombres.
