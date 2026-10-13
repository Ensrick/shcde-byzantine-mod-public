"""S-BALANCE-02: which written cost sources exist at HEAD versus only in the working copy (read-only).

Usage: py -3 -I sbal02_design_sources.py <repo>
"""
import subprocess
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\danjo\source\repos\shcde-byzantine-mod"


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True).stdout.decode("utf-8", "replace")


print("HEAD", git("rev-parse", "--short=8", "HEAD").strip())
print("status:", git("status", "--short", "--", "DESIGN.md", "WORK_LOG.md",
                     "runtime/BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md",
                     "runtime/BYZANTINE_BALANCE_CANDIDATE.md").strip().replace("\n", " | "))
head = git("show", "HEAD:DESIGN.md").splitlines()
print("HEAD DESIGN.md lines", len(head))
for n in list(range(86, 88)) + list(range(91, 99)) + [207, 209]:
    print("  HEAD DESIGN.md:%d %s" % (n, head[n - 1][:150]))
for phrase in ("Latest firm decisions", "Horse valuation", "80 additional gold"):
    hits = git("log", "--oneline", "-S", phrase, "--", "DESIGN.md").strip()
    print("git log -S %r -- DESIGN.md: %s" % (phrase, hits or "no commit"))
work = open(REPO + "/DESIGN.md", encoding="utf-8", errors="replace").read().splitlines()
for n in (201, 211, 213, 214, 215, 218, 223):
    print("  WORKING DESIGN.md:%d %s" % (n, work[n - 1][:150]))
wl = git("show", "HEAD:WORK_LOG.md").splitlines()
hits = [i + 1 for i, l in enumerate(wl) if "20gold+bow+leather" in l]
print("HEAD WORK_LOG.md lines with '20gold+bow+leather':", hits)
for n in hits[:1]:
    print("  HEAD WORK_LOG.md:%d %s" % (n, wl[n - 1][:260]))
