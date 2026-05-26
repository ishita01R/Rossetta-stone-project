"""Compile-time errors with line and column when we know them."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SourceLocation:
    line: int
    column: int

    def __str__(self) -> str:
        return f"{self.line}:{self.column}"


class CompileError(Exception):
    """Lexer, parser, or type checker found something wrong."""

    def __init__(
        self,
        message: str,
        *,
        location: SourceLocation | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.location = location
        self.hint = hint

    def format(self, source_lines: list[str] | None = None) -> str:
        if self.location is not None:
            lines = [f"{self.location}: error: {self.message}"]
            if source_lines is not None:
                idx = self.location.line - 1
                if 0 <= idx < len(source_lines):
                    src_line = source_lines[idx]
                    lines.append(f"  {src_line}")
                    caret = " " * (self.location.column - 1) + "^"
                    lines.append(f"  {caret}")
        else:
            lines = [f"error: {self.message}"]

        if self.hint:
            lines.append(f"  note: {self.hint}")
        return "\n".join(lines)
