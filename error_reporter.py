# Error Reporter (Person B): one place where every component reports errors
#
# Contract (interfaces.ErrorReporter):  report(line_no, message)
# Errors are kept in order, printed on the console (R8), and read later by
# the Trace Writer and the GUI through all().
#
# Decision O5 (B + C): a short code plus a message, built with error_message():
#     "E05 format 3 displacement out of range (-2048..2047): disp 2100"
from enum import Enum


class ErrorCode(Enum):
    UNKNOWN_INSTRUCTION = ("E01", "unknown instruction")
    BAD_OPERAND = ("E02", "bad operand")
    WRONG_PREFIX = ("E03", "wrong prefix")
    DUPLICATE_LABEL = ("E04", "duplicate label")
    F3_OUT_OF_RANGE = ("E05", "format 3 displacement out of range (-2048..2047)")
    F5_CONSTANT = ("E06", "format 5 constant must be 0..255")
    F5_REGISTER = ("E07", "format 5 register must be A, X, L, B, S or T")
    F6_ADDRESS = ("E08", "format 6 address above FFFF")
    F6_INDEXED = ("E09", "format 6 cannot use ,X (indexed)")
    F6_IMM_IND = ("E10", "format 6 cannot use # or @")
    ODD_HEX = ("E11", "odd number of hex digits in X'...'")
    UNDEFINED_SYMBOL = ("E12", "undefined symbol at END")
    UNSUPPORTED_DIRECTIVE = ("E13", "directive not supported")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def text(self) -> str:
        return self.value[1]


def error_message(code: ErrorCode, detail: str = "") -> str:
    return f"{code.code} {code.text}" + (f": {detail}" if detail else "")


class ErrorReporter:
    def __init__(self, echo: bool = True) -> None:
        self._errors: list[tuple[int, str]] = []
        self._echo = echo

    def report(self, line_no: int, message: str) -> None:
        self._errors.append((line_no, message))
        if self._echo:
            print(f"Error (Line {line_no}): {message}")

    def errors_for(self, line_no: int) -> list[str]:
        return [m for n, m in self._errors if n == line_no]

    def all(self) -> list[tuple[int, str]]:
        """A copy of every error so far, in order (Trace Writer and GUI)."""
        return list(self._errors)

    def has_errors(self) -> bool:
        return bool(self._errors)
