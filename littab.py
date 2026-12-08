"""littab.py -- Person C.  The literal table and the placing of literal pools.

Each literal: its text, length, address, whether it is placed, and its
waiting list.  Same text is one entry; pool order is order of first use.
text is the literal with =, as written, without ,X:  =C'EOF'
"""
from interfaces import Reference


class LiteralTable:
    def __init__(self, writer, encoder, errors) -> None:
        self._writer = writer
        self._encoder = encoder
        self._errors = errors
        # one entry per literal text, in order of first use:
        # text -> {"hex", "length", "address", "placed", "refs"}
        self._entries: dict[str, dict] = {}

    @staticmethod
    def _hex_of(text: str) -> str:
        body = text[1:] if text.startswith("=") else text
        kind, data = body[0].upper(), body[2:-1]
        if body[1] != "'" or not body.endswith("'") or len(body) < 4:
            raise ValueError(text)
        if kind == "C":
            return data.encode("ascii").hex().upper()
        if kind == "X":
            return data.upper()
        raise ValueError(text)

    def lookup(self, text: str) -> int | None:
        # the address if the literal is placed, otherwise None
        entry = self._entries.get(text)
        if entry is not None and entry["placed"]:
            return entry["address"]
        return None

    def add_reference(self, text: str, ref: Reference) -> None:
        entry = self._entries.get(text)
        if entry is None:
            try:
                hex_text = self._hex_of(text)
            except (ValueError, IndexError, UnicodeEncodeError):
                self._errors.report(ref.line.line_no, "bad operand")
                return
            entry = {"hex": hex_text, "length": len(hex_text) // 2,
                     "address": None, "placed": False, "refs": []}
            self._entries[text] = entry
        entry["refs"].append(ref)

    def place_pool(self, locctr: int) -> int:
        # 1. every entry not placed yet, in order of first use
        pending = [(t, e) for t, e in self._entries.items() if not e["placed"]]
        if not pending:
            return locctr
        # 2. place them: address, written like ordinary items (mask 0)
        for _, e in pending:
            e["address"] = locctr
            e["placed"] = True
            self._writer.add(locctr, e["hex"], 0)
            locctr += e["length"]
        # 3. flush once
        self._writer.flush()
        # 4. corrections: literal by literal, each ref oldest first
        for _, e in pending:
            for ref in e["refs"]:
                result = self._encoder.encode(ref.line, ref.address, e["address"])
                if result.error:
                    self._errors.report(ref.line.line_no, result.error)
                else:
                    self._writer.correction(ref.address, result.code, result.mask)
            # 5. empty the waiting list
            e["refs"] = []
        return locctr

    def snapshot(self) -> list:
        # [(text, length, address or None, placed, [ref.address, ...]), ...]
        return [(t, e["length"], e["address"], e["placed"],
                 [r.address for r in e["refs"]])
                for t, e in self._entries.items()]
