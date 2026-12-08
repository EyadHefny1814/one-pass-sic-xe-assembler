"""encoder.py -- Person C.  Builds the object code of instructions, WORD and BYTE.

target is the address of the name or literal in the operand; None means it is
not known yet, so dummy zeros are written (mask 0).
"""
from interfaces import EncodeResult
from optab import REGISTERS
from structs import ParsedLine


class Encoder:
    def __init__(self, checker) -> None:
        self._checker = checker

    def encode(self, line: ParsedLine, address: int,
               target: int | None) -> EncodeResult:
        # 1. the Checker decides whether the line is an error
        message = self._checker.check(line, address, target)
        if message:
            return EncodeResult(error=message)
        # 2. build the code by format, as upper-case hex text
        try:
            if line.mnemonic == "WORD":
                return self._word(line, target)
            if line.mnemonic == "BYTE":
                return self._byte(line)
            fmt = line.format
            if fmt == 1:
                return EncodeResult(f"{line.opcode:02X}")
            if fmt == 2:
                return EncodeResult(self._format2(line))
            if fmt == 3:
                return EncodeResult(self._format3(line, address, target))
            if fmt == 4:
                return self._format4(line, target)
            if fmt == 5:
                return EncodeResult(self._format5(line))
            if fmt == 6:
                return self._format6(line, target)
        except (KeyError, ValueError, IndexError):
            return EncodeResult(error="bad operand")
        # RESW, RESB, START, END, LTORG: no object code
        return EncodeResult()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _ni_x(line):
        mode = line.addr_mode
        if mode == "IMMEDIATE":
            n, i = 0, 1
        elif mode == "INDIRECT":
            n, i = 1, 0
        else:                                  # SIMPLE and INDEXED
            n, i = 1, 1
        x = 8 if mode == "INDEXED" else 0
        return n, i, x

    @staticmethod
    def _number(line):
        return int(line.operand.lstrip("#@").strip())

    @staticmethod
    def _has_name(line):
        return line.operand_kind in ("SYMBOL", "LITERAL")

    # ------------------------------------------------------------------ formats
    def _format2(self, line):
        parts = [p.strip() for p in (line.operand or "").split(",")]
        r1 = r2 = 0
        mn = line.mnemonic
        if mn in ("CLEAR", "TIXR"):
            r1 = REGISTERS[parts[0].upper()]
        elif mn in ("SHIFTL", "SHIFTR"):
            r1 = REGISTERS[parts[0].upper()]
            r2 = int(parts[1]) - 1
        elif mn == "SVC":
            r1 = int(parts[0])
        else:
            r1 = REGISTERS[parts[0].upper()]
            r2 = REGISTERS[parts[1].upper()]
        return f"{line.opcode:02X}{r1:X}{r2:X}"

    def _format3(self, line, address, target):
        n, i, x = self._ni_x(line)
        first = (line.opcode & 0xFC) | (n << 1) | i
        if line.operand is None:                       # RSUB
            xbpe, disp = 0, 0
        elif self._has_name(line):                     # name or literal: PC-relative
            xbpe = x | 2
            disp = 0 if target is None else target - (address + 3)
        else:                                          # immediate number
            xbpe, disp = 0, self._number(line)
        return f"{first:02X}{xbpe:X}{disp & 0xFFF:03X}"

    def _format4(self, line, target):
        n, i, x = self._ni_x(line)
        first = (line.opcode & 0xFC) | (n << 1) | i
        mask = 0
        if line.operand is None:
            addr = 0
        elif self._has_name(line):
            addr = 0 if target is None else target
            if target is not None:
                mask = 0x01F
        else:
            addr = self._number(line)
        return EncodeResult(f"{first:02X}{x | 1:X}{addr & 0xFFFFF:05X}", mask)

    def _format5(self, line):
        parts = [p.strip() for p in line.operand.split(",")]
        reg = REGISTERS[parts[0].upper()]
        return f"{line.opcode:02X}{reg:X}0{int(parts[1]) & 0xFF:02X}"

    def _format6(self, line, target):
        mask = 0
        addr = 0
        if line.operand is not None and self._has_name(line) and target is not None:
            addr, mask = target, 0x00F
        elif line.operand is not None and not self._has_name(line):
            addr = self._number(line)          # &LDA 4096: a constant address, mask 0
        return EncodeResult(f"{line.opcode & 0xFC:02X}{addr & 0xFFFF:04X}", mask)

    # ------------------------------------------------------------------ data
    def _word(self, line, target):
        if self._has_name(line):
            if target is None:
                return EncodeResult("000000")
            return EncodeResult(f"{target & 0xFFFFFF:06X}", 0x03F)
        return EncodeResult(f"{int(line.operand) & 0xFFFFFF:06X}")

    def _byte(self, line):
        text = line.operand.strip()
        kind, data = text[0].upper(), text[2:-1]
        if kind == "C":
            return EncodeResult(data.encode("ascii").hex().upper())
        if kind == "X":
            return EncodeResult(data.upper())
        raise ValueError("BYTE")
