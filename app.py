#!/usr/bin/env python3
"""
Calculadora de tabla de la verdad con 1/0.
Soporta: AND (&), OR (|), NOT (!), XOR (^), -> (implicación), <-> (equivalencia)
y paréntesis. Las variables deben ser letras (a–z, A–Z) y distintas.
"""

import sys
from typing import Dict, Set


class Token:
    """Token para el parser de expresiones booleanas."""
    def __init__(self, type_: str, value: str):
        self.type = type_  # VAR, NOT, AND, OR, XOR, IMPL, EQUIV, LPAREN, RPAREN, END
        self.value = value

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)})"


class Lexer:
    """Lexer para expresiones lógicas con 1/0."""

    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.length = len(text)

    def peek(self) -> str:
        if self.pos < self.length:
            return self.text[self.pos]
        return ""

    def consume(self, expected: str) -> bool:
        if self.peek() == expected:
            self.pos += 1
            return True
        return False

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while self.pos < self.length:
            ch = self.peek()

            # Espacios
            if ch in " \t\n\r":
                self.pos += 1
                continue

            # Paréntesis
            if ch == "(":
                tokens.append(Token("LPAREN", "("))
                self.pos += 1
                continue
            if ch == ")":
                tokens.append(Token("RPAREN", ")"))
                self.pos += 1
                continue

            # Variables (letras)
            if ch.isalpha():
                var = ch
                self.pos += 1
                while self.pos < self.length and self.text[self.pos].isalpha():
                    var += self.text[self.pos]
                    self.pos += 1
                tokens.append(Token("VAR", var))
                continue

            # Operadores de varios caracteres
            # XOR ^
            if ch == "^":
                tokens.append(Token("XOR", "^"))
                self.pos += 1
                continue

            # NOT !
            if ch == "!":
                tokens.append(Token("NOT", "!"))
                self.pos += 1
                continue

            # Implicación ->
            if ch == "-":
                self.pos += 1
                if self.pos < self.length and self.text[self.pos] == ">":
                    tokens.append(Token("IMPL", "->"))
                    self.pos += 1
                    continue
                raise SyntaxError(f"Carácter inesperado '-' en posición {self.pos - 1}. ¿Quisiste decir '->'?")

            # Equivalencia <->
            if ch == "<":
                self.pos += 1
                if self.pos < self.length and self.text[self.pos] == "-":
                    self.pos += 1
                    if self.pos < self.length and self.text[self.pos] == ">":
                        tokens.append(Token("EQUIV", "<->"))
                        self.pos += 1
                        continue
                raise SyntaxError(f"Carácter inesperado '<' en posición {self.pos - 1}. ¿Quisiste decir '<->'?")

            # AND & o AND
            if ch == "&":
                tokens.append(Token("AND", "&"))
                self.pos += 1
                continue
            if self.pos + 2 <= self.length and self.text[self.pos:self.pos+3].lower() == "and":
                tokens.append(Token("AND", "AND"))
                self.pos += 3
                continue

            # OR | o OR
            if ch == "|":
                tokens.append(Token("OR", "|"))
                self.pos += 1
                continue
            if self.pos + 1 <= self.length and self.text[self.pos:self.pos+2].lower() == "or":
                tokens.append(Token("OR", "OR"))
                self.pos += 2
                continue

            raise SyntaxError(f"Carácter inesperado '{ch}' en posición {self.pos}.")

        tokens.append(Token("END", ""))
        return tokens


# ================= Parser recursivo descendente =================

class ASTNode:
    pass


class VarNode(ASTNode):
    def __init__(self, name: str):
        self.name = name


class NotNode(ASTNode):
    def __init__(self, operand: ASTNode):
        self.operand = operand


class BinOpNode(ASTNode):
    def __init__(self, op: str, left: ASTNode, right: ASTNode):
        self.op = op
        self.left = left
        self.right = right


class Parser:
    """
    Parser LL(1) para expresiones lógicas:
    E -> I ( (-> | <->) I )*
    I -> A ( (|) A )*
    A -> X ( (&) X )*
    X -> Y ( (^) Y )*
    Y -> ! Y | (E) | VAR
    """

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token("END", "")

    def consume(self, type_: str) -> Token:
        if self.peek().type == type_:
            tok = self.tokens[self.pos]
            self.pos += 1
            return tok
        raise SyntaxError(f"Se esperaba {type_} pero se encontró {self.peek().type} en posición {self.pos}.")

    def parse(self) -> ASTNode:
        ast = self.parse_e()
        self.consume("END")
        return ast

    # E -> I ( (-> | <->) I )*
    def parse_e(self) -> ASTNode:
        node = self.parse_i()
        while self.peek().type in ("IMPL", "EQUIV"):
            op = self.peek().type
            self.pos += 1
            right = self.parse_i()
            node = BinOpNode(op, node, right)
        return node

    # I -> A ( (|) A )*
    def parse_i(self) -> ASTNode:
        node = self.parse_a()
        while self.peek().type == "OR":
            self.pos += 1
            right = self.parse_a()
            node = BinOpNode("OR", node, right)
        return node

    # A -> X ( (&) X )*
    def parse_a(self) -> ASTNode:
        node = self.parse_x()
        while self.peek().type == "AND":
            self.pos += 1
            right = self.parse_x()
            node = BinOpNode("AND", node, right)
        return node

    # X -> Y ( (^) Y )*
    def parse_x(self) -> ASTNode:
        node = self.parse_y()
        while self.peek().type == "XOR":
            self.pos += 1
            right = self.parse_y()
            node = BinOpNode("XOR", node, right)
        return node

    # Y -> ! Y | (E) | VAR
    def parse_y(self) -> ASTNode:
        # NOT
        if self.peek().type == "NOT":
            self.pos += 1
            node = self.parse_y()
            return NotNode(node)

        # Paréntesis
        if self.peek().type == "LPAREN":
            self.pos += 1
            node = self.parse_e()
            self.consume("RPAREN")
            return node

        # Variable
        if self.peek().type == "VAR":
            var = self.peek().value
            self.pos += 1
            return VarNode(var)

        raise SyntaxError(f"Expresión inesperada en posición {self.pos}: {self.peek()}.")


# ================= Evaluador =================

def evaluate(ast: ASTNode, values: Dict[str, int]) -> int:
    """
    Evalúa el AST con valores 1/0 para cada variable.
    Devuelve 1 o 0.
    """
    if isinstance(ast, VarNode):
        if ast.name not in values:
            raise ValueError(f"Variable desconocida: {ast.name}")
        return values[ast.name]

    if isinstance(ast, NotNode):
        v = evaluate(ast.operand, values)
        return 1 - v  # NOT: 0->1, 1->0

    if isinstance(ast, BinOpNode):
        l = evaluate(ast.left, values)
        r = evaluate(ast.right, values)

        if ast.op == "AND":
            return l & r
        if ast.op == "OR":
            return l | r
        if ast.op == "XOR":
            return l ^ r
        if ast.op == "IMPL":
            # p -> q = (not p) or q
            return (1 - l) | r
        if ast.op == "EQUIV":
            # p <-> q = (p == q)
            return 1 if l == r else 0

        raise ValueError(f"Operador desconocido: {ast.op}")

    raise ValueError("AST desconocido.")


def extract_variables(ast: ASTNode) -> Set[str]:
    """Recorre el AST y recolecta nombres de variables."""
    vars_set: Set[str] = set()

    def _walk(node: ASTNode):
        if isinstance(node, VarNode):
            vars_set.add(node.name)
        elif isinstance(node, NotNode):
            _walk(node.operand)
        elif isinstance(node, BinOpNode):
            _walk(node.left)
            _walk(node.right)

    _walk(ast)
    return vars_set


def generate_truth_table(expression: str) -> None:
    """
    Construye y muestra la tabla de verdad para la expresión dada,
    usando 1 (verdadero) y 0 (falso).
    """
    # Lexer
    lexer = Lexer(expression)
    tokens = lexer.tokenize()

    # Parser
    parser = Parser(tokens)
    ast = parser.parse()

    # Variables
    variables = sorted(list(extract_variables(ast)))
    if not variables:
        raise ValueError("La expresión no contiene variables.")

    n_vars = len(variables)

    # Encabezado
    header = variables + [expression]
    print(" | ".join(header))
    print("-" * (len(" | ".join(header)) + 2))

    # Combinaciones de valores (todas las filas)
    for i in range(2 ** n_vars):
        # Asignar valores 1/0 a cada variable (binario)
        values = {}
        for j, var in enumerate(variables):
            bit = (i >> (n_vars - j - 1)) & 1
            values[var] = bit

        # Evaluar
        result = evaluate(ast, values)

        # Fila: valores + resultado
        row = [str(values[var]) for var in variables] + [str(result)]
        print(" | ".join(row))


def main():
    if len(sys.argv) > 1:
        expr = " ".join(sys.argv[1:])
    else:
        print("Calculadora de tabla de la verdad (1/0)")
        print("Operadores: AND (&), OR (|), NOT (!), XOR (^), ->, <->")
        print("Ejemplos: (a & b) -> c   |   !a | b   |   a <-> b")
        print("Introduce la expresión: ", end="")
        expr = input().strip()

    if not expr:
        print("Error: no se ha introducido ninguna expresión.")
        sys.exit(1)

    try:
        generate_truth_table(expr)
    except (SyntaxError, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()