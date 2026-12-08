# Driver: loops over the parsed lines and owns LOCCTR
from interfaces import ErrorReporter, LiteralTable, SymbolTable
from line_processor import LineProcessor
from object_writer import ObjectWriter
from structs import LineState, ParsedLine

DIRECTIVES = {"START", "END", "LTORG", "RESW", "RESB", "WORD", "BYTE"}


class Driver:
    def __init__(self, processor: LineProcessor, writer: ObjectWriter,
                 symtab: SymbolTable, littab: LiteralTable,
                 errors: ErrorReporter) -> None:
        self._processor = processor
        self._writer = writer
        self._symtab = symtab
        self._littab = littab
        self._errors = errors

    # lines: the rearranged, parsed source. Returns one LineState per line
    def assemble(self, lines: list[ParsedLine]) -> list[LineState]:
        states = []
        start = locctr = 0
        first_instruction = None
        started = ended = False

        for line in lines:
            before, code = locctr, ""

            if line.mnemonic == "START":
                start = locctr = before = self._start_address(line)
                self._writer.start(line.label or "", start)
                self._program = line.label
                started = True
            else:
                if not started:
                    self._writer.start("", 0)
                    self._errors.report(line.line_no, "missing START")
                    started = True

                if line.mnemonic == "END":
                    locctr = self._end(line, locctr, start, first_instruction)
                    ended = True
                elif line.mnemonic == "LTORG":
                    if line.error:
                        self._errors.report(line.line_no, line.error)
                    else:
                        locctr = self._littab.place_pool(locctr)
                else:
                    if (first_instruction is None and not line.error
                            and line.mnemonic not in DIRECTIVES):
                        first_instruction = locctr
                    locctr, code = self._processor.process(line, locctr)

            states.append(self._state(line, before, code))
            if ended:
                break

        if lines and not ended:
            last = lines[-1].line_no
            self._errors.report(last, "missing END")
            end_line = ParsedLine(last, mnemonic="END")
            self._end(end_line, locctr, start, first_instruction)
        return states

    def _start_address(self, line: ParsedLine) -> int:
        if line.error:
            self._errors.report(line.line_no, line.error)
        try:
            return int(line.operand or "0", 16)
        except ValueError:
            self._errors.report(line.line_no, "bad START address")
            return 0

    def _end(self, line: ParsedLine, locctr: int, start: int,
             first_instruction: int | None) -> int:
        if line.error:
            self._errors.report(line.line_no, line.error)
        locctr = self._littab.place_pool(locctr)

        for name, line_no in self._symtab.undefined_symbols():
            self._errors.report(line_no, f"undefined symbol {name}")

        entry = start if first_instruction is None else first_instruction
        if line.operand:
            address = self._symtab.lookup(line.operand)
            if address is None and line.operand == getattr(self, "_program", None):
                address = start               # O6: "END COPY" names the program: its start
            if address is None:
                self._errors.report(line.line_no,
                                    f"undefined entry point {line.operand}")
            else:
                entry = address

        self._writer.end(entry, locctr)
        return locctr

    def _state(self, line: ParsedLine, locctr: int, code: str) -> LineState:
        parts = [line.label or "",
                 (line.prefix or "") + line.mnemonic,
                 line.operand or ""]
        statement = f"{parts[0]:<8} {parts[1]:<7} {parts[2]}".rstrip()
        return LineState(line.line_no, locctr, statement, code,
                         self._symtab.snapshot(), self._littab.snapshot(),
                         self._writer.snapshot())
