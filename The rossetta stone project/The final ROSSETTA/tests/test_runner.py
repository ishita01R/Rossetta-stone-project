"""Tests for running generated Python."""

from pathlib import Path

from c2py.pipeline import compile_source
from c2py.runner import run_python_source

ROOT = Path(__file__).resolve().parents[1]


def test_run_hello():
    src = (ROOT / "examples" / "hello.c").read_text(encoding="utf-8")
    py = compile_source(src)
    stdout, stderr, code = run_python_source(py)
    assert code == 0
    assert stderr == ""
    assert stdout.strip() == "7"
