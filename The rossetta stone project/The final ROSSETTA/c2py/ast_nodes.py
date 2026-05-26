"""Abstract syntax tree for the supported C subset (parse tree / IR for semantic pass)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Union

from c2py.errors import SourceLocation


TypeSpec = Literal["int", "void"]


@dataclass
class Program:
    decls: list["ExternalDecl"]
    location: SourceLocation | None = None


@dataclass
class FunctionDecl:
    name: str
    return_type: TypeSpec
    params: list[Param]
    body: Block
    location: SourceLocation | None = None


@dataclass
class Param:
    type: TypeSpec
    name: str
    location: SourceLocation | None = None


@dataclass
class VarDecl:
    type: TypeSpec
    name: str
    init: "Expr | None"
    location: SourceLocation | None = None


@dataclass
class Block:
    stmts: list["Stmt"]
    location: SourceLocation | None = None


@dataclass
class VarDeclStmt:
    decl: VarDecl


@dataclass
class ExprStmt:
    expr: "Expr"


@dataclass
class EmptyStmt:
    """Standalone `;`"""


@dataclass
class IfStmt:
    condition: "Expr"
    then_branch: "Stmt"
    else_branch: "Stmt | None"


@dataclass
class WhileStmt:
    condition: "Expr"
    body: "Stmt"


@dataclass
class ForStmt:
    init: "VarDecl | Expr | None"
    condition: "Expr | None"
    step: "Expr | None"
    body: "Stmt"


@dataclass
class ReturnStmt:
    value: "Expr | None"
    location: SourceLocation | None = None


@dataclass
class BlockStmt:
    block: Block


@dataclass
class BinaryExpr:
    op: str
    left: "Expr"
    right: "Expr"
    location: SourceLocation | None = None


@dataclass
class UnaryExpr:
    op: str
    operand: "Expr"
    location: SourceLocation | None = None


@dataclass
class CallExpr:
    name: str
    args: list["Expr"]
    location: SourceLocation | None = None


@dataclass
class AssignExpr:
    name: str
    value: "Expr"
    location: SourceLocation | None = None


@dataclass
class IdentExpr:
    name: str
    location: SourceLocation | None = None


@dataclass
class IntLiteral:
    value: int
    location: SourceLocation | None = None


@dataclass
class StringLiteral:
    value: str
    location: SourceLocation | None = None


Expr = Union[
    BinaryExpr,
    UnaryExpr,
    CallExpr,
    AssignExpr,
    IdentExpr,
    IntLiteral,
    StringLiteral,
]

Stmt = Union[
    VarDeclStmt,
    ExprStmt,
    IfStmt,
    WhileStmt,
    ForStmt,
    ReturnStmt,
    BlockStmt,
    EmptyStmt,
]

ExternalDecl = Union[FunctionDecl, VarDecl]
