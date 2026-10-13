"""Heuristic scan of ilspycmd decompiles of installed plugin DLLs.

For every hook/detour/R3 subscription registration, find the callback body and
check whether a multiplayer test is reachable (same file, call/property closure,
depth <= 4). Prints callbacks with no reachable test. Heuristic only: name-based
call graph, no cross-assembly resolution.
"""
import re
import sys
from pathlib import Path

MP = re.compile(r"IsMultiplayerGame|\.MultiplayerGame\b|MPGameActive|\bSinglePlayer\b|ActiveSinglePlayer")
DECL = re.compile(r"^(\t+)(?:\[[^\]]*\]\s*)*(?:(?:private|internal|public|protected|static|unsafe|override|virtual|sealed|new|extern|async)\s+)+[\w<>\[\],.?* ]+?\b(\w+)\s*(\(|=>|$)")
REG = [
    re.compile(r"AddDetour\(\s*\w+\s*,\s*HookTarget\.FromRva\([^)]*\)\s*,\s*(\w+)"),
    re.compile(r"AddContextHook\(\s*\w+\s*,\s*HookTarget\.FromRva\([^)]*\)\s*,\s*(\w+)"),
    re.compile(r"new Hook\([^;]*?,\s*(?:new \w+\()?(\w+)\)?\)"),
    re.compile(r"Detour<\w+>\([^;]*?,\s*(\w+)\)"),
    re.compile(r"Observable\.Subscribe\((\w+)\)"),
    re.compile(r"(?:Install|Attach)<\w+>\([^;]*?,\s*(\w+)[,)]"),
    re.compile(r"\b(\w*[Cc]allback) = (\w+);"),
]
INLINE = re.compile(r"Observable\.Subscribe\(delegate|Observable\.Subscribe\(\(?\w*\)?\s*=>")


def bodies(lines):
    out = {}
    i = 0
    n = len(lines)
    while i < n:
        m = DECL.match(lines[i])
        if m:
            ind, name, tail = m.group(1), m.group(2), m.group(3)
            if tail == "=>" or "=>" in lines[i]:
                out.setdefault(name, []).append(lines[i])
            else:
                j = i + 1
                while j < n and lines[j].strip() == "":
                    j += 1
                if j < n and lines[j] == ind + "{":
                    k = j + 1
                    while k < n and lines[k] != ind + "}":
                        k += 1
                    out.setdefault(name, []).append("\n".join(lines[i:k + 1]))
        i += 1
    return out


IDENT = re.compile(r"\b([A-Za-z_]\w*)\b")


def guarded(text, table, depth, seen):
    if MP.search(text):
        return True
    if depth == 0:
        return False
    for ident in set(IDENT.findall(text)):
        if ident in seen or ident not in table:
            continue
        seen.add(ident)
        for b in table[ident]:
            if guarded(b, table, depth - 1, seen):
                return True
    return False


def inline_block(lines, i):
    ind = re.match(r"^(\t*)", lines[i]).group(1)
    k = i + 1
    while k < len(lines) and not lines[k].startswith(ind + "}"):
        k += 1
    return "\n".join(lines[i:k + 1])


def main():
    root = Path(sys.argv[1])
    for f in sorted(root.glob("*.cs")):
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        table = bodies(lines)
        rows = []
        for i, line in enumerate(lines):
            names = []
            for rx in REG:
                for m in rx.finditer(line):
                    names.append(m.groups()[-1])
            for name in names:
                if name in ("null", "this", "delegate"):
                    continue
                ok = any(guarded(b, table, 4, {name}) for b in table.get(name, []))
                found = name in table
                if not ok:
                    rows.append((i + 1, name, "no-body" if not found else "UNGUARDED", line.strip()[:150]))
            if INLINE.search(line):
                blk = inline_block(lines, i)
                if not guarded(blk, table, 4, set()):
                    rows.append((i + 1, "<inline>", "UNGUARDED", line.strip()[:150]))
        print(f"== {f.name}: {len(rows)} callbacks without a reachable multiplayer test")
        for r in rows:
            print(f"   {f.name}:{r[0]} {r[1]} [{r[2]}] {r[3]}")


if __name__ == "__main__":
    main()
