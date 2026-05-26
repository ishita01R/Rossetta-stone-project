"""Recursive-descent parser: builds an AST (parse tree) from tokens."""

from __future__ import annotations

from c2py.ast_nodes import (
    AssignExpr,
    BinaryExpr,
    Block,
    BlockStmt,
    CallExpr,
    EmptyStmt,
    ExprStmt,
    ForStmt,
    FunctionDecl,
    IdentExpr,
    IfStmt,
    IntLiteral,
    Param,
    Program,
    ReturnStmt,
    Stmt,
    StringLiteral,
    UnaryExpr,
    VarDecl,
    VarDeclStmt,
    WhileStmt,
)
from c2py.errors import CompileError, SourceLocation
from c2py.tokens import Token, TokenKind


class Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self._tokens = tokens
        self._i = 0

    def parse(self) -> Program:
        decls: list = []
        while not self._check(TokenKind.EOF):
            decls.append(self._parse_external_decl())
        loc = self._peek().location
        return Program(decls, loc)

    # --- top level ---

    def _parse_external_decl(self):
        loc = self._peek().location
        ret = self._parse_type_specifier()
        name_tok = self._expect(TokenKind.IDENT, "expected function or variable name")
        name = name_tok.lexeme
        if self._check(TokenKind.LPAREN):
            if ret == "void" and name == "main":
                pass  # ok
            return self._parse_function_rest(ret, name, loc)
        # global variable
        if ret == "void":
            raise CompileError(
                "invalid variable declaration: `void` is not a variable type",
                location=name_tok.location,
            )
        init = None
        if self._match(TokenKind.ASSIGN):
            init = self._parse_expr()
        self._expect(TokenKind.SEMI, "expected `;` after global variable declaration")
        return VarDecl(ret, name, init, loc)

    def _parse_function_rest(self, ret: str, name: str, loc: SourceLocation | None):
        self._expect(TokenKind.LPAREN, "expected `(` after function name")
        params: list[Param] = []
        if self._check(TokenKind.VOID) and self._peek_ahead(1).kind == TokenKind.RPAREN:
            self._advance()
            self._expect(TokenKind.RPAREN, "expected `)` after `void`")
        elif not self._check(TokenKind.RPAREN):
            while True:
                ploc = self._peek().location
                ptype = self._parse_type_specifier()
                if ptype == "void":
                    raise CompileError(
                        "`void` parameter is only allowed as `void` in empty parameter list",
                        location=ploc,
                    )
                pname = self._expect(TokenKind.IDENT, "expected parameter name")
                params.append(Param(ptype, pname.lexeme, ploc))
                if not self._match(TokenKind.COMMA):
                    break
            self._expect(TokenKind.RPAREN, "expected `)` after parameters")
        else:
            self._advance()
        body = self._parse_block()
        return FunctionDecl(name, ret, params, body, loc)

    def _parse_block(self) -> Block:
        loc = self._peek().location
        self._expect(TokenKind.LBRACE, "expected `{`")
        stmts: list[Stmt] = []
        while not self._check(TokenKind.RBRACE):
            stmts.append(self._parse_stmt())
        self._expect(TokenKind.RBRACE, "expected `}`")
        return Block(stmts, loc)

    def _parse_stmt(self) -> Stmt:
        if self._check(TokenKind.LBRACE):
            return BlockStmt(self._parse_block())

        if self._check(TokenKind.SEMI):
            self._advance()
            return EmptyStmt()

        if self._check(TokenKind.IF):
            return self._parse_if()

        if self._check(TokenKind.WHILE):
            return self._parse_while()

        if self._check(TokenKind.FOR):
            return self._parse_for()

        if self._check(TokenKind.RETURN):
            return self._parse_return()

        if self._check(TokenKind.INT):
            return self._parse_local_var_decl()

        # expr stmt
        expr = self._parse_expr()
        self._expect(TokenKind.SEMI, "expected `;` after expression")
        return ExprStmt(expr)

    def _parse_if(self) -> IfStmt:
        self._expect(TokenKind.IF, "expected `if`")
        self._expect(TokenKind.LPAREN, "expected `(` after `if`")
        cond = self._parse_expr()
        self._expect(TokenKind.RPAREN, "expected `)` after if condition")
        then_b = self._parse_stmt()
        else_b = None
        if self._match(TokenKind.ELSE):
            else_b = self._parse_stmt()
        return IfStmt(cond, then_b, else_b)

    def _parse_while(self) -> WhileStmt:
        self._expect(TokenKind.WHILE, "expected `while`")
        self._expect(TokenKind.LPAREN, "expected `(` after `while`")
        cond = self._parse_expr()
        self._expect(TokenKind.RPAREN, "expected `)` after while condition")
        body = self._parse_stmt()
        return WhileStmt(cond, body)

    def _parse_for(self) -> ForStmt:
        self._expect(TokenKind.FOR, "expected `for`")
        self._expect(TokenKind.LPAREN, "expected `(` after `for`")
        init: VarDecl | None | object = None
        if self._match(TokenKind.SEMI):
            init = None
        elif self._check(TokenKind.INT):
            loc = self._peek().location
            self._advance()
            vname = self._expect(TokenKind.IDENT, "expected variable name in for-init")
            init_expr = None
            if self._match(TokenKind.ASSIGN):
                init_expr = self._parse_expr()
            init = VarDecl("int", vname.lexeme, init_expr, loc)
            self._expect(TokenKind.SEMI, "expected `;` after for-init declaration")
        else:
            init = self._parse_expr()
            self._expect(TokenKind.SEMI, "expected `;` after for-init expression")
        cond = None
        if not self._check(TokenKind.SEMI):
            cond = self._parse_expr()
        self._expect(TokenKind.SEMI, "expected `;` in for loop")
        step = None
        if not self._check(TokenKind.RPAREN):
            step = self._parse_expr()
        self._expect(TokenKind.RPAREN, "expected `)` after for clauses")
        body = self._parse_stmt()
        return ForStmt(init, cond, step, body)

    def _parse_return(self) -> ReturnStmt:
        loc = self._peek().location
        self._expect(TokenKind.RETURN, "expected `return`")
        val = None
        if not self._check(TokenKind.SEMI):
            val = self._parse_expr()
        self._expect(TokenKind.SEMI, "expected `;` after return")
        return ReturnStmt(val, loc)

    def _parse_local_var_decl(self) -> VarDeclStmt:
        loc = self._peek().location
        self._expect(TokenKind.INT, "expected `int`")
        name_tok = self._expect(TokenKind.IDENT, "expected variable name")
        init = None
        if self._match(TokenKind.ASSIGN):
            init = self._parse_expr()
        self._expect(TokenKind.SEMI, "expected `;` after local declaration")
        decl = VarDecl("int", name_tok.lexeme, init, loc)
        return VarDeclStmt(decl)

    # --- expressions (precedence climbing) ---

    def _parse_expr(self):
        return self._parse_assign()

    def _parse_assign(self):
        lhs = self._parse_logical_or()
        if self._match(TokenKind.ASSIGN):
            if not isinstance(lhs, IdentExpr):
                raise CompileError(
                    "left-hand side of assignment must be an identifier",
                    location=lhs.location if hasattr(lhs, "location") else None,
                )
            rhs = self._parse_assign()
            return AssignExpr(lhs.name, rhs, lhs.location)
        return lhs

    def _parse_logical_or(self):
        left = self._parse_logical_and()
        while self._match(TokenKind.OR):
            op = "||"
            right = self._parse_logical_and()
            loc = left.location
            left = BinaryExpr(op, left, right, loc)
        return left

    def _parse_logical_and(self):
        left = self._parse_equality()
        while self._match(TokenKind.AND):
            op = "&&"
            right = self._parse_equality()
            left = BinaryExpr(op, left, right, left.location)
        return left

    def _parse_equality(self):
        left = self._parse_relational()
        while True:
            if self._match(TokenKind.EQ):
                op = "=="
            elif self._match(TokenKind.NE):
                op = "!="
            else:
                break
            right = self._parse_relational()
            left = BinaryExpr(op, left, right, left.location)
        return left

    def _parse_relational(self):
        left = self._parse_additive()
        while True:
            if self._match(TokenKind.LT):
                op = "<"
            elif self._match(TokenKind.LE):
                op = "<="
            elif self._match(TokenKind.GT):
                op = ">"
            elif self._match(TokenKind.GE):
                op = ">="
            else:
                break
            right = self._parse_additive()
            left = BinaryExpr(op, left, right, left.location)
        return left

    def _parse_additive(self):
        left = self._parse_multiplicative()
        while True:
            if self._match(TokenKind.PLUS):
                op = "+"
            elif self._match(TokenKind.MINUS):
                op = "-"
            else:
                break
            right = self._parse_multiplicative()
            left = BinaryExpr(op, left, right, left.location)
        return left

    def _parse_multiplicative(self):
        left = self._parse_unary()
        while True:
            if self._match(TokenKind.STAR):
                op = "*"
            elif self._match(TokenKind.SLASH):
                op = "/"
            elif self._match(TokenKind.MOD):
                op = "%"
            else:
                break
            right = self._parse_unary()
            left = BinaryExpr(op, left, right, left.location)
        return left

    def _parse_unary(self):
        if self._check(TokenKind.NOT):
            loc = self._peek().location
            self._advance()
            return UnaryExpr("!", self._parse_unary(), loc)
        if self._check(TokenKind.MINUS):
            loc = self._peek().location
            self._advance()
            return UnaryExpr("-", self._parse_unary(), loc)
        if self._check(TokenKind.PLUS):
            loc = self._peek().location
            self._advance()
            return UnaryExpr("+", self._parse_unary(), loc)
        return self._parse_postfix()

    def _parse_postfix(self):
        expr = self._parse_primary()
        # calls: ident(...) already handled in primary for ident
        return expr

    def _parse_primary(self):
        if self._check(TokenKind.INTEGER):
            tok = self._expect(TokenKind.INTEGER, "expected integer literal")
            return IntLiteral(int(tok.lexeme), tok.location)
        if self._check(TokenKind.STRING):
            tok = self._expect(TokenKind.STRING, "expected string literal")
            return StringLiteral(tok.lexeme, tok.location)
        if self._check(TokenKind.LPAREN):
            self._advance()
            e = self._parse_expr()
            self._expect(TokenKind.RPAREN, "expected `)` after expression")
            return e
        if self._check(TokenKind.IDENT):
            tok = self._peek()
            name = tok.lexeme
            loc = tok.location
            self._advance()
            if self._match(TokenKind.LPAREN):
                args: list = []
                if not self._check(TokenKind.RPAREN):
                    while True:
                        args.append(self._parse_expr())
                        if not self._match(TokenKind.COMMA):
                            break
                self._expect(TokenKind.RPAREN, "expected `)` after arguments")
                return CallExpr(name, args, loc)
            return IdentExpr(name, loc)
        bad = self._peek()
        raise CompileError(
            f"unexpected token {bad.kind.name} {bad.lexeme!r}",
            location=bad.location,
            hint="expected expression",
        )

    def _parse_type_specifier(self) -> str:
        if self._match(TokenKind.INT):
            return "int"
        if self._match(TokenKind.VOID):
            return "void"
        raise CompileError(
            f"expected type name (`int` or `void`), got {self._peek().kind.name}",
            location=self._peek().location,
        )

    # --- helpers ---

    def _peek(self) -> Token:
        return self._tokens[self._i]

    def _peek_ahead(self, n: int) -> Token:
        j = self._i + n
        if j >= len(self._tokens):
            return self._tokens[-1]
        return self._tokens[j]

    def _advance(self) -> Token:
        t = self._peek()
        if self._i < len(self._tokens) - 1:
            self._i += 1
        return t

    def _check(self, kind: TokenKind) -> bool:
        return self._peek().kind == kind

    def _match(self, kind: TokenKind) -> bool:
        if self._check(kind):
            self._advance()
            return True
        return False

    def _expect(self, kind: TokenKind, message: str) -> Token:
        tok = self._peek()
        if tok.kind != kind:
            raise CompileError(
                f"{message} (got {tok.kind.name} {tok.lexeme!r})",
                location=tok.location,
                hint=f"expected {kind.name}",
            )
        return self._advance()


def parse(tokens: list[Token]) -> Program:
    return Parser(tokens).parse()
