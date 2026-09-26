"""Measure the skirt over every validation state and frame (Blender 4.4, headless).

  blender --background -t 2 --factory-startup --python-exit-code 1 <blend> \
      --python <this folder>/evaluate.py -- --tag <tag> [--install] [--variant <name>] [--raw]

<blend> is the base (tag "before"), or the saved fix candidate (tag "after"). --install puts the skirt
rig on the open base in memory first (development and variants; nothing is saved). --variant picks a
solver from variants.py instead of skirt_rig.solve (the rejected options). Frame-by-frame states are
solved and filtered over time as skirt_rig.bake keys them (--raw: per frame, unfiltered); phase lists
are solved per pose. Besides metrics.measure() per frame it records the loop seam (skirt and trousers),
a repeat-solve check and the frame-to-frame acceleration of the skirt. Writes out/eval_<tag>.json and
out/skirt_<tag>.npz (skirt and liner world vertices per frame).
"""

import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metrics as mt  # noqa: E402
import sf_lib as sf  # noqa: E402
import skirt_rig as sr  # noqa: E402

ARGS = sf.script_args()
TAG = ARGS[ARGS.index("--tag") + 1]
VARIANT = ARGS[ARGS.index("--variant") + 1] if "--variant" in ARGS else None
RAW = "--raw" in ARGS          # the per-pose solve without the bake's temporal filter
# Frame-by-frame states are measured as skirt_rig.bake keys them (solved, then filtered over time);
# the phase lists (sprite phases, melee) are solved pose by pose, as a builder posing phases by hand gets.
CONTINUOUS = ("idle", "walk", "death_back", "death_forward", "sit", "dig", "celebrate")
LOOPS = ("idle", "walk")          # B1 loops: the last frame is (nearly) the first


def main():
    t0 = time.time()
    O = bpy.data.objects
    rig, body, liner = O[sf.RIG], O[sf.BODY], O[sf.LINER]
    sf.hide_props()
    poses, meta = sf.load_poses()
    names = next(iter(poses.values()))[0]
    sf.reset_pose(rig)
    skirt = sr.skirt_vertices(body)
    installed = any(b.name.startswith(sr.PREFIX) for b in rig.data.bones)
    if "--install" in ARGS and not installed:
        sr.install(rig)
        installed = True
    solve = None
    if installed:
        solve = sr.solve
        if VARIANT:
            import variants
            solve = variants.SOLVERS[VARIANT](rig)
    M = mt.SkirtMetrics(body, skirt, O[sf.LEGS], O[sf.FEET], liner, supports=[O["Byzantine_Quilted_Cuirass"]])
    report = {"tag": TAG, "file": sf.rel(bpy.data.filepath), "installed": installed, "variant": VARIANT,
              "poses": meta["base_sha256"], "b1": meta["b1"], "states": {}}
    arrays = {}
    timings = {}
    for state, (_names, frames, info) in poses.items():
        rows, co_skirt, co_liner = [], [], []
        ts = time.time()
        skirt_poses = None
        if solve and not RAW and state in CONTINUOUS:   # as baked: solved per frame, filtered over time
            cyclic = float(np.abs(frames[0] - frames[-1]).max()) < 1e-3
            solved = []
            for arr in frames:
                sf.apply_pose_array(rig, names, arr)
                solve(rig)
                solved.append(sr.capture(rig))
            skirt_poses = sr.smooth(solved, cyclic)
        for fi, arr in enumerate(frames):
            sf.apply_pose_array(rig, names, arr)
            if skirt_poses is not None:
                sr.apply(rig, skirt_poses[fi])
            elif solve:
                solve(rig)
            r = M.measure()
            rows.append(r)
            co_skirt.append(M.skirt_co().astype(np.float32))
            co_liner.append(sf.world_co(liner).astype(np.float32))
        timings[state] = time.time() - ts
        co_skirt, co_liner = np.array(co_skirt), np.array(co_liner)
        arrays[f"{state}::skirt"], arrays[f"{state}::liner"] = co_skirt, co_liner
        summary = mt.summarize([{k: v for k, v in r.items() if k != "stretch_where"} for r in rows])
        if state in LOOPS:
            summary["loop_seam_skirt_mm"] = float(np.linalg.norm(co_skirt[-1] - co_skirt[0], axis=1).max() * 1000)
            legs = []
            for arr in (frames[0], frames[-1]):
                sf.apply_pose_array(rig, names, arr)
                legs.append(sf.world_co(O[sf.LEGS]))
            summary["loop_seam_trousers_mm"] = float(np.linalg.norm(legs[1] - legs[0], axis=1).max() * 1000)
        if solve:                                # the solver is a pure function of the pose
            worst = 0.0
            for fi in (0, len(frames) // 2, len(frames) - 1):
                sf.apply_pose_array(rig, names, frames[fi])
                solve(rig)
                a = sr.capture(rig)
                sf.apply_pose_array(rig, names, frames[fi])
                solve(rig)
                worst = max(worst, float(np.abs(sr.capture(rig) - a).max()))
            summary["repeat_solve_max_diff"] = worst
        # frame-to-frame smoothness: second difference of every skirt vertex (mm)
        if len(co_skirt) > 2:
            acc = np.linalg.norm(co_skirt[2:] - 2 * co_skirt[1:-1] + co_skirt[:-2], axis=2) * 1000
            summary["accel_mm"] = {"max": float(acc.max()), "p99": float(np.percentile(acc, 99))}
        summary["frames"] = len(rows)
        report["states"][state] = {"summary": summary, "frames": [
            {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]}
        s = summary
        sf.log(f"{TAG} {state:22s} n={len(rows):3d} low {s['skirt_low_mm']['min']:7.1f} liner {s['liner_low_mm']['min']:7.1f} "
               f"pairs {s['leg_pairs']['max']:4.0f} depth {s['leg_depth_mm']['max']:5.1f} "
               f"stretch {s['stretch_max']['max']:4.2f} ({s['stretch_mm_max']['max']:4.0f} mm) sheet {s['sheet_cm2']['max']:6.1f} "
               f"accel {s.get('accel_mm', {}).get('max', 0):5.1f} {timings[state]:.1f}s")
    sf.reset_pose(rig)
    if installed:
        sr.reset(rig)
    report["seconds"] = round(time.time() - t0, 1)
    sf.OUT.mkdir(parents=True, exist_ok=True)
    sf.write_json(sf.OUT / f"eval_{TAG}.json", report)
    np.savez_compressed(sf.OUT / f"skirt_{TAG}.npz", **arrays)
    sf.log("saved", sf.OUT / f"eval_{TAG}.json", report["seconds"], "s")


main()
