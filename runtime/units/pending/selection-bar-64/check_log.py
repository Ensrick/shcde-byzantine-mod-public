"""Offline log gate for the #64 selection bar (CONVENTIONS.md section 9). Reads a preserved LogOutput.log.

Usage: py -3 check_log.py <LogOutput.log> [--expect-split] [--expect-clicks]

PASS needs the bar's startup registry line and no fault line. --expect-split also needs the first split
layout line (the author selected at least one Byzantine unit); --expect-clicks also needs a first_click line
for a kind's own button and one for a carrier button. Prints every selection-bar BZSTAT line it used.
"""
import re
import sys

LINE = re.compile(r"BZSTAT schema=1 kind=(\w+) plugin=ByzantineUnits .*feature=selection_bar(.*)$")


def main() -> int:
    path = sys.argv[1]
    lines = []
    with open(path, encoding="utf-8", errors="replace") as log:
        for raw in log:
            match = LINE.search(raw.rstrip("\r\n"))
            if match:
                lines.append((match.group(1), match.group(0)))
    for _, text in lines:
        print(text)
    registry = [t for k, t in lines if k == "registry" and "writer=selection_bar" in t]
    faults = [t for k, t in lines if k in ("fault", "counter")]
    split = [t for k, t in lines if k == "summary" and "event=first_split_layout" in t]
    clicks = [t for k, t in lines if k == "summary" and "event=first_click" in t]
    kind_clicks = [t for t in clicks if "target=byzantine:" in t]
    carrier_clicks = [t for t in clicks if re.search(r"target=\w+Selected\b", t)]
    failures = []
    if not registry:
        failures.append("no selection-bar registry line: the bar did not start (look for 'Troop selection bar split unavailable')")
    if faults:
        failures.append(f"{len(faults)} fault/counter line(s): the bar fell back to native layout")
    if "--expect-split" in sys.argv and not split:
        failures.append("no first_split_layout line: no Byzantine kind was split off")
    if "--expect-clicks" in sys.argv and (not kind_clicks or not carrier_clicks):
        failures.append(f"click lines: {len(kind_clicks)} on kind buttons, {len(carrier_clicks)} on carrier buttons; need both")
    for failure in failures:
        print("FAIL " + failure)
    print("PASS" if not failures else "FAIL")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
