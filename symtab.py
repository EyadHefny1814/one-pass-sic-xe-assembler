# Symbol Table: tracks labels, addresses, and forward-reference waiting lists
from dataclasses import dataclass, field

from interfaces import Reference


@dataclass(frozen=True)
class SymSnapshot:
    name: str
    address: int | None
    defined: bool
    waiting: tuple[int, ...] = ()


@dataclass
class _SymEntry:
    name: str
    address: int | None = None
    defined: bool = False
    forward_refs: list[Reference] = field(default_factory=list)


class SymbolTable:
    def __init__(self) -> None:
        self._entries: dict[str, _SymEntry] = {}

    def lookup(self, name: str) -> int | None:
        entry = self._entries.get(name)
        if entry is None or not entry.defined:
            return None
        return entry.address

    def define(self, name: str, address: int) -> None:
        entry = self._entries.get(name)
        if entry is None:
            self._entries[name] = _SymEntry(name=name, address=address, defined=True)
        else:
            entry.address = address
            entry.defined = True

    def add_reference(self, name: str, ref: Reference) -> None:
        entry = self._entries.get(name)
        if entry is None:
            entry = _SymEntry(name=name)
            self._entries[name] = entry
        entry.forward_refs.append(ref)

    def pop_references(self, name: str) -> list[Reference]:
        entry = self._entries.get(name)
        if entry is None or not entry.forward_refs:
            return []
        refs = list(entry.forward_refs)
        entry.forward_refs.clear()
        return refs

    def has_references(self, name: str) -> bool:
        entry = self._entries.get(name)
        return entry is not None and len(entry.forward_refs) > 0

    def undefined_symbols(self) -> list[tuple[str, int]]:
        missing: list[tuple[str, int]] = []
        for entry in self._entries.values():
            if not entry.defined:
                first_line = entry.forward_refs[0].line.line_no if entry.forward_refs else 0
                missing.append((entry.name, first_line))
        return missing

    def snapshot(self) -> list[SymSnapshot]:
        return [
            SymSnapshot(
                name=entry.name,
                address=entry.address,
                defined=entry.defined,
                waiting=tuple(ref.address for ref in entry.forward_refs),
            )
            for entry in self._entries.values()
        ]
