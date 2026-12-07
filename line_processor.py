# Line Processor: handles one parsed line (label step, then operation step)
from interfaces import (Encoder, ErrorReporter, LiteralTable, Reference,
                        Resolver, SymbolTable)
from object_writer import ObjectWriter
from structs import ParsedLine

# values of ParsedLine.operand_kind that need a table (agree with Person B)
SYMBOL = "SYMBOL"
LITERAL = "LITERAL"


class LineProcessor:
    def __init__(self, symtab: SymbolTable, littab: LiteralTable,
                 encoder: Encoder, resolver: Resolver,
                 writer: ObjectWriter, errors: ErrorReporter) -> None:
        self._symtab = symtab
        self._littab = littab
        self._encoder = encoder
        self._resolver = resolver
        self._writer = writer
        self._errors = errors

    # called by the Driver, returns (new LOCCTR, object code of this line)
    def process(self, line: ParsedLine, locctr: int) -> tuple[int, str]:
        label_ok = self._label_step(line, locctr)
        next_locctr = locctr + line.size

        if line.error:
            self._errors.report(line.line_no, line.error)
        if line.error or not label_ok:
            self._writer.gap()
            return next_locctr, ""

        if line.mnemonic in ("RESW", "RESB"):
            self._writer.gap()
            return next_locctr, ""

        return next_locctr, self._operation_step(line, locctr)

    def _label_step(self, line: ParsedLine, locctr: int) -> bool:
        if not line.label:
            return True
        if self._symtab.lookup(line.label) is not None:
            self._errors.report(line.line_no, f"duplicate label {line.label}")
            return False
        self._symtab.define(line.label, locctr)
        self._resolver.resolve(line.label)
        return True

    def _operation_step(self, line: ParsedLine, locctr: int) -> str:
        table, name, target = None, "", None
        if line.operand_kind == SYMBOL:
            table = self._symtab
            name = line.operand.lstrip("#@").split(",")[0]
        elif line.operand_kind == LITERAL:
            table = self._littab
            name = line.operand.removesuffix(",X")
        if table is not None:
            target = table.lookup(name)

        result = self._encoder.encode(line, locctr, target)
        if result.error:
            self._errors.report(line.line_no, result.error)
            self._writer.gap()
            return ""

        forward = table is not None and target is None
        if forward:
            table.add_reference(name, Reference(locctr, line))
        self._writer.add(locctr, result.code, 0 if forward else result.mask)
        return result.code
