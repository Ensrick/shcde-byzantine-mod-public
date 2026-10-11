"""Fail-closed offline check for the exact native Tanner/Rawhide prototype contract."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


EXPECTED = {
    "tanner_store_hide": "0x13ea53",
    "tanner_process_hide": "0x13ecee",
    "tanner_dropoff": "0x13ef88",
    "stockpile_add_good": "0xb6100",
    "player_add_resources": "0xb58b0",
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dll", type=Path)
    args = parser.parse_args()
    baseline = json.loads(Path(__file__).with_name("native_audit.json").read_text(encoding="utf-8"))
    current_hash = hashlib.sha256(args.dll.read_bytes()).hexdigest()
    if current_hash != baseline["sha256"]:
        raise SystemExit("Native DLL changed; re-audit before running Rawhide")
    with tempfile.TemporaryDirectory(prefix="rawhide-audit-") as temp:
        receipt = Path(temp) / "receipt.json"
        subprocess.run([sys.executable, str(Path(__file__).with_name("audit_native.py")),
                        str(args.dll), "--output", str(receipt)], check=True)
        data = json.loads(receipt.read_text(encoding="utf-8"))
    for name, rva in EXPECTED.items():
        found = data["signatures"][name]
        if len(found) != 1 or found[0]["rva"] != rva:
            raise SystemExit(f"{name} shifted or is ambiguous: {found}")
    categories = data["storage_categories"]["values"]
    if len(categories) != 25 or categories[5] != categories[2] or categories[5] != 10:
        raise SystemExit("Cowhides no longer use the 25-entry native Stockpile goods category")
    if data != baseline:
        raise SystemExit("Native diagnostic receipt changed on the pinned DLL")
    print("PASS: native good 5 maps to Stockpile; Tanner and goods callbacks match pinned DLL")


if __name__ == "__main__":
    main()
