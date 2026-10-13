"""E-02 read-only: dump the native unit-update table (RVA 0x321CB0) of the installed CrusaderDE.dll
and map each entry to its eChimps name (SE v2.14.1 Interop/Enums.cs). Usage:
py -3 -I update_table.py <CrusaderDE.dll> <se_v2.14.1_Enums.cs>"""
import hashlib
import re
import struct
import sys

dll_path, enums_path = sys.argv[1], sys.argv[2]
data = open(dll_path, "rb").read()
print("dll sha256", hashlib.sha256(data).hexdigest().upper())

pe = struct.unpack_from("<I", data, 0x3C)[0]
assert data[pe:pe + 4] == b"PE\0\0"
nsec = struct.unpack_from("<H", data, pe + 6)[0]
optsz = struct.unpack_from("<H", data, pe + 20)[0]
opt = pe + 24
assert struct.unpack_from("<H", data, opt)[0] == 0x20B  # PE32+
image_base = struct.unpack_from("<Q", data, opt + 24)[0]
secs = []
off = opt + optsz
for i in range(nsec):
    name = data[off:off + 8].rstrip(b"\0").decode()
    vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", data, off + 8)
    secs.append((name, va, max(vsize, rawsize), rawptr))
    off += 40


def rva_to_off(rva):
    for name, va, size, rawptr in secs:
        if va <= rva < va + size:
            return rawptr + (rva - va), name
    raise ValueError(hex(rva))


src = open(enums_path, encoding="utf-8").read()
block = re.search(r"public enum eChimps : UInt16\s*\{(.*?)\}", src, re.S).group(1)
names = [n.strip() for n in re.sub(r"//.*", "", block).split(",") if n.strip()]

TABLE = 0x321CB0
o, sec = rva_to_off(TABLE)
print("image base", hex(image_base), "table section", sec)
for idx, name in enumerate(names):
    if name == "CHIMP_NUM_TYPES":
        break
    va = struct.unpack_from("<Q", data, o + 8 * idx)[0]
    print(f"{idx:3d} {name:34s} {va:#x} FUN_{va:x}")
