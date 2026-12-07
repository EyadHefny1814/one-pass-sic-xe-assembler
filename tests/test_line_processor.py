from interfaces import EncodeResult
from line_processor import LineProcessor
from object_writer import ObjectWriter
from structs import ParsedLine


class FakeTable:
    def __init__(self):
        self.addresses = {}
        self.refs = {}

    def lookup(self, name):
        return self.addresses.get(name)

    def define(self, name, address):
        self.addresses[name] = address

    def add_reference(self, name, ref):
        self.refs.setdefault(name, []).append(ref)


class FakeEncoder:
    def encode(self, line, address, target):
        if line.mnemonic == "BAD":
            return EncodeResult(error="bad operand")
        if target is None:
            return EncodeResult("3F100000", 0x01F)
        return EncodeResult(f"3F1{target:05X}", 0x01F)


class FakeResolver:
    def __init__(self):
        self.called = []

    def resolve(self, symbol):
        self.called.append(symbol)


class FakeErrors:
    def __init__(self):
        self.messages = []

    def report(self, line_no, message):
        self.messages.append((line_no, message))


symtab, littab = FakeTable(), FakeTable()
resolver, errors = FakeResolver(), FakeErrors()
writer = ObjectWriter()
writer.start("T", 0)
lp = LineProcessor(symtab, littab, FakeEncoder(), resolver, writer, errors)


def jump(n, operand, label=None):
    return ParsedLine(n, label=label, mnemonic="J", operand=operand,
                      operand_kind="SYMBOL", size=4)


# forward reference: dummy zeros, waiting list, mask forced to 0
assert lp.process(jump(1, "SKIP"), 0) == (4, "3F100000")
assert symtab.refs["SKIP"][0].address == 0
assert writer.snapshot()[1].startswith("T 000000 04 000")

# label defined and resolved, then a known operand is cut with its mask
assert lp.process(jump(2, "SKIP", label="SKIP"), 4) == (8, "3F100004")
assert symtab.addresses["SKIP"] == 4 and resolver.called == ["SKIP"]
assert writer.snapshot()[1].startswith("T 000000 08 01F")

# duplicate label, parser error, encoder error: no code, LOCCTR advances
assert lp.process(jump(3, "SKIP", label="SKIP"), 8) == (12, "")
assert lp.process(ParsedLine(4, mnemonic="X", size=3, error="unknown"), 12) == (15, "")
assert lp.process(ParsedLine(5, mnemonic="BAD", operand="Q",
                             operand_kind="SYMBOL", size=3), 15) == (18, "")
assert "Q" not in symtab.refs
assert [m[0] for m in errors.messages] == [3, 4, 5]

# reserved space produces no code
assert lp.process(ParsedLine(6, mnemonic="RESW", size=30), 18) == (48, "")

# literal goes to the literal table, with ,X removed
lp.process(ParsedLine(7, mnemonic="LDCH", operand="=C'A,B',X",
                      operand_kind="LITERAL", size=3), 48)
assert "=C'A,B'" in littab.refs
print("line processor tests passed")
