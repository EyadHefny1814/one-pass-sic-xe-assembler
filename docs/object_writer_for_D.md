# Object Writer: guide for Person D

Built by Youssef (Person A). Code: `object_writer.py`.

## What it does
It takes ready object code from other parts of the program and arranges it
into records. It does not translate instructions and does not read the
Symbol Table.

## What it makes
- **H**: program name, start address, length
- **T**: object code, with its start address, length and mask
- **E**: the address where execution starts

Use the writer object you are given; do not create your own.

## How you use it

### Resolver, when a symbol gets defined
1. `writer.flush()` closes the current T record.
2. `writer.correction(address, code, mask)` once per waiting line, oldest first.

| Parameter | Meaning |
|---|---|
| `address` | integer, where the waiting instruction starts |
| `code` | hex string, the whole corrected instruction |
| `mask` | integer, given with the code by the Encoder |

If a correction is impossible, report the error and skip that line.

```python
writer.flush()
writer.correction(0x1003, "3F101009", 0x01F)
```
produces `T 001003 04 01F 3F101009`

### Trace Writer
You don't call the Object Writer. Each line state has `records`, a copy of the
records up to that line, with the open one marked `(open)`.
