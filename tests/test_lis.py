from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import lis

SCRIPT = Path(lis.__file__).resolve()


class ParserTests(unittest.TestCase):
    def test_reads_nested_values(self) -> None:
        result = lis.parse(" \t (1 (2.5 hello) ()) \n")
        self.assertEqual(result, [1, [2.5, "hello"], []])
        self.assertIsInstance(result[1][1], lis.Symbol)

    def test_rejects_incomplete_input(self) -> None:
        for source in ("", "  \n", "(", "(1 (2 3)"):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(
                    SyntaxError,
                    "unexpected EOF",
                ),
            ):
                lis.parse(source)

    def test_rejects_unmatched_and_trailing_tokens(self) -> None:
        for source, message in (
            (")", r"unexpected \)"),
            ("1 2", "trailing tokens"),
            ("(+ 1 2))", "trailing tokens"),
        ):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(
                    SyntaxError,
                    message,
                ),
            ):
                lis.parse(source)

    def test_read_from_tokens_consumes_only_first_form(self) -> None:
        tokens = lis.tokenize("(1 (2)) 3")
        self.assertEqual(lis.read_from_tokens(tokens), [1, [2]])
        self.assertEqual(tokens, ["3"])
        self.assertEqual(lis.read_from_tokens(tokens), 3)
        self.assertEqual(tokens, [])

    def test_parse_many(self) -> None:
        self.assertEqual(lis.parse_many("\t\n "), [])
        self.assertEqual(lis.parse_many("1\n(2 (3)) 4"), [1, [2, [3]], 4])
        with self.assertRaisesRegex(SyntaxError, "unexpected EOF"):
            lis.parse_many("1 (2")


class EvaluatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.env = lis.standard_env()

    def evaluate(self, source: str) -> lis.Value:
        return lis.eval(lis.parse(source), self.env)

    def test_number_predicate(self) -> None:
        for source in ("0", "-2.5"):
            with self.subTest(source=source):
                self.assertIs(self.evaluate(f"(number? {source})"), True)
        for source in (
            "(quote x)",
            "(quote ())",
            "(list 1 2)",
            "(lambda () 0)",
            "(= 1 1)",
        ):
            with self.subTest(source=source):
                self.assertIs(self.evaluate(f"(number? {source})"), False)

    def test_closure_with_lexical_mutation(self) -> None:
        self.evaluate(
            "(define counter (lambda (n)  (lambda () (begin (set! n (+ n 1)) n))))",
        )
        self.evaluate("(define first (counter 0))")
        self.evaluate("(define second (counter 10))")
        self.assertEqual(self.evaluate("(first)"), 1)
        self.assertEqual(self.evaluate("(second)"), 11)
        self.assertEqual(self.evaluate("(first)"), 2)

    def test_if_evaluates_only_the_selected_branch(self) -> None:
        self.assertEqual(self.evaluate("(if (= 1 1) 7 missing)"), 7)
        self.assertEqual(self.evaluate("(if (= 0 1) missing 8)"), 8)

    def test_quoted_empty_list_is_a_value(self) -> None:
        self.assertEqual(self.evaluate("(quote ())"), [])
        self.assertEqual(lis.lispstr(self.evaluate("(quote (a () 2))")), "(a () 2)")
        with self.assertRaisesRegex(SyntaxError, "empty list"):
            self.evaluate("()")

    def test_lambda_arity(self) -> None:
        self.assertEqual(self.evaluate("((lambda () 7))"), 7)
        self.assertEqual(self.evaluate("((lambda (x) x) 7)"), 7)
        for source, actual in (
            ("((lambda (x) x))", 0),
            ("((lambda (x) x) 1 2)", 2),
            ("(apply (lambda (x) x) (list 1 2))", 2),
        ):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(
                    TypeError,
                    f"expected 1 argument, got {actual}",
                ),
            ):
                self.evaluate(source)

    def test_malformed_special_forms(self) -> None:
        for source, message in (
            ("(quote)", "quote: expected 1 argument"),
            ("(if 1 2)", "if: expected 3 arguments"),
            ("(define x 1 2)", "define: expected 2 arguments"),
            ("(define 1 2)", "can only define symbols"),
            ("(set! x)", "set!: expected 2 arguments"),
            ("(set! 1 2)", "can only set! symbols"),
            ("(lambda ())", "lambda: expected 2 arguments"),
            ("(lambda x x)", "list of symbols"),
            ("(lambda (1) 2)", "list of symbols"),
            ("(lambda (x x) x)", "must be distinct"),
        ):
            with (
                self.subTest(source=source),
                self.assertRaisesRegex(
                    SyntaxError,
                    message,
                ),
            ):
                self.evaluate(source)

    def test_non_callable(self) -> None:
        with self.assertRaisesRegex(TypeError, "1 is not callable"):
            self.evaluate("(1 2)")


class CommandLineTests(unittest.TestCase):
    def run_script(
        self,
        *args: str,
        source: str = "",
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), *args],
            input=source,
            capture_output=True,
            encoding="utf-8",
            check=False,
            timeout=10,
        )

    def test_repl_handles_blank_lines_and_continues_after_errors(self) -> None:
        result = self.run_script(source="\n(define x\n  3)\n)\n(+ x 4)\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout,
            "lis.py> lis.py> ...> 3\nlis.py> lis.py> 7\nlis.py> ",
        )
        self.assertEqual(result.stderr, "SyntaxError: unexpected )\n")

    def test_repl_reports_unfinished_input_at_eof(self) -> None:
        result = self.run_script(source="(+ 1\n")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "SyntaxError: unexpected EOF while reading\n")

    def test_reads_a_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "sample.lisp"
            file.write_text("(define 数 3)\n(* 数\n   数)\n", encoding="utf-8")
            result = self.run_script(str(file))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "3\n9\n")
        self.assertEqual(result.stderr, "")

    def test_stdin_script_uses_one_environment_and_no_prompts(self) -> None:
        result = self.run_script("-", source="(define x 2) (+ x 3)\n(quote (x))")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "2\n5\n(x)\n")
        self.assertEqual(result.stderr, "")

    def test_invalid_script_fails_before_evaluation(self) -> None:
        result = self.run_script("-", source="(+ 1 2) (+ 3")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "SyntaxError: unexpected EOF while reading\n")

    def test_runtime_error_stops_script(self) -> None:
        result = self.run_script("-", source="1 (/ 1 0) 2")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "1\n")
        self.assertEqual(result.stderr, "ZeroDivisionError: division by zero\n")

    def test_missing_script_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            result = self.run_script(str(Path(directory) / "missing.lisp"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("FileNotFoundError:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
