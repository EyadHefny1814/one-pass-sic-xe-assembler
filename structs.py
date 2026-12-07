# Shared data structures used between components
from dataclasses import dataclass, field
from enum import Enum


class MoveStatus(Enum):
    NOT_VARIABLE = "NOT_VARIABLE"
    MOVED = "MOVED"
    BLOCKED = "BLOCKED"


@dataclass
class TokenLine:
    line_no: int
    label: str | None = None
    prefix: str | None = None      # "+" or "&"
    mnemonic: str = ""
    operand: str | None = None


@dataclass
class ParsedLine:
    # from the Lexer
    line_no: int
    label: str | None = None
    prefix: str | None = None
    mnemonic: str = ""
    operand: str | None = None
    # from the Parser
    opcode: int | None = None
    format: int | None = None
    size: int = 0
    addr_mode: str | None = None
    operand_kind: str | None = None
    error: str | None = None
    # from the Rearranger
    move_status: MoveStatus = MoveStatus.NOT_VARIABLE
    blocked_by: str | None = None


@dataclass
class LineState:
    line_no: int
    locctr: int
    statement: str
    object_code: str = ""
    symtab: list = field(default_factory=list)   # copy of the Symbol Table
    littab: list = field(default_factory=list)   # copy of the Literal Table
    records: list[str] = field(default_factory=list)
