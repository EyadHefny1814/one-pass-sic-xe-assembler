# One-Pass SIC/XE Assembler

Systems Programming team project: a one-pass assembler for a modified SIC/XE machine.
It rearranges the source (R1), then reads it once and writes the object program
(H, T, E records) and a trace of every line.

Handles formats 1 to 6, literals with pools at LTORG and END, forward references
with dummy zeros and correction T records, and the half-byte relocation mask.

## Team

| Person | Owns |
|---|---|
| A, Youssef Wael Mehanna | Driver, Line Processor, Object Writer, shared structs |
| B, Eyad Mohamed Hefny | Lexer, Parser, OPTAB, Rearranger (R1), Error Reporter, Encoder Checker |
| C, Shehab Khaled | Encoder, Literal Table and literal pools |
| D, Marwan Mahmoud | Symbol Table, Resolver, Trace Writer |

## Requirements

Python 3.14 (3.10 or newer works), standard library only. Nothing to install.

## How to run

```
python main.py TESTFW.txt
```

It writes, next to the source file:

| File | Content |
|---|---|
| `TESTFW_student_rearranged.txt` | the source after R1 |
| `TESTFW_student_obj.txt` | the object program: H, T and E records |
| `TESTFW_student_trace.txt` | R1 report, errors, and the state after every line |

Errors are also printed on the console with their line number.

To see everything the assembler does, line by line (labels, forward references,
corrections, literal pools, records written), with the errors at the end:

```
python main.py TESTFW.txt --log
```

To export the object program (H, T, E records) to a text file of your own:

```
python main.py TESTFW.txt my_object.txt
```

### Graphical interface (bonus)

```
python gui.py                 # opens TESTFW.txt
python gui.py other.txt
```

On Windows you can also double-click `Run_GUI.bat` (no terminal needed), or drag a
source file onto it to open that file.

Two ready test programs are in `samples/`: `demo.txt` (literals, LTORG, a forward
reference, formats 5 and 6, one error) and `errors.txt` (seven different errors).

Click any line to see the symbol table, the literal table and the object records
as they were right after it. Tabs show the R1 report, the errors, the object
program and the source. It writes the same three output files, and the
"Export object file…" and "Export trace…" buttons save them anywhere you choose.
The "Monitor log" panel at the bottom shows everything the assembler did, line
by line, with the errors at the end; "Replay step by step" plays it again and
moves through the lines as it goes.

## Tests

```
python -m unittest tests/test_part_b.py tests/test_integration.py -v
python tests/test_driver.py
python tests/test_line_processor.py
python tests/test_object_writer.py
python tests/test_symtab_resolver.py
python tests/test_trace_writer.py
```

The object file for TESTFW.txt matches the answer key exactly.

## Files

| File | Component |
|---|---|
| `main.py` | joins everything and writes the three output files |
| `structs.py`, `interfaces.py` | shared data and contracts |
| `lexer.py`, `parser.py`, `optab.py` | front end |
| `rearranger.py`, `front_end.py` | R1 |
| `driver.py`, `line_processor.py`, `object_writer.py` | assembler core |
| `encoder_checker.py`, `encoder.py` | Encoder: checks, then builds the bytes |
| `symtab.py`, `resolver.py` | symbols and correction records |
| `littab.py` | literals and pools |
| `error_reporter.py`, `trace_writer.py` | errors and the trace |
| `gui.py` | graphical interface (bonus) |
| `monitor_log.py` | the line-by-line log (GUI panel and `--log`) |

More detail per component in `docs/`. The project report is `Project_Report.pdf`.
