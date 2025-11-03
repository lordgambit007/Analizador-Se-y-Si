
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Union
from astnodes import *

class SemaError(Exception): pass

def ty_name(t: Ty) -> str:
    if isinstance(t, TyInt): return "int"
    if isinstance(t, TyFloat): return "float"
    if isinstance(t, TyBool): return "bool"
    return "<?>"

def unify_num(t1: Ty, t2: Ty) -> Ty:
    # num ⊕ num, con promoción int→float
    if isinstance(t1, TyFloat) or isinstance(t2, TyFloat):
        if isinstance(t1, (TyInt, TyFloat)) and isinstance(t2, (TyInt, TyFloat)):
            return TyFloat()
    if isinstance(t1, TyInt) and isinstance(t2, TyInt):
        return TyInt()
    return None

@dataclass
class Sym:
    ty: Ty
    line: int
    col: int

class Scope:
    def __init__(self, parent: "Scope|None" = None):
        self.parent = parent
        self.tab: Dict[str, Sym] = {}
    def declare(self, name: str, sym: Sym, line:int, col:int):
        if name in self.tab:
            raise SemaError(f"declaración duplicada de '{name}' en {line}:{col}")
        self.tab[name] = sym
    def lookup(self, name: str) -> Sym|None:
        s = self
        while s:
            if name in s.tab:
                return s.tab[name]
            s = s.parent
        return None

class Sema:
    def __init__(self, filename="<stdin>"):
        self.filename = filename
        self.errors: List[str] = []

    def error_at(self, line:int, col:int, msg:str):
        self.errors.append(f"{self.filename}:{line}:{col}: {msg}")

    def check(self, prog: Program) -> bool:
        scope = Scope()
        for it in prog.items:
            if isinstance(it, Decl):
                self.decl(scope, it)
            else:
                self.stmt(scope, it)
        return len(self.errors) == 0

    def decl(self, scope: Scope, d: Decl):
        try:
            scope.declare(d.name, Sym(d.ty, d.line, d.col), d.line, d.col)
        except SemaError as e:
            self.error_at(d.line, d.col, str(e))
            return
        if d.init is not None:
            ety = self.expr(scope, d.init)
            if not self.compat_assign(d.ty, ety):
                self.error_at(d.line, d.col, f"no se puede inicializar '{d.name}' de tipo {ty_name(d.ty)} con {ty_name(ety)}")

    def stmt(self, scope: Scope, s: Stmt):
        if isinstance(s, Block):
            child = Scope(scope)
            for it in s.items:
                if isinstance(it, Decl):
                    self.decl(child, it)
                else:
                    self.stmt(child, it)
        elif isinstance(s, Assign):
            sym = scope.lookup(s.name)
            if not sym:
                self.error_at(s.line, s.col, f"variable no declarada '{s.name}'")
                return
            ety = self.expr(scope, s.expr)
            if not self.compat_assign(sym.ty, ety):
                self.error_at(s.line, s.col, f"asignación incompatible: {ty_name(sym.ty)} = {ty_name(ety)}")
        elif isinstance(s, Print):
            self.expr(scope, s.expr)  # for type checking, any type allowed to print
        elif isinstance(s, If):
            cty = self.expr(scope, s.cond)
            if not isinstance(cty, TyBool):
                self.error_at(s.line, s.col, f"la condición del if debe ser bool, no {ty_name(cty)}")
            self.stmt(scope, s.then)
            if s.other:
                self.stmt(scope, s.other)
        elif isinstance(s, While):
            cty = self.expr(scope, s.cond)
            if not isinstance(cty, TyBool):
                self.error_at(s.line, s.col, f"la condición del while debe ser bool, no {ty_name(cty)}")
            self.stmt(scope, s.body)
        else:
            self.error_at(getattr(s,'line',1), getattr(s,'col',1), "sentencia desconocida")

    def expr(self, scope: Scope, e: Expr) -> Ty:
        if isinstance(e, IntLit): return TyInt()
        if isinstance(e, FloatLit): return TyFloat()
        if isinstance(e, BoolLit): return TyBool()
        if isinstance(e, Var):
            sym = scope.lookup(e.name)
            if not sym:
                self.error_at(e.line, e.col, f"variable no declarada '{e.name}'")
                return TyInt()  # fallback para continuar
            return sym.ty
        if isinstance(e, Unary):
            t = self.expr(scope, e.expr)
            if e.op == "!":
                if not isinstance(t, TyBool):
                    self.error_at(e.line, e.col, f"operador '!' requiere bool, no {ty_name(t)}")
                    return TyBool()
                return TyBool()
            if e.op == "-":
                if isinstance(t, (TyInt, TyFloat)):
                    return t
                self.error_at(e.line, e.col, f"operador unario '-' requiere numérico, no {ty_name(t)}")
                return TyInt()
        if isinstance(e, Binary):
            lt = self.expr(scope, e.left)
            rt = self.expr(scope, e.right)
            if e.op in ("+","-","*","/"):
                u = unify_num(lt, rt)
                if u is None:
                    self.error_at(e.line, e.col, f"operación aritmética requiere numéricos, no {ty_name(lt)} y {ty_name(rt)}")
                    return TyInt()
                return u
            if e.op in ("<","<=",">",">="):
                u = unify_num(lt, rt)
                if u is None:
                    self.error_at(e.line, e.col, f"comparación requiere numéricos, no {ty_name(lt)} y {ty_name(rt)}")
                    return TyBool()
                return TyBool()
            if e.op in ("==","!="):
                # igualdad: permitir entre numéricos (con promoción) o bool-bool exacto
                if isinstance(lt, TyBool) and isinstance(rt, TyBool):
                    return TyBool()
                if unify_num(lt, rt) is not None:
                    return TyBool()
                self.error_at(e.line, e.col, f"igualdad entre tipos incompatibles: {ty_name(lt)} y {ty_name(rt)}")
                return TyBool()
            if e.op in ("&&","||"):
                if isinstance(lt, TyBool) and isinstance(rt, TyBool):
                    return TyBool()
                self.error_at(e.line, e.col, f"operador lógico requiere bool, no {ty_name(lt)} y {ty_name(rt)}")
                return TyBool()
        # fallback
        return TyInt()

    def compat_assign(self, target: Ty, src: Ty) -> bool:
        if type(target) is type(src):
            return True
        # permitir int -> float
        if isinstance(target, TyFloat) and isinstance(src, TyInt):
            return True
        return False
