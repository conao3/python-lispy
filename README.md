<p align="center"><img src="docs/assets/banner.png" alt="lispy: A Lisp interpreter in Python based on Peter Norvig&#x27;s lis.py" width="880"></p>
<p align="center"><strong>A Lisp interpreter in Python based on Peter Norvig's lis.py</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-lispy" alt="License"></a> <a href="https://github.com/conao3/python-lispy/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-lispy?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#examples">Examples</a> | <a href="#license">License</a></p>

`lispy` is a single-file Lisp interpreter (`lis.py`) for Python 3.12+ with zero runtime dependencies, adapted from Peter Norvig's `lis.py`. It adds a multiline REPL, script and stdin execution, and a clean Python embedding API while keeping the entire implementation self-contained.

## Installation

Clone the repository and run `lis.py` directly with Python 3.12+:

```bash
git clone https://github.com/conao3/python-lispy.git
cd python-lispy
python3 lis.py
```

## Usage

Run interactively, execute a `.lisp` file, or pipe expressions over standard input:

```bash
# Interactive multiline REPL
python3 lis.py

# Execute a script file
python3 lis.py program.lisp

# Evaluate from stdin
echo '(+ 1 2 3)' | python3 lis.py
```

## Examples

### REPL Session

```lisp
lis.py> (define fact
          (lambda (n)
            (if (<= n 1) 1 (* n (fact (- n 1))))))
lis.py> (fact 5)
120
```

### Python API

Import `lis` directly to parse and evaluate Lisp expressions inside Python:

```python
import lis

env = lis.standard_env()
for expr in lis.parse_many("(define r 10) (* pi (* r r))"):
    result = lis.eval(expr, env)

print(result)  # 314.1592653589793
```

Available helpers:

- `lis.parse(program)`: parses a single S-expression string into an AST.
- `lis.parse_many(program)`: parses multiple top-level S-expressions.
- `lis.eval(x, env)`: evaluates an expression in the given environment.
- `lis.standard_env()`: builds a fresh environment populated with built-in math and list procedures.

## License

Repository modifications by `conao3` are licensed under the Apache License 2.0. See [LICENSE](LICENSE) for details. Derived from Peter Norvig's `lis.py`.
