# Mini C → Python

This project is a **source-to-source compiler** for a **small C-like language** (“Mini C”), **not** full ISO C. It maps Mini C to readable Python.

## What Mini C includes

- Types: `int`, `void` (for functions with no return value)
- Variables: globals and locals, optional initializer (`int x = 0;`)
- Functions: `int name(int a, int b) { ... }` or `void f(void) { ... }`
- Statements: `;`, `if` / `else`, `while`, `for`, `return`, blocks `{ ... }`
- Expressions: integers, string literals (with escapes like `\n`), identifiers, calls, `=`, arithmetic (`+ - * / %`), comparisons, `&&` `||` `!`
- I/O: `printf` with a small format subset (see `c2py/runtime.py`)

## What is not included (full C)

No preprocessor (`#include`, `#define`), no `struct` / `union` / `enum`, no pointers, no `typedef`, no `switch`, no `goto`, no full `stdio`, and no guarantee of C’s exact evaluation or integer rules.

## Usage

```bash
python -m c2py examples/hello.c -o hello.py
python hello.py
```

Run tests: `python -m pytest tests/`

## Web UI

Install dependencies (`pip install -r requirements.txt`), then from the project root:

```bash
python web/app.py
```

Open http://127.0.0.1:5080 in your browser. Use **Convert to Python** for the translation only, or **Output** to convert and run in one step (program output appears in the right-hand panel).
