MAX_T_BYTES = 30  # regular T record limit (1E)


class ObjectWriter:
    def __init__(self) -> None:
        self._name = ""
        self._start = 0
        self._length = 0              # known only at END
        self._records: list[str] = []  # finished T records, in order
        self._open_start: int | None = None
        self._open_codes: list[str] = []
        self._entry: int | None = None

    # called by the Driver
    def start(self, name: str, start_address: int) -> None:
        self._name = name
        self._start = start_address

    def end(self, entry_address: int, end_address: int) -> None:
        self.flush()
        self._length = end_address - self._start
        self._entry = entry_address

    # called by the Line Processor
    def add(self, address: int, code: str, mask: int = 0) -> None:
        if not code:
            return
        limit = MAX_T_BYTES * 2       # in hex digits
        if len(code) > limit:         # e.g. a very long BYTE constant
            for i in range(0, len(code), limit):
                piece_mask = mask if i + limit >= len(code) else 0
                self.add(address + i // 2, code[i:i + limit], piece_mask)
            return
        if self._open_start is not None:
            too_long = self._open_size() + len(code) // 2 > MAX_T_BYTES
            if address != self._start_of_next() or too_long:
                self.flush()
        if self._open_start is None:
            self._open_start = address
        self._open_codes.append(code)
        if mask:                      # cut right after a relocatable item
            self._close(mask)

    def gap(self) -> None:
        self.flush()

    # called by the Resolver
    def flush(self) -> None:
        if self._open_start is not None:
            self._close(0)

    def correction(self, address: int, code: str, mask: int = 0) -> None:
        self.flush()
        self._records.append(self._format_t(address, [code], mask))

    # output
    def snapshot(self) -> list[str]:
        lines = [self._header()] + list(self._records)
        if self._open_start is not None:
            record = self._format_t(self._open_start, self._open_codes, 0)
            lines.append(record + "  (open)")
        if self._entry is not None:
            lines.append(f"E {self._entry:06X}")
        return lines

    def text(self) -> str:
        return "\n".join(self.snapshot()) + "\n"

    # private helpers
    def _header(self) -> str:
        return f"H {self._name[:6]:<6} {self._start:06X} {self._length:06X}"

    def _open_size(self) -> int:
        return sum(len(c) for c in self._open_codes) // 2

    def _start_of_next(self) -> int:
        return self._open_start + self._open_size()

    def _close(self, mask: int) -> None:
        record = self._format_t(self._open_start, self._open_codes, mask)
        self._records.append(record)
        self._open_start = None
        self._open_codes = []

    @staticmethod
    def _format_t(address: int, codes: list[str], mask: int) -> str:
        size = sum(len(c) for c in codes) // 2
        return f"T {address:06X} {size:02X} {mask:03X} {' '.join(codes)}"