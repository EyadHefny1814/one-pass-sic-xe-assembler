# Object Writer: guide for Person C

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

### Encoder Builder
You don't call the Object Writer. Return the object code as a hex string,
together with its mask:

| Mask | When |
|---|---|
| `0x000` | nothing to relocate |
| `0x01F` | format 4 holding an address |
| `0x00F` | format 6 holding an address |
| `0x03F` | WORD holding an address |

### Literal pool
```python
writer.add(address, code, 0)             # for each literal's bytes
writer.flush()                           # once, after the whole pool
writer.correction(address, code, mask)   # for each waiting line, literal by literal
```
- `address`: an integer, for example `0x1003`
- `code`: a hex string, for example `"454F46"`
