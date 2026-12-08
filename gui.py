# gui.py: graphical interface for the one-pass assembler (bonus, spec section 7)
#
#     python gui.py              (opens TESTFW.txt if it is next to it)
#     python gui.py prog.txt
#
# It shows the same data the trace file shows (decision D13): it reads the
# ParsedLine list, the LineState list and the errors from main.run(), never the
# trace file. Click a line to see the symbol table, the literal table and the
# object records as they were right after that line.
# Standard library only (tkinter ships with Python on Windows and macOS).
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from main import run
from monitor_log import build_log
from structs import MoveStatus

MONO = ("Consolas", 10) if sys.platform.startswith("win") else ("Menlo", 11) if sys.platform == "darwin" else ("DejaVu Sans Mono", 10)
ERROR_BG = "#fde2e1"
MOVED_BG = "#e3f4e8"
BLOCKED_BG = "#fff1d6"


def _hex4(value):
    return f"{value:04X}" if isinstance(value, int) else "----"


def _waiting(addresses):
    return ", ".join(_hex4(a) for a in addresses) if addresses else ""


def _symbol_row(item):
    """SymSnapshot (D) -> name, address, defined, waiting."""
    name = getattr(item, "name", item[0] if isinstance(item, (tuple, list)) else str(item))
    address = getattr(item, "address", item[1] if isinstance(item, (tuple, list)) and len(item) > 1 else None)
    defined = getattr(item, "defined", address is not None)
    waiting = getattr(item, "waiting", ())
    return name, _hex4(address), "yes" if defined else "no", _waiting(waiting)


def _literal_row(item):
    """LiteralTable.snapshot() (C): (text, length, address, placed, waiting)."""
    if isinstance(item, (tuple, list)) and len(item) == 5:
        text, length, address, placed, waiting = item
        return text, length, _hex4(address), "yes" if placed else "no", _waiting(waiting)
    return str(item), "", "", "", ""


class AssemblerGUI(tk.Tk):
    def __init__(self, source=None):
        super().__init__()
        self.title("One-Pass SIC/XE Assembler")
        self.geometry("1280x860")
        self.minsize(980, 560)
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Treeview", font=MONO, rowheight=22)
        style.configure("Treeview.Heading", font=("TkDefaultFont", 10, "bold"))
        style.configure("Header.TLabel", font=("TkDefaultFont", 11, "bold"))

        self.source = tk.StringVar(value=source or "")
        self.status = tk.StringVar(value="Open a source file, then press Assemble.")
        self.result = None

        self._build_toolbar()
        ttk.Label(self, textvariable=self.status, anchor="w", padding=(10, 4)).pack(fill="x", side="bottom")
        self._build_tabs()

        if source and os.path.exists(source):
            self.after(100, self.assemble)

    # ------------------------------------------------------------------ layout
    def _build_toolbar(self):
        bar = ttk.Frame(self, padding=(10, 8))
        bar.pack(fill="x")
        ttk.Button(bar, text="Open source…", command=self.choose_file).pack(side="left")
        ttk.Entry(bar, textvariable=self.source, width=70).pack(side="left", padx=8, fill="x", expand=True)
        ttk.Button(bar, text="Assemble", command=self.assemble).pack(side="left")
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y", padx=8)
        ttk.Button(bar, text="Export object file…", command=self.export_object).pack(side="left")
        ttk.Button(bar, text="Export trace…", command=self.export_trace).pack(side="left", padx=(6, 0))

    def _build_tabs(self):
        split = ttk.PanedWindow(self, orient="vertical")
        split.pack(fill="both", expand=True, padx=10, pady=(0, 4))
        self.tabs = ttk.Notebook(split)
        split.add(self.tabs, weight=3)
        split.add(self._build_log(split), weight=1)
        self._build_trace_tab()
        self._build_r1_tab()
        self._build_errors_tab()
        self.object_text = self._text_tab("Object program")
        self.source_text = self._text_tab("Source")

    def _tree(self, parent, columns, widths, height=None):
        frame = ttk.Frame(parent)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height or 10)
        for col, width in zip(columns, widths):
            tree.heading(col, text=col)
            tree.column(col, width=width, anchor="w", stretch=col == columns[-1] or width > 200)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        tree.tag_configure("error", background=ERROR_BG)
        tree.tag_configure("moved", background=MOVED_BG)
        tree.tag_configure("blocked", background=BLOCKED_BG)
        return frame, tree

    def _build_log(self, parent):
        frame = ttk.Frame(parent, padding=(0, 6, 0, 0))
        head = ttk.Frame(frame)
        head.pack(fill="x")
        ttk.Label(head, text="Monitor log", style="Header.TLabel").pack(side="left")
        ttk.Label(head, text="   everything the assembler did, line by line; click a line to jump to it",
                  foreground="gray40").pack(side="left")
        ttk.Button(head, text="Stop", command=self.stop_replay).pack(side="right")
        ttk.Button(head, text="Replay step by step", command=self.replay).pack(side="right", padx=(0, 6))
        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True, pady=(4, 0))
        self.log = tk.Text(body, height=9, font=MONO, wrap="none", relief="solid", borderwidth=1)
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set, state="disabled", cursor="arrow")
        self.log.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for tag, options in {"head": {"font": MONO[:1] + (MONO[1], "bold")},
                             "info": {"foreground": "gray35"}, "code": {"foreground": "#1a7f37"},
                             "rec": {"foreground": "#0b5cad"}, "fwd": {"foreground": "#9a6700"},
                             "fix": {"foreground": "#8250df"}, "done": {"foreground": "#1a7f37"},
                             "error": {"foreground": "#b42318", "font": MONO[:1] + (MONO[1], "bold")},
                             "current": {"background": "#fff8c5"}}.items():
            self.log.tag_configure(tag, **options)
        self.log.bind("<Button-1>", self._log_click)
        self.log_entries, self.log_rows, self.replaying = [], [], False
        return frame

    def _write_log(self, entries, replace=True):
        self.log.configure(state="normal")
        if replace:
            self.log.delete("1.0", "end")
            self.log_rows = []
        for text, tag, index in entries:
            self.log.insert("end", text + "\n", (tag,))
            self.log_rows.append(index)
        self.log.configure(state="disabled")
        self.log.see("end")

    def _log_click(self, event):
        row = int(self.log.index(f"@{event.x},{event.y}").split(".")[0]) - 1
        if 0 <= row < len(self.log_rows) and self.log_rows[row] is not None:
            iid = str(self.log_rows[row])
            self.tabs.select(0)
            self.lines_tree.selection_set(iid)
            self.lines_tree.see(iid)
        return "break"

    def replay(self):
        if not self.log_entries:
            return
        self.replaying = True
        self._write_log([])
        self._replay_step(0)

    def stop_replay(self):
        self.replaying = False

    def _replay_step(self, k):
        if not self.replaying or k >= len(self.log_entries):
            self.replaying = False
            return
        text, tag, index = self.log_entries[k]
        self._write_log([(text, tag, index)], replace=False)
        if index is not None and tag == "head":
            self.tabs.select(0)
            self.lines_tree.selection_set(str(index))
            self.lines_tree.see(str(index))
        self.after(350 if tag == "head" else 120, self._replay_step, k + 1)

    def _build_trace_tab(self):
        tab = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(tab, text="Assembly trace")
        panes = ttk.PanedWindow(tab, orient="horizontal")
        panes.pack(fill="both", expand=True)

        left = ttk.Frame(panes)
        ttk.Label(left, text="Lines (rearranged source)", style="Header.TLabel").pack(anchor="w", pady=(0, 4))
        frame, self.lines_tree = self._tree(left, ("Line", "LOCCTR", "Statement", "Object code"), (50, 70, 260, 180))
        frame.pack(fill="both", expand=True)
        self.lines_tree.bind("<<TreeviewSelect>>", self.show_state)
        panes.add(left, weight=3)

        right = ttk.Frame(panes, padding=(8, 0, 0, 0))
        self.state_title = tk.StringVar(value="State after the selected line")
        ttk.Label(right, textvariable=self.state_title, style="Header.TLabel").pack(anchor="w", pady=(0, 4))

        ttk.Label(right, text="Symbol table").pack(anchor="w")
        frame, self.sym_tree = self._tree(right, ("Name", "Address", "Defined", "Waiting"), (110, 70, 70, 160), 5)
        frame.pack(fill="both", expand=True, pady=(0, 6))

        ttk.Label(right, text="Literal table").pack(anchor="w")
        frame, self.lit_tree = self._tree(right, ("Literal", "Length", "Address", "Placed", "Waiting"),
                                          (110, 60, 70, 60, 120), 3)
        frame.pack(fill="both", expand=True, pady=(0, 6))

        ttk.Label(right, text="Object records so far (open record marked)").pack(anchor="w")
        self.records_text = tk.Text(right, height=6, font=MONO, wrap="none", relief="solid", borderwidth=1)
        self.records_text.pack(fill="both", expand=True, pady=(0, 6))

        ttk.Label(right, text="Errors on this line").pack(anchor="w")
        self.line_errors = tk.Text(right, height=2, font=MONO, wrap="word", relief="solid", borderwidth=1,
                                   foreground="#b42318")
        self.line_errors.pack(fill="x")
        panes.add(right, weight=4)

    def _build_r1_tab(self):
        tab = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(tab, text="R1 rearrangement")
        ttk.Label(tab, text="Every data definition: moved, blocked (and by which instruction), or why it stays",
                  style="Header.TLabel").pack(anchor="w", pady=(0, 4))
        frame, self.r1_tree = self._tree(tab, ("Line", "Label", "Statement", "Result", "Blocked by"),
                                         (50, 90, 160, 260, 300), 8)
        frame.pack(fill="x")
        ttk.Label(tab, text="Rearranged source", style="Header.TLabel").pack(anchor="w", pady=(10, 4))
        self.rearranged_text = tk.Text(tab, font=MONO, wrap="none", relief="solid", borderwidth=1)
        self.rearranged_text.pack(fill="both", expand=True)

    def _build_errors_tab(self):
        tab = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(tab, text="Errors")
        frame, self.errors_tree = self._tree(tab, ("Line", "Message"), (60, 900))
        frame.pack(fill="both", expand=True)

    def _text_tab(self, title):
        tab = ttk.Frame(self.tabs, padding=6)
        self.tabs.add(tab, text=title)
        text = tk.Text(tab, font=MONO, wrap="none", relief="solid", borderwidth=1)
        text.pack(fill="both", expand=True)
        return text

    # ----------------------------------------------------------------- actions
    def choose_file(self):
        path = filedialog.askopenfilename(title="Choose a SIC/XE source file",
                                          filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            self.source.set(path)
            self.assemble()

    def assemble(self):
        path = self.source.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showwarning("No source file", "Choose a source file first.")
            return
        try:
            self.result = run(path, echo_errors=False)
        except Exception as exc:                      # show it instead of closing the window
            messagebox.showerror("Assembler stopped", f"{type(exc).__name__}: {exc}")
            return
        self._fill(path)

    # ------------------------------------------------------------------ export
    def object_program_text(self):
        """The H, T and E records exactly as in the _student_obj.txt file."""
        return "\n".join(self.result.object_program) + "\n"

    def trace_text(self):
        from front_end import student_name
        return self._read(student_name(self.source.get().strip(), "trace"))

    def save_text(self, path, text):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def _export(self, kind, title, text_of):
        if self.result is None:
            messagebox.showwarning("Nothing to export", "Assemble a source file first.")
            return
        from front_end import student_name
        suggested = os.path.basename(student_name(self.source.get().strip(), kind))
        path = filedialog.asksaveasfilename(title=title, initialfile=suggested, defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            self.save_text(path, text_of())
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc))
            return
        self.status.set(f"Exported to {path}")

    def export_object(self):
        self._export("obj", "Export object file (H, T, E records)", self.object_program_text)

    def export_trace(self):
        self._export("trace", "Export trace file", self.trace_text)

    def _fill(self, path):
        r = self.result
        errors_by_line = {}
        for line_no, message in r.errors:
            errors_by_line.setdefault(line_no, []).append(message)
        self.errors_by_line = errors_by_line

        for tree in (self.lines_tree, self.r1_tree, self.errors_tree):
            tree.delete(*tree.get_children())
        self.states = {}
        for i, state in enumerate(r.states):
            iid = str(i)
            self.states[iid] = state
            tags = ("error",) if state.line_no in errors_by_line else ()
            self.lines_tree.insert("", "end", iid=iid, tags=tags,
                                   values=(state.line_no, f"{state.locctr:04X}", state.statement,
                                           state.object_code or "-"))

        for line in sorted(r.lines, key=lambda x: x.line_no):
            if line.mnemonic not in ("RESW", "RESB", "BYTE", "WORD"):
                continue
            stmt = f"{line.mnemonic} {line.operand or ''}".strip()
            if line.move_status == MoveStatus.MOVED:
                result, tag = "moved to just after START", "moved"
            elif line.move_status == MoveStatus.BLOCKED:
                result, tag = "not moved: blocked", "blocked"
            elif line.label is None:
                result, tag = "stays: unlabeled data", ""
            elif line.error:
                result, tag = "stays: the line has an error", "error"
            else:
                result, tag = "stays: WORD holding a label", ""
            self.r1_tree.insert("", "end", tags=(tag,) if tag else (),
                                values=(line.line_no, line.label or "", stmt, result, line.blocked_by or ""))

        for line_no, message in r.errors:
            self.errors_tree.insert("", "end", values=(line_no, message), tags=("error",))

        self._set_text(self.object_text, "\n".join(r.object_program))
        self._set_text(self.source_text, self._read(path))
        from front_end import student_name
        self._set_text(self.rearranged_text, self._read(student_name(path, "rearranged")))

        self.tabs.tab(2, text=f"Errors ({len(r.errors)})")
        self.status.set(f"{os.path.basename(path)}: {len(r.states)} lines, {len(r.errors)} error(s). "
                        f"Wrote the _student_rearranged, _student_obj and _student_trace files next to it.")
        if r.states:
            self.lines_tree.selection_set("0")
            self.lines_tree.focus("0")
        self.replaying = False
        self.log_entries = build_log(r)
        self._write_log(self.log_entries)

    def show_state(self, _event=None):
        selected = self.lines_tree.selection()
        if not selected:
            return
        state = self.states[selected[0]]
        self.state_title.set(f"State after line {state.line_no}   (LOCCTR {state.locctr:04X})")
        self.sym_tree.delete(*self.sym_tree.get_children())
        for item in state.symtab:
            row = _symbol_row(item)
            self.sym_tree.insert("", "end", values=row, tags=("blocked",) if row[2] == "no" else ())
        self.lit_tree.delete(*self.lit_tree.get_children())
        for item in state.littab:
            row = _literal_row(item)
            self.lit_tree.insert("", "end", values=row, tags=("blocked",) if row[3] == "no" else ())
        self._set_text(self.records_text, "\n".join(state.records))
        messages = self.errors_by_line.get(state.line_no, [])
        self.line_errors.configure(foreground="#b42318" if messages else "gray40")
        self._set_text(self.line_errors, "\n".join(messages) or "none")

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def _read(path):
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""

    @staticmethod
    def _set_text(widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="disabled")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    default = os.path.join(here, "TESTFW.txt")
    source = sys.argv[1] if len(sys.argv) > 1 else (default if os.path.exists(default) else None)
    AssemblerGUI(source).mainloop()


if __name__ == "__main__":
    main()
