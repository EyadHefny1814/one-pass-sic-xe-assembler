import tempfile
from pathlib import Path

from driver import Driver
from interfaces import EncodeResult, Reference
from line_processor import LineProcessor
from object_writer import ObjectWriter
from resolver import Resolver
from structs import MoveStatus, ParsedLine
from symtab import SymbolTable
from trace_writer import TraceWriter


class FakeEncoder:
    def encode(self, line: ParsedLine, address: int, target: int | None) -> EncodeResult:
        if line.mnemonic == "WORD":
            return EncodeResult("000005", 0)
        addr = 0 if target is None else target
        return EncodeResult(f"3F1{addr:05X}", 0x01F)


class FakeLittab:
    def lookup(self, text: str) -> int | None:
        return None

    def add_reference(self, text: str, ref: Reference) -> None:
        pass

    def place_pool(self, locctr: int) -> int:
        return locctr

    def snapshot(self) -> list:
        return [("=C'EOF'", 0x1010)]


class FakeErrors:
    def __init__(self) -> None:
        self.messages: list[tuple[int, str]] = []

    def report(self, line_no: int, message: str) -> None:
        self.messages.append((line_no, message))

    def errors(self) -> list[tuple[int, str]]:
        return list(self.messages)


symtab = SymbolTable()
littab = FakeLittab()
writer = ObjectWriter()
errors = FakeErrors()
encoder = FakeEncoder()
resolver = Resolver(symtab, encoder, writer, errors)
processor = LineProcessor(symtab, littab, encoder, resolver, writer, errors)
driver = Driver(processor, writer, symtab, littab, errors)

lines = [
    ParsedLine(1, label="DEMO", mnemonic="START", operand="1000"),
    ParsedLine(2, label="COUNT", mnemonic="WORD", operand="5", size=3,
               move_status=MoveStatus.MOVED),
    ParsedLine(3, label="FIRST", prefix="+", mnemonic="J", operand="BIG",
               operand_kind="SYMBOL", size=4),
    ParsedLine(4, label="BIG", mnemonic="RESB", operand="3000", size=3000,
               move_status=MoveStatus.BLOCKED, blocked_by="line 3"),
    ParsedLine(5, mnemonic="END", operand="FIRST"),
]

states = driver.assemble(lines)
tw = TraceWriter()

with tempfile.TemporaryDirectory() as tmp:
    out_file = Path(tmp) / "TESTFW_student_trace.txt"
    written = tw.write(states, path=out_file, lines=lines, errors=errors.errors(),
                       print_console_errors=False)
    text = written.read_text(encoding="utf-8")

assert "=== REARRANGEMENT REPORT ===" in text
assert "COUNT" in text and "-> MOVED" in text
assert "BIG" in text and "-> BLOCKED (blocked by line 3)" in text
assert "=== ERRORS ===\nNone" in text
assert "=== ASSEMBLY TRACE ===" in text
assert "LOCCTR: 1003" in text
assert "(open)" in text
assert "=C'EOF'" in text
assert "E 001003" in text

print("trace writer tests passed")
