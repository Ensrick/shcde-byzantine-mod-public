"""Render a unit's committed Blender actions as raw sprite frames for its stock carrier's slots, for the in-game
preview (headless Blender 4.4). The unit's .blend is opened and never saved.

Camera, scale, pivot, render settings and lights are the Hoplite sprite pipeline's
(art/hoplite/sprites/sprite_config.json through render_sprites.Camera, setup_render and setup_lights), so every
preview unit shares one look and one ground point. Facings turn Shared_Humanoid_Height by (3 - facing) x 45 deg,
as the Hoplite's and Sol's own reviews do. A unit module (unit_<name>.py next to this file) names its .blend,
its blocks (phase, facing, in-between, carrier slot) and how to pose one frame, following the unit author's
own review scripts.

Per block, under --out/raw/<block>/, the files art/hoplite/sprites/finish_sprites.py reads:
  <key>.png          beauty (Cycles, the Hoplite's settings)
  <key>.shadow.npz   the posed meshes sheared onto the ground (the unit's shadow exclusions left out)
  frames.json        camera, shadow and mask settings, and one record per frame
alpha_masks.py then writes each <key>_raw_m.png (alpha only: the preview has no team colour).
With --resume, a frame whose image exists from a run with the same fingerprint is not rendered again.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python runtime/preview/tools/render_unit_sprites.py -- --unit vanguard \
      --out runtime/preview/out/vanguard --blocks walk_javelin [--samples 8] [--keys ...] [--resume]
"""
import argparse
import hashlib
import importlib
import json
import math
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SPRITES = REPO / "art" / "hoplite" / "sprites"
ACTIONS = REPO / "art" / "hoplite" / "actions"
TURNTABLE = "Shared_Humanoid_Height"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--blocks", nargs="+", required=True)
    ap.add_argument("--keys", nargs="*", help="render only these frame keys")
    ap.add_argument("--samples", type=int, help="override for smoke tests; recorded in frames.json")
    ap.add_argument("--resume", action="store_true")
    return ap.parse_args(argv)


def render_collections():
    """Collections that render: not excluded from the view layer and not hidden for render, all the way up."""
    on = set()

    def walk(lc, parent_on):
        ok = parent_on and not lc.exclude and not lc.collection.hide_render
        if ok:
            on.add(lc.collection)
        for child in lc.children:
            walk(child, ok)

    walk(bpy.context.view_layer.layer_collection, True)
    return on


class Geometry:
    """Bounds and the ground shadow of the rendered meshes in the current pose (render_sprites.Geometry's
    method on the unit's own objects): vertices sheared onto the ground, triangles kept for the finisher."""

    def __init__(self, cfg, cam, exclude):
        self.cam, self.exclude = cam, exclude
        self.shear = cfg["shadow"]["shear"]
        self.ground_z = cfg["ground_z"]
        self.collections = render_collections()
        self.topology, self.topology_file = None, None

    def meshes(self):
        objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
                and any(c in self.collections for c in o.users_collection)]
        shadow = [o for o in objs if not any(o.name.startswith(e) for e in self.exclude)]
        return objs, shadow

    def frame(self, key, out_dir):
        objs, shadow_objs = self.meshes()
        dg = bpy.context.evaluated_depsgraph_get()
        cam = self.cam
        body, pts, tris, off = [], [], [], 0
        for o in objs:
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            co = np.empty(len(me.vertices) * 3, dtype=np.float64)
            me.vertices.foreach_get("co", co)
            m = np.array(ev.matrix_world)
            world = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
            body.append(world)
            if o in shadow_objs and len(world):
                me.calc_loop_triangles()
                t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
                me.loop_triangles.foreach_get("vertices", t)
                z = np.maximum(0.0, world[:, 2] - self.ground_z)
                g = np.stack([world[:, 0] + self.shear[0] * z, world[:, 1] + self.shear[1] * z,
                              np.full(len(world), self.ground_z)], axis=1)
                pts.append(cam.to_px(g))
                tris.append(t.reshape(-1, 3) + off)
                off += len(world)
            ev.to_mesh_clear()
        body_px = cam.to_px(np.vstack(body))
        pts, tris = np.vstack(pts), np.vstack(tris)
        if self.topology is None or len(self.topology) != len(tris) or not np.array_equal(self.topology, tris):
            self.topology = tris
            self.topology_file = out_dir / f"{key}.topology.npy"
            np.save(self.topology_file, tris)
        q = np.round(pts * 32.0).astype(np.int32)
        np.savez_compressed(out_dir / f"{key}.shadow.npz", pts32=q, topology=np.array(self.topology_file.name))
        both = np.vstack([body_px, pts])
        return {"bounds_px": [round(float(both[:, 0].min()), 2), round(float(both[:, 1].min()), 2),
                              round(float(both[:, 0].max()), 2), round(float(both[:, 1].max()), 2)],
                "body_bounds_px": [round(float(body_px[:, 0].min()), 2), round(float(body_px[:, 1].min()), 2),
                                   round(float(body_px[:, 0].max()), 2), round(float(body_px[:, 1].max()), 2)],
                "rendered_objects": len(objs), "shadow_objects": len(shadow_objs),
                "shadow_vertices": int(len(pts)), "shadow_triangles": int(len(tris))}


def main():
    args = parse()
    sys.path[:0] = [str(HERE), str(ACTIONS), str(SPRITES), str(REPO / "art" / "tools")]
    unit = importlib.import_module(f"unit_{args.unit}")
    bpy.ops.wm.open_mainfile(filepath=str(unit.BLEND))
    import render_sprites as rs  # noqa: E402  (camera, render settings and lights; the shared file is only read)

    cfg = json.loads((SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    samples = args.samples or cfg["render"]["samples"]
    preset = cfg["lighting"]["preset"]
    rs.setup_render(cfg, samples)
    scene = bpy.context.scene
    scene.render.use_motion_blur = False          # whatever the unit's file had
    scene.render.use_border = False
    bpy.context.view_layer.material_override = None
    cam = rs.Camera(cfg)
    light_info = rs.setup_lights(cfg, preset)
    ground = bpy.data.objects.get("Ground")
    if ground:
        ground.hide_render = True
    turntable = bpy.data.objects[TURNTABLE]
    posing = unit.Posing()
    geo = Geometry(cfg, cam, unit.SHADOW_EXCLUDE)
    blend_sha = sha256(unit.BLEND)
    source = {"source": str(unit.BLEND.relative_to(REPO)).replace("\\", "/"), "sha256": blend_sha,
              "unit_module": Path(unit.__file__).name, "unit_module_sha256": sha256(unit.__file__)}
    fingerprint = hashlib.sha256(json.dumps(
        {"render": cfg["render"], "camera": cfg["camera"], "canvas": cfg["canvas"], "px_per_m": cfg["px_per_m"],
         "ground_z": cfg["ground_z"], "shadow": cfg["shadow"], "lighting": cfg["lighting"]["presets"][preset],
         "samples": samples, "source": source, "renderer_sha256": sha256(__file__)},
        sort_keys=True).encode()).hexdigest()
    print("## setup", json.dumps({"unit": unit.UNIT, "file": unit.FILE, "camera": cam.info(), "samples": samples}))

    for block in args.blocks:
        out_dir = args.out / "raw" / block
        out_dir.mkdir(parents=True, exist_ok=True)
        geo.topology = None
        records = []
        for phase, facing, alt, slot in unit.frames(block):
            key = f"{block}_p{phase:02d}{'x' if alt else ''}_f{facing}"
            if args.keys and key not in args.keys:
                continue
            records.append({"key": key, "block": block, "phase": phase, "facing": facing, "alt": alt,
                            "slot": f"{unit.FILE}-{slot}{'x' if alt else ''}",
                            "source": dict(source, action=posing.describe(block, phase, alt))})
        man_path = out_dir / "frames.json"
        done = set()
        if args.resume and man_path.exists():
            prev = json.loads(man_path.read_text(encoding="utf-8"))
            if prev.get("fingerprint") == fingerprint:
                done = {f["key"] for f in prev["frames"]}

        def pose(rec):
            posing.pose(rec["block"], rec["phase"], rec["alt"])
            # a unit whose builder turns its own turntable (props parented beside the body) says so
            face = getattr(posing, "face", None)
            if face is not None:
                face(rec["block"], rec["facing"])
            else:
                turntable.rotation_euler.z = math.radians((3 - rec["facing"]) * 45)
            bpy.context.view_layer.update()

        t0 = time.time()
        clipped, margin = [], cfg["canvas"]["margin_px"]
        for rec in records:
            pose(rec)
            rec.update(geo.frame(rec["key"], out_dir))
            x0, y0, x1, y1 = rec["bounds_px"]
            if x0 < margin or y0 < margin or x1 > cam.W - margin or y1 > cam.H - margin:
                clipped.append((rec["key"], rec["bounds_px"]))
        print(f"## geometry {block} {len(records)} frames {time.time() - t0:.1f}s", flush=True)
        if clipped:
            for k, b in clipped[:20]:
                print("## CLIPS", k, b)
            raise SystemExit(f"{block}: {len(clipped)} frames reach the {cam.W}x{cam.H} canvas edge")

        t0 = time.time()
        for i, rec in enumerate(records):
            path = out_dir / f"{rec['key']}.png"
            rec["image"], rec["raw_mask"], rec["shadow"] = path.name, f"{rec['key']}_raw_m.png", f"{rec['key']}.shadow.npz"
            if rec["key"] in done and path.is_file():
                continue
            pose(rec)
            t1 = time.time()
            bpy.context.scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            assert path.is_file(), path
            print(f"## beauty {i + 1}/{len(records)} {rec['key']} {time.time() - t1:.2f}s", flush=True)
        print(f"## beauty pass {block} {len(records)} frames {time.time() - t0:.1f}s", flush=True)
        posing.restore()
        man = {"schema": "preview_unit_raw/1", "unit": unit.UNIT, "file": unit.FILE, "group": block,
               "camera": cam.info(), "render": dict(cfg["render"], samples=samples), "shadow": dict(
                   cfg["shadow"], exclude_objects=list(unit.SHADOW_EXCLUDE)), "mask": cfg["mask"],
               "lighting": light_info, "atlas_pixels_per_unit": cfg["atlas"]["pixels_per_unit"],
               "readability": {"shaft_scale": None, "note": "the unit's own props, not thickened"},
               "team_colour": "none: the preview has no team colour", "fingerprint": fingerprint,
               "blender": bpy.app.version_string, "frames": records, "written": time.strftime("%Y-%m-%d %H:%M:%S")}
        man_path.write_text(json.dumps(man, indent=1), encoding="utf-8")
        print("## manifest", man_path, len(records), flush=True)


main()
