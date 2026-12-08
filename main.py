# main.py: runs the whole one-pass assembler
#
#     python main.py TESTFW.txt
#
# Writes the three files of spec section 6, next to the source:
#     TESTFW_student_rearranged.txt   (R1)
#     TESTFW_student_obj.txt          (H, T, E records)
#     TESTFW_student_trace.txt        (R7: R1 report, errors, state after every line)
# Errors are printed on the console with their line number (R8).
import sys

from driver import Driver
from encoder import Encoder
from encoder_checker import Checker
from error_reporter import ErrorReporter
from front_end import run_front_end, student_name
from line_processor import LineProcessor
from littab import LiteralTable
from object_writer import ObjectWriter
from resolver import Resolver
from symtab import SymbolTable
from trace_writer import TraceWriter


def object_file_line(record: str) -> str:
    """'H TESTFW 000000 000028' -> 'HTESTFW000000000028' (spec R6 layout, no spaces).
    The program name keeps its 6-character padding."""
    if record.startswith("H"):
        name, rest = record[2:8], record[8:].split()
        return "H" + name.ljust(6) + "".join(rest)
    return record.replace(" ", "")


def assemble(source: str) -> list[tuple[int, str]]:
    # front end (B): Lexer -> Parser -> R1, writes the rearranged source
    lines = run_front_end(source, student_name(source, "rearranged"))

    # core (A, C, D)
    errors = ErrorReporter()
    writer = ObjectWriter()
    symtab = SymbolTable()
    encoder = Encoder(Checker())
    littab = LiteralTable(writer, encoder, errors)
    resolver = Resolver(symtab, encoder, writer, errors)
    processor = LineProcessor(symtab, littab, encoder, resolver, writer, errors)
    states = Driver(processor, writer, symtab, littab, errors).assemble(lines)

    # outputs
    with open(student_name(source, "obj"), "w", encoding="utf-8") as f:
        for record in writer.snapshot():
            f.write(object_file_line(record) + "\n")
    TraceWriter().write(states, student_name(source, "trace"), lines=lines,
                        errors=errors.all(), print_console_errors=False)
    return errors.all()


def main() -> None:
    source = sys.argv[1] if len(sys.argv) > 1 else "TESTFW.txt"
    found = assemble(source)
    for kind in ("rearranged", "obj", "trace"):
        print(f"wrote {student_name(source, kind)}")
    print(f"{len(found)} error(s)" if found else "no errors")


if __name__ == "__main__":
    main()
