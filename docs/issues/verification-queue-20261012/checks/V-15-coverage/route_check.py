"""V-15: compare logged VANGUARD_ROUTE baseBankReuse with the installed-bytes coverage prediction.

Usage: py -3 -I route_check.py <coverage_v15.json | coverage_v15_table.tsv> <LogOutput.log> [<LogOutput.log> ...]

Prediction: baseBankReuse is true exactly when the logged art slot resolves to LEGACY
(base pages 0/1, copied into the shield bank by the loader fill) for the logged request
(normal or alternate). All 18 shield banks share one class per range (coverage table),
so one overlay bank (chevrons_gold) is used as the reference.
Read-only: prints to stdout.
"""
import csv
import hashlib
import json
import sys


def load_ranges(table_path, bank="chevrons_gold"):
    """Accepts coverage_v15.json (uses its "table" list) or coverage_v15_table.tsv."""
    out = {"normal": [], "alternate": []}
    if table_path.lower().endswith(".json"):
        with open(table_path, encoding="utf-8") as f:
            rows = json.load(f)["table"]
    else:
        with open(table_path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
    for row in rows:
        if row["bank"] != bank:
            continue
        out[row["request"]].append((int(row["lo"]), int(row["hi"]), row["range"], row["resolvesTo"]))
    return out


def classify(ranges, req, slot):
    hits = [(name, res) for lo, hi, name, res in ranges[req] if lo <= slot <= hi]
    if not hits:
        return "unknown", "?"
    legacy = any(res.upper().startswith("LEGACY") for _, res in hits)
    return ("legacy" if legacy else "current-or-null"), hits[0][0]


def main():
    tsv, logs = sys.argv[1], sys.argv[2:]
    ranges = load_ranges(tsv)
    for path in logs:
        data = open(path, "rb").read()
        sha = hashlib.sha256(data).hexdigest()[:8].upper()
        n = match = 0
        true_lines = []
        mism = []
        for i, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            if "VANGUARD_ROUTE" not in line:
                continue
            j = json.loads(line[line.index("{"):])
            req = "alternate" if j["alternate"] else "normal"
            cls, name = classify(ranges, req, j["art"])
            pred = cls == "legacy"
            n += 1
            if pred == j["baseBankReuse"]:
                match += 1
            else:
                mism.append((i, j["art"], req, cls))
            if j["baseBankReuse"]:
                true_lines.append(f"  line {i}: art {j['art']} ({name}, {req}) owner/aiState {j['owner']} action {j['action']}")
        print(f"log sha256 {sha}: VANGUARD_ROUTE lines {n}, prediction matches {match}, mismatches {mism}")
        print(f"  baseBankReuse=true lines: {len(true_lines)}")
        print("\n".join(true_lines))


if __name__ == "__main__":
    main()
