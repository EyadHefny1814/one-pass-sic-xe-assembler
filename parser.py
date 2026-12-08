# Parser (Person B): checks and classifies each TokenLine into a ParsedLine
#
# Fills opcode, format, size, addr_mode, operand_kind and error.
#
#   operand_kind  "SYMBOL"  a name: LDA ALPHA, LDA #NUM, STCH BUF,X, WORD BUF, END FIRST
#                 "LITERAL" =C'EOF', =X'05'
#                 None      anything else (numbers, registers, constants, no operand)
#   addr_mode     "SIMPLE", "IMMEDIATE", "INDIRECT", "INDEXED" for formats 3, 4, 6
#                 None for formats 1, 2, 5 and directives
#
# Errors are only stored in line.error; the Line Processor reports them (A's docs).
# An error line keeps the size it would have had (R8).
# Decision O3 (B): an unknown instruction gets a size guessed from the line:
#   '+' prefix -> 4 bytes, otherwise 3 bytes.
from error_reporter import ErrorCode, error_message
from optab import (F2_REGISTERS, F2_SHAPE, FORMAT_SIZE, OPTAB,
                   SUPPORTED_DIRECTIVES, UNSUPPORTED_DIRECTIVES)
from structs import ParsedLine, TokenLine

SYMBOL = "SYMBOL"
LITERAL = "LITERAL"
SIMPLE, IMMEDIATE, INDIRECT, INDEXED = "SIMPLE", "IMMEDIATE", "INDIRECT", "INDEXED"
HEX = set("0123456789ABCDEF")


def is_symbol_name(s: str) -> bool:
    return bool(s) and s[0].isalpha() and all(c.isalnum() or c == "_" for c in s)


def is_decimal(s: str) -> bool:
    return bool(s) and (s[1:] if s[0] == "-" else s).isdigit()


def byte_constant_size(text: str) -> int | None:
    """C'EOF' -> 3, X'F1' -> 1, X'F1F' -> 2 (odd digits are reported by the Encoder Checker).
    None when the shape is wrong."""
    if len(text) < 3 or text[1] != "'" or not text.endswith("'"):
        return None
    kind, body = text[0].upper(), text[2:-1]
    if kind == "C":
        return len(body) if body else None
    if kind == "X":
        if not body or any(c.upper() not in HEX for c in body):
            return None
        return (len(body) + 1) // 2
    return None


def literal_size(text: str) -> int:
    size = byte_constant_size(text[1:])
    return size if size is not None else 0


def symbol_of(line: ParsedLine) -> str:
    """The name an operand refers to, the same way the Line Processor cuts it."""
    return (line.operand or "").lstrip("#@").split(",")[0]


def parse(tok: TokenLine) -> ParsedLine:
    line = ParsedLine(line_no=tok.line_no, label=tok.label, prefix=tok.prefix,
                      mnemonic=(tok.mnemonic or "").upper(), operand=tok.operand)

    if not line.mnemonic:
        line.error = error_message(ErrorCode.UNKNOWN_INSTRUCTION, "missing instruction")
    elif line.mnemonic in SUPPORTED_DIRECTIVES or line.mnemonic in UNSUPPORTED_DIRECTIVES:
        _directive(line)
    elif line.mnemonic in OPTAB:
        _instruction(line)
    else:
        line.error = error_message(ErrorCode.UNKNOWN_INSTRUCTION,
                                   (line.prefix or "") + line.mnemonic)
        line.size = 4 if line.prefix == "+" else 3          # decision O3
    return line


def parse_all(tokens: list[TokenLine]) -> list[ParsedLine]:
    return [parse(t) for t in tokens]


def _set_error(line: ParsedLine, code: ErrorCode, detail: str = "") -> None:
    if line.error is None:                                  # first error only
        line.error = error_message(code, detail)


# ---------------------------------------------------------------- directives

def _directive(line: ParsedLine) -> None:
    m, opd = line.mnemonic, line.operand
    if line.prefix:
        _set_error(line, ErrorCode.WRONG_PREFIX, f"'{line.prefix}' on directive {m}")
    if m in UNSUPPORTED_DIRECTIVES:
        _set_error(line, ErrorCode.UNSUPPORTED_DIRECTIVE, m)
        return

    if m == "START":
        if opd is not None and any(c.upper() not in HEX for c in opd):
            _set_error(line, ErrorCode.BAD_OPERAND, f"START needs a hex address, got '{opd}'")
    elif m == "END":
        if opd is not None:
            if is_symbol_name(opd):
                line.operand_kind = SYMBOL
            else:
                _set_error(line, ErrorCode.BAD_OPERAND, f"END '{opd}'")
    elif m == "LTORG":
        if opd is not None:
            _set_error(line, ErrorCode.BAD_OPERAND, "LTORG takes no operand")
    elif m == "WORD":
        line.size = 3
        if opd is None:
            _set_error(line, ErrorCode.BAD_OPERAND, "WORD needs a value")
        elif is_symbol_name(opd):
            line.operand_kind = SYMBOL                      # WORD BUF: address of a label
        elif not is_decimal(opd):
            _set_error(line, ErrorCode.BAD_OPERAND, f"WORD '{opd}'")
    elif m == "BYTE":
        size = byte_constant_size(opd or "")
        if size is None:
            _set_error(line, ErrorCode.BAD_OPERAND, f"BYTE needs C'..' or X'..', got '{opd}'")
        else:
            line.size = size
    elif m in ("RESW", "RESB"):
        if opd is None or not opd.isdigit():
            _set_error(line, ErrorCode.BAD_OPERAND, f"{m} needs a positive number")
        else:
            line.size = int(opd) * (3 if m == "RESW" else 1)


# -------------------------------------------------------------- instructions

def _instruction(line: ParsedLine) -> None:
    line.opcode, formats = OPTAB[line.mnemonic]
    line.format = formats[0]
    if line.prefix:
        if 3 not in formats:            # + and & only on format 3/4 instructions
            _set_error(line, ErrorCode.WRONG_PREFIX,
                       f"'{line.prefix}' on format {formats[0]} instruction {line.mnemonic}")
        else:
            line.format = 4 if line.prefix == "+" else 6
    line.size = FORMAT_SIZE[line.format]

    if line.format == 1:
        _no_operand(line)
    elif line.format == 2:
        _format2(line)
    elif line.format == 5:
        _format5(line)
    else:
        _format346(line)


def _no_operand(line: ParsedLine) -> None:
    if line.operand is not None:
        _set_error(line, ErrorCode.BAD_OPERAND, f"{line.mnemonic} takes no operand")


def _format2(line: ParsedLine) -> None:
    if line.operand is None:
        _set_error(line, ErrorCode.BAD_OPERAND, f"{line.mnemonic} needs an operand")
        return
    shape = F2_SHAPE.get(line.mnemonic, "rr")
    parts = [x.strip() for x in line.operand.split(",")]
    if len(parts) != len(shape):
        _set_error(line, ErrorCode.BAD_OPERAND,
                   f"{line.mnemonic} needs {len(shape)} operand(s), got '{line.operand}'")
        return
    for kind, part in zip(shape, parts):
        if kind == "r" and part.upper() not in F2_REGISTERS:
            _set_error(line, ErrorCode.BAD_OPERAND, f"bad register name '{part}'")
        elif kind == "n" and not part.isdigit():
            _set_error(line, ErrorCode.BAD_OPERAND, f"'{part}' should be a number")


def _format5(line: ParsedLine) -> None:
    parts = [x.strip() for x in (line.operand or "").split(",")]
    if len(parts) != 2 or not all(parts):
        _set_error(line, ErrorCode.BAD_OPERAND,
                   f"{line.mnemonic} needs 'register,constant', got '{line.operand}'")
    # register and constant values are checked by the Encoder Checker


def _format346(line: ParsedLine) -> None:
    line.addr_mode = SIMPLE
    if line.mnemonic == "RSUB":
        _no_operand(line)
        return
    s = line.operand
    if s is None:
        _set_error(line, ErrorCode.BAD_OPERAND, f"{line.mnemonic} needs an operand")
        return

    if s.startswith("="):
        if byte_constant_size(s[1:]) is None:
            _set_error(line, ErrorCode.BAD_OPERAND, f"bad literal '{s}'")
        else:
            line.operand_kind = LITERAL
        return
    if s.startswith("#"):
        line.addr_mode, s = IMMEDIATE, s[1:]
    elif s.startswith("@"):
        line.addr_mode, s = INDIRECT, s[1:]
    if s.upper().endswith(",X"):
        if line.addr_mode != SIMPLE:
            _set_error(line, ErrorCode.BAD_OPERAND, "',X' cannot be combined with '#' or '@'")
            return
        line.addr_mode, s = INDEXED, s[:-2]

    if s.isdigit():
        return                                              # a number: operand_kind stays None
    if is_symbol_name(s):
        line.operand_kind = SYMBOL
    else:
        _set_error(line, ErrorCode.BAD_OPERAND, f"'{line.operand}'")
