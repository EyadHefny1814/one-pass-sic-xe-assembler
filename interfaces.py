# Contracts: what the Line Processor and Driver expect from other components
from dataclasses import dataclass
from typing import Protocol

from structs import ParsedLine


@dataclass
class EncodeResult:
    code: str = ""
    mask: int = 0
    error: str | None = None


@dataclass
class Reference:
    address: int          # where the waiting instruction starts
    line: ParsedLine      # needed to encode it again later


class SymbolTable(Protocol):                      # Person D
    def lookup(self, name: str) -> int | None: ...
    def define(self, name: str, address: int) -> None: ...
    def add_reference(self, name: str, ref: Reference) -> None: ...
    def snapshot(self) -> list: ...
    def undefined_symbols(self) -> list[tuple[str, int]]: ...


class Resolver(Protocol):                         # Person D
    def resolve(self, symbol: str) -> None: ...


class Encoder(Protocol):                          # Persons B and C
    def encode(self, line: ParsedLine, address: int,
               target: int | None) -> EncodeResult: ...


class LiteralTable(Protocol):                     # Person C
    def lookup(self, text: str) -> int | None: ...
    def add_reference(self, text: str, ref: Reference) -> None: ...
    def place_pool(self, locctr: int) -> int: ...
    def snapshot(self) -> list: ...


class ErrorReporter(Protocol):                    # Person B
    def report(self, line_no: int, message: str) -> None: ...
