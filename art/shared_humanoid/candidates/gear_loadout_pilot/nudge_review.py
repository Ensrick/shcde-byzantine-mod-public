"""Before/after review sheet for any attachment nudge (input .blend is never saved).

  blender --background -t 2 --factory-startup <approved spearman.blend> --python nudge_review.py --
          <nudges_before.json|zero> <nudges_after.json> <item> [out.png]
Rows: BEFORE / AFTER. Columns: front close-up, his-right-side close-up, top close-up,
three-quarter full body. The yellow diamond marks the socket point.
"""
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SHCDE_REPO", Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "tools"))
import attachment_nudge as an  # noqa: E402
import attachment_sockets as sockets  # noqa: E402
import body_charts as bc  # noqa: E402
import gear_kit as gk  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
before_path, after_path, item = args[0], args[1], args[2]
out_png = Path(args[3]) if len(args) > 3 else HERE / "out" / "nudge" / f"review_{item}.png"
out_png.parent.mkdir(parents=True, exist_ok=True)
anatomy = json.loads((REPO / "art/hoplite/shared_spearman/anatomy_map.json").read_text(encoding="utf-8"))
frames = sockets.load_manifest(REPO / "art/shared_humanoid/candidates/attachment_socket_pilot/attachment_frames.json")
after = an.load_nudges(after_path)
if before_path == "zero":
    before = json.loads(json.dumps(after))
    e = before["nudges"][item]
    e.update({k: 0.0 for k in an.FIELDS})
else:
    before = an.load_nudges(before_path)
rig = bpy.data.objects[anatomy["rig"]]
scene = bpy.context.scene
prop_name = frames["prop_sockets"][after["nudges"][item]["prop_socket"]]["object"]
prop = bpy.data.objects[prop_name]
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 24
tmp = out_png.parent / "_review_tmp"
tmp.mkdir(exist_ok=True)
VIEWS = [("front close-up", (0.0, 1.0, 0.0), 0.75, None), ("his right side close-up", (1.0, 0.0, 0.0), 0.75, None),
         ("top close-up", (0.0, 0.25, -1.0), 0.75, None), ("three-quarter full body", (2.7, 5.0, -0.85), 3.4, (0, 0, 1.3))]
rows = []
for label, nudges in (("BEFORE", before), ("AFTER", after)):
    an.attach_with_nudge(sockets, rig, prop, frames, anatomy, nudges, item)
    body_name = nudges["nudges"][item]["body_socket"]
    grip = sockets.prop_socket_world(prop, frames["prop_sockets"][nudges["nudges"][item]["prop_socket"]])
    row = []
    for k, (vname, direction, ortho, target) in enumerate(VIEWS):
        cam = gk.ensure_camera("ReviewCam")
        center = Vector(target) if target else grip.translation
        d = Vector(direction).normalized()
        cam.location = center - d * 20.0
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.data.ortho_scale = ortho
        cam.data.clip_end = 100.0
        raw = gk.render_png(cam, tmp / f"{label}_{k}.png", (420, 420))
        px, py = bc.project_px(cam, grip.translation, 420, 420)
        entry = nudges["nudges"][item]
        text = [f"{label}: {vname}", "move: " + an.describe(entry, an.MOVES), "turn: " + an.describe(entry, an.TURNS),
                f"{item} on {body_name}"]
        row.append((bc.annotate(raw, tmp / f"{label}_{k}_cap.png", text, [(px, py, (1.0, 0.86, 0.1))]), 1))
    rows.append(row)
gk.contact_sheet(rows, out_png)
for p in tmp.glob("*.png"):
    p.unlink()
tmp.rmdir()
print("## review sheet", out_png)
