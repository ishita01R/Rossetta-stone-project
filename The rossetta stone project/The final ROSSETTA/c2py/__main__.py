"""Command line: python -m c2py input.c [-o out.py]"""

from __future__ import annotations

import argparse
import sys

from c2py.pipeline import compile_source_with_errors


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Translate Mini C (a small C-like language) into Python.",
    )
    parser.add_argument("input", help="Path to a .c file")
    parser.add_argument(
        "-o",
        "--output",
        help="Write Python here (default: print to the terminal)",
    )
    args = parser.parse_args()

    try:
        with open(args.input, encoding="utf-8") as f:
            source = f.read()
    except OSError as e:
        print(f"c2py: cannot read {args.input!r}: {e}", file=sys.stderr)
        sys.exit(1)

    python_code, err = compile_source_with_errors(source)
    if err:
        print(err, file=sys.stderr)
        sys.exit(1)

    assert python_code is not None

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(python_code)
        except OSError as e:
            print(f"c2py: cannot write {args.output!r}: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(python_code, end="")


if __name__ == "__main__":
    main()
