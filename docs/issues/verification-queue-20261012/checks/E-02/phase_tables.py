"""E-02 read-only: dump native phase tables (signed bytes up to the first value < 1, as the
handlers stop there) from the installed CrusaderDE.dll and compare each victory table's phase set
with the idle tables of the same handler. Usage: py -3 -I phase_tables.py <CrusaderDE.dll>"""
import hashlib
import struct
import sys

data = open(sys.argv[1], "rb").read()
print("dll sha256", hashlib.sha256(data).hexdigest().upper())
pe = struct.unpack_from("<I", data, 0x3C)[0]
nsec = struct.unpack_from("<H", data, pe + 6)[0]
optsz = struct.unpack_from("<H", data, pe + 20)[0]
off = pe + 24 + optsz
secs = []
for _ in range(nsec):
    vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", data, off + 8)
    secs.append((va, max(vsize, rawsize), rawptr))
    off += 40


def table(rva, limit=256):
    for va, size, rawptr in secs:
        if va <= rva < va + size:
            o = rawptr + rva - va
            out = []
            for i in range(limit):
                v = struct.unpack_from("<b", data, o + i)[0]
                if v < 1:
                    return out
                out.append(v)
            return out
    raise ValueError(hex(rva))


# (unit, decompile ref, victory tables, idle tables, image formula -> slot = image - 1)
UNITS = [
    ("Arab Bow (Arabian Archer), chimp 70, GM 190", "FUN_180167d40 state 7 DEC:204842-204873; state 8 DEC:204874-",
     [0x32FA38], [0x32FCE0, 0x32FC90], "victory image = phase + 0x36C (slot phase+875, no facing term); alert idle image = phase + 0x3A8 (slot phase+935)"),
    ("Arab Swordsman, chimp 75, GM 195", "FUN_18016f590 state 3 DEC:208206-208233; state 1 DEC:208151-208205",
     [0x330500], [0x330580, 0x3305E0, 0x330640, 0x3306D0], "both image = phase + 0x130"),
    ("Bedouin Camel Lancer, chimp 78, GM 208", "FUN_1801731f0 state 3 DEC:210041-210069; state 1 DEC:210013-210040",
     [0x320AB0], [0x320AB0, 0x320B00], "both image = 8*phase + 0x1F9 + facing"),
    ("Bedouin Eunuch, chimp 80, GM 210", "FUN_180174f90 state 3 DEC:211056-211105; state 1 DEC:211014-211055",
     [0x320D48, 0x320D90, 0x320E10, 0x320DD8], [0x320D10, 0x320D48, 0x320D90, 0x320E10], "both image = 8*phase + 0x2F1 + facing"),
    ("Bedouin Sapper, chimp 84, GM 214", "FUN_18017b540 state 3 DEC:214200-214227; states 1-2 DEC:214140-214199",
     [0x321338], [0x321370, 0x321300, 0x321338], "both image = 8*phase + 0x1FD (no facing term)"),
    ("Bedouin Demolisher, chimp 85, GM 215", "FUN_18017cf50 state 3 DEC:215065-215113; state 2 DEC:215021-215064",
     [0x321520, 0x3214E8, 0x3214A0], [0x3214A0, 0x321520, 0x3214E8], "victory image = 8*phase + 0x3F1 + facing (+0x100 kit); see idle formula in DEC"),
    ("Bedouin Skirmisher, chimp 82, GM 212 (control; carrier doc says loop A)", "FUN_180178350 DEC:212645-212650, 212947-212949",
     [0x3210B0], [0x3210B0, 0x3210D8], "both image = 8*phase + 0x3D1 + facing"),
]

for name, ref, vic, idle, formula in UNITS:
    print(f"\n== {name}\n   {ref}\n   {formula}")
    idle_set = set()
    for t in idle:
        v = table(t)
        idle_set |= set(v)
        print(f"   idle    {t:#08x} n={len(v):3d} phases {min(v) if v else '-'}-{max(v) if v else '-'}: {v}")
    vic_set = set()
    for t in vic:
        v = table(t)
        vic_set |= set(v)
        print(f"   victory {t:#08x} n={len(v):3d} phases {min(v) if v else '-'}-{max(v) if v else '-'}: {v}")
    extra = sorted(vic_set - idle_set)
    print(f"   victory phases not used by any idle table: {extra if extra else 'none'}")
