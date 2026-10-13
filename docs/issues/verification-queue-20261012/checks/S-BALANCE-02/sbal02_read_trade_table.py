"""S-BALANCE-02: read the native market buy/sell tables (per 5 items) from CrusaderDE.dll (read-only).
Usage: py -3 -I sbal02_read_trade_table.py <CrusaderDE.dll>. eGoods names per runtime/economy/inspection/Enums.decompiled.cs:3915-3943."""
import hashlib
import struct
import sys

path = sys.argv[1]
data = open(path, "rb").read()
print("sha256", hashlib.sha256(data).hexdigest().upper())
pe = struct.unpack_from("<I", data, 0x3C)[0]
assert data[pe:pe + 4] == b"PE\0\0"
nsec = struct.unpack_from("<H", data, pe + 6)[0]
optsz = struct.unpack_from("<H", data, pe + 20)[0]
sec = pe + 24 + optsz
secs = []
for i in range(nsec):
    o = sec + 40 * i
    name = data[o:o + 8].rstrip(b"\0").decode()
    vsize, va, rsize, rptr = struct.unpack_from("<IIII", data, o + 8)
    secs.append((name, va, vsize, rptr, rsize))


def rva2off(rva):
    for name, va, vsize, rptr, rsize in secs:
        if va <= rva < va + max(vsize, rsize):
            return rptr + (rva - va), name
    raise ValueError(hex(rva))


names = {0: "none", 2: "wood", 3: "hops", 4: "stone", 6: "iron", 7: "pitch raw",
         8: "pitch refined", 17: "bow", 18: "crossbow", 19: "spear", 20: "pike",
         21: "mace", 22: "sword", 23: "leather", 24: "heavy armour"}
base = 0x310EB0
for label, rva in (("buy (per 5)", base), ("sell (per 5)", base + 0x70)):
    off, s = rva2off(rva)
    vals = struct.unpack_from("<28I", data, off)
    print(label, "rva", hex(rva), "section", s, "file_off", hex(off))
    for i, v in enumerate(vals):
        tag = names.get(i, "")
        print(f"  eGoods {i:2d} {tag:13s} {v:5d}  per-item {v/5:.1f}")
