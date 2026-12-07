from driver import Driver
from object_writer import ObjectWriter
from structs import ParsedLine


class FakeTable:
    def __init__(self):
        self.addresses = {}
        self.missing = []

    def lookup(self, name):
        return self.addresses.get(name)

    def snapshot(self):
        return list(self.addresses.items())

    def undefined_symbols(self):
        return self.missing

    def place_pool(self, locctr):
        return locctr


class FakeProcessor:
    def __init__(self, writer, symtab):
        self.writer, self.symtab = writer, symtab

    def process(self, line, locctr):
        if line.label:
            self.symtab.addresses[line.label] = locctr
        code = "000005" if line.mnemonic == "WORD" else "B400"
        self.writer.add(locctr, code)
        return locctr + len(code) // 2, code


class FakeErrors:
    def __init__(self):
        self.messages = []

    def report(self, line_no, message):
        self.messages.append((line_no, message))


def run(lines, missing=()):
    writer, symtab, errors = ObjectWriter(), FakeTable(), FakeErrors()
    symtab.missing = list(missing)
    driver = Driver(FakeProcessor(writer, symtab), writer, symtab,
                    FakeTable(), errors)
    return driver.assemble(lines), writer, errors


head = [ParsedLine(1, label="DEMO", mnemonic="START", operand="1000"),
        ParsedLine(2, label="NUM", mnemonic="WORD", operand="5"),
        ParsedLine(3, label="FIRST", mnemonic="CLEAR", operand="A")]

states, writer, errors = run(head + [ParsedLine(4, mnemonic="END", operand="FIRST")])
assert writer.snapshot() == ["H DEMO   001000 000005",
                             "T 001000 05 000 000005 B400",
                             "E 001003"], writer.snapshot()
assert [s.locctr for s in states] == [0x1000, 0x1000, 0x1003, 0x1005]
assert states[1].records[-1].endswith("(open)")
assert errors.messages == []

# END without operand: entry is the first instruction
_, writer, _ = run(head + [ParsedLine(4, mnemonic="END")])
assert writer.snapshot()[-1] == "E 001003"

# undefined symbol, undefined entry point, missing END
_, _, errors = run(head + [ParsedLine(4, mnemonic="END", operand="NOPE")],
                   missing=[("X", 3)])
assert [m[0] for m in errors.messages] == [3, 4]
_, writer, errors = run(head)
assert errors.messages == [(3, "missing END")]
assert writer.snapshot()[-1] == "E 001003"
print("driver tests passed")
