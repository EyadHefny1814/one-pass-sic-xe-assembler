# Resolver: patches forward-referenced instructions once their symbol is defined
from interfaces import Encoder, ErrorReporter
from object_writer import ObjectWriter
from symtab import SymbolTable


class Resolver:
    def __init__(self, symtab: SymbolTable, encoder: Encoder,
                 writer: ObjectWriter, errors: ErrorReporter) -> None:
        self._symtab = symtab
        self._encoder = encoder
        self._writer = writer
        self._errors = errors

    def resolve(self, symbol: str) -> None:
        refs = self._symtab.pop_references(symbol)
        if not refs:
            return

        target = self._symtab.lookup(symbol)
        if target is None:
            return

        self._writer.flush()
        for ref in refs:
            result = self._encoder.encode(ref.line, ref.address, target)
            if result.error:
                self._errors.report(ref.line.line_no, result.error)
                continue
            self._writer.correction(ref.address, result.code, result.mask)
