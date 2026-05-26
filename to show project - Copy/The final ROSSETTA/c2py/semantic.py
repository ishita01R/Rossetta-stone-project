"""Semantic analysis: symbol tables, scopes, and C→logical Python mapping checks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

import c2py.ast_nodes as ast
from c2py.errors import CompileError, SourceLocation


class SymbolKind(Enum):
    VAR = auto()
    FUNCTION = auto()
    BUILTIN = auto()


@dataclass
class Symbol:
    kind: SymbolKind
    type: str  # "int" | "void" for functions as return type
    arity: int | None = None  # for functions


BUILTINS: dict[str, Symbol] = {
    "printf": Symbol(SymbolKind.BUILTIN, "void", arity=-1),  # variadic
}


class SemanticAnalyzer:
    def __init__(self) -> None:
        self._scopes: list[dict[str, Symbol]] = []
        self._functions: dict[str, ast.FunctionDecl] = {}
        self._current_return_type: str | None = None

    def analyze(self, program: ast.Program) -> None:
        self._scopes = [dict(BUILTINS)]
        self._functions = {}
        # first pass: register globals and function signatures
        for decl in program.decls:
            if isinstance(decl, ast.VarDecl):
                if decl.name in self._functions:
                    raise CompileError(
                        f"`{decl.name}` conflicts with a function declaration",
                        location=decl.location,
                    )
                self._declare_global_var(decl)
            elif isinstance(decl, ast.FunctionDecl):
                if decl.name in self._scopes[0]:
                    raise CompileError(
                        f"redefinition of `{decl.name}`",
                        location=decl.location,
                    )
                if decl.name in self._functions:
                    raise CompileError(
                        f"redefinition of function `{decl.name}`",
                        location=decl.location,
                    )
                self._functions[decl.name] = decl
                sym = Symbol(SymbolKind.FUNCTION, decl.return_type, arity=len(decl.params))
                self._scopes[0][decl.name] = sym
        # second pass: function bodies
        for decl in program.decls:
            if isinstance(decl, ast.FunctionDecl):
                self._analyze_function(decl)

    def _declare_global_var(self, decl: ast.VarDecl) -> None:
        self._declare_in_current_scope(
            decl.name,
            Symbol(SymbolKind.VAR, decl.type),
            decl.location,
        )
        if decl.init is not None:
            self._analyze_expr(decl.init)

    def _declare_in_current_scope(
        self, name: str, sym: Symbol, loc: SourceLocation | None
    ) -> None:
        if name in self._scopes[-1]:
            raise CompileError(f"redefinition of `{name}`", location=loc)
        self._scopes[-1][name] = sym

    def _push_scope(self) -> None:
        self._scopes.append({})

    def _pop_scope(self) -> None:
        self._scopes.pop()

    def _lookup(self, name: str) -> Symbol | None:
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def _analyze_function(self, fn: ast.FunctionDecl) -> None:
        self._current_return_type = fn.return_type
        self._push_scope()
        for p in fn.params:
            self._declare_in_current_scope(
                p.name,
                Symbol(SymbolKind.VAR, p.type),
                p.location,
            )
        self._analyze_block(fn.body, is_function_body=True)
        self._pop_scope()
        self._current_return_type = None

    def _analyze_block(self, block: ast.Block, *, is_function_body: bool = False) -> None:
        if not is_function_body:
            self._push_scope()
        for st in block.stmts:
            self._analyze_stmt(st)
        if not is_function_body:
            self._pop_scope()

    def _analyze_stmt(self, stmt: ast.Stmt) -> None:
        if isinstance(stmt, ast.VarDeclStmt):
            d = stmt.decl
            self._declare_in_current_scope(
                d.name,
                Symbol(SymbolKind.VAR, d.type),
                d.location,
            )
            if d.init is not None:
                self._analyze_expr(d.init)
        elif isinstance(stmt, ast.ExprStmt):
            self._analyze_expr(stmt.expr)
        elif isinstance(stmt, ast.EmptyStmt):
            return
        elif isinstance(stmt, ast.IfStmt):
            self._analyze_expr(stmt.condition)
            self._analyze_stmt(stmt.then_branch)
            if stmt.else_branch is not None:
                self._analyze_stmt(stmt.else_branch)
        elif isinstance(stmt, ast.WhileStmt):
            self._analyze_expr(stmt.condition)
            self._analyze_stmt(stmt.body)
        elif isinstance(stmt, ast.ForStmt):
            self._push_scope()
            if isinstance(stmt.init, ast.VarDecl):
                self._declare_in_current_scope(
                    stmt.init.name,
                    Symbol(SymbolKind.VAR, stmt.init.type),
                    stmt.init.location,
                )
                if stmt.init.init is not None:
                    self._analyze_expr(stmt.init.init)
            elif stmt.init is not None:
                self._analyze_expr(stmt.init)
            if stmt.condition is not None:
                self._analyze_expr(stmt.condition)
            if stmt.step is not None:
                self._analyze_expr(stmt.step)
            self._analyze_stmt(stmt.body)
            self._pop_scope()
        elif isinstance(stmt, ast.ReturnStmt):
            rt = self._current_return_type
            if rt is None:
                raise CompileError("`return` outside function", location=stmt.location)
            if rt == "void":
                if stmt.value is not None:
                    raise CompileError(
                        "`void` function cannot return a value",
                        location=stmt.location,
                    )
            else:
                if stmt.value is None:
                    raise CompileError(
                        "non-void function must return a value",
                        location=stmt.location,
                    )
                self._analyze_expr(stmt.value)
        elif isinstance(stmt, ast.BlockStmt):
            self._analyze_block(stmt.block)
        else:
            raise CompileError("internal error: unknown statement type")

    def _analyze_expr(self, expr: ast.Expr) -> None:
        if isinstance(expr, (ast.IntLiteral, ast.StringLiteral)):
            return
        if isinstance(expr, ast.IdentExpr):
            sym = self._lookup(expr.name)
            if sym is None:
                raise CompileError(
                    f"undeclared identifier `{expr.name}`",
                    location=expr.location,
                )
            return
        if isinstance(expr, ast.BinaryExpr):
            self._analyze_expr(expr.left)
            self._analyze_expr(expr.right)
            return
        if isinstance(expr, ast.UnaryExpr):
            self._analyze_expr(expr.operand)
            return
        if isinstance(expr, ast.AssignExpr):
            sym = self._lookup(expr.name)
            if sym is None:
                raise CompileError(
                    f"undeclared identifier `{expr.name}`",
                    location=expr.location,
                )
            if sym.kind != SymbolKind.VAR:
                raise CompileError(
                    f"assignment target must be a variable, not `{expr.name}`",
                    location=expr.location,
                )
            self._analyze_expr(expr.value)
            return
        if isinstance(expr, ast.CallExpr):
            sym = self._lookup(expr.name)
            if sym is None:
                raise CompileError(
                    f"undeclared function `{expr.name}`",
                    location=expr.location,
                )
            if sym.kind == SymbolKind.BUILTIN:
                for a in expr.args:
                    self._analyze_expr(a)
                return
            if sym.kind != SymbolKind.FUNCTION:
                raise CompileError(
                    f"`{expr.name}` is not callable",
                    location=expr.location,
                )
            fn = self._functions.get(expr.name)
            if fn is None:
                raise CompileError(
                    f"unknown function `{expr.name}`",
                    location=expr.location,
                )
            if sym.arity != len(expr.args):
                raise CompileError(
                    f"wrong number of arguments to `{expr.name}` "
                    f"(expected {sym.arity}, got {len(expr.args)})",
                    location=expr.location,
                )
            for a in expr.args:
                self._analyze_expr(a)
            return
        raise CompileError("internal error: unknown expression type")


def analyze(program: ast.Program) -> None:
    SemanticAnalyzer().analyze(program)
