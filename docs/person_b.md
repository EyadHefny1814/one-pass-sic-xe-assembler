# Front end, Error Reporter and Encoder Checker

Owner: Eyad (Person B)
Files: lexer.py, parser.py, optab.py, rearranger.py, error_reporter.py,
encoder_checker.py, front_end.py, tests/test_part_b.py

## For the Driver (A)

    from front_end import run_front_end, student_name
    lines = run_front_end("TESTFW.txt", student_name("TESTFW.txt", "rearranged"))
    states = driver.assemble(lines)

`lines` is the rearranged ParsedLine list. `student_name` gives the spec file
names: TESTFW_student_rearranged.txt, TESTFW_student_obj.txt, TESTFW_student_trace.txt.

## ParsedLine values (agree with C)

- operand_kind: "SYMBOL" for a name (also #NAME, @NAME, NAME,X, WORD NAME, END NAME),
  "LITERAL" for =C'..' / =X'..', otherwise None
- addr_mode: "SIMPLE", "IMMEDIATE", "INDIRECT", "INDEXED" for formats 3, 4 and 6,
  None for formats 1, 2, 5 and directives
- prefix: "+", "&" or None
- error: a message like "E03 wrong prefix: '+' on format 2 instruction CLEAR", or None
- size: always set, also on error lines

## Encoder Checker (with C)

    from encoder_checker import Checker
    from encoder import Encoder              # C
    encoder = Encoder(Checker())

C's Encoder calls checker.check(line, address, target) first. It returns an
error message, or None when the line can be encoded, so C's code only builds
bytes for good lines.

The check covers: parser errors, format 3 range (when target is known),
format 5 register and constant, format 6 ,X / # / @ / above FFFF,
odd hex digits in BYTE and literals, numbers too big for 12 or 20 bits.

## Full wiring (tested on TESTFW: matches the answer key)

    lines = run_front_end("TESTFW.txt", student_name("TESTFW.txt", "rearranged"))
    errors = ErrorReporter(); writer = ObjectWriter(); symtab = SymbolTable()
    encoder = Encoder(Checker())
    littab = LiteralTable(writer, encoder, errors)
    resolver = Resolver(symtab, encoder, writer, errors)
    processor = LineProcessor(symtab, littab, encoder, resolver, writer, errors)
    states = Driver(processor, writer, symtab, littab, errors).assemble(lines)

## Error Reporter

    from error_reporter import ErrorReporter
    errors = ErrorReporter()
    errors.report(line_no, message)          # also printed on the console
    errors.all()                             # list of (line_no, message) for the trace

Error messages are a code plus text (decision O5), e.g. "E05 format 3
displacement out of range (-2048..2047): disp 2100". Build new ones with
error_message(ErrorCode.X, detail) so the trace reads the same everywhere.

## Decisions

- O2: R1 strategy B, move all then pull back the ones that break a format 3 range.
- O3: unknown instruction size from the line: "+" gives 4 bytes, anything else 3.
- O5: errors are a short code plus a message.

## Tests

    python -m unittest tests/test_part_b.py -v
