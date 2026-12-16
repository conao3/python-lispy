<p align="center"><img src="docs/assets/banner.png" alt="python-lispy: A Lisp interpreter in Python based on Peter Norvig&#x27;s lis.py" width="880"></p>

<p align="center"><strong>A Lisp interpreter in Python based on Peter Norvig's lis.py</strong></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-lispy" alt="License"></a> <a href="https://github.com/conao3/python-lispy/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-lispy?style=flat" alt="GitHub stars"></a></p>

<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#examples">Examples</a> | <a href="#license">License</a></p>

<h1>python-lispy</h1>

A Lisp interpreter implemented in Python, based on Peter Norvig's classic tutorial [How to Write a (Lisp) Interpreter (in Python)](https://norvig.com/lispy.html). This implementation has been modernized for Python 3.12.

The source is derived from [lis.py](https://norvig.com/lis.py) (as of 2023-12-01).

## Installation

The interpreter requires Python 3.12 or newer and has no runtime dependencies.
You can run `lis.py` directly from the checkout. Poetry is optional for running
the interpreter and is used to install development tools.

## Usage

Start the interactive REPL:

```bash
python3 lis.py
```

Enter one expression at a time. An unfinished expression continues at the
`...>` prompt, so it can span multiple lines. Ctrl-D or Ctrl-C exits.

Run a UTF-8 file or read a script from standard input:

```bash
python3 lis.py program.lisp
printf '(define x 3)\n(* x x)\n' | python3 lis.py -
```

In script mode, expressions share one environment and their results are printed
one per line, with no prompts. A syntax error prevents the script from running;
an evaluation error stops it at the failing expression. Both exit with status 1.

For Python callers, `lis.parse(text)` reads exactly one expression,
`lis.parse_many(text)` reads zero or more, and `lis.eval(expression, env)`
evaluates an expression. Use `lis.standard_env()` to start an independent session.

## Examples

```lisp
$ python3 lis.py
lis.py> (define circle-area (lambda (r) (* pi (* r r))))
<__main__.Procedure object at 0x102ab4f20>
lis.py> (circle-area 3)
28.274333882308138
lis.py> (define fact (lambda (n) (if (<= n 1) 1 (* n (fact (- n 1))))))
<__main__.Procedure object at 0x102ab7950>
lis.py> (fact 10)
3628800
lis.py> (fact 100)
93326215443944152681699238856266700490715968264381621468592963895217599993229915608941463976156518286253697920827223758251185210916864000000000000000000000000
lis.py> (circle-area (fact 10))
41369087205782.695
lis.py> (define first car)
<function standard_env.<locals>.<lambda> at 0x102ac8400>
lis.py> (define rest cdr)
<function standard_env.<locals>.<lambda> at 0x102ac85e0>
lis.py> (define count (lambda (item L) (if L (+ (equal? item (first L)) (count item (rest L))) 0)))
<__main__.Procedure object at 0x102ad8320>
lis.py> (count 0 (list 0 1 2 3 0 0))
3
lis.py> (count (quote the) (quote (the more the merrier the bigger the better)))
4
lis.py> (define twice (lambda (x) (* 2 x)))
<__main__.Procedure object at 0x102ad98b0>
lis.py> (twice 5)
10
lis.py> (define repeat (lambda (f) (lambda (x) (f (f x)))))
<__main__.Procedure object at 0x102a7f8f0>
lis.py> ((repeat twice) 10)
40
lis.py> ((repeat (repeat twice)) 10)
160
lis.py> ((repeat (repeat (repeat twice))) 10)
2560
lis.py> ((repeat (repeat (repeat (repeat twice)))) 10)
655360
lis.py> (pow 2 16)
65536.0
lis.py> (define fib (lambda (n) (if (< n 2) 1 (+ (fib (- n 1)) (fib (- n 2))))))
<__main__.Procedure object at 0x102ad9670>
lis.py> (define range (lambda (a b) (if (= a b) (quote ()) (cons a (range (+ a 1) b)))))
<__main__.Procedure object at 0x102ad8e00>
lis.py> (range 0 10)
(0 1 2 3 4 5 6 7 8 9)
lis.py> (map fib (range 0 10))
(1 1 2 3 5 8 13 21 34 55)
lis.py> (map fib (range 0 20))
(1 1 2 3 5 8 13 21 34 55 89 144 233 377 610 987 1597 2584 4181 6765)
```

## Development

Run the standard-library test suite with no additional dependencies:

```bash
python3 -m unittest discover -s tests -v
```

To install and run the repository's pre-commit hooks:

```bash
poetry install
poetry run pre-commit install
poetry run pre-commit run --all-files
```

## License

The original article does not specify a license. Please contact us if there are any concerns.

All modifications made in this repository are released under the Apache-2.0 license.
