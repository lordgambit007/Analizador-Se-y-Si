
import re
from dataclasses import dataclass

@dataclass
class Token:
    kind: str
    value: str
    line: int
    col: int

class LexError(Exception):
    pass

KEYWORDS = {
    "let","int","float","bool","if","else","while","true","false","print"
}

TOKEN_SPEC = [
    ("WS",      r"[ \t]+"),
    ("COMMENT", r"//[^\n]*"),
    ("NEWLINE", r"\n"),
    ("FLOAT",   r"\d+\.\d+"),
    ("NUMBER",  r"\d+"),
    ("ID",      r"[A-Za-z_][A-Za-z0-9_]*"),
    ("OP",      r"\|\||&&|==|!=|<=|>=|[+\-*/<>=!()]"),
    ("LBRACE",  r"\{"),
    ("RBRACE",  r"\}"),
    ("SEMI",    r";"),
    ("COLON",   r":"),
    (None,      r"."), # any other single char -> error
]

MASTER_RE = re.compile("|".join(f"(?P<{name}>{pattern})" if name else f"(?P<ERR_{i}>{pattern})"
                                for i,(name,pattern) in enumerate(TOKEN_SPEC)))

def lex(text, filename="<stdin>"):
    line = 1
    col = 1
    pos = 0
    tokens = []
    while pos < len(text):
        m = MASTER_RE.match(text, pos)
        if not m:
            raise LexError(f"{filename}:{line}:{col}: carácter inesperado")
        kind = m.lastgroup
        lexeme = m.group(kind)
        if kind == "NEWLINE":
            line += 1
            col = 1
        elif kind in ("WS","COMMENT"):
            col += len(lexeme)
        elif kind and kind.startswith("ERR_"):
            raise LexError(f"{filename}:{line}:{col}: carácter inesperado '{lexeme}'")
        else:
            if kind == "ID" and lexeme in KEYWORDS:
                kind = lexeme.upper()
            tokens.append(Token(kind, lexeme, line, col))
            col += len(lexeme)
        pos = m.end()
    tokens.append(Token("EOF","",line,col))
    return tokens
