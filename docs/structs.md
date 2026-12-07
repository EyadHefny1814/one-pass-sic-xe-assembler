# Shared data structures

Owner: Youssef (Person A)
Files: structs.py and interfaces.py

These are the objects that move between our components.
Import them. Do not make your own copies.

    from structs import TokenLine, ParsedLine, MoveStatus, LineState
    from interfaces import EncodeResult, Reference

## TokenLine

One source line split into fields:
line_no, label, prefix, mnemonic, operand.

## ParsedLine

One checked line. It has the TokenLine fields, plus:

- opcode, format, size
- addr_mode, operand_kind
- error
- move_status, blocked_by

## MoveStatus

What the Rearranger did with a line:

- NOT_VARIABLE
- MOVED
- BLOCKED

## LineState

The picture after one line:
line_no, locctr, statement, object_code, symtab, littab, records.

## EncodeResult

What the Encoder returns: code, mask, error.

## Reference

One waiting instruction:

- address: where it starts
- line: its ParsedLine

---

## Person B

- The Lexer creates TokenLine.
- The Parser creates ParsedLine.
- The Rearranger fills move_status and blocked_by.
- The Encoder checks return EncodeResult with an error.

Agree the values of addr_mode with C.

---

## Person C

- The Encoder reads ParsedLine and returns EncodeResult.
- The literal table stores Reference objects in its waiting lists.

---

## Person D

- The symbol table stores Reference objects in its waiting lists.
- The Resolver uses ref.address and ref.line to build a correction.
- The Trace Writer reads LineState, and move_status and blocked_by.
