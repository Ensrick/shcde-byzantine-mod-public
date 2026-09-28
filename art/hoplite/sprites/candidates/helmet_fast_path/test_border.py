"""Experiment: full-scene Cycles render confined to a fixed helmet camera rectangle.

This is strictly candidate-local and does not alter any production renderer.
Use the normal alert renderer with one --keys entry to compare against existing
full-frame steel_42 samples. The full scene remains visible for occlusion.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "art/hoplite/sprites"), str(ROOT / "runtime/preview/tools")]
import render_sprites  # noqa: E402
import render_hoplite_alert  # noqa: E402

normal_render = render_sprites.render_to
normal_frame = render_sprites.Geometry.frame
ROI_BY_KEY = {}


def measure_frame(self, key, out_dir):
    result = normal_frame(self, key, out_dir)
    dg = bpy.context.evaluated_depsgraph_get()
    helmet = bpy.data.objects["Byzantine_Fitted_Helmet"].evaluated_get(dg)
    mesh = helmet.to_mesh()
    coords = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", coords)
    m = np.asarray(helmet.matrix_world)
    world = coords.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    helmet.to_mesh_clear()
    px = self.cam.to_px(world)
    # Cycles indirect bounces can change a few pixels beyond the helmet mesh
    # (e.g. one-level differences on a nearby upright spear), so keep a generous
    # physical margin and verify it against full-scene paired renders.
    pad = 70
    roi = (max(0, int(np.floor(px[:, 0].min())) - pad),
           max(0, int(np.floor(px[:, 1].min())) - pad),
           min(self.cam.W, int(np.ceil(px[:, 0].max())) + pad),
           min(self.cam.H, int(np.ceil(px[:, 1].max())) + pad))
    ROI_BY_KEY[key] = roi
    print("## helmet_border", key, roi, flush=True)
    return result


def border_render(path):
    scene = bpy.context.scene
    key = Path(path).stem.removesuffix("_raw_m")
    left, top, right, bottom = ROI_BY_KEY[key]
    width, height = scene.render.resolution_x, scene.render.resolution_y
    scene.render.use_border = True
    scene.render.use_crop_to_border = False
    scene.render.border_min_x = left / width
    scene.render.border_max_x = right / width
    scene.render.border_min_y = 1 - bottom / height
    scene.render.border_max_y = 1 - top / height
    normal_render(path)


render_sprites.render_to = border_render
render_sprites.Geometry.frame = measure_frame
result_dir = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
if "--main" in sys.argv:
    sys.argv.remove("--main")
    render_sprites.main()
else:
    render_hoplite_alert.main()
(result_dir / "helmet_roi.json").write_text(json.dumps(ROI_BY_KEY, indent=2) + "\n", encoding="utf-8")
