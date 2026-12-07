# Line Processor

Owner: Youssef (Person A)
File: line_processor.py

## What it does

It handles one source line at a time:

1. If the line has a label, it defines it and fixes the waiting lines.
2. It looks up the operand, if it is a name or a literal.
3. It asks the Encoder for the object code.
4. It sends the code to the Object Writer.

Nobody else calls it. It calls your functions, listed below.
A line with an error produces no code, but the address still advances.

---

## Person B

### What each parsed line must contain

- line_no: line number in the rearranged source
- label: the label, or None
- prefix: "+", "&" or None
- mnemonic: without the prefix, for example "LDA"
- operand: as written, for example "#NUM", "BUF,X" or "=C'EOF'"
- opcode and format: from OPTAB
- size: how many bytes the line takes
- addr_mode: agree on the values with C
- operand_kind: "SYMBOL" for a name, "LITERAL" for a literal, otherwise None
- error: a message, or None

### Size rules

- RESW and RESB: the number of bytes reserved
- WORD: 3
- BYTE: the length of its data
- A line with an error still needs its normal size

A WORD with a label as its operand is a "SYMBOL".

### Errors

For errors found while parsing, only fill in "error".
Do not report them yourself, my code does it.

### Error Reporter

    report(line_no, message)

### Encoder Checker (together with C)

If something is wrong, return:

    EncodeResult(error="message")

---

## Person C

### Encoder

    encode(line, address, target)

- address: where this line starts
- target: the address of the name or literal
- If the operand is a name or literal and target is None,
  write dummy zeros. This is not an error.

It returns an EncodeResult with code, mask and error.

### Literal table

    lookup(text)

Returns the address, or None if not placed yet.

    add_reference(text, ref)

Adds a waiting line, and creates the literal if it is new.

---

## Person D

### Symbol table

    lookup(name)

Returns the address, or None if not defined yet.

    define(name, address)

Gives a label its address.

    add_reference(name, ref)

Adds a waiting line, and creates the name if it is new.

### Resolver

    resolve(name)

I call it after every label definition.
If no line is waiting, do nothing at all.
