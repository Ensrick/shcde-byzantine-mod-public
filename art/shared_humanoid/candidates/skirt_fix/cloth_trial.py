"""Option 3 trial: a baked Blender cloth simulation of the skirt only (Blender 4.4, headless).

  blender --background -t 2 --factory-startup --python-exit-code 1 <BASE .blend> \
      --python <this folder>/cloth_trial.py

A copy of the skirt (the tunic below the belt, with its source weights) is skinned to the rig and
simulated with Blender cloth: the band just below the belt is pinned to the body, the trousers,
boots and a ground plane collide. The rig plays the validation states from out/poses.npz as
actions (30 fps). Measured with the same metrics as the bone fix, plus what only a simulation has:
repeat determinism, loop closure over repeated cycles, and jitter while the body is still.
Writes out/cloth_trial_<config>.json. Nothing is saved to any .blend.
"""

import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics as mt  # noqa: E402
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

PIN_TOP, PIN_FREE = 0.90, 0.84      # pinned above PIN_TOP (rest z), free below PIN_FREE
SETTLE = 20                         # frames holding the first pose before the motion starts
HOLD = 20                           # frames holding the last pose after it (jitter check)
ARGS = sf.script_args()
RENDER_DIR = Path(ARGS[ARGS.index("--render") + 1]) if "--render" in ARGS else None
# "a": Blender's cotton-like defaults; "b": more damping and collision quality (fewer flying folds)
CONFIGS = {
    "a": {"quality": 8, "mass": 0.25, "tension_stiffness": 15.0, "compression_stiffness": 15.0,
          "shear_stiffness": 5.0, "bending_stiffness": 0.5, "air_damping": 1.0, "pin_stiffness": 1.0,
          "distance_min": 0.004, "collision_quality": 4},
    "b": {"quality": 12, "mass": 0.3, "tension_stiffness": 20.0, "compression_stiffness": 20.0,
          "shear_stiffness": 10.0, "bending_stiffness": 1.0, "air_damping": 4.0, "tension_damping": 10.0,
          "compression_damping": 10.0, "shear_damping": 10.0, "pin_stiffness": 1.0,
          "distance_min": 0.006, "collision_quality": 6},
}
CONFIG = ARGS[ARGS.index("--config") + 1] if "--config" in ARGS else "a"
SETTINGS = CONFIGS[CONFIG]
RENDER = {"death_back": [12, 16, 20, 23, 26, 28, 33, 45], "sit": [13, 20, 26], "walk": [0, 8, 16, 24]}


def render_frames(scene, rig, cloth_obj, body, state, frames):
    """Close-up review renders (Workbench, like the bone trials) with the body's own skirt hidden."""
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "TEXTURE"
    sh.show_shadows = sh.show_cavity = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    cam = sf.gk.ensure_camera("CT_Cam")
    mask = body.modifiers.new("hide skirt", "MASK")        # the cloth copy replaces the skirt
    grp = body.vertex_groups.new(name="ct_not_skirt")
    skirt = set(int(i) for i in sr.skirt_vertices(body))
    grp.add([v.index for v in body.data.vertices if v.index not in skirt], 1.0, "REPLACE")
    mask.vertex_group = grp.name
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    for f in frames:
        scene.frame_set(f + 1)
        p = rig.matrix_world @ rig.pose.bones["pelvis"].head
        tgt = (p.x, p.y, max(p.z - 0.1, 0.25))
        for v, dvec in (("3q", (2.7, 5.0, -0.85)), ("side", (-1.0, 0.0, -0.25)), ("front", (0.0, 1.0, -0.3))):
            sf.gk.aim_camera(cam, tgt, dvec, 1.7)
            sf.gk.render_png(cam, RENDER_DIR / f"cloth_{state}_{f - SETTLE:02d}_{v}.png", (420, 420))
    body.modifiers.remove(mask)
    body.vertex_groups.remove(grp)


def make_cloth_object(body, skirt):
    """Skirt faces of the body as their own object, same weights, Armature then Cloth."""
    me = body.data.copy()
    obj = bpy.data.objects.new("Skirt_Cloth_Trial", me)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = body.parent
    keep = np.zeros(len(me.vertices), dtype=bool)
    keep[skirt] = True
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    for m in body.modifiers:
        if m.type == "ARMATURE":
            a = obj.modifiers.new("Armature", "ARMATURE")
            a.object, a.use_deform_preserve_volume = m.object, m.use_deform_preserve_volume
    pin = obj.vertex_groups.new(name="cloth_pin")
    for v in me.vertices:
        w = sr.smoothstep(PIN_FREE, PIN_TOP, v.co.z)
        if w > 0.0:
            pin.add([v.index], w, "REPLACE")
    cloth = obj.modifiers.new("Cloth", "CLOTH")
    s = cloth.settings
    for key, value in SETTINGS.items():
        if hasattr(s, key):
            setattr(s, key, value)
    s.vertex_group_mass = "cloth_pin"
    c = cloth.collision_settings
    c.use_collision = True
    c.distance_min = SETTINGS["distance_min"]
    c.collision_quality = SETTINGS["collision_quality"]
    c.use_self_collision = False
    return obj, cloth


def add_colliders(rig):
    O = bpy.data.objects
    for name in (sf.LEGS, sf.FEET):
        m = O[name].modifiers.new("Collision", "COLLISION")
        O[name].collision.thickness_outer = 0.004
    me = bpy.data.meshes.new("Cloth_Trial_Ground")
    me.from_pydata([(-50, -50, 0), (50, -50, 0), (50, 50, 0), (-50, 50, 0)], [], [(0, 1, 2, 3)])
    ground = O.new("Cloth_Trial_Ground", me)
    bpy.context.scene.collection.objects.link(ground)
    ground.location = (0, 0, sf.GROUND_Z)
    ground.modifiers.new("Collision", "COLLISION")
    ground.collision.thickness_outer = 0.002
    ground.hide_render = True


def write_action(rig, names, frames_arr, times, name):
    keys = {}
    for i, n in enumerate(names):
        base = f'pose.bones["{n}"]'
        for k in range(4):
            keys[(base + ".rotation_quaternion", k)] = [v for t, a in zip(times, frames_arr) for v in (t, a[i, k])]
        for k in range(3):
            keys[(base + ".location", k)] = [v for t, a in zip(times, frames_arr) for v in (t, a[i, 4 + k])]
    return sf.ac.write_keys(name, rig, keys)


def run_sim(scene, rig, cloth_obj, action, first, last):
    """Step the simulation frame by frame from `first` (cache reset) and return world coordinates."""
    sf.ac.play(rig, action)
    scene.frame_start, scene.frame_end = first, last
    cloth_obj.modifiers["Cloth"].point_cache.frame_start = first
    cloth_obj.modifiers["Cloth"].point_cache.frame_end = last
    scene.frame_set(first)
    out = []
    for f in range(first, last + 1):
        scene.frame_set(f)
        out.append(sf.world_co(cloth_obj).astype(np.float64))
    return np.array(out)


def main():
    t0 = time.time()
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 30, 1.0
    O = bpy.data.objects
    rig, body = O[sf.RIG], O[sf.BODY]
    sf.hide_props()
    poses, meta = sf.load_poses()
    names = next(iter(poses.values()))[0]
    sf.reset_pose(rig)
    skirt = sr.skirt_vertices(body)
    cloth_obj, cloth = make_cloth_object(body, skirt)
    add_colliders(rig)
    # the metrics treat the cloth object as the "body" whose skirt is every vertex
    M = mt.SkirtMetrics(cloth_obj, np.arange(len(cloth_obj.data.vertices)), O[sf.LEGS], O[sf.FEET])
    report = {"config": CONFIG, "settings": dict(SETTINGS, pins=[PIN_FREE, PIN_TOP], settle_frames=SETTLE,
                                                 hold_frames=HOLD, fps=30), "states": {}}

    def sequence(state, cycles=1):
        arr = list(poses[state][1])
        seq = [arr[0]] * SETTLE + arr * cycles + [arr[-1]] * HOLD
        return seq

    for state, cycles in (("death_back", 1), ("walk", 3), ("sit", 1), ("idle", 1)):
        seq = sequence(state, cycles)
        action = write_action(rig, names, seq, list(range(1, len(seq) + 1)), f"CT_{state}")
        ts = time.time()
        co = run_sim(scene, rig, cloth_obj, action, 1, len(seq))
        sim_s = time.time() - ts
        co2 = run_sim(scene, rig, cloth_obj, action, 1, len(seq))      # repeat: determinism
        rows = []
        for f in range(len(seq)):
            scene.frame_set(f + 1)
            # read the cached result back through the metrics (same code as the bone fix)
            rows.append(M.measure())
        n = len(poses[state][1])
        motion = range(SETTLE, SETTLE + n * cycles)
        summ = mt.summarize([{k: v for k, v in rows[f].items() if k != "stretch_where"} for f in motion])
        summ["determinism_max_mm"] = float(np.abs(co - co2).max() * 1000)
        hold = co[-HOLD + 5:]
        summ["hold_jitter_mm_per_frame"] = float(np.linalg.norm(np.diff(hold, axis=0), axis=2).max() * 1000)
        summ["hold_jitter_px_at_60px_per_m"] = round(summ["hold_jitter_mm_per_frame"] * 0.06, 2)
        mo = co[SETTLE:SETTLE + n * cycles]
        acc = np.linalg.norm(mo[2:] - 2 * mo[1:-1] + mo[:-2], axis=2) * 1000
        summ["accel_mm"] = {"max": float(acc.max()), "p99": float(np.percentile(acc, 99))}
        if cycles > 1:
            # a baked single cycle loops only if its last frame meets its first
            c3 = SETTLE + n * (cycles - 1)
            summ["loop_seam_mm"] = float(np.linalg.norm(co[c3 + n - 1] - co[c3], axis=1).max() * 1000)
            summ["cycle2_vs_cycle3_mm"] = float(np.linalg.norm(co[c3:c3 + n] - co[c3 - n:c3], axis=2).max() * 1000)
        summ["sim_seconds"] = round(sim_s, 1)
        summ["frames"] = len(seq)
        report["states"][state] = summ
        sf.log(f"cloth {state}: low {summ['skirt_low_mm']['min']:.1f} pairs {summ['leg_pairs']['max']} "
               f"(free {summ['leg_pairs_free']['max']}) depth {summ['leg_depth_mm']['max']:.1f} stretch "
               f"{summ['stretch_max']['max']:.2f} sheet {summ['sheet_cm2']['max']:.0f} det {summ['determinism_max_mm']:.3f} "
               f"jitter {summ['hold_jitter_mm_per_frame']:.2f} seam {summ.get('loop_seam_mm')} {sim_s:.1f}s")
        np.save(sf.OUT / f"cloth_{state}.npy", co.astype(np.float32))
        if RENDER_DIR:
            render_frames(scene, rig, cloth_obj, body, state, [SETTLE + i for i in RENDER.get(state, [])])
    report["seconds"] = round(time.time() - t0, 1)
    sf.write_json(sf.OUT / f"cloth_trial_{CONFIG}.json", report)
    sf.log("saved", sf.OUT / f"cloth_trial_{CONFIG}.json", report["seconds"], "s")


main()
