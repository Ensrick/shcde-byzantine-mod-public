"""U-SEN-01 offline re-hash (read-only).

Reads every Sentinel approval record from the committed tree (git show HEAD:...),
hashes the file each record names, and binds the motion-JSON approvals (no native
scene) to their approval commits through the git LFS pointer oid.

Usage: py -3 -I usen01_rehash.py <repo>   -> writes usen01_rehash.tsv next to this script
"""
import hashlib
import json
import os
import subprocess
import sys

REPO = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\danjo\source\repos\shcde-byzantine-mod"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "usen01_rehash.tsv")


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def head_json(path):
    return json.loads(git("show", f"HEAD:{path}").decode("utf-8"))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve(p):
    p = p.replace("\\", "/")
    if p[1:3] == ":/":
        return p
    if p.startswith("art/"):
        return os.path.join(REPO, p)
    return os.path.join(REPO, "art/sentinel", p)


def get(d, dotted):
    for part in dotted.split("."):
        d = d[part]
    return d


REV = "art/sentinel/review/"
# (row, record, sha field, file field or explicit path)
SPECS = [
    ("walk R48", REV + "walk_free_swing_r48/approval.json", "candidate_sha256", "candidate"),
    ("walk R48 preview", REV + "walk_free_swing_r48/approval.json", "preview.sha256", "preview.path"),
    ("sprint R45", REV + "sprint_smooth_swing_r45/approval.json", "candidate_sha256", "candidate"),
    ("sprint R45 preview", REV + "sprint_smooth_swing_r45/approval.json", "preview.sha256", "preview.path"),
    ("shoot up R31", REV + "direct_up_r31/approval.json", "candidate_sha256", "candidate"),
    ("shoot up R31 bow recipe", REV + "direct_up_r31/approval.json", "equipment_recipe_sha256", "=art/sentinel/review/recurve_unwind_r29/bow.py"),
    ("shoot down R31", REV + "direct_down_r31/approval.json", "candidate_sha256", "candidate"),
    ("bow R29", REV + "recurve_unwind_r29/approval.json", "candidate_sha256", "candidate"),
    ("bow R29 recipe", REV + "recurve_unwind_r29/approval.json", "equipment_recipe_sha256", "=art/sentinel/review/recurve_unwind_r29/bow.py"),
    ("axe chop R51", REV + "axe_chop_r51/approval.json", "candidate_sha256", "candidate"),
    ("axe chop R51 preview", REV + "axe_chop_r51/approval.json", "preview.sha256", "preview.path"),
    ("axe sweep R53", REV + "axe_sweep_r53/approval.json", "candidate_sha256", "candidate"),
    ("axe sweep R53 preview", REV + "axe_sweep_r53/approval.json", "preview.sha256", "preview.path"),
    ("overhead R69", REV + "axe_varangian_r69/approval.json", "candidate_sha256", "candidate"),
    ("overhead R69 preview", REV + "axe_varangian_r69/approval.json", "preview_sha256", "preview"),
    ("horizontal R71 (path from README.md:12-14)", REV + "axe_acceleration_r71/approval.json", "candidate_sha256",
     "=D:/CodexArtReviews/sentinel_axe_acceleration_r71/Sentinel_Accelerating_Horizontal_R71.blend"),
    ("horizontal R71 preview", REV + "axe_acceleration_r71/approval.json", "preview.sha256", "preview.file"),
    ("dig/fill R81 v3", REV + "dig_belt_axe_r81/approval.json", "source.sha256", "source.path"),
    ("team depth R65", REV + "team_depth_r65/approval.json", "native_candidate_sha256", "native_candidate"),
    ("celebrate R54 preview", REV + "celebrate_r54/approval.json", "preview.sha256", "preview.path"),
    ("chained shots R76 media0", REV + "chained_shots_r76/approval.json", "media", 0),
    ("chained shots R76 media1", REV + "chained_shots_r76/approval.json", "media", 1),
]
CURRENT = "art/sentinel/CURRENT_REVIEW.json"
CUR_KEYS = [("level shot R27", "approved_level_shooting"), ("alert idle R38", "approved_alert_idle"),
            ("relaxed idle R39", "approved_relaxed_idle")]

# Motion approvals without a native scene: (row, approval commit, path)
LFS = [
    ("celebrate R54", "83ff7198", "art/sentinel/review/celebrate_r54/fitted.json"),
    ("ladder up R56", "ced0249c", "art/sentinel/review/ladder_hoplite_r56/fitted.json"),
    ("arrow death R57", "e5095ba0", "art/sentinel/review/deaths_r57/fitted_arrow.json"),
    ("melee death R57 'Good, C'", "116184b7", "art/sentinel/review/deaths_r57/fitted_melee.json"),
    ("melee death R57 pre-C (must differ)", "e5095ba0", "art/sentinel/review/deaths_r57/fitted_melee.json"),
]
FROZEN = ["art/sentinel/game_ready_r66/export_inputs.json", "art/sentinel/game_ready_r72/review_inputs.json"]

rows = [("row", "record", "expected8", "actual8", "result", "file")]
for row, rec, field, src in SPECS:
    d = head_json(rec)
    if field == "media":
        m = d["media"][src]
        exp, path = m["sha256"], m["path"]
    else:
        exp = get(d, field)
        path = src[1:] if isinstance(src, str) and src.startswith("=") else get(d, src)
    full = resolve(path)
    act = sha(full) if os.path.exists(full) else "MISSING"
    rows.append((row, rec, exp[:8], act[:8], "MATCH" if act == exp else "MISMATCH", path))

cur = head_json(CURRENT)
for row, key in CUR_KEYS:
    e = cur[key]
    full = resolve(e["candidate"])
    act = sha(full) if os.path.exists(full) else "MISSING"
    rows.append((row + " (CURRENT_REVIEW only)", CURRENT + "#" + key, e["candidate_sha256"][:8], act[:8],
                 "MATCH" if act == e["candidate_sha256"] else "MISMATCH", e["candidate"]))

frozen = [head_json(p)["inputs"] for p in FROZEN]
for row, commit, path in LFS:
    ptr = git("show", f"{commit}:{path}").decode("utf-8", "replace")
    oid = next((l.split("sha256:")[1].strip() for l in ptr.splitlines() if l.startswith("oid sha256:")), "NOT_LFS")
    work = sha(os.path.join(REPO, path))
    fz = ["%s=%s" % (os.path.basename(os.path.dirname(p)), "same" if f.get(path, {}).get("sha256") == oid else "differs")
          for p, f in zip(FROZEN, frozen)]
    rows.append((row, f"{commit}:{path} (LFS oid)", oid[:8], work[:8], "MATCH" if oid == work else "DIFFERS",
                 "frozen " + " ".join(fz)))

# Frozen export-input manifests: re-hash every non-image input they list.
IMG = (".png", ".jpg", ".gif", ".exr")
for man in FROZEN + ["art/sentinel/game_ready_r70/review_inputs.json"]:
    inputs = head_json(man)["inputs"]
    counts = {"MATCH": 0, "MISMATCH": 0, "MISSING": 0, "image_skipped": 0}
    bad = []
    for p, v in inputs.items():
        if p.lower().endswith(IMG):
            counts["image_skipped"] += 1
            continue
        q = p.replace("\\", "/")
        full = q if q[1:3] == ":/" else os.path.join(REPO, q)
        if not os.path.exists(full):
            counts["MISSING"] += 1
            bad.append(p)
            continue
        if sha(full) == v["sha256"]:
            counts["MATCH"] += 1
        else:
            counts["MISMATCH"] += 1
            bad.append(p)
    rows.append(("frozen inputs", man, "", "", " ".join("%s=%d" % kv for kv in counts.items()),
                 "differing: " + (", ".join(bad) if bad else "none")))

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    for r in rows:
        f.write("\t".join(str(c) for c in r) + "\n")
for r in rows:
    print("\t".join(str(c) for c in r))
