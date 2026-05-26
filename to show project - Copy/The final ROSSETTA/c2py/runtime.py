"""printf helper used by generated Python code."""

from __future__ import annotations


def printf(fmt: str, *args: object) -> None:
    """
    Small printf stand-in: %d, %s, %%, plus plain text.
    Does not add a newline unless the format string ends with one.
    """
    parts: list[str] = []
    i = 0
    arg_i = 0

    while i < len(fmt):
        if fmt[i] == "%" and i + 1 < len(fmt):
            spec = fmt[i + 1]
            if spec == "%":
                parts.append("%")
                i += 2
                continue
            if spec == "d":
                if arg_i >= len(args):
                    raise TypeError("printf: not enough arguments for %d")
                parts.append(str(int(args[arg_i])))
                arg_i += 1
                i += 2
                continue
            if spec == "s":
                if arg_i >= len(args):
                    raise TypeError("printf: not enough arguments for %s")
                parts.append(str(args[arg_i]))
                arg_i += 1
                i += 2
                continue
        parts.append(fmt[i])
        i += 1

    if arg_i != len(args):
        raise TypeError("printf: too many arguments")

    print("".join(parts), end="")
