from object_writer import ObjectWriter

# forward reference program
w = ObjectWriter()
w.start("DEMO", 0x1000)
w.add(0x1000, "000005")
w.add(0x1003, "3F100000")
w.add(0x1007, "B400")
w.flush()
w.correction(0x1003, "3F101009", 0x01F)
w.add(0x1009, "03101000", 0x01F)
w.end(0x1003, 0x100D)
assert w.snapshot() == [
    "H DEMO   001000 00000D",
    "T 001000 09 000 000005 3F100000 B400",
    "T 001003 04 01F 3F101009",
    "T 001009 04 01F 03101000",
    "E 001003",
], w.snapshot()

# 30 byte limit, open marker, no empty records
w = ObjectWriter()
w.start("X", 0)
for i in range(11):
    w.add(i * 3, "000001")
assert w.snapshot()[1].startswith("T 000000 1E 000")
assert w.snapshot()[2] == "T 00001E 03 000 000001  (open)"
w.gap()
w.flush()
assert len(w.snapshot()) == 3

# long item, empty item, address jump, long name
w = ObjectWriter()
w.start("LONGNAME", 0)
w.add(0, "41" * 70)
w.add(70, "")
w.add(100, "B400")
w.end(0, 102)
s = w.snapshot()
assert [r.split()[1:3] for r in s[1:-1]] == [
    ["000000", "1E"], ["00001E", "1E"], ["00003C", "0A"], ["000064", "02"]], s
assert s[0] == "H LONGNA 000000 000066"

# program with no code
w = ObjectWriter()
w.start("A", 5)
w.end(5, 5)
assert w.snapshot() == ["H A      000005 000000", "E 000005"]
print("all tests passed")
