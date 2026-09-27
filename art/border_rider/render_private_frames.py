"""Render the Border Rider's exact Horse Archer carrier slots into private PNGs.

One headless Blender mode at a time, all at one fixed 57.37 px/m camera and
ground pivot. This does not alter game files or the stock Horse Archer atlas.
Run on the uniform-scale shared body with ``-- <mode>`` (mounted, idle, death,
death_arrow, actions). Add ``mask`` after the mode for the rider-only material-ID
pass, or ``mask-smoke=N`` for a small isolated proof. Each output can resume by
skipping existing PNGs of the expected canvas size.

This is a rough Workbench art pass. The two-layer separation and shared shot
must pass their small proofs before these thousands of images are rendered.
"""

import json
import math
import struct
import sys
from array import array
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "horse"))
import br_common as br  # noqa: E402
import build_mounted as bm  # noqa: E402
import build_idle_death as bid  # noqa: E402
import build_actions as ba  # noqa: E402

hc = br.hc
OUT = HERE / "_work" / "private_frames"
SIZE = 256
DEATH_SIZE = 512
LAYERS = {"horse": "body_horse_archer", "rider": "body_horse_archer_top"}
LOWER = {"Male_Peasant_Legs", "Male_Peasant_Feet"}
HORSE_KIT = {"BR_Tack", "BR_Reins"}
BLOCKS = {"ride": 0, "melee": 128, "moving_shot": 272, "death": 560,
          "arrow_death": 752, "standing_shot": 944, "idle": 1200, "shot": 272}


class SmokeLimit(Exception):
    pass


class FrameWriter:
    def __init__(self, root=OUT, limit=None, size=SIZE, resume=True, mask_pass=False, coat_pass=False):
        self.root = root
        self.limit = limit
        self.size = size
        self.resume = resume
        self.mask_pass = mask_pass
        self.coat_pass = coat_pass
        assert not (mask_pass and coat_pass)
        self.cam = None
        self.tt = None
        self.pivot = None
        self.done = 0
        self.skipped = 0

    def ready(self):
        if self.cam is not None:
            return
        hc.setup_render(True)
        self.cam = hc.gk.ensure_camera("Border_Rider_Private_Atlas_Camera")
        hc.gk.aim_camera(self.cam, (0.0, 0.0, 1.15), hc.GAME_DIR, self.size / hc.GAME_PPM)
        bpy.context.scene.render.resolution_x = self.size
        bpy.context.scene.render.resolution_y = self.size
        self.tt = bpy.data.objects["Review_Turntable"]
        # aim_camera sets object transforms; flush the depsgraph before reading
        # matrix_world or the camera still appears to be at its old transform.
        bpy.context.view_layer.update()
        v = world_to_camera_view(bpy.context.scene, self.cam, Vector((0.0, 0.0, hc.GROUND_Z)))
        px, py = v.x * self.size, (1.0 - v.y) * self.size
        dx, dy = round(px) - px, round(py) - py
        axes = self.cam.matrix_world.to_3x3()
        self.cam.matrix_world.translation += -axes.col[0] * (dx / hc.GAME_PPM) + axes.col[1] * (dy / hc.GAME_PPM)
        bpy.context.view_layer.update()
        v = world_to_camera_view(bpy.context.scene, self.cam, Vector((0.0, 0.0, hc.GROUND_Z)))
        self.pivot = (v.x * self.size, (1.0 - v.y) * self.size)
        assert all(abs(q - round(q)) < 0.02 for q in self.pivot), self.pivot
        if self.mask_pass:
            import team_mask
            self.team_regions = team_mask.prepare_scene()
        if self.coat_pass:
            import coat_mask
            self.coat_regions = coat_mask.prepare_scene()
        print("## fixed camera", self.size, "px", hc.GAME_PPM, "px/m; pivot top-left", self.pivot, flush=True)

    def frame(self, layer, block, index, facing, alternate=False):
        if self.mask_pass and layer != "rider":
            return
        if self.coat_pass and layer != "horse":
            return
        if self.limit is not None and self.done >= self.limit:
            raise SmokeLimit
        self.ready()
        slot = BLOCKS[block] + 8 * index + facing
        suffix = "x" if alternate else ""
        path = self.root / layer / f"{LAYERS[layer]}-{slot}{suffix}{'_m' if self.mask_pass else '_coat_m' if self.coat_pass else ''}.png"
        if self.resume and path.is_file():
            with path.open("rb") as file:
                header = file.read(24)
            if len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n" and \
                    struct.unpack(">II", header[16:24]) == (self.size, self.size):
                self.skipped += 1
                return
        path.parent.mkdir(parents=True, exist_ok=True)
        if self.mask_pass:
            import team_mask
            team_mask.blacken_late_materials()
        if self.coat_pass:
            import coat_mask
            coat_mask.blacken_late_materials()
        self.tt.rotation_euler.z = hc.facing_turn(facing)
        bpy.context.view_layer.update()
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        original = {o: o.hide_render for o in meshes}
        if layer == "horse":
            allowed = {o for o in meshes if o.name == "Horse" or o.name in HORSE_KIT | LOWER}
        else:
            allowed = {o for o in meshes if o.name != "Horse" and o.name not in HORSE_KIT | LOWER}
        assert allowed, (layer, block)
        try:
            for obj in meshes:
                obj.hide_render = original[obj] or obj not in allowed
            bpy.context.view_layer.update()
            hc.gk.render_png(self.cam, path, (self.size, self.size))
            if self.done == 0:
                image = bpy.data.images.load(str(path), check_existing=False)
                try:
                    assert tuple(image.size) == (self.size, self.size), f"first rendered layer has the wrong size: {path}"
                    pixels = array("f", [0.0]) * (self.size * self.size * 4)
                    image.pixels.foreach_get(pixels)
                    assert max(pixels[3::4]) > 0.0, f"first rendered layer is empty: {path}"
                finally:
                    bpy.data.images.remove(image)
        finally:
            for obj, hidden in original.items():
                obj.hide_render = hidden
        self.done += 1
        if self.done % 64 == 0:
            print("## rendered", self.done, "frames; last", path.name, flush=True)

    def finish(self, mode, complete=True):
        self.tt.rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        data = {"schema": "border_rider_private_frames/1", "mode": mode, "complete": complete,
                "canvas_px": [self.size, self.size], "px_per_m": hc.GAME_PPM,
                "atlas_pixels_per_unit": 64, "pivot_px_top_left": list(self.pivot),
                "render": "Blender Workbench; transparent; geometry team mask" if self.mask_pass else
                          "Blender Workbench; transparent; geometry horse-coat mask" if self.coat_pass else
                          "Blender Workbench; transparent; draft art",
                "mask_pass": self.mask_pass,
                "coat_pass": self.coat_pass,
                "written": self.done, "resumed": self.skipped}
        if self.mask_pass:
            data["team_regions"] = self.team_regions
        if self.coat_pass:
            data["coat_regions"] = self.coat_regions
        path = self.root / f"{mode}{'_mask' if self.mask_pass else '_coat_mask' if self.coat_pass else ''}.json"
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print("## done", mode, data, flush=True)


def build_mounted_samples():
    sc, rider, hr, torso_rest, _back_z, s0, _calib = bm.setup()
    saved = json.loads((br.DATA / "mounted.json").read_text(encoding="utf-8"))
    bm.load_calibration(rider, saved["calibration"])
    kit = bm.build_kit(sc, rider, hr, _back_z)
    spear, strap, reins = kit["spear"], kit["strap"], kit["reins"]
    horse_poses = [sc.horse_pose("Horse_Gallop", k) for k in range(br.N)]
    saddles = [br.saddle_frame(hp, s0, torso_rest) for hp in horse_poses]
    absorb = br.absorb_pitch(saddles)
    samples = []
    for hp, saddle, lean in zip(horse_poses, saddles, absorb):
        pose, _rep, bow = rider.solve(saddle, hp, lean)
        samples.append({"hp": hp, "pose": pose, "bow": bow})
    lines = [br.spear_rest_line(s["pose"], kit["anchors"]) for s in samples]
    spears, _sway = br.simulate_spear([a for a, _ in lines], [b for _, b in lines],
                                      [s["pose"].m["spine_03"].to_3x3().col[0].copy() for s in samples])
    for s, spear_m in zip(samples, spears):
        s["spear"] = spear_m
        s["strap"] = br.strap_path(s["pose"], kit["anchors"], spear_m)
        grip = s["bow"].translation
        s["reins"] = br.rein_path(s["hp"]["Head"] @ kit["bit"][1],
                                   s["hp"]["Head"] @ kit["bit"][-1], grip, s["bow"])
    return sc, kit, samples


def mounted(writer):
    sc, kit, samples = build_mounted_samples()
    spear, strap, reins = kit["spear"], kit["strap"], kit["reins"]
    for sample in range(br.N):
        s = samples[sample]
        hc.play(sc.horse, bpy.data.actions["Horse_Gallop"])
        hc.frame_set(sample)
        bm.apply_rider(sc, s["pose"])
        spear.matrix_basis = s["spear"]
        bm.set_strap(strap, s["strap"])
        bm.set_reins(reins, s["reins"])
        bpy.context.view_layer.update()
        p, alt = divmod(sample, 2)
        for facing in range(8):
            writer.frame("horse", "ride", p, facing, bool(alt))
            writer.frame("rider", "ride", p, facing, bool(alt))
            writer.frame("horse", "moving_shot", p, facing, bool(alt))


def idle_or_death(writer, mode):
    stage = bid.Stage()
    sc, kit = stage.sc, stage.kit
    spear, strap, reins = kit["spear"], kit["strap"], kit["reins"]
    if mode == "idle":
        frames, _sway = bid.idle_props(stage, bid.idle_frames(stage))
    else:
        frames, _land = bid.death_frames(stage, mode == "death_arrow")
        frames = bid.props_for_deaths(stage, frames, mode == "death_arrow")
    for f in frames:
        stage.horse_pose(f["action"], f["frame"], 0.0)
        sc.horse_tt.matrix_basis = f["rear"] @ stage.horse_tt_rest
        bpy.context.view_layer.update()
        stage.apply(f["pose"])
        stage.bow.matrix_world = sc.tt.matrix_world @ f["bow_m"]
        spear.matrix_basis = f["spear"]
        strap.hide_render = not f["strap_on"]
        if f["strap_on"]:
            bm.set_strap(strap, f["strap"])
        bm.set_reins(reins, f["reins"])
        stage.arrow.hide_render = f["arrow"] is None
        if f["arrow"] is not None:
            stage.arrow.matrix_basis = f["arrow"]
        bpy.context.view_layer.update()
        index = f["p"] - 1
        block = "idle" if mode == "idle" else "arrow_death" if mode == "death_arrow" else "death"
        for facing in range(8):
            writer.frame("horse", block, index, facing)
            writer.frame("rider", block, index, facing)
            if mode == "idle":
                writer.frame("horse", "standing_shot", index, facing)


def actions(writer):
    """Reuse the tested action authoring path, changing only its output callback.

    The saved search keys avoid repeating costly exploratory searches. Reports,
    contact sheets and original media are untouched.
    """
    saved = json.loads((br.DATA / "actions.json").read_text(encoding="utf-8"))["states"]

    def keys(state):
        return {int(k): dict(row) for k, row in saved[state]["keys"].items()}

    def shot(self, _saddle):
        self.grip_summary = saved["shot"]["checks"]["one_grip"]
        return keys("shot")

    def reins(self, _saddle):
        info = saved["melee"]["checks"]["rein_fist"]
        self.rein_turn = (info["yaw_deg"], info["pitch_deg"])
        return info

    def melee(self, _saddle):
        return keys("melee")

    def views(state, count, pose, _meshes, labels, **_kwargs):
        if state not in ("shot", "melee"):
            raise AssertionError(state)
        for i in range(count):
            phase = int(labels[i])
            pose(i)
            index = phase - 1
            for facing in range(8):
                if state == "melee":
                    writer.frame("horse", "melee", index, facing)
                writer.frame("rider", state, index, facing)
        return {"views": {}}

    ba.Actions.search_shot = shot
    ba.Actions.search_reins = reins
    ba.Actions.search_melee = melee
    hc.render_views = views
    hc.render_mp4 = lambda *_a, **_k: "private atlas; movie unchanged"
    hc.write_sheet_manifest = lambda *_a, **_k: None
    hc.write_json = lambda *_a, **_k: None
    ba.closeups = lambda *_a, **_k: {}
    original_argv = sys.argv
    try:
        sys.argv = [original_argv[0], "--", "shot", "melee"]
        ba.main()
    finally:
        sys.argv = original_argv


def main():
    assert "--" in sys.argv, "pass -- <mounted|idle|death|death_arrow|actions>"
    args = sys.argv[sys.argv.index("--") + 1:]
    mode = args[0]
    assert mode in ("mounted", "idle", "death", "death_arrow", "actions")
    extra = args[1:]
    mask_pass = "mask" in extra or any(value.startswith("mask-smoke=") for value in extra)
    coat_pass = "coat-mask" in extra or any(value.startswith("coat-smoke=") for value in extra)
    limit_option = next((value for value in extra if value.startswith(("smoke=", "mask-smoke=", "coat-smoke="))), None)
    limit = int(limit_option.split("=", 1)[1]) if limit_option is not None else None
    size = DEATH_SIZE if mode in ("death", "death_arrow") else SIZE
    proof = HERE / "_work" / "team_mask_smoke" / mode if mask_pass else \
            HERE / "_work" / "coat_mask_smoke" / mode if coat_pass else \
            HERE / "_work" / "private_smoke_final" / mode
    root = proof if limit else (HERE / "_work" / "coat_masks" if coat_pass else OUT)
    # A coat rebuild must not silently reuse an ID mask after the model,
    # animation, camera or shield/tack geometry has changed.
    writer = FrameWriter(root, limit, size, resume=not coat_pass,
                         mask_pass=mask_pass, coat_pass=coat_pass)
    try:
        if mode == "mounted":
            mounted(writer)
        elif mode == "actions":
            actions(writer)
        else:
            idle_or_death(writer, mode)
    except SmokeLimit:
        print("## smoke render stopped at", writer.done, "frames", flush=True)
        writer.finish(mode, complete=False)
    else:
        writer.finish(mode)


if __name__ == "__main__":
    main()
