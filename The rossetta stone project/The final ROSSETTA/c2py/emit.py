"""Turn the analyzed AST into readable Python source."""

from __future__ import annotations

import c2py.ast_nodes as ast


class Emitter:
    def __init__(self, program: ast.Program) -> None:
        self.program = program
        self.globals = {d.name for d in program.decls if isinstance(d, ast.VarDecl)}
        self.lines: list[str] = []
        self.indent = 0
        self.emitted_globals: set[str] = set()

    def emit(self) -> str:
        self.lines = []
        self.line("from c2py.runtime import printf")
        self.line("")

        for decl in self.program.decls:
            if isinstance(decl, ast.VarDecl):
                self.global_var(decl)

        for decl in self.program.decls:
            if isinstance(decl, ast.FunctionDecl):
                self.function(decl)

        has_main = any(
            isinstance(d, ast.FunctionDecl) and d.name == "main"
            for d in self.program.decls
        )
        if has_main:
            self.line("")
            self.line("if __name__ == '__main__':")
            self.indent += 1
            self.line("main()")
            self.indent -= 1

        return "\n".join(self.lines)

    def line(self, text: str) -> None:
        pad = "    " * self.indent
        self.lines.append(pad + text)

    def global_var(self, decl: ast.VarDecl) -> None:
        if decl.init is not None:
            self.line(f"{decl.name} = {self.expr(decl.init)}")
        else:
            self.line(f"{decl.name} = 0")

    def function(self, fn: ast.FunctionDecl) -> None:
        self.emitted_globals = set()
        params = ", ".join(p.name for p in fn.params)
        self.line(f"def {fn.name}({params}):")
        self.indent += 1
        self.block(fn.body)
        self.indent -= 1

    def block(self, block: ast.Block) -> None:
        if not block.stmts:
            self.line("pass")
        for stmt in block.stmts:
            self.stmt(stmt)

    def stmt(self, stmt: ast.Stmt) -> None:
        if isinstance(stmt, ast.VarDeclStmt):
            d = stmt.decl
            if d.init is not None:
                self.line(f"{d.name} = {self.expr(d.init)}")
            else:
                self.line(f"{d.name} = 0")

        elif isinstance(stmt, ast.ExprStmt):
            self.line(self.expr(stmt.expr))

        elif isinstance(stmt, ast.EmptyStmt):
            self.line("pass")

        elif isinstance(stmt, ast.IfStmt):
            self.line(f"if {self.expr(stmt.condition)}:")
            self.indent += 1
            self.stmt(stmt.then_branch)
            self.indent -= 1
            if stmt.else_branch is not None:
                self.line("else:")
                self.indent += 1
                self.stmt(stmt.else_branch)
                self.indent -= 1

        elif isinstance(stmt, ast.WhileStmt):
            self.line(f"while {self.expr(stmt.condition)}:")
            self.indent += 1
            self.stmt(stmt.body)
            self.indent -= 1

        elif isinstance(stmt, ast.ForStmt):
            self.for_loop(stmt)

        elif isinstance(stmt, ast.ReturnStmt):
            if stmt.value is None:
                self.line("return")
            else:
                self.line(f"return {self.expr(stmt.value)}")

        elif isinstance(stmt, ast.BlockStmt):
            self.block(stmt.block)

        else:
            raise RuntimeError("unknown statement in emitter")

    def for_loop(self, stmt: ast.ForStmt) -> None:
        if isinstance(stmt.init, ast.VarDecl):
            if stmt.init.init is not None:
                self.line(f"{stmt.init.name} = {self.expr(stmt.init.init)}")
            else:
                self.line(f"{stmt.init.name} = 0")
        elif stmt.init is not None:
            self.line(self.expr(stmt.init))

        cond = self.expr(stmt.condition) if stmt.condition is not None else "True"
        self.line(f"while {cond}:")
        self.indent += 1
        self.stmt(stmt.body)
        if stmt.step is not None:
            self.line(self.expr(stmt.step))
        self.indent -= 1

    def maybe_global(self, name: str) -> None:
        if name not in self.globals or name in self.emitted_globals:
            return
        self.emitted_globals.add(name)
        self.line(f"global {name}")

    def expr(self, node: ast.Expr) -> str:
        if isinstance(node, ast.IntLiteral):
            return str(node.value)
        if isinstance(node, ast.StringLiteral):
            return repr(node.value)
        if isinstance(node, ast.IdentExpr):
            return node.name
        if isinstance(node, ast.UnaryExpr):
            inner = self.expr(node.operand)
            if node.op == "!":
                return f"(not ({inner}))"
            if node.op == "-":
                return f"(-({inner}))"
            return f"(+({inner}))"
        if isinstance(node, ast.BinaryExpr):
            left = self.expr(node.left)
            right = self.expr(node.right)
            if node.op == "&&":
                return f"({left} and {right})"
            if node.op == "||":
                return f"({left} or {right})"
            return f"({left} {node.op} {right})"
        if isinstance(node, ast.AssignExpr):
            self.maybe_global(node.name)
            return f"{node.name} = {self.expr(node.value)}"
        if isinstance(node, ast.CallExpr):
            args = ", ".join(self.expr(a) for a in node.args)
            return f"{node.name}({args})"
        raise RuntimeError("unknown expression in emitter")


def emit(program: ast.Program) -> str:
    return Emitter(program).emit()
