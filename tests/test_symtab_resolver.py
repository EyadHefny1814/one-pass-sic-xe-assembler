from driver import Driver
from interfaces import EncodeResult, Reference
from line_processor import LineProcessor
from object_writer import ObjectWriter
from resolver import Resolver
from structs import ParsedLine
from symtab import SymbolTable


class FakeEncoder:
    def encode(self, line: ParsedLine, address: int, target: int | None) -> EncodeResult:
        if line.mnemonic == "WORD":
            if line.operand_kind == "SYMBOL":
                val = 0 if target is None else target
                return EncodeResult(f"{val:06X}", 0x03F)
            return EncodeResult(f"{int(line.operand or '0'):06X}", 0)
        if line.mnemonic == "BADF3" and target is not None:
            return EncodeResult(error="displacement out of range")
        addr = 0 if target is None else target
        if line.prefix == "+":
            return EncodeResult(f"3F1{addr:05X}", 0x01F)
        return EncodeResult(f"3F2{addr:03X}", 0)


class FakeLittab:
    def lookup(self, text: str) -> int | None:
        return None

    def add_reference(self, text: str, ref: Reference) -> None:
        pass

    def place_pool(self, locctr: int) -> int:
        return locctr

    def snapshot(self) -> list:
        return []


class FakeErrors:
    def __init__(self) -> None:
        self.messages: list[tuple[int, str]] = []

    def report(self, line_no: int, message: str) -> None:
        self.messages.append((line_no, message))


# 1. SymbolTable unit tests: forward ref does not count as defined
st = SymbolTable()
ref1 = Reference(0x1000, ParsedLine(2, mnemonic="J", operand="ALPHA", operand_kind="SYMBOL", size=4, prefix="+"))
ref2 = Reference(0x1004, ParsedLine(3, mnemonic="LDA", operand="ALPHA", operand_kind="SYMBOL", size=4, prefix="+"))
st.add_reference("ALPHA", ref1)
st.add_reference("ALPHA", ref2)
assert st.lookup("ALPHA") is None
assert st.undefined_symbols() == [("ALPHA", 2)]

snap_before = st.snapshot()
assert len(snap_before) == 1
assert snap_before[0].defined is False
assert snap_before[0].waiting == (0x1000, 0x1004)

# Define preserves waiting list and lookup returns address; prior snapshot stays immutable
st.define("ALPHA", 0x1010)
assert st.lookup("ALPHA") == 0x1010
assert st.undefined_symbols() == []
assert snap_before[0].defined is False  # snapshot did not mutate

# 2. Resolver: no-op when nothing is waiting (does not flush open T record)
writer = ObjectWriter()
writer.start("DEMO", 0x1000)
writer.add(0x1000, "B400")
errors = FakeErrors()
resolver = Resolver(st, FakeEncoder(), writer, errors)
resolver.resolve("UNUSED")
assert writer.snapshot()[-1].endswith("(open)")

# 3. Resolver: flushes once, emits corrections oldest-first, clears waiting list
writer.add(0x1002, "B410")
resolver.resolve("ALPHA")
assert st.pop_references("ALPHA") == []
recs = writer.snapshot()
assert recs == [
    "H DEMO   001000 000000",
    "T 001000 04 000 B400 B410",
    "T 001000 04 01F 3F101010",
    "T 001004 04 01F 3F101010",
], recs

# 4. Resolver: encoder error during correction reports on ref's line and skips correction
st2 = SymbolTable()
bad_ref = Reference(0x1000, ParsedLine(7, mnemonic="BADF3", operand="FAR", operand_kind="SYMBOL", size=3))
st2.add_reference("FAR", bad_ref)
st2.define("FAR", 0x5000)
w2 = ObjectWriter()
w2.start("ERR", 0x1000)
e2 = FakeErrors()
Resolver(st2, FakeEncoder(), w2, e2).resolve("FAR")
assert e2.messages == [(7, "displacement out of range")]
assert len(w2.snapshot()) == 1  # only H record, no correction T record

# 5. Full integration with Person A's Driver + LineProcessor + ObjectWriter
symtab = SymbolTable()
littab = FakeLittab()
writer = ObjectWriter()
errors = FakeErrors()
encoder = FakeEncoder()
resolver = Resolver(symtab, encoder, writer, errors)
processor = LineProcessor(symtab, littab, encoder, resolver, writer, errors)
driver = Driver(processor, writer, symtab, littab, errors)

program = [
    ParsedLine(1, label="DEMO", mnemonic="START", operand="1000"),
    ParsedLine(2, label="FIRST", prefix="+", mnemonic="J", operand="TARGET", operand_kind="SYMBOL", size=4),
    ParsedLine(3, mnemonic="LDA", operand="MISSING", operand_kind="SYMBOL", size=3),
    ParsedLine(4, label="TARGET", mnemonic="WORD", operand="5", size=3),
    ParsedLine(5, mnemonic="END", operand="FIRST"),
]
states = driver.assemble(program)
assert len(states) == 5
assert errors.messages == [(3, "undefined symbol MISSING")]
assert writer.snapshot() == [
    "H DEMO   001000 00000A",
    "T 001000 07 000 3F100000 3F2000",
    "T 001000 04 01F 3F101007",
    "T 001007 03 000 000005",
    "E 001000",
], writer.snapshot()

print("symtab and resolver tests passed")
