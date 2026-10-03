"""Write coverage.json next to an identity atlas's manifest: which carrier blocks its frames.tsv fills (system Python).

The ByzantineUnits plugin (runtime/units/) keeps the native frame for any slot missing from frames.tsv, so an
atlas may be partial; this records how far each one is. Block tables are the carrier docs' render plans
(art/hoplite/CARRIER_SWORDSMAN.md, CARRIER_KNIGHT.md, CARRIER_BEDOUIN_HEALER.md, CARRIER_ARCHER.md,
CARRIER_SKIRMISHER.md, CARRIER_FIRE_THROWER.md).

  py -3.13 runtime/preview/tools/identity_coverage.py runtime/preview/out/identity_units/Cataphract/body_knight
"""
import csv
import json
import sys
from pathlib import Path

# file: (highest slot, [(block, first slot, last slot, has x in-betweens)])
CARRIERS = {
    "body_swordsman": (1087, [
        ("walk", 0, 127, True), ("idle", 128, 223, False),
        ("melee variant 0, overhead (also attack a building)", 224, 319, False),
        ("melee variant 1, lunge", 320, 415, False), ("celebrate", 448, 511, False),
        ("death A (112, 114-116)", 512, 703, False), ("death C (113)", 704, 895, False),
        ("death B (111, arrow)", 896, 1087, False)]),
    "body_knight": (1823, [
        ("walk, family A", 0, 127, True), ("gallop, family A", 128, 255, True), ("idle, family A", 384, 479, False),
        ("celebrate, family A", 480, 575, False), ("melee, family A", 576, 719, False),
        ("walk, family B", 720, 847, True), ("gallop, family B", 848, 975, True), ("idle, family B", 1104, 1199, False),
        ("celebrate, family B", 1200, 1295, False), ("melee, family B", 1296, 1439, False),
        ("death A (111), both families", 1440, 1631, False), ("death B (112-116), both families", 1632, 1823, False)]),
    "body_bedouin_healer": (1599, [
        ("walk", 0, 127, True), ("heal (the blessing)", 384, 639, False), ("idle", 640, 895, False),
        ("death with arrow (111)", 896, 1087, False), ("death (114-116)", 1088, 1279, False),
        ("death, doubled over (113)", 1280, 1471, False), ("run", 1472, 1599, True)]),
    "body_arab_grenadier": (1255, [
        ("walk", 0, 127, True), ("melee (also a building)", 128, 383, False), ("throw", 384, 639, False),
        ("idle, front (alert 1-16, rest 16-40)", 640, 679, False), ("death, arrow (111)", 680, 871, False),
        ("death (113)", 872, 1063, False), ("death (112, 114-116)", 1064, 1255, False)]),
    "body_skirmisher": (2427, [
        ("walk, javelin in hand", 0, 127, True), ("walk, no javelin", 128, 255, True),
        ("run, javelin in hand", 256, 383, True), ("run, no javelin", 384, 511, True),
        ("melee (also a building)", 512, 767, False), ("dig and fill a moat", 768, 887, False),
        ("climb a ladder", 888, 983, False), ("idle, javelin in hand (and celebrate)", 984, 1239, False),
        ("idle, no javelin (and celebrate)", 1240, 1495, False), ("javelin throw", 1496, 1751, False),
        ("death, arrow (111)", 1752, 1943, False), ("death (114-116)", 1944, 2135, False),
        ("death, forward (113)", 2172, 2363, False), ("fall from a ladder", 2364, 2427, False)]),
    "body_archer": (1751, [
        ("walk", 0, 127, True), ("run", 128, 255, True), ("draw", 256, 319, False), ("aim, level", 320, 327, False),
        ("release, level", 384, 447, False), ("aim, up", 448, 479, False), ("release, up", 480, 543, False),
        ("aim, down", 544, 575, False), ("release, down", 576, 639, False),
        ("celebrate (a pass ends on 640-643)", 640, 687, False), ("idle, alert and rest (front)", 688, 703, False),
        ("sit, rest, stand (front)", 704, 718, False), ("melee (phases 7-9 never requested)", 792, 887, False),
        ("climb a ladder", 888, 983, False), ("fall from a ladder", 984, 1047, False),
        ("dig and fill a moat", 1048, 1175, False), ("death, arrow (111)", 1176, 1367, False),
        ("death, forward fall (113)", 1368, 1559, False), ("death, backward fall (114-116)", 1560, 1751, False)]),
}
# Slots above a carrier's own: the Vanguard's relaxed-idle clips (runtime/units/IDLE_CLIPS.md, ByzantineUnits 0.1.23
# and later). Each owns a 32-phase, 8-facing block, slot = first + 8 x (phase - 1) + facing; a clip is absent, or whole
# with exactly 16 or 32 phases and nothing after; any other fill fails the build, as the units' offline checks do.
CLIPS = {
    "body_skirmisher": [("relaxed idle clip: javelin spin", 2428), ("relaxed idle clip: glance at the sword", 2684),
                        ("relaxed idle clip: practice swing", 2940)],
}
CLIP_PHASES = (16, 32)


def coverage(folder):
    folder = Path(folder)
    man = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    top, blocks = CARRIERS[man["file"]]
    rows = list(csv.DictReader(open(folder / "frames.tsv", encoding="utf-8"), delimiter="\t"))
    prim = {int(r["slot"]) for r in rows if r["alt"] == "0"}
    alt = {int(r["slot"]) for r in rows if r["alt"] == "1"}
    out, known = [], set()
    for name, a, b, x in blocks:
        want = set(range(a, b + 1))
        known |= want
        have, have_x = len(prim & want), len(alt & want) if x else 0
        total = len(want) * (2 if x else 1)
        status = ("complete" if have + have_x == total else "missing" if have + have_x == 0 else "partial")
        out.append({"block": name, "slots": f"{a}-{b}" + (f" + {a}x-{b}x" if x else ""), "frames": have + have_x,
                    "of": total, "status": status})
    clips = []
    if man['unit'] == 'FireSiphoner' and man['file'] == 'body_arab_grenadier':
        from unit_fire_siphoner_game import BANKS
        for label, (first, count, _seconds, _cyclic) in BANKS.items():
            want = set(range(first, first+8*count))
            known |= want
            have = prim & want
            if have == want and not (alt & want):
                status = 'complete'
            elif not have and not (alt & want):
                status = 'absent'
            else:
                raise SystemExit(f'{folder}: incomplete Fire Siphoner private {label} bank')
            clips.append({'clip': 'Fire Siphoner '+label, 'slots': f'{first}-{first+8*count-1}',
                          'phases': count, 'status': status})
        top = max([top] + [first+8*count-1 for first,count,_s,_c in BANKS.values()])
    for name, first in CLIPS.get(man["file"], []):
        block = set(range(first, first + 8 * 32))
        known |= block
        have = prim & block
        phases = len(have) // 8
        if not have and not (alt & block):
            status = "absent"
        elif not (alt & block) and phases in CLIP_PHASES and have == set(range(first, first + 8 * phases)):
            status = "complete"
        else:
            raise SystemExit(f"{folder}: {name} is not a whole 16- or 32-phase clip ({len(have)} frames in "
                             f"{first}-{first + 255}, in-betweens {len(alt & block)})")
        clips.append({"clip": name, "slots": f"{first}-{first + (8 * phases if phases else 256) - 1}",
                      "phases": phases, "status": status})
    stray = sorted((prim | alt) - known)
    if stray or max(prim | alt) > max([top] + [first + 255 for _n, first in CLIPS.get(man["file"], [])]):
        raise SystemExit(f"{folder}: slots outside the carrier's blocks: {stray[:10]}")
    doc = {"schema": "byzantine_identity_coverage/1", "unit": man["unit"], "file": man["file"], "maxSlot": top,
           "frames": len(rows), "complete": all(b["status"] == "complete" for b in out),
           "covered": [b["block"] for b in out if b["status"] == "complete"],
           "partial": [b["block"] for b in out if b["status"] == "partial"],
           "missing": [b["block"] for b in out if b["status"] == "missing"], "blocks": out,
           **({"clips": clips} if clips else {}),
           "framesSha256": man["framesSha256"],
           "fallback": "a slot missing from frames.tsv keeps the native frame (ByzantineUnits per-slot fallback)"}
    path = folder / "coverage.json"
    if path.exists():                          # never overwritten: set aside as coverage.bak.v<n>.json
        n = 1
        while path.with_name(f"coverage.bak.v{n}.json").exists():
            n += 1
        path.rename(path.with_name(f"coverage.bak.v{n}.json"))
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"{man['unit']}/{man['file']}: {len(rows)} frames; complete: {', '.join(doc['covered']) or 'none'}; "
          f"partial: {', '.join(doc['partial']) or 'none'}; missing: {', '.join(doc['missing']) or 'none'}"
          + "".join(f"; {c['clip']}: {c['phases']} phases" if c["status"] == "complete" else f"; {c['clip']}: absent"
                    for c in clips))
    return doc


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        coverage(arg)
