"""Render Hoplite states from hoplite-actions' B3 files with the shared sprite renderer (headless Blender 4.4).

The B3 files (art/hoplite/actions/b3/*.json) are built with the B3 grip (b3_common: the pinky curled
round the shaft), so the renderer must pose the right hand with that grip. This wrapper imports b2_common
and then b3_common, which switches b2_common's grip digits to B3, and hands over to
art/hoplite/sprites/render_sprites.py with a copy of its sprite_config.json whose requested blocks point
at the B3 files: b2/<state>.json -> b3/<state>.json and Hoplite_B2_* -> Hoplite_B3_*, unless
hoplite_b3_sources.json names another file (the idle slots take b3/alert.json). Only B3 blocks may share
one process: the B2 files carry the B2 grip.

Three of the renderer's classes assume B2's objects, so this wrapper swaps in its own (the shared file is
not changed): DigExtras for B3's dig (objects named B3_*, the shield slung on the back, the spear hidden in
every phase); PropExtras, which sends a B3 file with per-phase object rows (the rest's grounded shield)
through b2_common.PhaseObjects; and Geometry, which allows a hidden spear and leaves its measurements empty.

The art folders are only read, and no bytecode is written next to them. Everything goes under --out:
  sprite_config_b3.json    the derived config
  raw/<block>/             render_sprites.py's raw frames (beauty, raw mask, shadow) and frames.json

  blender --background -t 2 --factory-startup --python-exit-code 1 \
      --python runtime/preview/tools/render_hoplite_b3.py -- --out runtime/preview/out/hoplite_b3 --blocks idle
Extra arguments after the blocks (for example --samples 8 or --resume) go to render_sprites.py.
"""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SPRITES = REPO / "art" / "hoplite" / "sprites"
ACTIONS = REPO / "art" / "hoplite" / "actions"


def b3_source(block, spec):
    """(source relative to the actions folder, action name) of a block's B3 revision."""
    override = json.loads((HERE / "hoplite_b3_sources.json").read_text(encoding="utf-8"))["blocks"].get(block)
    if override:
        return override["source"], override["action"]
    return "b3/" + Path(spec["source"]).name, spec["action"].replace("Hoplite_B2_", "Hoplite_B3_")


def derived_config(blocks, base_config=None):
    source_config = base_config or SPRITES / "sprite_config.json"
    cfg = json.loads(source_config.read_text(encoding="utf-8"))
    for block in blocks:
        spec = cfg["blocks"].get(block)
        if spec is None:
            raise SystemExit(f"{block}: not a block in sprite_config.json")
        source, action = b3_source(block, spec)
        path = ACTIONS / source
        if not path.is_file():
            raise SystemExit(f"{block}: {path} does not exist (no committed B3 revision of this state)")
        data = json.loads(path.read_text(encoding="utf-8"))
        if action not in data["actions"]:
            raise SystemExit(f"{block}: {source} has no action {action} ({sorted(data['actions'])})")
        cfg["blocks"][block] = dict(spec, source=source, action=action)
    cfg["notes"] = cfg.get("notes", []) + [
        "Derived by runtime/preview/tools/render_hoplite_b3.py for the in-game preview: "
        f"blocks {', '.join(blocks)} read from their B3 files."]
    return cfg


def patch_renderer(rs, b1, b2):
    """Subclasses of render_sprites' DigExtras and Geometry for B3's objects (see the module docstring)."""
    import bpy
    import numpy as np
    from mathutils import Matrix

    class DigExtrasB3:
        """DigExtras for b3_dig.py's state file: the shovel and soil rebuilt with b2_dig's constructors under
        b3_dig's names (B3_Shovel, B3_Soil_*), then the per-phase rows and visibility from the file (the
        shield on his back, the spear hidden), through b2_common.PhaseObjects as the builder renders them."""

        def __init__(self, ctx, meta, poses):
            import b2_dig as d
            d.SHOVEL = meta["shovel"]
            self.phases = sorted(poses)
            shovel = d.make_shovel(ctx)
            shovel.name = "B3_Shovel"
            if rs.SHAFTS is not None:
                rs.SHAFTS.apply(shovel, "B2_Shovel_Wood", rs.SHAFT_SCALE)
            lump = d.make_blob(ctx, "B3_Soil_Lump", d.SOIL["lump"], 3)
            clods = [d.make_blob(ctx, f"B3_Soil_Clod_{j}", (0.035 + 0.01 * (j % 3),) * 3, 10 + j)
                     for j in range(d.SOIL["clods"])]
            by_name = {"B3_Shovel": shovel, "B3_Soil_Lump": lump, b2.SPEAR: ctx.props[b2.SPEAR],
                       b2.SHIELD: ctx.props[b2.SHIELD], **{f"B3_Soil_Clod_{j}": c for j, c in enumerate(clods)}}
            rows, vis = meta["objects_armature_space_4x4_row_major"], meta["visible"]
            unknown = sorted((set(rows) | set(vis)) - set(by_name))
            assert not unknown, f"objects this wrapper does not build: {unknown}"
            mats = {by_name[n]: [Matrix([v[0:4], v[4:8], v[8:12], v[12:16]]) for v in seq] for n, seq in rows.items()}
            assert all(len(seq) == len(self.phases) for seq in mats.values())
            self.hook = b2.PhaseObjects(ctx, mats, {by_name[n]: flags for n, flags in vis.items()})
            self.shovel = shovel
            self.made = [shovel, lump] + clods
            self.restore()                      # inactive until a frame of this block is posed

        def __call__(self, phase):
            self.shovel.hide_render = False     # the soil's and the spear's visibility is per phase (the hook)
            self.hook(self.phases.index(phase))

        def restore(self):
            self.hook.restore(hide=self.made)
            # PhaseObjects.restore hides everything it toggles, the spear too; the other blocks carry it
            self.hook.ctx.props[b2.SPEAR].hide_render = False
            bpy.context.view_layer.update()

    class GeometryB3(rs.Geometry):
        """Geometry that also accepts a frame without the spear (B3 dig); the spear's measurements are None."""

        def spear_hidden(self):
            return self.ctx.props[b2.SPEAR].hide_render

        def visible(self):
            if not self.spear_hidden():
                return super().visible()
            objs = [o for o in self.ctx.meshes if not o.hide_render]
            shadow = [o for o in objs if not any(o.name == e or o.name.startswith(e + ".") for e in self.excl)]
            return objs, shadow

        def frame(self, key, out_dir):
            if not self.spear_hidden():
                return super().frame(key, out_dir)
            # render_sprites.Geometry.frame without the spear's measurements
            objs, shadow_objs = self.visible()
            ev = self.evaluate(objs, shadow_objs)
            cam = self.cam
            body_px = cam.to_px(np.vstack([w for w, _t in ev.values()]))
            pts, tris, off = [], [], 0
            for o in shadow_objs:
                w, t = ev[o.name]
                z = np.maximum(0.0, w[:, 2] - self.ground_z)
                g = np.stack([w[:, 0] + self.shear[0] * z, w[:, 1] + self.shear[1] * z,
                              np.full(len(w), self.ground_z)], axis=1)
                pts.append(cam.to_px(g))
                tris.append(t + off)
                off += len(w)
            pts, tris = np.vstack(pts), np.vstack(tris)
            if self.topology is None or len(self.topology) != len(tris) or not np.array_equal(self.topology, tris):
                self.topology = tris
                self.topology_file = out_dir / f"{key}.topology.npy"
                np.save(self.topology_file, tris)
            q = np.round(pts * 32.0).astype(np.int32)
            assert np.abs(q).max() < 2 ** 31 - 1
            np.savez_compressed(out_dir / f"{key}.shadow.npz", pts32=q, topology=np.array(self.topology_file.name))
            both = np.vstack([body_px, pts])
            helmet = ev[b1.HELMET][0]
            helmet_top = float(((helmet - np.array(cam.ground)) @ cam.U).max() * cam.ppm)
            pel = np.array(self.ctx.rig.matrix_world @ self.ctx.rig.pose.bones["pelvis"].head)
            shield = ev[rs.SHIELD_PARTS[0]][0].mean(axis=0)
            return {
                "spear_shaft_axis_px": None, "spear_butt_mm": None,
                "grip_height_m": round(getattr(self.ctx, "grip_height", float("nan")), 4),
                "bounds_px": [round(float(both[:, 0].min()), 2), round(float(both[:, 1].min()), 2),
                              round(float(both[:, 0].max()), 2), round(float(both[:, 1].max()), 2)],
                "body_bounds_px": [round(float(body_px[:, 0].min()), 2), round(float(body_px[:, 1].min()), 2),
                                   round(float(body_px[:, 0].max()), 2), round(float(body_px[:, 1].max()), 2)],
                "helmet_top_above_pivot_px": round(helmet_top, 2),
                "pelvis_px": [round(float(v), 2) for v in cam.to_px(pel[None])[0]],
                "shield_dx_px": round(float((shield - pel) @ cam.R * cam.ppm), 2),
                "shield_depth_m": round(float((shield - pel) @ cam.D), 4),
                "spear_dx_px": None, "spear_depth_m": None,
                "shadow_vertices": int(len(pts)), "shadow_triangles": int(len(tris)),
                "shadow_objects": len(shadow_objs), "rendered_objects": len(objs)}

    class ObjectExtrasB3:
        """Per-phase props from a B3 state file's objects_armature_space_4x4_row_major (and visible, if
        any), applied through b2_common.PhaseObjects as the builder renders them. B3's rest sets the
        shield down this way while the spear stays in the hand."""

        def __init__(self, ctx, meta, poses):
            self.ctx = ctx
            self.phases = sorted(poses)
            by_name = {b2.SPEAR: ctx.props[b2.SPEAR], b2.SHIELD: ctx.props[b2.SHIELD]}
            rows, vis = meta["objects_armature_space_4x4_row_major"], meta.get("visible", {})
            unknown = sorted((set(rows) | set(vis)) - set(by_name))
            assert not unknown, f"objects this wrapper does not build: {unknown}"
            mats = {by_name[n]: [Matrix([v[0:4], v[4:8], v[8:12], v[12:16]]) for v in seq] for n, seq in rows.items()}
            assert all(len(seq) == len(self.phases) for seq in mats.values())
            self.hook = b2.PhaseObjects(ctx, mats, {by_name[n]: flags for n, flags in vis.items()})
            self.restore()                      # inactive until a frame of this block is posed

        def __call__(self, phase):
            self.hook(self.phases.index(phase))

        def restore(self):
            self.hook.restore()
            self.ctx.props[b2.SPEAR].hide_render = False
            bpy.context.view_layer.update()

    renderer_props = rs.PropExtras

    def prop_extras(ctx, meta, poses):
        """B3 object rows go to ObjectExtrasB3; B2-style prop rows (the deaths) to the renderer's own
        PropExtras, with the arrow built by b3_death.make_arrow (B3's rounder, darker shaft and whiter
        fletching) from the file's own arrow numbers."""
        if "props_armature_space_4x4_row_major" not in meta:
            return ObjectExtrasB3(ctx, meta, poses)
        if not meta.get("arrow"):
            return renderer_props(ctx, meta, poses)
        d2 = rs.import_b2_death()
        saved = sys.argv
        sys.argv = [saved[0], "--", "back"]          # as import_b2_death: the death builders read argv
        try:
            import b3_death as d3
        finally:
            sys.argv = saved
        b2_arrow = d2.make_arrow

        def make_arrow(ctx_, pose):
            d3.ARROW = dict(meta["arrow"])
            return d3.make_arrow(ctx_, pose)

        d2.make_arrow = make_arrow
        try:
            return renderer_props(ctx, meta, poses)
        finally:
            d2.make_arrow = b2_arrow

    rs.PropExtras = prop_extras
    rs.DigExtras = DigExtrasB3
    rs.Geometry = GeometryB3


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--blocks", nargs="+", required=True)
    ap.add_argument("--base-config", type=Path, help="base sprite config; defaults to the approved sprite_config.json")
    args, passthrough = ap.parse_known_args(argv)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = out / "sprite_config_b3.json"
    config.write_text(json.dumps(derived_config(args.blocks, args.base_config), indent=1), encoding="utf-8")

    sys.path[:0] = [str(ACTIONS), str(SPRITES)]
    import b1_common as b1  # noqa: E402
    import b2_common as b2  # noqa: E402
    import b3_common  # noqa: F401,E402  (switches b2_common's grip digits to the B3 grip)
    import render_sprites  # noqa: E402

    patch_renderer(render_sprites, b1, b2)
    sys.argv = [sys.argv[0], "--", "--config", str(config), "--out", str(out / "raw"),
                "--blocks", *args.blocks, *passthrough]
    render_sprites.main()


if __name__ == "__main__":
    main()
