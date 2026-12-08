# Rearranger, R1 (Person B)
#
# Reorders the SAME ParsedLine list in place and fills move_status and
# blocked_by on every line (decision D03).
#
# Spec R1:
#   1. START stays first, END stays last; instructions and LTORG keep their order.
#   2. A variable is a labeled RESW, RESB, BYTE, or WORD with a decimal constant.
#      Variables move to just after START, keeping their relative order.
#      A WORD whose operand is a label is not moved; unlabeled data stays.
#   3. A variable stays if a format 3 instruction that refers to it was in
#      PC-relative range (-2048..2047) before the move and would not be after it.
#
# Decision O2 (B): "move all, then pull back". Assume every variable moves, lay
# the program out, block the variables a format 3 instruction can no longer
# reach, repeat until nothing new is blocked (it ends: variables only get blocked).
from parser import SYMBOL, LITERAL, literal_size, symbol_of
from structs import MoveStatus, ParsedLine

DISP_MIN, DISP_MAX = -2048, 2047
DATA = ("RESW", "RESB", "BYTE", "WORD")


def is_variable(line: ParsedLine) -> bool:
    if line.label is None or line.error is not None:
        return False
    if line.mnemonic in ("RESW", "RESB", "BYTE"):
        return True
    return line.mnemonic == "WORD" and line.operand_kind != SYMBOL


def start_address(lines: list[ParsedLine]) -> int:
    for line in lines:
        if line.mnemonic == "START":
            try:
                return int(line.operand or "0", 16)
            except ValueError:
                return 0
    return 0


def compute_addresses(order: list[ParsedLine], start: int) -> dict[int, int]:
    """{line_no: address}; literal pools at LTORG and END are counted."""
    addr, loc, pending = {}, start, []
    for line in order:
        addr[line.line_no] = loc
        if line.operand_kind == LITERAL:
            text = line.operand.removesuffix(",X")
            if text not in pending:
                pending.append(text)
        loc += line.size
        if line.mnemonic in ("LTORG", "END"):
            loc += sum(literal_size(t) for t in pending)
            pending = []
    return addr


def statement(line: ParsedLine) -> str:
    """Source text in the TESTFW layout (label in column 1, mnemonic in column 9)."""
    op = (line.prefix or "") + line.mnemonic
    return f"{line.label or '':<8}{op:<8}{line.operand or ''}".rstrip()


def _in_range(user: ParsedLine, var: ParsedLine, addr: dict[int, int]) -> bool:
    disp = addr[var.line_no] - (addr[user.line_no] + 3)
    return DISP_MIN <= disp <= DISP_MAX


def _layout(lines: list[ParsedLine], movers: list[ParsedLine]) -> list[ParsedLine]:
    start_idx = next((i for i, x in enumerate(lines) if x.mnemonic == "START"), -1)
    head = lines[:start_idx + 1]
    rest = [x for x in lines[start_idx + 1:] if x not in movers]
    return head + movers + rest


def rearrange(lines: list[ParsedLine]) -> None:
    start = start_address(lines)
    original = compute_addresses(lines, start)
    variables = [x for x in lines if is_variable(x)]
    users = [x for x in lines if x.format == 3 and x.operand_kind == SYMBOL and x.error is None]

    blocked: dict[str, ParsedLine] = {}
    while True:
        movers = [v for v in variables if v.label not in blocked]
        order = _layout(lines, movers)
        after = compute_addresses(order, start)
        new_blocks = {}
        for var in movers:
            for user in users:
                if (symbol_of(user) == var.label and _in_range(user, var, original)
                        and not _in_range(user, var, after)):
                    new_blocks[var.label] = user
                    break
        if not new_blocks:
            break
        blocked.update(new_blocks)

    for line in lines:
        line.move_status, line.blocked_by = MoveStatus.NOT_VARIABLE, None
    for var in variables:
        if var.label in blocked:
            user = blocked[var.label]
            var.move_status = MoveStatus.BLOCKED
            var.blocked_by = f"line {user.line_no}: {' '.join(statement(user).split())}"
        else:
            var.move_status = MoveStatus.MOVED
    lines[:] = order


def report_lines(lines: list[ParsedLine]) -> list[str]:
    """For every data line: moved, blocked (and by which instruction), or why it stays."""
    out = ["R1 REARRANGEMENT REPORT"]
    for line in sorted((x for x in lines if x.mnemonic in DATA), key=lambda x: x.line_no):
        name = line.label or "(no label)"
        stmt = f"{line.mnemonic} {line.operand or ''}".strip()
        if line.move_status == MoveStatus.MOVED:
            why = "MOVED to just after START"
        elif line.move_status == MoveStatus.BLOCKED:
            why = f"NOT moved: blocked by {line.blocked_by}"
        elif line.label is None:
            why = "NOT moved: unlabeled data stays in place"
        elif line.error is not None:
            why = "NOT moved: the line has an error"
        else:
            why = "NOT moved: WORD whose operand is a label"
        out.append(f"Line {line.line_no:>3} | {name:<8} {stmt:<16} -> {why}")
    return out


def write_rearranged(lines: list[ParsedLine], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(statement(line) + "\n")
