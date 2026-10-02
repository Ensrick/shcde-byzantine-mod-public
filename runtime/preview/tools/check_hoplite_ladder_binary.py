"""Read-only gate for the exact game DLL used by HopliteLadderRoute.

This checks PE section mapping, the full DLL hash, both detour entry hashes,
the native class-1 permission row, per-type path defaults, and the shared-update call.
It never loads the DLL, attaches to the game, or writes game files.

    py -3.13 -B runtime/preview/tools/check_hoplite_ladder_binary.py
"""

import hashlib
import struct
from pathlib import Path


GAME = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
    r"\Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll"
)
GAME_SHA = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2"
ENTRY = {
    0x181E00: (0x2C, "123e80d9de1f8d55aa176789dc42d04dc940d30fd2bac0bc75988b8cfd5fb086"),
    0x19AB10: (0x60, "181ab2574270ecabb1e981c525798b88a9acdb593571a3149df0ba854edb8dc1"),
}


def read_rva(image, sections, rva, size):
    for va, span, raw in sections:
        if va <= rva and rva + size <= va + span:
            return image[raw + rva - va:raw + rva - va + size]
    raise ValueError(f"RVA 0x{rva:X} does not fit a PE section")


def main():
    image = GAME.read_bytes()
    assert hashlib.sha256(image).hexdigest() == GAME_SHA, "game DLL differs from audited build"
    pe = struct.unpack_from("<I", image, 0x3C)[0]
    assert image[pe:pe + 4] == b"PE\0\0"
    count = struct.unpack_from("<H", image, pe + 6)[0]
    optional_size = struct.unpack_from("<H", image, pe + 20)[0]
    sections = []
    for i in range(count):
        off = pe + 24 + optional_size + i * 40
        virtual_size, va, raw_size, raw = struct.unpack_from("<IIII", image, off + 8)
        sections.append((va, max(virtual_size, raw_size), raw))

    for rva, (length, expected) in ENTRY.items():
        actual = hashlib.sha256(read_rva(image, sections, rva, length)).hexdigest()
        assert actual == expected, f"RVA 0x{rva:X}: {actual} != {expected}"
        print(f"PASS RVA 0x{rva:X}: {length} unchanged bytes, sha256 {actual[:12]}")

    # The permission function loads the unit type at manager + unitId*0x490 + 0x6E6:
    # 0x6E6 = the 0x65C unit array plus the GameUnit type field at +0x8A.
    permission = read_rva(image, sections, 0x181E00, 0x2C)
    assert permission[:19].hex() == "4863c24869d090040000480fbf840ae6060000"
    row = {typ: struct.unpack("<I", read_rva(image, sections, 0x32BDB0 + typ * 4, 4))[0]
           for typ in (22, 24, 25, 26, 82)}
    assert row == {22: 1, 24: 1, 25: 0, 26: 1, 82: 1}, row
    print("PASS native ladder permission: Pikeman=0, Archer/Spearman/Maceman/Skirmisher=1")

    modes = {typ: struct.unpack("<I", read_rva(image, sections, 0x32B0C0 + typ * 4, 4))[0]
             for typ in (22, 24, 25, 26, 28)}
    assert modes == {22: 1, 24: 1, 25: 0, 26: 1, 28: 0}, modes
    print("PASS native macro path defaults: Pikeman/Swordsman=0, Archer/Spearman/Maceman=1")

    # 0x1841B9 loads EDX (native unit ID, record zero reserved) before the call at 0x1841D6.
    call = read_rva(image, sections, 0x1841D6, 5)
    assert call[0] == 0xE8
    target = 0x1841D6 + 5 + struct.unpack_from("<i", call, 1)[0]
    assert target == 0x19AB10, hex(target)
    assert read_rva(image, sections, 0x1841B9, 7).hex() == "48631504c17a00"
    print("PASS shared ladder update is called with manager in RCX and native unit ID in EDX")


if __name__ == "__main__":
    main()
