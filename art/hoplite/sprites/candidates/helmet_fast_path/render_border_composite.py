"""Candidate-only Hoplite helmet render: full scene in a projected camera border.

The Cycles sample/lighting/material remains production-identical. For each
frame this copies a SAME-POSE baseline raw beauty, replaces the rectangular
helmet neighbourhood with the Cycles border result, and copies the existing
full raw team mask. The source model and approved files are never modified.

This deliberately fails if the candidate and baseline alpha differ anywhere
inside the border, or if a boundary pixel differs: both signal that a material-
only splice could change geometry or leave a visible seam. Subsequent atlas
building must still run the existing finisher, 0.90 team-paint correction, and
complete slot/alpha/mask audit. No deployment is performed here.
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "art/hoplite/sprites"), str(ROOT / "runtime/preview/tools")]
import render_sprites as rs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
parser = argparse.ArgumentParser(add_help=False)
parser.add_argument("--driver", choices=("alert", "dig", "rest", "b3", "b4_melee", "b4_arrow"),
                    required=True)
parser.add_argument("--baseline-raw", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--border-pad", type=int, default=70)
args, passthrough = parser.parse_known_args(argv)
assert 70 <= args.border_pad <= 120, "the validated 70px lower bound must be kept"
BASE = args.baseline_raw.resolve()
OUT = args.out.resolve()
assert BASE.is_dir() and OUT != BASE and BASE not in OUT.parents
OUT.mkdir(parents=True, exist_ok=True)
ROI_BY_KEY = {}
GROUP_BY_KEY = {}
orig_render = rs.render_to


def projected_roi(frame_obj, key, out_dir):
    dg = bpy.context.evaluated_depsgraph_get()
    helmet = bpy.data.objects["Byzantine_Fitted_Helmet"].evaluated_get(dg)
    mesh = helmet.to_mesh()
    coords = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coords)
    m = np.asarray(helmet.matrix_world)
    world = coords.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    helmet.to_mesh_clear()
    px = frame_obj.cam.to_px(world)
    pad = args.border_pad
    roi = (max(0, int(np.floor(px[:, 0].min())) - pad),
           max(0, int(np.floor(px[:, 1].min())) - pad),
           min(frame_obj.cam.W, int(np.ceil(px[:, 0].max())) + pad),
           min(frame_obj.cam.H, int(np.ceil(px[:, 1].max())) + pad))
    assert roi[0] < roi[2] and roi[1] < roi[3]
    ROI_BY_KEY[key] = roi
    GROUP_BY_KEY[key] = Path(out_dir).name


def instrument_geometry(cls):
    original = cls.frame

    def frame(self, key, out_dir):
        result = original(self, key, out_dir)
        projected_roi(self, key, out_dir)
        return result

    cls.frame = frame


def border_render(path):
    path = Path(path)
    key = path.stem.removesuffix("_raw_m")
    assert key in ROI_BY_KEY, key
    group = path.parent.name
    GROUP_BY_KEY[key] = group
    baseline = BASE / group / path.name
    assert baseline.is_file(), f"missing exact-pose baseline: {baseline}"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.stem.endswith("_raw_m"):
        # Material edit cannot affect team membership; copy the full native mask.
        shutil.copy2(baseline, path)
        return
    left, top, right, bottom = ROI_BY_KEY[key]
    scene = bpy.context.scene
    width, height = scene.render.resolution_x, scene.render.resolution_y
    assert (width, height) == (384, 384), "native-pixel proof is canvas-specific"
    scene.render.use_border = True
    scene.render.use_crop_to_border = False
    scene.render.border_min_x = left / width
    scene.render.border_max_x = right / width
    scene.render.border_min_y = 1 - bottom / height
    scene.render.border_max_y = 1 - top / height
    border_path = OUT / "border" / group / path.name
    border_path.parent.mkdir(parents=True, exist_ok=True)
    orig_render(border_path)
    print("## helmet_border", key, [left, top, right, bottom], flush=True)


rs.render_to = border_render
instrument_geometry(rs.Geometry)

if args.driver in ("b3", "b4_melee", "dig"):
    import render_hoplite_b3 as b3  # noqa: E402

    original_patch = b3.patch_renderer

    def patched_renderer(*values):
        original_patch(*values)
        instrument_geometry(rs.Geometry)

    b3.patch_renderer = patched_renderer

if args.driver == "alert":
    import render_hoplite_alert as driver  # noqa: E402
elif args.driver == "dig":
    import render_hoplite_dig as driver  # noqa: E402
elif args.driver == "rest":
    import render_hoplite_rest as driver  # noqa: E402
elif args.driver == "b3":
    driver = b3
elif args.driver == "b4_arrow":
    # This wrapper deliberately uses the direct renderer and B3 grip, but not
    # b3.patch_renderer; that is how the approved smaller chest arrow was made.
    driver = None
else:
    # The official b4_melee wrapper invokes b3.main at import time, so mirror
    # only its source mapping here and keep this script in charge of arguments.
    melee = {"melee_level": "melee", "melee_up": "melee_up", "melee_down": "melee_down"}
    b3_source = b3.b3_source

    def b4_source(block, spec):
        if block in melee:
            state = melee[block]
            label = {"melee": "Level", "melee_up": "Up", "melee_down": "Down"}[state]
            return f"b4_melee/{state}.json", f"Hoplite_B4_Melee_{label}_Phases"
        return b3_source(block, spec)

    b3.b3_source = b4_source
    driver = b3

# The B4 arrow's official script consumes --out as its raw-frame directory;
# other wrappers consume a stage root and append /raw themselves.
sys.argv = [sys.argv[0], "--", "--out", str(OUT / "raw" if args.driver == "b4_arrow" else OUT),
            *passthrough]
if args.driver == "b4_arrow":
    import runpy

    runpy.run_path(str(ROOT / "art/hoplite/actions/b4_arrow/render_sprite_sample.py"), run_name="__main__")
else:
    driver.main()
roi_file = OUT / "helmet_border_rois.json"
roi_file.write_text(json.dumps({"rois": ROI_BY_KEY, "groups": GROUP_BY_KEY}, indent=2) + "\n",
                    encoding="utf-8")
subprocess.run(["py", "-3", str(HERE / "compose_border.py"), "--out", str(OUT),
                "--baseline-raw", str(BASE), "--roi-json", str(roi_file),
                "--driver", args.driver, "--border-pad", str(args.border_pad)],
               check=True, cwd=ROOT)
