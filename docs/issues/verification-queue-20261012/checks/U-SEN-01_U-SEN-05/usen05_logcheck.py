"""U-SEN-05 log check (read-only) over frozen author-session logs.

Usage: py -3 -I usen05_logcheck.py <LogOutput.log> [...]
Prints log sha256/line count, Sentinel editor placements, every Sentinel 'first managed frame'
diagnostic with its art slot decoded against the installed Units 178aedb3 selector layout
(banks stride 2048; melee/dig 28672+p*2048; ranged 43008+p*8192+h*2048; idles 49152/49664+p*8192),
and the missing-frame lines (capped at 40 per session by the installed code).
"""
import hashlib
import re
import sys


def region(art):
    if art < 14336:
        return "banked bank %d slot %d" % (art // 2048, art % 2048)
    if art < 28672:
        return "R70 legacy rows (unreachable by selector)"
    if art < 43008:
        p, off = divmod(art - 28672, 2048)
        return "melee/dig dense pattern %d offset %d" % (p, off)
    p, off = divmod(art - 43008, 8192)
    if off < 6144:
        return "ranged dense pattern %d height %d offset %d" % (p, off // 2048, off % 2048)
    off -= 6144
    return "idle dense pattern %d %s offset %d" % (p, "alert" if off < 512 else "relaxed", off % 512)


for path in sys.argv[1:]:
    data = open(path, "rb").read()
    lines = data.decode("utf-8", "replace").splitlines()
    print("== %s sha256 %s lines %d" % (path, hashlib.sha256(data).hexdigest()[:8].upper(), len(lines)))
    placed = [i + 1 for i, l in enumerate(lines) if "Sentinel placed in the editor" in l]
    print("Sentinel editor placements: %d (first line %s)" % (len(placed), placed[:1]))
    for i, l in enumerate(lines):
        m = re.search(r"Sentinel: first frame drawn over the Archer \(body_archer native slot (\d+), art slot (\d+)\)", l)
        if m:
            print("  :%d first draw native %s art %s -> %s" % (i + 1, m.group(1), m.group(2), region(int(m.group(2)))))
        m = re.search(r"(sentinel-r\d+:[a-z-]+): first managed frame assigned \(.*?nativeAI (\d+).*?native (\d+), art (\d+)", l)
        if m:
            print("  :%d %s nativeAI %s native %s art %s -> %s" % (i + 1, m.group(1), m.group(2), m.group(3),
                                                                  m.group(4), region(int(m.group(4)))))
    nf = [i + 1 for i, l in enumerate(lines) if "no frame for" in l]
    nfa = [i + 1 for i, l in enumerate(lines) if "no frame for body_archer" in l]
    print("'no frame for' lines: %d (last at %s; cap 40 per session); body_archer: %d" %
          (len(nf), nf[-1] if nf else None, len(nfa)))
