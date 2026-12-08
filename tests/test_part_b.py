# Tests for Person B: Lexer, Parser, Rearranger, Error Reporter, Encoder Checker
# Run from the repository folder:   python -m unittest tests/test_part_b.py -v
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from encoder_checker import Checker, check          # noqa: E402
from error_reporter import ErrorReporter                   # noqa: E402
from lexer import lex_line                                 # noqa: E402
from parser import parse, parse_all                        # noqa: E402
from rearranger import compute_addresses, rearrange, report_lines, start_address  # noqa: E402
from structs import MoveStatus                             # noqa: E402

TESTFW = """\
TESTFW  START   0
MSG     BYTE    C'OK'
RESULT  RESW    1
PTR     WORD    RESULT
FIRST   LDA     #5
        +STA    RESULT
        &LDA    RESULT
        &STA    DONE
        ADD     =X'01'
        JEQ     DONE
PTR2    WORD    DONE
        FLOAT
        CLEAR   X
        ADDK    X,5
DONE    RSUB
        LTORG
        END     FIRST
"""


def P(text):
    return parse(lex_line(text, 1))


def program(text):
    toks = [lex_line(l, i) for i, l in enumerate(text.strip("\n").splitlines(), start=1)]
    return parse_all([t for t in toks if t])


def first_error(text, address=0, target=None):
    line = P(text)
    return check(line, address, target)


class LexerTests(unittest.TestCase):
    def test_fields(self):
        t = lex_line("FIRST   +STA    RESULT", 5)
        self.assertEqual((t.line_no, t.label, t.prefix, t.mnemonic, t.operand),
                         (5, "FIRST", "+", "STA", "RESULT"))

    def test_no_label_no_prefix(self):
        t = lex_line("        LDA     ALPHA", 1)
        self.assertEqual((t.label, t.prefix), (None, None))

    def test_quoted_operand_with_space(self):
        self.assertEqual(lex_line("MSG  BYTE  C'HI THERE'", 1).operand, "C'HI THERE'")

    def test_comments_skipped(self):
        self.assertIsNone(lex_line(". comment", 1))
        self.assertIsNone(lex_line("", 1))


class ParserTests(unittest.TestCase):
    def test_formats_and_sizes(self):
        for text, fmt, size in [("        FLOAT", 1, 1), ("        CLEAR   X", 2, 2),
                                ("        LDA     #5", 3, 3), ("        +STA    RESULT", 4, 4),
                                ("        ADDK    X,5", 5, 3), ("        &LDA    RESULT", 6, 3)]:
            line = P(text)
            self.assertIsNone(line.error, text)
            self.assertEqual((line.format, line.size), (fmt, size), text)

    def test_operand_kind_for_line_processor(self):
        self.assertEqual(P("        LDA     ALPHA").operand_kind, "SYMBOL")
        self.assertEqual(P("        LDA     #NUM").operand_kind, "SYMBOL")
        self.assertEqual(P("        STCH    BUF,X").operand_kind, "SYMBOL")
        self.assertEqual(P("PTR     WORD    RESULT").operand_kind, "SYMBOL")
        self.assertEqual(P("        ADD     =X'01'").operand_kind, "LITERAL")
        self.assertIsNone(P("        LDA     #5").operand_kind)
        self.assertIsNone(P("ONE     WORD    1").operand_kind)
        self.assertIsNone(P("        CLEAR   X").operand_kind)

    def test_addr_mode(self):
        self.assertEqual(P("        LDA     ALPHA").addr_mode, "SIMPLE")
        self.assertEqual(P("        LDA     #5").addr_mode, "IMMEDIATE")
        self.assertEqual(P("        J       @RET").addr_mode, "INDIRECT")
        self.assertEqual(P("        STCH    BUF,X").addr_mode, "INDEXED")
        self.assertIsNone(P("        ADDK    X,5").addr_mode)

    def test_opcodes(self):
        self.assertEqual(P("        ADDK    X,5").opcode, 0xF8)
        self.assertEqual(P("        SUBK    T,200").opcode, 0xF9)
        self.assertEqual(P("        LDA     ALPHA").opcode, 0x00)

    def test_errors_stored_with_size(self):
        for text, code, size in [("        FOO     X", "E01", 3), ("        +FOO    X", "E01", 4),
                                 ("        SIO", "E01", 3), ("        +CLEAR  X", "E03", 2),
                                 ("        &FIX", "E03", 1), ("        &ADDK   X,5", "E03", 3),
                                 ("        CLEAR   Q", "E02", 2), ("        ADDR    A", "E02", 2),
                                 ("        LDA", "E02", 3), ("        BASE    ALPHA", "E13", 0)]:
            line = P(text)
            self.assertTrue(line.error and line.error.startswith(code), text)
            self.assertEqual(line.size, size, text)


class RearrangerTests(unittest.TestCase):
    def test_testfw(self):
        lines = program(TESTFW)
        rearrange(lines)
        addr = compute_addresses(lines, start_address(lines))
        by_label = {x.label: x for x in lines if x.label}
        self.assertEqual(addr[lines[-1].line_no], 0x28)          # H length in the answer key
        self.assertEqual(addr[by_label["FIRST"].line_no], 0x08)  # E entry in the answer key
        self.assertEqual(by_label["MSG"].move_status, MoveStatus.MOVED)
        self.assertEqual(by_label["RESULT"].move_status, MoveStatus.MOVED)
        self.assertEqual(by_label["PTR"].move_status, MoveStatus.NOT_VARIABLE)
        self.assertEqual(by_label["PTR2"].move_status, MoveStatus.NOT_VARIABLE)

    def test_moves_data_up(self):
        lines = program("""
COPY    START   1000
FIRST   LDA     ALPHA
        STA     PTR
        +JSUB   SUB
ALPHA   WORD    5
BUF     RESB    10
PTR     WORD    BUF
SUB     RSUB
        END     FIRST
""")
        rearrange(lines)
        self.assertEqual([x.label or x.mnemonic for x in lines],
                         ["COPY", "ALPHA", "BUF", "FIRST", "STA", "JSUB", "PTR", "SUB", "END"])

    def test_blocked(self):
        lines = program("""
COPY    START   1000
FIRST   LDA     X1
X1      WORD    3
BIG     RESB    4096
        END     FIRST
""")
        rearrange(lines)
        x1 = next(x for x in lines if x.label == "X1")
        self.assertEqual(x1.move_status, MoveStatus.BLOCKED)
        self.assertEqual(x1.blocked_by, "line 2: FIRST LDA X1")
        self.assertEqual(next(x for x in lines if x.label == "BIG").move_status, MoveStatus.MOVED)
        self.assertIn("blocked by line 2", "\n".join(report_lines(lines)))

    def test_far_before_does_not_block(self):
        lines = program("""
COPY    START   0
        RESB    3000
FIRST   LDA     ALPHA
        RESB    3000
ALPHA   WORD    5
        END     FIRST
""")
        rearrange(lines)
        self.assertEqual(next(x for x in lines if x.label == "ALPHA").move_status, MoveStatus.MOVED)


class CheckerTests(unittest.TestCase):
    def test_ok_lines(self):
        self.assertIsNone(first_error("        ADDK    X,5"))
        self.assertIsNone(first_error("        &LDA    RESULT", 0x1000, 0x1000))
        self.assertIsNone(first_error("        LDA     ALPHA", 0x1000, None))   # forward ref

    def test_spec_errors(self):
        for text, code, address, target in [
                ("        SUBK    A,300", "E06", 0, None), ("        ADDK    Q,5", "E07", 0, None),
                ("        &LDA    BUF,X", "E09", 0, None), ("        &LDA    #5", "E10", 0, None),
                ("        &LDA    BIG", "E08", 0, 0x10000),
                ("        LDA     FAR", "E05", 0x1000, 0x1003 + 2048),
                ("        LDA     FAR", "E05", 0x1000, 0x1003 - 2049),
                ("B       BYTE    X'F1F'", "E11", 0, None), ("        LDA     =X'1F2'", "E11", 0, None),
                ("        +CLEAR  X", "E03", 0, None)]:
            error = first_error(text, address, target)
            self.assertTrue(error and error.startswith(code), f"{text} -> {error}")

    def test_range_edges_ok(self):
        self.assertIsNone(first_error("        LDA     FAR", 0x1000, 0x1003 + 2047))
        self.assertIsNone(first_error("        LDA     FAR", 0x1000, 0x1003 - 2048))

    def test_checker_object_for_c(self):
        self.assertIsNone(Checker().check(P("        ADDK    X,5"), 0, None))
        self.assertTrue(Checker().check(P("        SUBK    A,300"), 0, None).startswith("E06"))


class ErrorReporterTests(unittest.TestCase):
    def test_order_and_lookup(self):
        r = ErrorReporter(echo=False)
        r.report(3, "a")
        r.report(1, "b")
        r.report(3, "c")
        self.assertEqual(r.all(), [(3, "a"), (1, "b"), (3, "c")])
        self.assertEqual(r.errors_for(3), ["a", "c"])


if __name__ == "__main__":
    unittest.main()
