# Lexer (Person B): reads the source file and splits each line into a TokenLine
#
# Source layout is as in TESTFW.txt (spec section 2):
#   - a line starting with a non-blank character has a label in column 1
#   - a line starting with a blank has no label
#   - a line starting with '.' is a comment; blank lines are skipped
#   - anything after the operand is a comment
from structs import TokenLine


def split_tokens(text: str) -> list[str]:
    """Split on whitespace, but keep quoted text together: C'HI THERE' is one token."""
    tokens, cur, in_quote = [], "", False
    for ch in text:
        if ch == "'":
            in_quote = not in_quote
            cur += ch
        elif ch.isspace() and not in_quote:
            if cur:
                tokens.append(cur)
                cur = ""
        else:
            cur += ch
    if cur:
        tokens.append(cur)
    return tokens


def lex_line(raw: str, line_no: int) -> TokenLine | None:
    """One source line -> TokenLine, or None for a comment or blank line."""
    raw = raw.rstrip("\r\n")
    if not raw.strip() or raw.strip().startswith("."):
        return None

    tokens = split_tokens(raw)
    label = tokens.pop(0) if not raw[0].isspace() else None

    prefix, mnemonic, operand = None, "", None
    if tokens:
        word = tokens.pop(0)
        if word[:1] in ("+", "&"):
            prefix, word = word[0], word[1:]
        mnemonic = word
    if tokens and not tokens[0].startswith("."):
        operand = tokens.pop(0)

    return TokenLine(line_no=line_no, label=label, prefix=prefix,
                     mnemonic=mnemonic, operand=operand)


def lex_file(path: str) -> list[TokenLine]:
    result = []
    with open(path, encoding="utf-8") as f:
        for line_no, raw in enumerate(f, start=1):
            token_line = lex_line(raw, line_no)
            if token_line is not None:
                result.append(token_line)
    return result
