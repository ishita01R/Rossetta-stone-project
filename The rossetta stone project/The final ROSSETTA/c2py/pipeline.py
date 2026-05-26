"""Compile Mini C source to Python in one pass."""

from __future__ import annotations

from c2py.emit import emit
from c2py.errors import CompileError
from c2py.lexer import tokenize
from c2py.parser import parse
from c2py.semantic import analyze


def compile_source(source: str) -> str:
    """Return Python source for the given Mini C program."""
    tokens = tokenize(source)
    tree = parse(tokens)
    analyze(tree)
    return emit(tree)


def compile_source_with_errors(source: str) -> tuple[str | None, str | None]:
    """
    Same as compile_source, but never raises.
    On success: (python_code, None). On failure: (None, formatted error text).
    """
    lines = source.splitlines()
    try:
        tokens = tokenize(source)
        tree = parse(tokens)
        analyze(tree)
        return emit(tree), None
    except CompileError as e:
        return None, e.format(lines)
