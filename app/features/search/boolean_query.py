from __future__ import annotations

import re


TOKEN_RE = re.compile(
    r'\s*(\(|\)|"[^"]*"|\bAND\b|\bOR\b|\bNOT\b|[^"\s()]+)\s*', re.IGNORECASE
)


def tokenize(q: str) -> list[str]:
    return [m.group(1) for m in TOKEN_RE.finditer(q or "") if m.group(1)]


class Node:
    def eval(self, text: str) -> bool:  # pragma: no cover
        raise NotImplementedError

    def eval_tokens(self, tokens: set[str]) -> bool:  # pragma: no cover
        raise NotImplementedError


class Term(Node):
    def __init__(self, term: str):
        self.term = term.strip('"').lower()

    def eval(self, text: str) -> bool:
        return self.term in text

    def eval_tokens(self, tokens: set[str]) -> bool:
        return self.term in tokens


class Not(Node):
    def __init__(self, child: Node):
        self.child = child

    def eval(self, text: str) -> bool:
        return not self.child.eval(text)

    def eval_tokens(self, tokens: set[str]) -> bool:
        return not self.child.eval_tokens(tokens)


class And(Node):
    def __init__(self, left: Node, right: Node):
        self.left = left
        self.right = right

    def eval(self, text: str) -> bool:
        return self.left.eval(text) and self.right.eval(text)

    def eval_tokens(self, tokens: set[str]) -> bool:
        return self.left.eval_tokens(tokens) and self.right.eval_tokens(tokens)


class Or(Node):
    def __init__(self, left: Node, right: Node):
        self.left = left
        self.right = right

    def eval(self, text: str) -> bool:
        return self.left.eval(text) or self.right.eval(text)

    def eval_tokens(self, tokens: set[str]) -> bool:
        return self.left.eval_tokens(tokens) or self.right.eval_tokens(tokens)


def parse_boolean_query(q: str) -> Node:
    tokens = tokenize(q)
    pos = 0

    def peek() -> str | None:
        nonlocal pos
        return tokens[pos] if pos < len(tokens) else None

    def eat(expected: str | None = None) -> str:
        nonlocal pos
        if pos >= len(tokens):
            raise ValueError("Unexpected end of query")
        t = tokens[pos]
        if expected and t.upper() != expected:
            raise ValueError(f"Expected {expected}")
        pos += 1
        return t

    def parse_primary() -> Node:
        t = peek()
        if t is None:
            raise ValueError("Empty query")
        if t == "(":
            eat("(")
            node = parse_expr()
            eat(")")
            return node
        if t.upper() == "NOT":
            eat("NOT")
            return Not(parse_primary())
        return Term(eat())

    def parse_and() -> Node:
        node = parse_primary()
        while True:
            t = peek()
            if t is None:
                break
            if t.upper() == "AND":
                eat("AND")
                node = And(node, parse_primary())
            else:
                break
        return node

    def parse_expr() -> Node:
        node = parse_and()
        while True:
            t = peek()
            if t is None:
                break
            if t.upper() == "OR":
                eat("OR")
                node = Or(node, parse_and())
            else:
                break
        return node

    ast = parse_expr()
    if pos != len(tokens):
        raise ValueError("Invalid query")
    return ast

