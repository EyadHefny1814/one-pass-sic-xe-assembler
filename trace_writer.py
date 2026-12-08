# Trace Writer: formats rearrangement report, errors, and per-line state snapshots
from pathlib import Path
from typing import Any

from structs import LineState, MoveStatus, ParsedLine


class TraceWriter:
    def format_rearrangement(self, lines: list[ParsedLine]) -> str:
        report: list[str] = ["=== REARRANGEMENT REPORT ==="]
        entries: list[str] = []
        for line in lines:
            if line.move_status == MoveStatus.MOVED:
                label = line.label or "(unlabeled)"
                entries.append(
                    f"Line {line.line_no:>3} | {label:<8} {line.mnemonic:<6} "
                    f"{line.operand or '':<12} -> MOVED"
                )
            elif line.move_status == MoveStatus.BLOCKED:
                label = line.label or "(unlabeled)"
                reason = f" (blocked by {line.blocked_by})" if line.blocked_by else ""
                entries.append(
                    f"Line {line.line_no:>3} | {label:<8} {line.mnemonic:<6} "
                    f"{line.operand or '':<12} -> BLOCKED{reason}"
                )
        if not entries:
            report.append("No variable definitions moved or blocked.")
        else:
            report.extend(entries)
        return "\n".join(report)

    def format_errors(self, errors: list[tuple[int, str]]) -> str:
        if not errors:
            return "=== ERRORS ===\nNone"
        lines = ["=== ERRORS ==="]
        for line_no, message in errors:
            lines.append(f"Error (Line {line_no}): {message}")
        return "\n".join(lines)

    def print_errors(self, errors: list[tuple[int, str]]) -> None:
        for line_no, message in errors:
            print(f"Error (Line {line_no}): {message}")

    def format_trace(
        self,
        states: list[LineState],
        lines: list[ParsedLine] | None = None,
        errors: list[tuple[int, str]] | None = None,
    ) -> str:
        sections: list[str] = []

        if lines is not None:
            sections.append(self.format_rearrangement(lines))

        if errors is not None:
            sections.append(self.format_errors(errors))

        sections.append("=== ASSEMBLY TRACE ===")
        for state in states:
            sections.append(self._format_state(state))

        return "\n\n".join(sections) + "\n"

    def write(
        self,
        states: list[LineState],
        path: str | Path = "TESTFW_student_trace.txt",
        lines: list[ParsedLine] | None = None,
        errors: list[tuple[int, str]] | None = None,
        print_console_errors: bool = True,
    ) -> Path:
        if print_console_errors and errors:
            self.print_errors(errors)
        content = self.format_trace(states, lines=lines, errors=errors)
        out_path = Path(path)
        out_path.write_text(content, encoding="utf-8")
        return out_path

    def _format_state(self, state: LineState) -> str:
        code_str = state.object_code if state.object_code else "-"
        block = [
            f"Line {state.line_no:>3} | LOCCTR: {state.locctr:04X} | "
            f"{state.statement:<30} | Code: {code_str}",
            "  SYMTAB:",
        ]
        if state.symtab:
            for item in state.symtab:
                block.append(f"    {self._format_sym_item(item)}")
        else:
            block.append("    (empty)")

        block.append("  LITTAB:")
        if state.littab:
            for item in state.littab:
                block.append(f"    {self._format_lit_item(item)}")
        else:
            block.append("    (empty)")

        block.append("  RECORDS:")
        if state.records:
            for rec in state.records:
                block.append(f"    {rec}")
        else:
            block.append("    (none)")

        return "\n".join(block)

    @staticmethod
    def _format_sym_item(item: Any) -> str:
        if hasattr(item, "name") and hasattr(item, "defined"):
            addr = f"{item.address:04X}" if item.address is not None else "----"
            status = "DEF" if item.defined else "UNDEF"
            waiting = getattr(item, "waiting", ())
            wait_str = f" waiting=[{', '.join(f'{a:04X}' for a in waiting)}]" if waiting else ""
            return f"{item.name:<10} addr={addr} [{status}]{wait_str}"
        if isinstance(item, dict):
            name = item.get("name", "?")
            raw_addr = item.get("address")
            addr = f"{raw_addr:04X}" if raw_addr is not None else "----"
            defined = item.get("defined", raw_addr is not None)
            status = "DEF" if defined else "UNDEF"
            return f"{name:<10} addr={addr} [{status}]"
        if isinstance(item, (tuple, list)) and len(item) >= 2:
            name, raw_addr = item[0], item[1]
            addr = f"{raw_addr:04X}" if raw_addr is not None else "----"
            return f"{name:<10} addr={addr}"
        return str(item)

    @staticmethod
    def _format_lit_item(item: Any) -> str:
        if hasattr(item, "text"):
            raw_addr = getattr(item, "address", None)
            addr = f"{raw_addr:04X}" if raw_addr is not None else "----"
            placed = getattr(item, "placed", raw_addr is not None)
            status = "PLACED" if placed else "PENDING"
            return f"{item.text:<12} addr={addr} [{status}]"
        if isinstance(item, dict):
            text = item.get("text", item.get("literal", "?"))
            raw_addr = item.get("address")
            addr = f"{raw_addr:04X}" if raw_addr is not None else "----"
            return f"{text:<12} addr={addr}"
        if isinstance(item, (tuple, list)) and len(item) == 5:
            # LiteralTable.snapshot() (C): (text, length, address, placed, waiting addresses)
            text, length, raw_addr, placed, waiting = item
            addr = f"{raw_addr:04X}" if raw_addr is not None else "----"
            status = "PLACED" if placed else "PENDING"
            wait_str = f" waiting=[{', '.join(f'{a:04X}' for a in waiting)}]" if waiting else ""
            return f"{text:<12} len={length} addr={addr} [{status}]{wait_str}"
        if isinstance(item, (tuple, list)) and len(item) >= 2:
            text, raw_addr = item[0], item[1]
            addr = f"{raw_addr:04X}" if raw_addr is not None else "----"
            return f"{text:<12} addr={addr}"
        return str(item)
