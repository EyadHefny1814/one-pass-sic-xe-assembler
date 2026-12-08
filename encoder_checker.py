# Encoder Checker (Person B). The Encoder is one box with two owners (D08):
#   B's Checker says if a line can be encoded; C's Encoder builds the bytes.
#
# C's Encoder calls it first:
#     encoder = Encoder(Checker())
#     message = checker.check(line, address, target)   # error message, or None when OK
#
#   address  where the line starts (for a correction: the waiting line's address)
#   target   address of the name or literal, or None when not known yet
#            (a forward reference: dummy zeros, nothing to range-check yet)
#
# The Resolver and the literal pool re-encode with the real target, so late
# errors (format 3 out of range, format 6 above FFFF) come from the same check.
from error_reporter import ErrorCode, error_message
from parser import IMMEDIATE, INDEXED, INDIRECT, LITERAL, SYMBOL
from structs import ParsedLine

F5_REGISTERS = {"A", "X", "L", "B", "S", "T"}


def _fail(code: ErrorCode, detail: str = "") -> str:
    return error_message(code, detail)


def _odd_hex(text: str) -> bool:
    t = text[1:] if text.startswith("=") else text
    return len(t) >= 3 and t[0].upper() == "X" and len(t[2:-1]) % 2 == 1


def _number(line: ParsedLine) -> int | None:
    """LDA #5 -> 5, &LDA 4096 -> 4096; None if the operand is not a number."""
    s = (line.operand or "").lstrip("#@").removesuffix(",X").removesuffix(",x")
    return int(s) if s.isdigit() else None


def check(line: ParsedLine, address: int, target: int | None) -> str | None:
    """The error message for this line, or None when it can be encoded."""
    if line.error:
        return line.error

    if line.format is None:                       # directives
        if line.mnemonic == "BYTE" and _odd_hex(line.operand or ""):
            return _fail(ErrorCode.ODD_HEX, line.operand)
        if line.mnemonic == "WORD" and line.operand_kind != SYMBOL:
            value = int(line.operand)
            if not -(1 << 23) <= value < (1 << 24):
                return _fail(ErrorCode.BAD_OPERAND, f"WORD {value} does not fit in 3 bytes")
        return None

    if line.operand_kind == LITERAL and _odd_hex(line.operand):
        return _fail(ErrorCode.ODD_HEX, line.operand)

    if line.format == 5:
        reg, const = [x.strip() for x in line.operand.split(",")]
        if reg.upper() not in F5_REGISTERS:
            return _fail(ErrorCode.F5_REGISTER, reg)
        if not const.isdigit() or int(const) > 255:
            return _fail(ErrorCode.F5_CONSTANT, const)
        return None

    if line.format == 6:
        if line.addr_mode == INDEXED:
            return _fail(ErrorCode.F6_INDEXED, line.operand)
        if line.addr_mode in (IMMEDIATE, INDIRECT):
            return _fail(ErrorCode.F6_IMM_IND, line.operand)
        addr = _number(line) if line.operand_kind is None else target
        if addr is not None and addr > 0xFFFF:
            return _fail(ErrorCode.F6_ADDRESS, f"{addr:X}")
        return None

    if line.format == 3 and line.mnemonic != "RSUB":
        if line.operand_kind is None:             # a number goes into disp (p = 0)
            value = _number(line)
            if value is not None and value > 0xFFF:
                return _fail(ErrorCode.BAD_OPERAND, f"{value} does not fit in 12 bits (use +)")
        elif target is not None:                  # PC-relative, no BASE in this project
            disp = target - (address + 3)
            if not -2048 <= disp <= 2047:
                return _fail(ErrorCode.F3_OUT_OF_RANGE, f"disp {disp}")
        return None

    if line.format == 4:
        addr = _number(line) if line.operand_kind is None else target
        if addr is not None and addr > 0xFFFFF:
            return _fail(ErrorCode.BAD_OPERAND, f"{addr:X} does not fit in 20 bits")
    return None                                   # formats 1 and 2: fully checked by the Parser


class Checker:
    """The object C's Encoder takes: Encoder(Checker())."""

    def check(self, line: ParsedLine, address: int, target: int | None) -> str | None:
        return check(line, address, target)
