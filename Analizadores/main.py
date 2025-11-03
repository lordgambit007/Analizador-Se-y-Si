
import sys
from lexer import lex, LexError
from parser import parse_text, ParseError
from sema import Sema

def main():
    if len(sys.argv) != 2:
        print("Uso: python3 main.py <archivo.min>")
        sys.exit(2)
    path = sys.argv[1]
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    try:
        ast = parse_text(text, filename=path)
    except (LexError, ParseError) as e:
        print(f"✗ Error de análisis: {e}")
        sys.exit(1)
    sema = Sema(filename=path)
    ok = sema.check(ast)
    if ok:
        print("✓ Análisis completado sin errores")
        sys.exit(0)
    else:
        print("✗ Se encontraron errores semánticos:")
        for err in sema.errors:
            print(" -", err)
        sys.exit(1)

if __name__ == "__main__":
    main()
