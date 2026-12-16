from __future__ import annotations

import argparse
import math
import operator
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any
from typing import Self

################ Lispy: Scheme Interpreter in Python
## (c) Peter Norvig, 2010-16; See http://norvig.com/lispy.html


################ Utils


def trap[T](fn: Callable[[], T]) -> tuple[T, None] | tuple[None, Exception]:
    "Run fn, return (result, None) unless exception, then (None, exception)."
    try:
        return (fn(), None)

    except Exception as e:  # noqa: BLE001
        return (None, e)


################ Types


class Symbol(str):
    "A Lisp Symbol is implemented as a Python str"


class Procedure:
    "A user-defined Scheme procedure."

    def __init__(self, parms: Any, body: Any, env: Env):
        self.parms, self.body, self.env = parms, body, env

    def __call__(self, *args: Value) -> Value:
        expected = len(self.parms)
        if len(args) != expected:
            noun = "argument" if expected == 1 else "arguments"
            raise TypeError(f"lambda: expected {expected} {noun}, got {len(args)}")
        return eval(self.body, Env(self.parms, args, self.env))


type Value = int | float | Symbol | list[Value] | Callable[..., Value] | Procedure


################ Parsing: parse, tokenize, and read_from_tokens


class _IncompleteExpression(SyntaxError):
    pass


def parse(program: str) -> Value:
    "Read exactly one Scheme expression from a string."
    tokens = tokenize(program)
    expression, end = _read_expression(tokens, 0)
    if end != len(tokens):
        raise SyntaxError("trailing tokens after expression")
    return expression


def parse_many(program: str) -> list[Value]:
    "Read all Scheme expressions from a string, in source order."
    tokens = tokenize(program)
    expressions = []
    index = 0
    while index < len(tokens):
        expression, index = _read_expression(tokens, index)
        expressions.append(expression)
    return expressions


def tokenize(s: str) -> list[str]:
    "Convert a string into a list of tokens."
    return s.replace("(", " ( ").replace(")", " ) ").split()


def read_from_tokens(tokens: list[str]) -> Value:
    "Read one expression, removing its tokens from the input list."
    expression, end = _read_expression(tokens, 0)
    del tokens[:end]
    return expression


def _read_expression(tokens: list[str], start: int) -> tuple[Value, int]:
    stack: list[list[Value]] = []
    for index in range(start, len(tokens)):
        token = tokens[index]
        if token == "(":
            stack.append([])
            continue
        if token == ")":
            if not stack:
                raise SyntaxError("unexpected )")
            expression = stack.pop()
        else:
            expression = atom(token)
        if not stack:
            return expression, index + 1
        stack[-1].append(expression)

    raise _IncompleteExpression("unexpected EOF while reading")


def atom(token: str) -> Any:
    "Numbers become numbers; every other token is a symbol."
    ret, err = trap(lambda: int(token))
    if err is None:
        return ret

    ret, err = trap(lambda: float(token))
    if err is None:
        return ret

    return Symbol(token)


################ Environments


def standard_env() -> Env:
    "An environment with some Scheme standard procedures."
    env = Env()
    env.update(vars(math))  # sin, cos, sqrt, pi, ...
    env.update(
        {
            "+": operator.add,
            "-": operator.sub,
            "*": operator.mul,
            "/": operator.truediv,
            ">": operator.gt,
            "<": operator.lt,
            ">=": operator.ge,
            "<=": operator.le,
            "=": operator.eq,
            "abs": abs,
            "append": operator.add,
            "apply": lambda proc, args: proc(*args),
            "begin": lambda *x: x[-1],
            "car": lambda x: x[0],
            "cdr": lambda x: x[1:],
            "cons": lambda x, y: [x] + y,
            "eq?": operator.is_,
            "equal?": operator.eq,
            "length": len,
            "list": lambda *x: list(x),
            "list?": lambda x: isinstance(x, list),
            "map": lambda *x: list(map(*x)),
            "max": max,
            "min": min,
            "not": operator.not_,
            "null?": lambda x: x == [],
            "number?": lambda x: (
                isinstance(x, (int, float)) and not isinstance(x, bool)
            ),
            "procedure?": callable,
            "round": round,
            "symbol?": lambda x: isinstance(x, Symbol),
        },
    )
    return env


class Env(dict[str, Any]):
    "An environment: a dict of {'var':val} pairs, with an outer Env."

    def __init__(
        self,
        parms: tuple[str, ...] = (),
        args: tuple[Value, ...] = (),
        outer: Env | None = None,
    ):
        self.update(zip(parms, args))
        self.outer = outer

    def find(self, var: str) -> Self:
        "Find the innermost Env where var appears."
        if var in self:
            return self

        if self.outer is None:
            raise KeyError(var)

        return self.outer.find(var)


global_env = standard_env()


################ Interaction: A REPL


def _print_error(error: Exception) -> None:
    name = "SyntaxError" if isinstance(error, SyntaxError) else type(error).__name__
    print(f"{name}: {error}", file=sys.stderr)


def repl(prompt: str = "lis.py> ") -> None:
    "A prompt-read-eval-print loop with continuation for unfinished expressions."
    try:
        import readline  # noqa: F401
    except ImportError:
        pass  # Line editing is optional.

    lines: list[str] = []
    incomplete: _IncompleteExpression | None = None
    while True:
        try:
            line = input("...> " if lines else prompt)
        except EOFError:
            if incomplete is not None:
                _print_error(incomplete)
            break
        except KeyboardInterrupt:
            break

        if not lines and not line.strip():
            continue
        lines.append(line)
        try:
            expression = parse("\n".join(lines))
        except _IncompleteExpression as error:
            incomplete = error
            continue
        except SyntaxError as error:
            _print_error(error)
        else:
            try:
                print(lispstr(eval(expression)))
            except KeyboardInterrupt:
                break
            except Exception as error:  # noqa: BLE001
                _print_error(error)
        lines.clear()
        incomplete = None


def lispstr(exp: Value) -> str:
    "Convert a Python object back into a Lisp-readable string."
    if isinstance(exp, list):
        return "(" + " ".join(map(lispstr, exp)) + ")"

    return str(exp)


################ eval


def _require_form_arguments(form: list[Value], count: int) -> None:
    actual = len(form) - 1
    if actual != count:
        noun = "argument" if count == 1 else "arguments"
        raise SyntaxError(f"{form[0]}: expected {count} {noun}, got {actual}")


def eval(x: Value, env: Env = global_env) -> Value:
    "Evaluate an expression in an environment."
    if isinstance(x, Symbol):  # variable reference
        return env.find(x)[x]

    elif not isinstance(x, list):  # constant literal
        return x

    elif not x:
        raise SyntaxError("cannot evaluate an empty list")

    elif x[0] == "quote":  # (quote exp)
        _require_form_arguments(x, 1)
        _, exp = x
        return exp

    elif x[0] == "if":  # (if test conseq alt)
        _require_form_arguments(x, 3)
        _, test, conseq, alt = x
        exp = conseq if eval(test, env) else alt
        return eval(exp, env)

    elif x[0] == "define":  # (define var exp)
        _require_form_arguments(x, 2)
        _, var, exp = x
        if not isinstance(var, Symbol):
            raise SyntaxError("can only define symbols")  # noqa: TRY004
        val = eval(exp, env)
        env[var] = val
        return val

    elif x[0] == "set!":  # (set! var exp)
        _require_form_arguments(x, 2)
        _, var, exp = x
        if not isinstance(var, Symbol):
            raise SyntaxError("can only set! symbols")  # noqa: TRY004
        val = eval(exp, env)
        env.find(var)[var] = val
        return val

    elif x[0] == "lambda":  # (lambda (var...) body)
        _require_form_arguments(x, 2)
        _, parms, body = x
        if not isinstance(parms, list) or not all(isinstance(p, Symbol) for p in parms):
            raise SyntaxError("lambda parameters must be a list of symbols")
        if len(parms) != len(set(parms)):
            raise SyntaxError("lambda parameters must be distinct")
        return Procedure(parms, body, env)

    proc = eval(x[0], env)
    if not callable(proc):
        raise TypeError(f"{lispstr(x[0])} is not callable")

    args = [eval(exp, env) for exp in x[1:]]
    return proc(*args)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Lispy interpreter.")
    parser.add_argument("source", nargs="?", help="Lisp file to run, or - for stdin")
    options = parser.parse_args(argv)
    if options.source is None:
        repl()
        return 0

    try:
        program = (
            sys.stdin.read()
            if options.source == "-"
            else Path(options.source).read_text(encoding="utf-8")
        )
        env = standard_env()
        for expression in parse_many(program):
            print(lispstr(eval(expression, env)))
    except Exception as error:  # noqa: BLE001
        _print_error(error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
