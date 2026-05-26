"""Break Mini C source into tokens (words, numbers, operators, and so on)."""

from __future__ import annotations

from c2py.errors import CompileError, SourceLocation
from c2py.tokens import KEYWORDS, Token, TokenKind


class Lexer:
    def __init__(self, source: str) -> None:
        self.src = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.out: list[Token] = []

    def tokenize(self) -> list[Token]:
        self.out = []
        while self.pos < len(self.src):
            self.skip_space_and_comments()
            if self.pos >= len(self.src):
                break
            self.out.append(self.next_token())
        self.out.append(Token(TokenKind.EOF, "", self.line, self.col))
        return self.out

    def skip_space_and_comments(self) -> None:
        while self.pos < len(self.src):
            ch = self.src[self.pos]
            if ch in " \t\r":
                self.advance()
            elif ch == "\n":
                self.advance_line()
            elif ch == "/" and self.peek(1) == "/":
                while self.pos < len(self.src) and self.src[self.pos] != "\n":
                    self.advance()
            elif ch == "/" and self.peek(1) == "*":
                self.advance()
                self.advance()
                while self.pos + 1 < len(self.src):
                    if self.src[self.pos] == "*" and self.peek(1) == "/":
                        self.advance()
                        self.advance()
                        break
                    if self.src[self.pos] == "\n":
                        self.advance_line()
                    else:
                        self.advance()
                else:
                    loc = SourceLocation(self.line, self.col)
                    raise CompileError("unterminated block comment", location=loc)
            else:
                break

    def next_token(self) -> Token:
        start_line, start_col = self.line, self.col
        ch = self.src[self.pos]

        if ch.isalpha() or ch == "_":
            return self.read_name(start_line, start_col)
        if ch.isdigit():
            return self.read_number(start_line, start_col)
        if ch == '"':
            return self.read_string(start_line, start_col)

        pair = ch + self.peek(1)
        doubles = {
            "==": TokenKind.EQ,
            "!=": TokenKind.NE,
            "<=": TokenKind.LE,
            ">=": TokenKind.GE,
            "&&": TokenKind.AND,
            "||": TokenKind.OR,
        }
        if pair in doubles:
            return self.take_two(doubles[pair], pair, start_line, start_col)

        singles = {
            "+": TokenKind.PLUS,
            "-": TokenKind.MINUS,
            "*": TokenKind.STAR,
            "/": TokenKind.SLASH,
            "%": TokenKind.MOD,
            "<": TokenKind.LT,
            ">": TokenKind.GT,
            "=": TokenKind.ASSIGN,
            ";": TokenKind.SEMI,
            ",": TokenKind.COMMA,
            "(": TokenKind.LPAREN,
            ")": TokenKind.RPAREN,
            "{": TokenKind.LBRACE,
            "}": TokenKind.RBRACE,
        }
        if ch == "!":
            self.advance()
            return Token(TokenKind.NOT, "!", start_line, start_col)
        if ch in singles:
            kind = singles[ch]
            self.advance()
            return Token(kind, ch, start_line, start_col)

        loc = SourceLocation(start_line, start_col)
        raise CompileError(f"unexpected character {ch!r}", location=loc)

    def take_two(self, kind: TokenKind, text: str, line: int, col: int) -> Token:
        self.advance()
        self.advance()
        return Token(kind, text, line, col)

    def read_name(self, start_line: int, start_col: int) -> Token:
        start = self.pos
        while self.pos < len(self.src) and (
            self.src[self.pos].isalnum() or self.src[self.pos] == "_"
        ):
            self.advance()
        text = self.src[start : self.pos]
        kind = KEYWORDS.get(text, TokenKind.IDENT)
        return Token(kind, text, start_line, start_col)

    def read_number(self, start_line: int, start_col: int) -> Token:
        start = self.pos
        while self.pos < len(self.src) and self.src[self.pos].isdigit():
            self.advance()
        text = self.src[start : self.pos]
        return Token(TokenKind.INTEGER, text, start_line, start_col)

    def read_string(self, start_line: int, start_col: int) -> Token:
        self.advance()  # opening quote
        chars: list[str] = []
        while self.pos < len(self.src) and self.src[self.pos] != '"':
            ch = self.src[self.pos]
            if ch == "\n":
                loc = SourceLocation(start_line, start_col)
                raise CompileError("newline in string literal", location=loc)
            if ch == "\\":
                self.advance()
                if self.pos >= len(self.src):
                    loc = SourceLocation(start_line, start_col)
                    raise CompileError("unterminated string literal", location=loc)
                esc = self.src[self.pos]
                self.advance()
                escapes = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "0": "\0"}
                chars.append(escapes.get(esc, esc))
                continue
            self.advance()
            chars.append(ch)
        if self.pos >= len(self.src) or self.src[self.pos] != '"':
            loc = SourceLocation(start_line, start_col)
            raise CompileError("unterminated string literal", location=loc)
        self.advance()  # closing quote
        return Token(TokenKind.STRING, "".join(chars), start_line, start_col)

    def peek(self, ahead: int) -> str:
        j = self.pos + ahead
        if j >= len(self.src):
            return ""
        return self.src[j]

    def advance(self) -> None:
        if self.pos >= len(self.src):
            return
        ch = self.src[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1

    def advance_line(self) -> None:
        if self.pos < len(self.src) and self.src[self.pos] == "\n":
            self.pos += 1
            self.line += 1
            self.col = 1


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()
