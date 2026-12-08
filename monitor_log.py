# monitor_log.py: what the assembler did at every line, as a readable log
#
# Built from the same data as the trace (ParsedLine list, LineState list,
# errors), by comparing each line's state with the one before it.
# Used by the GUI's "Monitor log" panel and by:  python main.py TESTFW.txt --log
from structs import MoveStatus


def _hex4(value):
    return f"{value:04X}" if isinstance(value, int) else "----"


def _sym_map(items):
    """name -> (address, defined, waiting) from a Symtab snapshot (D)."""
    out = {}
    for item in items:
        name, address, defined, waiting = (getattr(item, "name", None), getattr(item, "address", None),
                                           getattr(item, "defined", False), tuple(getattr(item, "waiting", ())))
        if name is not None:
            out[name] = (address, defined, waiting)
    return out


def _lit_map(items):
    """text -> (length, address, placed, waiting) from a Littab snapshot (C)."""
    return {it[0]: (it[1], it[2], it[3], tuple(it[4])) for it in items
            if isinstance(it, (tuple, list)) and len(it) == 5}


def _addrs(values):
    return ", ".join(_hex4(a) for a in values)


def build_log(result):
    """What happened at every line, in order, as (text, tag, state index).
    Built by comparing each line's state with the one before it, so it shows
    exactly what the assembler did: labels, forward references, corrections,
    literal pools, records written and errors. Errors are listed again at the end."""
    out = []
    moved = [l.label for l in result.lines if l.move_status == MoveStatus.MOVED]
    blocked = [f"{l.label} (blocked by {l.blocked_by})" for l in result.lines
               if l.move_status == MoveStatus.BLOCKED]
    out.append((f"R1: moved {', '.join(moved) or 'nothing'}"
                + (f"; not moved: {', '.join(blocked)}" if blocked else ""), "info", None))

    errors_by_line = {}
    for line_no, message in result.errors:
        errors_by_line.setdefault(line_no, []).append(message)
    shown_errors = set()
    prev_sym, prev_lit, prev_closed = {}, {}, 0

    for i, state in enumerate(result.states):
        out.append((f"line {state.line_no:>3}  LOCCTR {state.locctr:04X}   {state.statement}", "head", i))
        sym, lit = _sym_map(state.symtab), _lit_map(state.littab)

        for name, (address, defined, waiting) in sym.items():
            before = prev_sym.get(name)
            was_defined = before is not None and before[1]
            if defined and not was_defined:
                if before and before[2]:
                    out.append((f"    {name} defined at {_hex4(address)}: flush, then correct the "
                                f"{len(before[2])} waiting line(s) at {_addrs(before[2])}", "fix", i))
                else:
                    out.append((f"    label {name} = {_hex4(address)}", "info", i))
            elif not defined:
                new = [a for a in waiting if a not in (before[2] if before else ())]
                if new:
                    out.append((f"    forward reference to {name}: dummy zeros at {_addrs(new)}, "
                                f"added to its waiting list", "fwd", i))

        for text, (length, address, placed, waiting) in lit.items():
            before = prev_lit.get(text)
            if placed and not (before and before[2]):
                fix = f", correct the lines at {_addrs(before[3])}" if before and before[3] else ""
                out.append((f"    literal pool: {text} placed at {_hex4(address)} ({length} byte(s)){fix}",
                            "fix", i))
            elif not placed:
                new = [a for a in waiting if a not in (before[3] if before else ())]
                if new:
                    out.append((f"    literal {text} not placed yet: dummy zeros at {_addrs(new)}, "
                                f"waits for the pool", "fwd", i))

        if state.object_code:
            out.append((f"    object code {state.object_code}", "code", i))

        closed = [r for r in state.records if "(open)" not in r and r.startswith("T")]
        for record in closed[prev_closed:]:
            out.append((f"    record written: {record}", "rec", i))
        prev_closed = len(closed)

        if state.line_no in errors_by_line and state.line_no not in shown_errors:
            shown_errors.add(state.line_no)
            for message in errors_by_line[state.line_no]:
                out.append((f"    ERROR: {message}", "error", i))
        prev_sym, prev_lit = sym, lit

    if result.object_program:
        out.append((f"object program ready: {result.object_program[0]} ... {result.object_program[-1]}",
                    "info", None))
    out.append(("", "info", None))
    if result.errors:
        out.append((f"=== finished with {len(result.errors)} error(s) ===", "error", None))
        for line_no, message in result.errors:
            out.append((f"    line {line_no}: {message}", "error", None))
    else:
        out.append(("=== finished: no errors ===", "done", None))
    return out


def print_log(result) -> None:
    for text, _tag, _index in build_log(result):
        print(text)
