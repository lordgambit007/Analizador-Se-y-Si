
from dataclasses import dataclass
from typing import List, Optional, Union

# Types
class Ty: pass
@dataclass
class TyInt(Ty): pass
@dataclass
class TyFloat(Ty): pass
@dataclass
class TyBool(Ty): pass

# AST Nodes
@dataclass
class Program:
    items: list  # list[Decl|Stmt]

# Declarations and statements
@dataclass
class Decl:
    name: str
    ty: Ty
    init: "Expr|None"
    line: int
    col: int

class Stmt: pass

@dataclass
class Block(Stmt):
    items: list  # list[Decl|Stmt]
    line: int
    col: int

@dataclass
class Assign(Stmt):
    name: str
    expr: "Expr"
    line: int
    col: int

@dataclass
class Print(Stmt):
    expr: "Expr"
    line: int
    col: int

@dataclass
class If(Stmt):
    cond: "Expr"
    then: Stmt
    other: "Stmt|None"
    line: int
    col: int

@dataclass
class While(Stmt):
    cond: "Expr"
    body: Stmt
    line: int
    col: int

# Expressions
class Expr: pass

@dataclass
class Var(Expr):
    name: str
    line: int
    col: int

@dataclass
class IntLit(Expr):
    value: int
    line: int
    col: int

@dataclass
class FloatLit(Expr):
    value: float
    line: int
    col: int

@dataclass
class BoolLit(Expr):
    value: bool
    line: int
    col: int

@dataclass
class Unary(Expr):
    op: str
    expr: Expr
    line: int
    col: int

@dataclass
class Binary(Expr):
    op: str
    left: Expr
    right: Expr
    line: int
    col: int
