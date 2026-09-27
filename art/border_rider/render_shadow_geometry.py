"""Bake Border Rider ground-shadow geometry without re-rendering beauty sprites.

Use the same headless Blender source, poses, camera, slot names and ground pivot as
render_private_frames.py. Each horse-layer PNG receives a parallel
``shadow/<basename>.shadow.npz`` file containing the projected union candidates:
``pts32`` (N x 2, signed int32 pixel coordinates multiplied by 32) and
``triangles`` (M x 3, signed int32 indices into pts32). Rasterise their union
at 3x and alpha-composite black 149/255 *under* the horse-layer beauty. The
upper rider layer is never shadowed a second time.

    blender --background <uniform-scale-base.blend> -t 2 --python-exit-code 1 \
      --python art/border_rider/render_shadow_geometry.py -- --mode idle
    ... -- --mode idle --smoke 2

Run once per mode: mounted, idle, death, death_arrow, actions. The smoke output
goes to _work/shadow_smoke/<mode>, not the production sidecar directory.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render_private_frames as private  # noqa: E402


HC = private.hc
SHEAR = (0.035, -0.09)  # art/hoplite/sprites/sprite_config.json
EXCLUDE = {
    "Ground", "BR_Reins", "BR_Spear", "BR_Spear_Strap", "BR_Bow",
    "BR_String", "BR_Arrow", "BR_Death_Arrow",
}


class ShadowWriter(private.FrameWriter):
    """Only the horse-layer slot receives a shadow, cast by horse *and* rider.

    The upper sprite can face separately while aiming; its exact silhouette is
    therefore not always known to the horse layer. The horse/rider pose selected
    by the source horse block gives a stable, non-double-counted ground contact
    shadow. Long, thin kit is excluded to avoid line artifacts on the ground.
    """

    def __init__(self, mode, out, smoke=None):
        size = private.DEATH_SIZE if mode in ("death", "death_arrow") else private.SIZE
        super().__init__(root=out, limit=smoke, size=size, resume=False, mask_pass=False)
        self.mode = mode
        self.out = out
        self.records = []
        self.seen = set()

    def _project(self, world):
        z = np.maximum(0.0, world[:, 2] - HC.GROUND_Z)
        ground = world.copy()
        ground[:, 0] += SHEAR[0] * z
        ground[:, 1] += SHEAR[1] * z
        ground[:, 2] = HC.GROUND_Z
        right = np.array(self.cam.matrix_world.to_3x3().col[0], dtype=np.float64)
        up = np.array(self.cam.matrix_world.to_3x3().col[1], dtype=np.float64)
        origin = np.array((0.0, 0.0, HC.GROUND_Z))
        offset = ground - origin
        px = self.pivot[0] + offset @ right * HC.GAME_PPM
        py = self.pivot[1] - offset @ up * HC.GAME_PPM
        return np.stack((px, py), axis=1)

    def _check_camera(self):
        # This fast orthographic projection must remain byte-aligned with the
        # beauty renderer even if gear_kit.aim_camera changes in the future.
        probes = np.array(((0.0, 0.0, HC.GROUND_Z),
                           (0.47, 0.22, HC.GROUND_Z),
                           (-0.31, -0.38, HC.GROUND_Z)), dtype=np.float64)
        ours = self._project(probes)
        for point, projected in zip(probes, ours):
            native = world_to_camera_view(bpy.context.scene, self.cam, Vector(point))
            expected = np.array((native.x * self.size, (1.0 - native.y) * self.size))
            if np.max(np.abs(projected - expected)) > 0.02:
                raise RuntimeError(f"Shadow projection differs from beauty camera: {projected}, {expected}")

    def _geometry(self):
        # Render-private's two layer passes hide the other layer only at paint
        # time. Here both visible posed layers cast into one horse-layer shadow.
        depsgraph = bpy.context.evaluated_depsgraph_get()
        pts, tris, names, vertex_offset = [], [], [], 0
        for obj in bpy.data.objects:
            if obj.type != "MESH" or obj.hide_render or obj.name in EXCLUDE:
                continue
            evaluated = obj.evaluated_get(depsgraph)
            mesh = evaluated.to_mesh()
            try:
                if not mesh.vertices or not mesh.polygons:
                    continue
                coords = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
                mesh.vertices.foreach_get("co", coords)
                matrix = np.array(evaluated.matrix_world, dtype=np.float64)
                world = coords.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
                mesh.calc_loop_triangles()
                indices = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
                mesh.loop_triangles.foreach_get("vertices", indices)
                if not len(indices):
                    continue
                pts.append(self._project(world))
                tris.append(indices.reshape(-1, 3) + vertex_offset)
                vertex_offset += len(world)
                names.append(obj.name)
            finally:
                evaluated.to_mesh_clear()
        if not pts:
            raise RuntimeError("No posed mesh can cast a Border Rider shadow")
        points = np.vstack(pts)
        triangles = np.vstack(tris)
        if not np.isfinite(points).all():
            raise RuntimeError("Non-finite projected shadow vertices")
        return points, triangles, names

    def frame(self, layer, block, index, facing, alternate=False):
        if layer != "horse":
            return
        if self.limit is not None and self.done >= self.limit:
            raise private.SmokeLimit
        self.ready()  # exactly the camera setup and integer pivot of the beauty pass
        if self.done == 0:
            self._check_camera()
        self.tt.rotation_euler.z = HC.facing_turn(facing)
        bpy.context.view_layer.update()
        slot = private.BLOCKS[block] + 8 * index + facing
        suffix = "x" if alternate else ""
        basename = f"body_horse_archer-{slot}{suffix}"
        key = (slot, bool(alternate))
        if key in self.seen:
            raise AssertionError(f"duplicate horse shadow slot: {key}")
        self.seen.add(key)
        points, triangles, names = self._geometry()
        # The projected silhouette must fit the same source frame; refusal is
        # preferable to silently chopping a cast shadow during composition.
        lo = points.min(axis=0)
        hi = points.max(axis=0)
        if lo.min() <= 0 or hi.max() >= self.size:
            raise RuntimeError(f"{basename}: projected shadow reaches {self.size}px canvas: {lo}, {hi}")
        quantized = np.rint(points * 32.0).astype(np.int32)
        self.out.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.out / f"{basename}.shadow.npz",
                            pts32=quantized, triangles=triangles.astype(np.int32))
        self.records.append({"slot": slot, "alternate": bool(alternate), "block": block,
                             "facing": facing, "basename": basename,
                             "vertices": int(len(points)), "triangles": int(len(triangles)),
                             "objects": names, "bounds_px": [round(float(lo[0]), 3),
                                                       round(float(lo[1]), 3),
                                                       round(float(hi[0]), 3),
                                                       round(float(hi[1]), 3)]})
        self.done += 1
        if self.done % 64 == 0:
            print("## shadow geometry", self.mode, self.done, basename, flush=True)

    def finish(self, complete=True):
        if self.tt is not None:
            self.tt.rotation_euler.z = 0.0
            bpy.context.view_layer.update()
        if self.pivot is None:
            raise RuntimeError("No shadow frames generated")
        expected = {"mounted": 512, "idle": 512, "death": 192,
                    "death_arrow": 192, "actions": 144}[self.mode]
        if complete and len(self.records) != expected:
            raise RuntimeError(f"{self.mode}: expected {expected} shadows; wrote {len(self.records)}")
        manifest = {"schema": "border_rider_shadow_geometry/1", "mode": self.mode,
                    "complete": complete, "frames": len(self.records),
                    "canvas_px": [self.size, self.size], "pivot_px_top_left": list(self.pivot),
                    "ground_z": HC.GROUND_Z, "shear": list(SHEAR),
                    "points_encoding": "pts32=int32 pixel coordinates times 32; top-left origin",
                    "triangles_encoding": "int32 triples indexing pts32; rasterise union",
                    "exclude_objects": sorted(EXCLUDE), "records": self.records}
        (self.out / f"{self.mode}.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        print("## shadow pass", self.mode, len(self.records), "complete", complete,
              "output", self.out, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = ("mounted", "idle", "death", "death_arrow", "actions")
    parser.add_argument("mode_positional", nargs="?", choices=modes,
                        help="mode as passed by run_proof.ps1")
    parser.add_argument("--mode", choices=modes,
                        help="explicit mode for direct Blender invocation")
    parser.add_argument("--smoke", type=int, metavar="FRAMES",
                        help="stop after this many horse slots; isolate output from production")
    parser.add_argument("--out", type=Path,
                        help="override output directory (normally _work/private_frames/shadow)")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    args.mode = args.mode or args.mode_positional
    if not args.mode:
        parser.error("one mode is required")
    if args.smoke is not None and args.smoke < 1:
        parser.error("--smoke must be positive")
    out = args.out or (HERE / "_work" / "shadow_smoke" / args.mode if args.smoke else
                       HERE / "_work" / "private_frames" / "shadow")
    writer = ShadowWriter(args.mode, out, args.smoke)
    try:
        if args.mode == "mounted":
            private.mounted(writer)
        elif args.mode == "actions":
            private.actions(writer)
        else:
            private.idle_or_death(writer, args.mode)
    except private.SmokeLimit:
        writer.finish(complete=False)
    else:
        writer.finish()


if __name__ == "__main__":
    main()
