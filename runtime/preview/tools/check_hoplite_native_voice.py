"""Verify static voice-hook entry hashes against the installed PE, without starting the game."""

from __future__ import annotations

import hashlib
import struct
from pathlib import Path

GAME_DLL = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll")
ENTRIES = {
    0x3BC0: ("6d8dcc0feeea4620711bfa47ac689ff4fb45e5d1e215212e51f36ec43482c372", "40535556574883ec78488b05d8473300"),
    0xEDF0: ("4803d4192539ad72de6d1a35bd0a93b36bacbe51788c4da213c0cd6d2e808fbd", "48895c2408574883ec2083792800488b"),
    0x1918A0: ("6ec891ad1af9a3c223782e12db0e7108821028b004511d542fba0c03c96527ab", "48895c240848896c2410488974241848"),
}


def main() -> None:
    raw = GAME_DLL.read_bytes()
    pe = struct.unpack_from("<I", raw, 0x3C)[0]
    assert raw[pe:pe + 4] == b"PE\0\0"
    count = struct.unpack_from("<H", raw, pe + 6)[0]
    optional = struct.unpack_from("<H", raw, pe + 20)[0]
    section_base = pe + 24 + optional
    sections = []
    for index in range(count):
        offset = section_base + index * 40
        name = raw[offset:offset + 8].split(b"\0", 1)[0].decode("ascii")
        virtual_size, rva, file_size, file_offset = struct.unpack_from("<IIII", raw, offset + 8)
        sections.append((name, rva, virtual_size, file_size, file_offset))
    print("DLL SHA-256:", hashlib.sha256(raw).hexdigest())
    for rva, (expected_hash, expected_prologue) in ENTRIES.items():
        section = next((s for s in sections if s[1] <= rva < s[1] + s[3]), None)
        if section is None:
            raise SystemExit(f"RVA {rva:x} absent from PE sections")
        offset = section[4] + rva - section[1]
        entry = raw[offset:offset + 256]
        actual_hash = hashlib.sha256(entry).hexdigest()
        actual_prologue = entry[:len(expected_prologue) // 2].hex()
        if actual_hash != expected_hash or actual_prologue != expected_prologue:
            raise SystemExit(f"RVA {rva:x} mismatch: sha={actual_hash} prologue={actual_prologue}")
        print(f"PASS RVA {rva:x} section={section[0]} file-offset={offset:x} sha={actual_hash}")


if __name__ == "__main__":
    main()
