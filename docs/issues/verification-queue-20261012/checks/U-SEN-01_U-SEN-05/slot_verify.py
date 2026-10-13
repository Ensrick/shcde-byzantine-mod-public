"""Independent re-audit of the INSTALLED Sentinel body_archer atlas (read-only).
Native requested blocks are taken from the installed DLL's CarrierFile Archer (decompile :10310),
not from the prior script."""
import csv, json, sys, os, hashlib, collections

D = sys.argv[1]
OUT = os.path.dirname(os.path.abspath(__file__))
tsv = os.path.join(D, "frames.tsv")
man = json.load(open(os.path.join(D, "manifest.json"), encoding="utf-8"))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest().upper()
res = {}
res["tsv_sha256"] = sha(tsv)
rows = list(csv.DictReader(open(tsv, encoding="utf-8"), delimiter="\t"))
normal, alt = {}, {}
dups = 0
for r in rows:
    k = (int(r["page"]), int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"]))
    t = alt if r["alt"] == "1" else normal
    if int(r["slot"]) in t:
        dups += 1
    t[int(r["slot"])] = k
res["normal"], res["alt"], res["dup_slot_rows"] = len(normal), len(alt), dups
# pages: exist + sha vs manifest
pages = man["pages"]
pg = []
for i, p in enumerate(pages):
    for key, hk in (("name", "sha256"), ("mask", "maskSha256")):
        fp = os.path.join(D, p[key])
        ok = os.path.exists(fp) and sha(fp) == p[hk].upper()
        pg.append((p[key], ok))
res["pages_in_manifest"] = len(pages)
res["page_files_hash_ok"] = sum(1 for _, ok in pg if ok)
res["page_files_bad"] = [n for n, ok in pg if not ok]
used_pages = sorted(set(k[0] for k in list(normal.values()) + list(alt.values())))
res["pages_referenced_by_rows"] = [min(used_pages), max(used_pages), len(used_pages)]
# installed SlotBlocks (decompile :10310)
blocks = [("walk",0,127),("run",128,255),("draw",256,319),("aim level",320,327),("release level",384,447),
 ("aim up",448,479),("release up",480,543),("aim down",544,575),("release down",576,639),("celebrate",640,687),
 ("idle",688,703),("sit and rest",704,718),("melee",792,887),("climb",888,983),("fall from ladder",984,1047),
 ("dig/fill",1048,1175),("death arrow",1176,1367),("death forward",1368,1559),("death backward",1560,1751)]
req = sorted(set(s for _, a, b in blocks for s in range(a, b + 1)))
res["installed_slotblock_slots"] = len(req)
for b in range(7):
    off = b * 2048
    res[f"bank{b}_missing_blockslots"] = sum(1 for s in req if s + off not in normal)
    res[f"bank{b}_missing_alt_0_255"] = sum(1 for s in range(256) if s + off not in alt)
    res[f"bank{b}_missing_extra_1752_1895"] = sum(1 for s in range(1752, 1896) if s + off not in normal)
# dense
def full(a, n):
    return sum(1 for i in range(n) if a + i not in normal)
dm = {}
for p in range(7):
    dm[p] = dict(chop=full(28672 + p*2048, 512), sweep=full(29184 + p*2048, 512), c2s=full(29696 + p*2048, 128),
                 s2c=full(29824 + p*2048, 128), dig=full(29952 + p*2048, 512),
                 ranged=[full(43008 + p*8192 + h*2048, 1016) for h in range(3)],
                 alert=full(49152 + p*8192, 512), relaxed=full(49664 + p*8192, 512))
res["dense_missing_counts"] = dm
# range histogram of normal slots
hist = collections.Counter()
for s in normal:
    if s < 14336: hist["0-14335 banks"] += 1
    elif s < 28672: hist["14336-28671 (R70)"] += 1
    elif s < 43008: hist["28672-43007 melee/dig"] += 1
    else: hist["43008+ ranged/idle"] += 1
res["normal_hist"] = dict(hist)
leg = [s for s in normal if 14336 <= s < 28672]
res["legacy_min_max"] = [min(leg), max(leg)] if leg else None
# alias checks across all 7 banks
def ident(dst, src):
    c = collections.Counter()
    for b in range(7):
        o = b * 2048
        for s, t in zip(dst, src):
            c["same" if normal[s+o] == normal[t+o] else "diff"] += 1
    return dict(c)
res["alias_984_1047_vs_1368+f"] = ident(range(984, 1048), [1368 + (s - 984) % 8 for s in range(984, 1048)])
res["alias_840_863_vs_792+f"] = ident(range(840, 864), [792 + (s - 840) % 8 for s in range(840, 864)])
res["alias_328_383_vs_320+f"] = ident(range(328, 384), [320 + (s - 328) % 8 for s in range(328, 384)])
res["alias_1056_1175_vs_1048+f"] = ident(range(1056, 1176), [1048 + (s - 1056) % 8 for s in range(1056, 1176)])
res["death_1560_1751_vs_1368_1559"] = ident(range(1560, 1752), range(1368, 1560))
res["relaxed_1752_1766_vs_704_718"] = ident(range(1752, 1767), range(704, 719))
# per-phase difference for death 114-116 vs 113 (bank 0..6): which phases differ
ph = collections.Counter()
for b in range(7):
    o = b * 2048
    for i in range(192):
        if normal[1560+i+o] != normal[1368+i+o]:
            ph[i // 8] += 1
res["death_diff_by_phase(phase:count over 7 banks x 8 facings)"] = dict(sorted(ph.items()))
# does 840-887 differ from 792-839 in bank0 (R67 sweep)?
res["bank0_840_887_unique_vs_792_839"] = sum(1 for s in range(840, 888) if normal[s] not in [normal[t] for t in range(792, 840)])
json.dump(res, open(os.path.join(OUT, "slot_verify.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
