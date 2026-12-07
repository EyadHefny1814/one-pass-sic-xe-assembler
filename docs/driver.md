# Driver

Owner: Youssef (Person A)
File: driver.py

## What it does

It goes through the parsed lines one by one and keeps the location counter.

- START: sets the location counter and opens the H record
- LTORG: asks for the literal pool to be placed
- END: places the last pool, reports undefined symbols,
  chooses the entry address and finishes the object program
- Any other line: gives it to the Line Processor

After every line it saves a "line state" for the trace and the GUI.

It is started like this:

    states = driver.assemble(lines)

---

## Person B

### What you give me

A list of parsed lines, in the order of the rearranged source.

- START: label is the program name, operand is the start address in hex
- START, END and LTORG have size 0

The fields of a parsed line are listed in line_processor.md.

### Error Reporter

    report(line_no, message)

My code calls this.

    errors()

Returns all errors in order, as (line_no, message).
The Trace Writer and the GUI read it.

---

## Person C

### Literal table

    place_pool(locctr)

I call it at LTORG and at END.

If no literal is waiting, do nothing and return locctr unchanged.

Otherwise:

1. Add the bytes of each literal to the Object Writer.
2. Flush the Object Writer.
3. Correct the waiting lines, literal by literal, oldest first.
4. Return the address after the last literal.

To build a correction:

    result = encoder.encode(ref.line, ref.address, literal_address)
    writer.correction(ref.address, result.code, result.mask)

If result.error is set, report it and write no correction.

Pool order is the order of first use.
Two literals with the same text are one entry.

    snapshot()

Returns a copy of the literal table, for the trace.

---

## Person D

### Symbol table

    undefined_symbols()

Returns every name that was never defined, as (name, line_no),
using the line number of its first use.

    snapshot()

Returns a copy of the symbol table, for the trace.

### Resolver corrections

For each waiting line, oldest first:

    target = symtab.lookup(name)
    result = encoder.encode(ref.line, ref.address, target)
    writer.correction(ref.address, result.code, result.mask)

Flush the writer once before the first correction.
If result.error is set, report it with ref.line.line_no and skip it.
Then empty the waiting list.

### Trace Writer

Each line state contains:

- line_no
- locctr
- statement
- object_code
- symtab
- littab
- records

The rearrangement report goes at the top of the trace.
Take it from move_status and blocked_by in the parsed lines.
Show errors with their line numbers, in the trace and on the console.

The output file is TESTFW_student_trace.txt.
