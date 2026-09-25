"""Render labelled body-part charts of the approved spearman (input .blend is never saved).

  blender --background -t 2 --factory-startup <repo>/art/hoplite/shared_spearman/shared_spearman.blend
          --python run_charts.py [-- <extra manifest.json> ...]
Writes out/charts/*.png next to this script. Repo files are only read.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True          # never leave __pycache__ in the repository
import bpy  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "tools"))  # art/tools holds body_charts.py
import body_charts  # noqa: E402

REPO = Path(os.environ.get("SHCDE_REPO", Path(__file__).resolve().parents[4]))
ANATOMY = REPO / "art/hoplite/shared_spearman/anatomy_map.json"
SOL_FRAMES = REPO / "art/shared_humanoid/candidates/attachment_socket_pilot/attachment_frames.json"
extra = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = HERE / "out" / "charts"
t0 = time.time()
anatomy = json.loads(ANATOMY.read_text(encoding="utf-8"))
manifests = {"attachment_frames.json": json.loads(SOL_FRAMES.read_text(encoding="utf-8"))}
for path in extra:
    manifests[Path(path).name] = json.loads(Path(path).read_text(encoding="utf-8"))
assert len(anatomy["roles"]) == 65
results = body_charts.render_all(out, anatomy, manifests)
labelled = set()
for name, (anchors, size) in results.items():
    labelled |= {t.split("  (")[0].replace("SOCKET ", "").replace("LANDMARK ", "").replace("PROP ", "")
                 for t in anchors}
    print(f"## {name}: {size[0]}x{size[1]} px, {len(anchors)} labels")
missing = [r for r in anatomy["roles"] if r not in labelled]
missing += [j for j in anatomy["joints"] if j not in labelled]
for m in manifests.values():
    for key in ("body_sockets", "body_landmarks", "prop_sockets"):
        missing += [s for s in m.get(key, {}) if s not in labelled]
print(f"## every role/joint/socket labelled at least once: {not missing} {missing}")
(out / "charts_index.json").write_text(json.dumps(
    {name: {"size_px": size, "labels_px": anchors} for name, (anchors, size) in results.items()}, indent=1))
print(f"## charts done in {time.time() - t0:.1f} s -> {out}")
