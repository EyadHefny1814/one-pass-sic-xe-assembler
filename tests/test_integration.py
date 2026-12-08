# Whole-assembler tests: every part together, through main.assemble()
# Run from the repository folder:   python -m unittest tests/test_integration.py -v
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from main import assemble                                   # noqa: E402

ANSWER_KEY = """\
HTESTFW000000000028
T000000020004F4B
T0000050303F000002
T0000080701F0100050F100002
T00000F0300F000002
T000012120000C00001B2000332000000000C0B410F81005
T0000120300F0C0024
T00001803000332009
T00001B0303F000024
T000024040004F000001
T000015030001B200F
E000008
"""


class WholeAssemblerTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_program(self, name, text):
        path = os.path.join(self.dir, name + ".txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        errors = assemble(path)
        with open(os.path.join(self.dir, name + "_student_obj.txt"), encoding="utf-8") as f:
            return f.read(), errors

    def test_testfw_matches_answer_key(self):
        with open(os.path.join(ROOT, "TESTFW.txt"), encoding="utf-8") as f:
            obj, errors = self.run_program("TESTFW", f.read())
        self.assertEqual(obj, ANSWER_KEY)
        self.assertEqual(errors, [])

    def test_literal_pool_and_corrections(self):          # notes, lesson 3
        obj, errors = self.run_program("LIT", """\
LIT     START   1000
        LDA     =C'EOF'
        COMP    =X'05'
        LDA     =C'EOF'
        RSUB
        LTORG
        LDA     =C'EOF'
        END     LIT
""")
        self.assertEqual(errors, [])
        for record in ("T00100003000032009", "T00100603000032003",
                       "T001003030002B2009", "T00101003000032FF9", "E001000"):
            self.assertIn(record, obj)
        self.assertIn("454F4605", obj)                     # the pool: EOF then 05

    def test_end_with_program_name(self):
        obj, errors = self.run_program("P", """\
P       START   2000
        RSUB
        END     P
""")
        self.assertEqual(errors, [])
        self.assertTrue(obj.endswith("E002000\n"))

    def test_format6_constant_address(self):
        obj, errors = self.run_program("F6", """\
F6      START   0
        &LDA    4096
        END     F6
""")
        self.assertEqual(errors, [])
        self.assertIn("001000", obj)

    def test_error_lines_keep_addresses(self):
        obj, errors = self.run_program("ERR", """\
ERR     START   1000
        SUBK    A,300
        ADDK    S,16
        END     ERR
""")
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0][1].startswith("E06"))
        self.assertIn("T00100303000F84010", obj)           # ADDK still at 1003


if __name__ == "__main__":
    unittest.main()
