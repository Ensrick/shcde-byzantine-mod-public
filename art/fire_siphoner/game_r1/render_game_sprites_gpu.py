"""Render a unit module's frames for an identity atlas (headless Blender 4.4): render_unit_sprites.py with the team
colour. The unit's .blend is opened and never saved.

Everything render_unit_sprites.py does (the Hoplite sprite pipeline's camera, scale, pivot, render settings and
lights; the unit module's blocks, posing and facings; the ground shadow; --resume), and, where the rendered scene
has team-colour parts, a second pass per frame for the team mask:
  - a material is team colour when it carries the custom property team_colour (true), as the units' builders tag
    them (cavalry's Cataphract plume and pennon, hoplite-actions' Vanguard shield face);
  - the beauty pass renders them as the scene has them (the builders' neutral albedo, about 0.67);
  - the mask pass shows every material as flat emission under the Raw view, red (1, 0, 0) for team colour and black
    for everything else (an object without a material gets a black one), at the beauty's samples, so each frame's
    <key>_raw_m.png has R = team coverage and alpha = the beauty's; finish_sprites.py takes the team region from R.
Without team-colour parts no mask pass is rendered, and alpha_masks.py writes the alpha-only masks as before. The
atlas is then packed with build_preview_assets.py --preserve-team-colour --team-mask-strength 0.76.

Per block, under --out/raw/<block>/: <key>.png, <key>_raw_m.png (team units), <key>.shadow.npz, frames.json. The
frames.json also lists the prepared third-party gear files the frames show ("gear": each file under
art/*/gear/_source/prepared/, art/*/*/gear/_source/prepared/ or art/shared_gear/*/_source/prepared/ with its SHA-256
and its sidecar's key and source), for the release gate.

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python runtime/preview/tools/render_identity_sprites.py -- --unit cataphract \
      --out runtime/preview/out/cataphract --blocks walk_A [--samples 8] [--keys ...] [--resume] [--gear-only]

--gear-only renders nothing: it poses every frame of each block and makes its gear record again, over frames already
rendered from the same .blend and unit module (when the record's own rules change), noting it in frames.json.
"""
import argparse
import hashlib
import importlib
import json
import math
import os
import sys
import time
import shutil
from pathlib import Path

sys.dont_write_bytecode = True

import bpy  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
HERE = REPO / 'runtime' / 'preview' / 'tools'
SPRITES = REPO / "art" / "hoplite" / "sprites"
ACTIONS = REPO / "art" / "hoplite" / "actions"
TURNTABLE = "Shared_Humanoid_Height"
TEAM = (1.0, 0.0, 0.0, 1.0)
# the units' own switches (VANGUARD_LOOK, SENTINEL_LOOK, UNIT_ICON_BEARER_REV, ...), recorded in frames.json
UNIT_ENV = ("VANGUARD_", "SENTINEL_", "UNIT_", "CAT_", "ICON_BEARER_", "FIRE_SIPHONER_", "VARANGIAN_")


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
    ap.add_argument("--gear-only", action="store_true",
                    help="make each block's gear record again over the frames already rendered from these inputs (the "
                         "images are not touched)")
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


def rendered_meshes(collections):
    return [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
            and any(c in collections for c in o.users_collection)]


class Geometry:
    """Bounds and the ground shadow of the rendered meshes in the current pose (render_sprites.Geometry's
    method on the unit's own objects): vertices sheared onto the ground, triangles kept for the finisher."""

    def __init__(self, cfg, cam, exclude):
        self.cam, self.exclude = cam, exclude
        self.shear = cfg["shadow"]["shear"]
        self.ground_z = cfg["ground_z"]
        self.collections = render_collections()
        self.topology, self.topology_file = None, None
        prop = bpy.data.objects['Sol_Hand_Siphon']
        group = prop.vertex_groups['FS_R1_Slender_Horn_Nozzle'].index
        mouth = [v.co.copy() for v in prop.data.vertices if any(g.group == group for g in v.groups)]
        assert mouth, 'Missing physical nozzle region'
        end = max(v.z for v in mouth)
        rim = [v for v in mouth if abs(v.z-end) < 1e-5]
        from mathutils import Vector
        self.muzzle_local = sum(rim, Vector()) / len(rim)

    def meshes(self):
        objs = rendered_meshes(self.collections)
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
        prop = bpy.data.objects['Sol_Hand_Siphon']
        tip = prop.matrix_world @ self.muzzle_local
        axis = prop.matrix_world.to_3x3().col[2].normalized()
        pixel = cam.to_px(np.array([list(tip)]))[0]
        return {"siphon_muzzle": {'local_m': list(self.muzzle_local), 'world_m': list(tip),
                                  'axis_world': list(axis), 'canvas_px_top_left': list(pixel),
                                  'held_visible': not prop.hide_render},
                "bounds_px": [round(float(both[:, 0].min()), 2), round(float(both[:, 1].min()), 2),
                              round(float(both[:, 0].max()), 2), round(float(both[:, 1].max()), 2)],
                "body_bounds_px": [round(float(body_px[:, 0].min()), 2), round(float(body_px[:, 1].min()), 2),
                                   round(float(body_px[:, 0].max()), 2), round(float(body_px[:, 1].max()), 2)],
                "rendered_objects": len(objs), "shadow_objects": len(shadow_objs),
                "shadow_vertices": int(len(pts)), "shadow_triangles": int(len(tris))}


def team_materials(objs):
    """The team-colour materials (custom property team_colour true) on the rendered meshes."""
    return sorted({m.name for o in objs for m in o.data.materials if m is not None and m.get("team_colour")})


def base_name(name):
    """A datablock's name without Blender's .001-style suffix."""
    head, _, tail = name.rpartition(".")
    return head if head and tail.isdigit() else name


class Gear:
    """The prepared third-party gear files (art/*/gear/_source/prepared/, the gear agents' output, and the gear units
    share, art/shared_gear/*/_source/prepared/) the rendered frames show: a prepared .blend whose meshes a rendered
    object uses, an image file under a prepared folder that a rendered material reads. Each with its path, SHA-256
    and its sidecar .json's key and source, for the release gate. A mesh copied from a prepared model under another
    name (the Cataphract's helmet, fitted to the head as Cataphract_Helmet_Mesh) is known by the model's key in its
    gear_model property, where one prepared .blend's sidecar has that key."""

    def __init__(self):
        self.meshes, self.keys = {}, {}           # mesh name -> prepared .blend; sidecar key -> prepared .blends
        blends = sorted((REPO / "art").glob("*/gear/_source/prepared/*.blend"))
        blends += sorted((REPO / "art").glob("*/*/gear/_source/prepared/*.blend"))    # a unit's B3 gear: the helmet
        blends += sorted((REPO / "art" / "shared_gear").glob("*/_source/prepared/*.blend"))
        for blend in blends:
            with bpy.data.libraries.load(str(blend), link=False) as (src, _dst):
                for name in src.meshes:           # only the names are read; nothing is appended
                    self.meshes.setdefault(name, blend)
            key = self.sidecar(blend).get("key")
            if key:
                self.keys.setdefault(key, []).append(blend)
        self.used, self.unsure = {}, set()

    def note(self, objs):
        for o in objs:
            name = base_name(o.data.name)
            blend = self.meshes.get(name)
            if blend is None and o.data.get("gear_model"):
                found = self.keys.get(o.data.get("gear_model"), [])
                if len(found) == 1:
                    blend = found[0]
                elif (name, o.data.get("gear_model")) not in self.unsure:
                    self.unsure.add((name, o.data.get("gear_model")))
                    print(f"## GEAR UNSURE {name}: gear_model {o.data.get('gear_model')} is the key of "
                          f"{len(found)} prepared files", flush=True)
            if blend is not None:
                self.used.setdefault(blend, set()).add(name)
            for m in o.data.materials:
                if m is None or not m.use_nodes:
                    continue
                for n in m.node_tree.nodes:
                    img = getattr(n, "image", None)
                    if img is not None and img.filepath:
                        path = Path(bpy.path.abspath(img.filepath)).resolve()
                        if path.is_file() and path.parent.name == "prepared" and (
                                "gear" in path.parts or "shared_gear" in path.parts):
                            self.used.setdefault(path, set()).add(img.name)

    @staticmethod
    def sidecar(path):
        """The prepared file's sidecar .json: a .blend's own; an image's, the sidecar in its folder that names it, or
        else the one whose name begins the image's (ornate_mace.json for ornate_mace_basecolor_1024.png), or else the
        one whose key begins it (helmet.json, key sheffrator_helmet, for sheffrator_helmet_basecolor_1024.png)."""
        if path.suffix == ".blend":
            side = path.with_suffix(".json")
            return json.loads(side.read_text(encoding="utf-8")) if side.is_file() else {}
        sides = sorted(path.parent.glob("*.json"))
        for side in sides:
            if path.stem in side.read_text(encoding="utf-8"):
                return json.loads(side.read_text(encoding="utf-8"))
        for side in sorted(sides, key=lambda s: -len(s.stem)):
            if path.stem.startswith(side.stem + "_"):
                return json.loads(side.read_text(encoding="utf-8"))
        metas = [json.loads(side.read_text(encoding="utf-8")) for side in sides]
        for meta in sorted(metas, key=lambda m: -len(str(m.get("key") or ""))):
            if meta.get("key") and path.stem.startswith(f"{meta['key']}_"):
                return meta
        return {}

    def report(self):
        out = []
        for path, names in sorted(self.used.items()):
            meta = self.sidecar(path)
            out.append({"path": str(path.relative_to(REPO)).replace("\\", "/"), "sha256": sha256(path),
                        "key": meta.get("key", path.stem), "source": meta.get("source"), "uses": sorted(names)})
        return out


def emission(name, rgba):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba
    em.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


class TeamMask:
    """The mask pass's materials: every material slot of the rendered meshes shows flat red (team colour) or black
    emission, an object without a material gets black; restore() puts every slot back. Applied before each mask
    frame (after the pose, which may rebuild or re-dress a prop) and restored after the block."""

    def __init__(self):
        self.red, self.black = emission("Identity_Mask_Team", TEAM), emission("Identity_Mask_Other", (0, 0, 0, 1))
        self.slots, self.added = {}, []

    def apply(self, objs):
        for o in objs:
            if not len(o.material_slots):
                o.data.materials.append(self.black)
                self.added.append(o.data)
                continue
            for i, slot in enumerate(o.material_slots):
                mat = slot.material
                if mat in (self.red, self.black):
                    continue
                self.slots[(o.name, i)] = (o, i, mat)
                slot.material = self.red if (mat is not None and mat.get("team_colour")) else self.black

    def restore(self):
        for o, i, mat in self.slots.values():
            if i < len(o.material_slots) and o.material_slots[i].material in (self.red, self.black):
                o.material_slots[i].material = mat
        for data in self.added:
            if len(data.materials) and data.materials[len(data.materials) - 1] == self.black:
                data.materials.pop(index=len(data.materials) - 1)
        self.slots, self.added = {}, []


def set_view(scene, transform, look="None"):
    vs = scene.view_settings
    vs.view_transform, vs.look = transform, look
    vs.exposure, vs.gamma = 0.0, 1.0
    vs.use_curve_mapping = False


def main():
    args = parse()
    sys.path[:0] = [str(HERE), str(ACTIONS), str(SPRITES), str(REPO / "art" / "tools")]
    unit = importlib.import_module(f"unit_{args.unit}")
    bpy.ops.wm.open_mainfile(filepath=str(unit.BLEND))
    import render_sprites as rs  # noqa: E402  (camera, render settings and lights; the shared file is only read)

    cfg = json.loads((SPRITES / "sprite_config.json").read_text(encoding="utf-8"))
    # Backend-only export variant. All 64 samples, camera, lights, color, poses,
    # shadow data and team passes are unchanged and recorded in the fingerprint.
    preferences = bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type = 'OPTIX'
    preferences.get_devices()
    enabled = []
    for device in preferences.devices:
        device.use = device.type == 'OPTIX'
        if device.use: enabled.append(device.name)
    assert enabled, 'No OptiX device available; do not silently change quality'
    cfg['render'] = dict(cfg['render'], device='GPU', compute_backend='OPTIX', enabled_devices=enabled)
    samples = args.samples or cfg["render"]["samples"]
    preset = cfg["lighting"]["preset"]
    rs.setup_render(cfg, samples)
    scene = bpy.context.scene
    scene.cycles.device = 'GPU'  # shared setup_render intentionally forces CPU
    assert scene.cycles.device == cfg['render']['device']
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
    mask = TeamMask()
    gear_index = Gear()
    blend_sha = sha256(unit.BLEND)
    source = {"source": str(unit.BLEND.relative_to(REPO)).replace("\\", "/"), "sha256": blend_sha,
              "unit_module": Path(unit.__file__).name, "unit_module_sha256": sha256(unit.__file__)}
    fingerprint = hashlib.sha256(json.dumps(
        {"render": cfg["render"], "camera": cfg["camera"], "canvas": cfg["canvas"], "px_per_m": cfg["px_per_m"],
         "ground_z": cfg["ground_z"], "shadow": cfg["shadow"], "lighting": cfg["lighting"]["presets"][preset],
         "samples": samples, "source": source, "renderer_sha256": sha256(__file__)},
        sort_keys=True).encode()).hexdigest()
    print("## setup", json.dumps({"unit": unit.UNIT, "file": unit.FILE, "camera": cam.info(), "samples": samples}))
    beauty_cache, mask_cache = {}, {}

    def sample_key(rec):
        return posing.sample_key(rec['block'], rec['phase'], rec['alt'], rec['facing'])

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
        gear = gear_index
        gear.used = {}                                # this block's prepared gear files
        done, done_mask = set(), set()
        if args.resume and man_path.exists():
            prev = json.loads(man_path.read_text(encoding="utf-8"))
            if prev.get("fingerprint") == fingerprint:
                done = {f["key"] for f in prev["frames"]}
                if prev.get("team_colour", {}).get("mask") == "rendered":
                    done_mask = done

        def pose(rec):
            posing.pose(rec["block"], rec["phase"], rec["alt"])
            # a unit whose builder turns its own turntable (props parented beside the body) says so
            face = getattr(posing, "face", None)
            if face is not None:
                face(rec["block"], rec["facing"])
            else:
                turntable.rotation_euler.z = math.radians((3 - rec["facing"]) * 45)
            bpy.context.view_layer.update()

        if args.gear_only:                            # the record only, over frames rendered from these same inputs
            if not man_path.exists():
                raise SystemExit(f"{block}: not rendered yet ({man_path})")
            prev = json.loads(man_path.read_text(encoding="utf-8"))
            was = prev["frames"][0]["source"]
            if (was["sha256"], was["unit_module_sha256"]) != (source["sha256"], source["unit_module_sha256"]) \
                    or len(prev["frames"]) != len(records):
                raise SystemExit(f"{block}: its frames were rendered from other inputs than these: render it again")
            for rec in records:
                pose(rec)
                gear.note(geo.meshes()[0])
            posing.restore()
            prev["gear"] = gear.report()
            prev["gear_recorded"] = {"renderer_sha256": sha256(__file__), "written": time.strftime("%Y-%m-%d %H:%M:%S"),
                                     "note": "the gear record made again over the frames as rendered (--gear-only); "
                                             "their images are untouched"}
            man_path.write_text(json.dumps(prev, indent=1), encoding="utf-8")
            print("## gear recorded", block, [g["path"] for g in prev["gear"]], flush=True)
            continue

        t0 = time.time()
        clipped, margin, team = [], cfg["canvas"]["margin_px"], set()
        for rec in records:
            pose(rec)
            rec.update(geo.frame(rec["key"], out_dir))
            team.update(team_materials(geo.meshes()[0]))
            gear.note(geo.meshes()[0])
            x0, y0, x1, y1 = rec["bounds_px"]
            if x0 < margin or y0 < margin or x1 > cam.W - margin or y1 > cam.H - margin:
                clipped.append((rec["key"], rec["bounds_px"]))
        print(f"## geometry {block} {len(records)} frames {time.time() - t0:.1f}s; team colour {sorted(team) or 'none'}",
              flush=True)
        if clipped:
            for k, b in clipped[:20]:
                print("## CLIPS", k, b)
            raise SystemExit(f"{block}: {len(clipped)} frames reach the {cam.W}x{cam.H} canvas edge")

        t0 = time.time()
        for i, rec in enumerate(records):
            path = out_dir / f"{rec['key']}.png"
            rec["image"], rec["raw_mask"], rec["shadow"] = path.name, f"{rec['key']}_raw_m.png", f"{rec['key']}.shadow.npz"
            if rec["key"] in done and path.is_file():
                beauty_cache[sample_key(rec)] = path
                continue
            cached = beauty_cache.get(sample_key(rec))
            if cached is not None:
                shutil.copyfile(cached, path)
                print('## exact beauty reuse', rec['key'], flush=True)
                continue
            pose(rec)
            t1 = time.time()
            bpy.context.scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            assert path.is_file(), path
            beauty_cache[sample_key(rec)] = path
            print(f"## beauty {i + 1}/{len(records)} {rec['key']} {time.time() - t1:.2f}s", flush=True)
        print(f"## beauty pass {block} {len(records)} frames {time.time() - t0:.1f}s", flush=True)

        if team:                                      # the mask pass: team colour red, everything else black
            t0 = time.time()
            set_view(scene, cfg["render"]["mask_view_transform"])
            dither = scene.render.dither_intensity
            scene.render.dither_intensity = 0.0       # exact 0 and 255, no dither noise in the mask
            try:
                for i, rec in enumerate(records):
                    path = out_dir / rec["raw_mask"]
                    if rec["key"] in done_mask and path.is_file():
                        mask_cache[sample_key(rec)] = path
                        continue
                    cached = mask_cache.get(sample_key(rec))
                    if cached is not None:
                        shutil.copyfile(cached, path)
                        print('## exact mask reuse', rec['key'], flush=True)
                        continue
                    pose(rec)
                    mask.apply(geo.meshes()[0])
                    bpy.context.view_layer.update()
                    t1 = time.time()
                    bpy.context.scene.render.filepath = str(path)
                    bpy.ops.render.render(write_still=True)
                    assert path.is_file(), path
                    mask_cache[sample_key(rec)] = path
                    print(f"## mask {i + 1}/{len(records)} {rec['key']} {time.time() - t1:.2f}s", flush=True)
            finally:
                mask.restore()
                scene.render.dither_intensity = dither
                set_view(scene, cfg["render"]["view_transform"], cfg["render"]["look"])
            print(f"## mask pass {block} {len(records)} frames {time.time() - t0:.1f}s", flush=True)
        posing.restore()
        man = {"schema": "preview_unit_raw/1", "unit": unit.UNIT, "file": unit.FILE, "group": block,
               "camera": cam.info(), "render": dict(cfg["render"], samples=samples), "shadow": dict(
                   cfg["shadow"], exclude_objects=list(unit.SHADOW_EXCLUDE)), "mask": cfg["mask"],
               "lighting": light_info, "atlas_pixels_per_unit": cfg["atlas"]["pixels_per_unit"],
               "readability": {"shaft_scale": None, "note": "the unit's own props, not thickened"},
               "team_colour": ({"mask": "rendered", "materials": sorted(team),
                                "pass": "Raw view, no dither, flat emission: team_colour materials (1, 0, 0), all else "
                                        "black", "samples": samples} if team else
                               {"mask": "none", "note": "no team-colour material rendered: alpha_masks.py writes the mask"}),
               "gear": gear.report(),
               "environment": {k: v for k, v in sorted(os.environ.items()) if k.startswith(UNIT_ENV)},
               "fingerprint": fingerprint, "blender": bpy.app.version_string, "frames": records,
               "written": time.strftime("%Y-%m-%d %H:%M:%S")}
        man_path.write_text(json.dumps(man, indent=1), encoding="utf-8")
        print("## manifest", man_path, len(records), flush=True)


main()
