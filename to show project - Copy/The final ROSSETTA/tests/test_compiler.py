"""Golden and error tests for the C→Python pipeline."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _compile(src: str) -> str:
    from c2py.pipeline import compile_source

    return compile_source(src)


def test_lexer_integer_and_op():
    from c2py.lexer import tokenize
    from c2py.tokens import TokenKind

    t = tokenize("1 + 2")
    kinds = [x.kind for x in t[:-1]]  # drop EOF
    assert kinds == [TokenKind.INTEGER, TokenKind.PLUS, TokenKind.INTEGER]


def test_parse_simple_main():
    from c2py.lexer import tokenize
    from c2py.parser import parse
    from c2py.ast_nodes import FunctionDecl, ReturnStmt, IntLiteral

    src = """
    int main(void) {
        return 0;
    }
    """
    prog = parse(tokenize(src))
    assert len(prog.decls) == 1
    fn = prog.decls[0]
    assert isinstance(fn, FunctionDecl)
    assert fn.name == "main"
    assert fn.return_type == "int"
    assert len(fn.body.stmts) == 1
    st = fn.body.stmts[0]
    assert isinstance(st, ReturnStmt)
    assert isinstance(st.value, IntLiteral)
    assert st.value.value == 0


def test_semantic_undeclared():
    from c2py.errors import CompileError
    from c2py.lexer import tokenize
    from c2py.parser import parse
    from c2py.semantic import analyze

    src = """
    int main(void) {
        return x;
    }
    """
    prog = parse(tokenize(src))
    with pytest.raises(CompileError) as ei:
        analyze(prog)
    assert "undeclared" in str(ei.value).lower()


def test_fib_end_to_end():
    src = (ROOT / "examples" / "fib.c").read_text(encoding="utf-8")
    py = _compile(src)
    ns: dict = {"__name__": "fib"}
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    exec(compile(py, "<fib>", "exec"), ns)
    # capture print from printf
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        ns["__name__"] = "__main__"
        ns["main"]()
    assert buf.getvalue().strip() == "55"


def test_cli(tmp_path):
    fib_c = ROOT / "examples" / "fib.c"
    out_py = tmp_path / "out.py"
    r = subprocess.run(
        [sys.executable, "-m", "c2py", str(fib_c), "-o", str(out_py)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    text = out_py.read_text(encoding="utf-8")
    assert "def fib" in text
    assert "from c2py.runtime import printf" in text
