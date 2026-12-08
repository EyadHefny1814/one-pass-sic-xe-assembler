# main.py: runs the whole one-pass assembler
#
#     python main.py TESTFW.txt
#     python main.py TESTFW.txt my_object.txt     (also export the object program to my_object.txt)
#     python main.py TESTFW.txt --log             (print everything the assembler did, line by line)
#
# Writes the three files of spec section 6, next to the source:
#     TESTFW_student_rearranged.txt   (R1)
#     TESTFW_student_obj.txt          (H, T, E records)
#     TESTFW_student_trace.txt        (R7: R1 report, errors, state after every line)
# Errors are printed on the console with their line number (R8).
import sys
from dataclasses import dataclass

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
from structs import LineState, ParsedLine
from trace_writer import TraceWriter


@dataclass
class AssemblyResult:
    """Everything one run produced; the GUI shows this (decision D13)."""
    lines: list[ParsedLine]            # rearranged, parsed source
    states: list[LineState]            # the state after every line
    errors: list[tuple[int, str]]      # (line_no, message), in order
    object_program: list[str]          # H, T, E records as written to the obj file


def object_file_line(record: str) -> str:
    """'H TESTFW 000000 000028' -> 'HTESTFW000000000028' (spec R6 layout, no spaces).
    The program name keeps its 6-character padding."""
    if record.startswith("H"):
        name, rest = record[2:8], record[8:].split()
        return "H" + name.ljust(6) + "".join(rest)
    return record.replace(" ", "")


def run(source: str, echo_errors: bool = True) -> AssemblyResult:
    # front end (B): Lexer -> Parser -> R1, writes the rearranged source
    lines = run_front_end(source, student_name(source, "rearranged"))

    # core (A, C, D)
    errors = ErrorReporter(echo=echo_errors)
    writer = ObjectWriter()
    symtab = SymbolTable()
    encoder = Encoder(Checker())
    littab = LiteralTable(writer, encoder, errors)
    resolver = Resolver(symtab, encoder, writer, errors)
    processor = LineProcessor(symtab, littab, encoder, resolver, writer, errors)
    states = Driver(processor, writer, symtab, littab, errors).assemble(lines)

    # outputs
    object_program = [object_file_line(r) for r in writer.snapshot()]
    with open(student_name(source, "obj"), "w", encoding="utf-8") as f:
        f.write("\n".join(object_program) + "\n")
    TraceWriter().write(states, student_name(source, "trace"), lines=lines,
                        errors=errors.all(), print_console_errors=False)
    return AssemblyResult(lines, states, errors.all(), object_program)


def assemble(source: str) -> list[tuple[int, str]]:
    return run(source).errors


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--log"]
    show_log = "--log" in sys.argv[1:]
    sys.argv[1:] = args
    source = sys.argv[1] if len(sys.argv) > 1 else "TESTFW.txt"
    result = run(source, echo_errors=not show_log)
    if show_log:
        from monitor_log import print_log
        print_log(result)
        print()
    found = result.errors
    for kind in ("rearranged", "obj", "trace"):
        print(f"wrote {student_name(source, kind)}")
    if len(sys.argv) > 2:                                  # export the object program
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write("\n".join(result.object_program) + "\n")
        print(f"exported object program to {sys.argv[2]}")
    print(f"{len(found)} error(s)" if found else "no errors")


if __name__ == "__main__":
    main()
