"""Read-only signature inventory for the native cowhide/stockpile path.

Usage: py -3 audit_native.py <CrusaderDE.dll> [--output receipt.json]
Requires capstone for the diagnostic instruction windows. It never loads the DLL.
"""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_64


SIGNATURES = {
    "tanner_store_hide": "48 69 C8 ?? ?? ?? ?? 42 C7 84 21 ?? ?? ?? ?? ?? ?? ?? ?? 66 42 C7 84 21",
    "tanner_process_hide": "48 69 C8 ?? ?? ?? ?? 33 FF 66 42 89 BC 21 ?? ?? ?? ?? 66 42 89 9C 21",
    "tanner_dropoff": "48 69 CB ?? ?? ?? ?? 66 42 FF 8C 21",
    "stockpile_add_good": "48 89 5C 24 ?? 48 89 6C 24 ?? 48 89 74 24 ?? 48 89 7C 24 ?? 41 56 48 83 EC ?? 44 8B 74 24",
    "player_add_resources": "89 54 24 ?? 48 89 4C 24 ?? 53 55 56 41 54",
}


def sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("Not a PE file")
    count, optional = struct.unpack_from("<HH", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    first = pe + 24 + optional
    rows = []
    for i in range(count):
        pos = first + i * 40
        name = data[pos:pos + 8].split(b"\0", 1)[0].decode("ascii")
        virtual_size, rva, raw_size, raw_offset = struct.unpack_from("<IIII", data, pos + 8)
        rows.append((name, rva, raw_offset, min(raw_size, virtual_size)))
    return rows


def find_pattern(body, signature):
    parts = [None if token == "??" else int(token, 16) for token in signature.split()]
    first = next(i for i, value in enumerate(parts) if value is not None)
    needle = bytes([parts[first]])
    start = 0
    while True:
        hit = body.find(needle, start)
        if hit < 0:
            return
        candidate = hit - first
        if candidate >= 0 and candidate + len(parts) <= len(body) and all(
            value is None or body[candidate + i] == value for i, value in enumerate(parts)
        ):
            yield candidate
        start = hit + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dll", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dump-rva", type=lambda value: int(value, 0))
    parser.add_argument("--dump-length", type=int, default=512)
    args = parser.parse_args()
    data = args.dll.read_bytes()
    text = next((r for r in sections(data) if r[0] == ".text"), None)
    if text is None:
        raise ValueError("PE has no .text section")
    _, text_rva, raw_offset, length = text
    body = data[raw_offset:raw_offset + length]
    pdata = next((row for row in sections(data) if row[0] == ".pdata"), None)
    functions = []
    if pdata is not None:
        _, _, pdata_offset, pdata_length = pdata
        for pos in range(pdata_offset, pdata_offset + pdata_length - 11, 12):
            start, end, _ = struct.unpack_from("<III", data, pos)
            if start < end:
                functions.append((start, end))
    decoder = Cs(CS_ARCH_X86, CS_MODE_64)
    if args.dump_rva is not None:
        offset = args.dump_rva - text_rva
        if offset < 0 or offset >= length or args.dump_length < 1 or args.dump_length > 4096:
            raise ValueError("Disassembly request is outside .text or exceeds 4096 bytes")
        for instruction in decoder.disasm(body[offset:offset + args.dump_length], args.dump_rva):
            print(f"0x{instruction.address:x}: {instruction.mnemonic} {instruction.op_str}")
        return
    result = {"schema": "rawhide_native_audit/1", "sha256": hashlib.sha256(data).hexdigest(), "signatures": {}}
    # c_game_goods_storage_category (0xBFD30) reads this 25-int native table.
    category_rva = 0xBFD3A + 0x227996
    section = next((row for row in sections(data) if row[1] <= category_rva < row[1] + row[3]), None)
    if section is not None:
        category_offset = section[2] + category_rva - section[1]
        categories = list(struct.unpack_from("<25i", data, category_offset))
        result["storage_categories"] = {"rva": f"0x{category_rva:x}", "values": categories,
                                        "cowhide_good_5": categories[5]}
    for name, signature in SIGNATURES.items():
        hits = list(find_pattern(body, signature))
        matches = []
        for hit in hits:
            start = max(0, hit - 30)
            # Diagnostic window only: beginning at an arbitrary preceding byte may misalign.
            instructions = [f"0x{ins.address:x}: {ins.mnemonic} {ins.op_str}" for ins in
                            decoder.disasm(body[hit:hit + 110], text_rva + hit)]
            function = next(((start_rva, end_rva) for start_rva, end_rva in functions
                             if start_rva <= text_rva + hit < end_rva), None)
            matches.append({"rva": f"0x{text_rva + hit:x}", "file_offset": raw_offset + hit,
                            "nearby_sha256": hashlib.sha256(body[start:hit + 110]).hexdigest(),
                            "function": [f"0x{rva:x}" for rva in function] if function else None,
                            "instructions_from_match": instructions})
        result["signatures"][name] = matches
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload)
    if any(len(matches) != 1 for matches in result["signatures"].values()):
        raise SystemExit("Expected exactly one match per pinned Script Extender signature")


if __name__ == "__main__":
    main()
