# Front end (Person B): Lexer -> Parser -> Rearranger (R1) in one call, for the Driver
#
#     lines = run_front_end("TESTFW.txt", "TESTFW_student_rearranged.txt")
#     states = driver.assemble(lines)
#
# Run alone to check B's part:   python front_end.py TESTFW.txt
import sys
from pathlib import Path

from lexer import lex_file
from parser import parse_all
from rearranger import (compute_addresses, rearrange, report_lines,
                        start_address, write_rearranged)
from structs import ParsedLine


def run_front_end(source_path: str, rearranged_path: str | None = None) -> list[ParsedLine]:
    lines = parse_all(lex_file(source_path))
    rearrange(lines)
    if rearranged_path:
        write_rearranged(lines, rearranged_path)
    return lines


def student_name(source_path: str, kind: str) -> str:
    """TESTFW.txt -> TESTFW_student_rearranged.txt (spec section 6 names)."""
    path = Path(source_path)
    stem = path.stem if path.stem.endswith("_student") else path.stem + "_student"
    return str(path.with_name(f"{stem}_{kind}.txt"))


def main(path: str) -> None:
    out = student_name(path, "rearranged")
    lines = run_front_end(path, out)
    print("\n".join(report_lines(lines)), "\n")
    addr = compute_addresses(lines, start_address(lines))
    print(f"{'LINE':<5}{'LOC':<6}{'STATEMENT':<28}{'FMT':<4}{'SIZE':<6}{'ADDR_MODE':<11}{'KIND':<9}ERROR")
    for line in lines:
        op = (line.prefix or "") + line.mnemonic
        stmt = f"{line.label or '':<8}{op:<8}{line.operand or ''}"
        print(f"{line.line_no:<5}{addr[line.line_no]:04X}  {stmt:<28}{line.format or '-':<4}"
              f"{line.size:<6}{line.addr_mode or '-':<11}{line.operand_kind or '-':<9}{line.error or ''}")
    end = next((x for x in lines if x.mnemonic == "END"), lines[-1])
    print(f"\nprogram length = {addr[end.line_no] - start_address(lines):06X}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "TESTFW.txt")
