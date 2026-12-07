# Object Writer

Owner: Youssef (Person A)
File: object_writer.py

## What it does

It takes ready object code and arranges it into records.
It does not translate instructions and does not read the tables.

It makes three kinds of records:

- H: program name, start address and length
- T: the object code, with its address, length and mask
- E: the address where execution starts

## What you hand it

- address: a number, for example 0x1003
- code: hex text, for example "3F101009"
- mask: a number, 0 when nothing needs relocation

Always use the writer object you are given.

---

## Person B

You do not use the Object Writer.

---

## Person C

### Encoder

Return every object code together with its mask:

- 0x01F for format 4 holding an address
- 0x00F for format 6 holding an address
- 0x03F for WORD holding an address
- 0 for everything else

### Literal pool

First, add the bytes of each literal:

    writer.add(address, code)

Then close the record, once:

    writer.flush()

Then correct each waiting line, literal by literal:

    writer.correction(address, code, mask)

---

## Person D

### Resolver

Do this only when at least one line is waiting.

First, close the current record:

    writer.flush()

Then, for each waiting line, oldest first:

    writer.correction(address, code, mask)

Example:

    writer.correction(0x1003, "3F101009", 0x01F)

Result:

    T 001003 04 01F 3F101009

If a correction is impossible, report the error and skip that line.

### Trace Writer

You do not call the writer.
Each line state already holds the records up to that line, in "records".
