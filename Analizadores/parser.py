
from typing import List
from lexer import Token, lex, LexError
from astnodes import *

class ParseError(Exception): pass

class Parser:
    def __init__(self, tokens: List[Token], filename="<stdin>"):
        self.toks = tokens
        self.i = 0
        self.filename = filename

    def cur(self) -> Token: return self.toks[self.i]
    def accept(self, kind: str) -> Token:
        if self.cur().kind == kind:
            t = self.cur()
            self.i += 1
            return t
        return None
    def expect(self, kind: str) -> Token:
        t = self.cur()
        if t.kind != kind:
            raise ParseError(f"{self.filename}:{t.line}:{t.col}: se esperaba '{kind}', se encontró '{t.kind}'")
        self.i += 1
        return t

    def parse(self) -> Program:
        items = []
        while self.cur().kind != "EOF":
            if self.cur().kind == "LET":
                items.append(self.decl())
            else:
                items.append(self.stmt())
        return Program(items)

    # decl := 'let' ID ':' type ( '=' expr )? ';'
    def decl(self) -> Decl:
        let = self.expect("LET")
        idt = self.expect("ID")
        self.expect("COLON")
        ty = self.type_()
        init = None
        if self.accept("OP") and self.toks[self.i-1].value == "=":
            init = self.expr()
        else:
            # roll back if not '='
            self.i -= 1
        self.expect("SEMI")
        return Decl(idt.value, ty, init, let.line, let.col)

    def type_(self) -> Ty:
        t = self.cur()
        if t.kind == "INT":
            self.i+=1; return TyInt()
        if t.kind == "FLOAT":
            self.i+=1; return TyFloat()
        if t.kind == "BOOL":
            self.i+=1; return TyBool()
        raise ParseError(f"{self.filename}:{t.line}:{t.col}: tipo inválido, se esperaba int|float|bool")

    # stmt
    def stmt(self) -> Stmt:
        t = self.cur()
        if t.kind == "ID":
            # assign ';'
            name = self.expect("ID")
            eq = self.expect("OP")
            if eq.value != "=":
                raise ParseError(f"{self.filename}:{eq.line}:{eq.col}: se esperaba '=' en asignación")
            e = self.expr()
            self.expect("SEMI")
            return Assign(name.value, e, name.line, name.col)
        if t.kind == "PRINT":
            p = self.expect("PRINT")
            self.expect("OP")  # '('
            if self.toks[self.i-1].value != "(":
                raise ParseError(f"{self.filename}:{t.line}:{t.col}: se esperaba '('")
            e = self.expr()
            self.expect("OP")  # ')'
            if self.toks[self.i-1].value != ")":
                raise ParseError(f"{self.filename}:{t.line}:{t.col}: se esperaba ')'")
            self.expect("SEMI")
            return Print(e, p.line, p.col)
        if t.kind == "IF":
            return self.ifstmt()
        if t.kind == "WHILE":
            return self.whilestmt()
        if t.kind == "LBRACE":
            return self.block()
        raise ParseError(f"{self.filename}:{t.line}:{t.col}: sentencia inválida")

    def block(self) -> Block:
        lb = self.expect("LBRACE")
        items = []
        while self.cur().kind not in ("RBRACE","EOF"):
            if self.cur().kind == "LET":
                items.append(self.decl())
            else:
                items.append(self.stmt())
        self.expect("RBRACE")
        return Block(items, lb.line, lb.col)

    def ifstmt(self) -> If:
        iff = self.expect("IF")
        self.expect("OP")
        if self.toks[self.i-1].value != "(":
            raise ParseError(f"{self.filename}:{iff.line}:{iff.col}: se esperaba '('")
        cond = self.expr()
        self.expect("OP")
        if self.toks[self.i-1].value != ")":
            raise ParseError(f"{self.filename}:{iff.line}:{iff.col}: se esperaba ')'")
        then = self.stmt()
        other = None
        if self.accept("ELSE"):
            other = self.stmt()
        return If(cond, then, other, iff.line, iff.col)

    def whilestmt(self) -> While:
        w = self.expect("WHILE")
        self.expect("OP")
        if self.toks[self.i-1].value != "(":
            raise ParseError(f"{self.filename}:{w.line}:{w.col}: se esperaba '('")
        cond = self.expr()
        self.expect("OP")
        if self.toks[self.i-1].value != ")":
            raise ParseError(f"{self.filename}:{w.line}:{w.col}: se esperaba ')'")
        body = self.stmt()
        return While(cond, body, w.line, w.col)

    # Expressions with precedence
    def expr(self) -> Expr: return self.logic_or()

    def logic_or(self) -> Expr:
        node = self.logic_and()
        while self.cur().kind=="OP" and self.cur().value=="||":
            op = self.expect("OP")
            rhs = self.logic_and()
            node = Binary(op.value, node, rhs, op.line, op.col)
        return node

    def logic_and(self) -> Expr:
        node = self.equality()
        while self.cur().kind=="OP" and self.cur().value=="&&":
            op = self.expect("OP")
            rhs = self.equality()
            node = Binary(op.value, node, rhs, op.line, op.col)
        return node

    def equality(self) -> Expr:
        node = self.relation()
        while self.cur().kind=="OP" and self.cur().value in ("==","!="):
            op = self.expect("OP")
            rhs = self.relation()
            node = Binary(op.value, node, rhs, op.line, op.col)
        return node

    def relation(self) -> Expr:
        node = self.add()
        while self.cur().kind=="OP" and self.cur().value in ("<","<=",">",">="):
            op = self.expect("OP")
            rhs = self.add()
            node = Binary(op.value, node, rhs, op.line, op.col)
        return node

    def add(self) -> Expr:
        node = self.mul()
        while self.cur().kind=="OP" and self.cur().value in ("+","-"):
            op = self.expect("OP")
            rhs = self.mul()
            node = Binary(op.value, node, rhs, op.line, op.col)
        return node

    def mul(self) -> Expr:
        node = self.unary()
        while self.cur().kind=="OP" and self.cur().value in ("*","/"):
            op = self.expect("OP")
            rhs = self.unary()
            node = Binary(op.value, node, rhs, op.line, op.col)
        return node

    def unary(self) -> Expr:
        if self.cur().kind=="OP" and self.cur().value in ("!","-"):
            op = self.expect("OP")
            expr = self.unary()
            return Unary(op.value, expr, op.line, op.col)
        return self.primary()

    def primary(self) -> Expr:
        t = self.cur()
        if t.kind=="NUMBER":
            self.i += 1
            return IntLit(int(t.value), t.line, t.col)
        if t.kind=="FLOAT":
            self.i += 1
            return FloatLit(float(t.value), t.line, t.col)
        if t.kind=="TRUE":
            self.i += 1
            return BoolLit(True, t.line, t.col)
        if t.kind=="FALSE":
            self.i += 1
            return BoolLit(False, t.line, t.col)
        if t.kind=="ID":
            self.i += 1
            return Var(t.value, t.line, t.col)
        if t.kind=="OP" and t.value=="(":
            self.i += 1
            node = self.expr()
            rp = self.expect("OP")
            if rp.value != ")":
                raise ParseError(f"{self.filename}:{rp.line}:{rp.col}: se esperaba ')'")
            return node
        raise ParseError(f"{self.filename}:{t.line}:{t.col}: expresión inválida")

def parse_text(text: str, filename="<stdin>") -> Program:
    toks = lex(text, filename)
    p = Parser(toks, filename)
    return p.parse()
