"""Measure the skirt over every validation state and frame (Blender 4.4, headless).

  blender --background -t 2 --factory-startup --python-exit-code 1 <blend> \
      --python <this folder>/evaluate.py -- --tag <tag> [--install] [--raw]

<blend> is the base (tag "before"), or the saved fix candidate (tag "after"). --install puts the skirt
rig on the open base in memory first (development; nothing is saved). The full frame runs (sf_lib.CONTINUOUS) are solved
and filtered over time as skirt_rig.bake keys them (--raw: per frame, unfiltered); phase lists are
solved per pose, as a builder posing phases gets them. Besides metrics.measure() per frame it records:
the skirt's extent at the game camera; the pose-to-pose motion of the skirt against the trousers'
(metrics.jumps: consecutive poses, and last to first for loops); for any tag but "before", how far the
skirt is from the base's (out/skirt_before.npz, same vertex indices); the loop seam; a repeat-solve
check. Writes out/eval_<tag>.json and out/skirt_<tag>.npz (skirt world vertices per frame).
"""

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
RAW = "--raw" in ARGS          # the per-pose solve without the bake's temporal filter
HEM_Z = 0.61                   # rest height below which a skirt vertex is on the hem row


def main():
    t0 = time.time()
    O = bpy.data.objects
    rig, body, liner, legs = O[sf.RIG], O[sf.BODY], O[sf.LINER], O[sf.LEGS]
    sf.hide_props()
    poses, meta = sf.load_poses()
    names = next(iter(poses.values()))[0]
    sf.reset_pose(rig)
    installed = any(b.name.startswith(sr.PREFIX) for b in rig.data.bones)
    if "--install" in ARGS and not installed:
        sr.install(rig)
        installed = True
    skirt = np.asarray(sr.skirt_vertices(body))
    rest_z = np.array([body.data.vertices[int(i)].co.z for i in skirt])
    solve = sr.solve if installed else None
    base = None
    if TAG != "before" and (sf.OUT / "skirt_before.npz").exists():
        base = np.load(sf.OUT / "skirt_before.npz")
        common, ia, ib = np.intersect1d(skirt, base["skirt_index"], return_indices=True)
        hem = rest_z[ia] < HEM_Z
    M = mt.SkirtMetrics(body, skirt, legs, O[sf.FEET], liner, supports=[O["Byzantine_Quilted_Cuirass"]])
    report = {"tag": TAG, "file": sf.rel(bpy.data.filepath), "installed": installed,
              "poses": meta["base_sha256"], "sources": meta["sources"], "states": {}}
    arrays = {"skirt_index": skirt, "skirt_rest": np.array([body.data.vertices[int(i)].co[:] for i in skirt])}
    for state, (_names, frames, info) in poses.items():
        rows, co_skirt, co_legs = [], [], []
        ts = time.time()
        skirt_poses = None
        if solve and not RAW and state in sf.CONTINUOUS:   # as baked: solved per frame, filtered over time
            cyclic = float(np.abs(frames[0] - frames[-1]).max()) < 1e-2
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
            co = M.skirt_co()
            r.update(mt.widths(co, sf.GAME_PPM))
            rows.append(r)
            co_skirt.append(co)
            co_legs.append(sf.world_co(legs))
        co_skirt, co_legs = np.array(co_skirt), np.array(co_legs)
        arrays[f"{state}::skirt"] = co_skirt.astype(np.float32)
        summary = mt.summarize([{k: v for k, v in r.items() if k != "stretch_where"} for r in rows])
        pairs = [(i, i + 1) for i in range(len(frames) - 1)]
        if info["loop"] and state not in sf.CONTINUOUS:
            pairs.append((len(frames) - 1, 0))
        jumps = mt.jumps(co_skirt, co_legs, pairs)
        summary["jump"] = {"worst": jumps["worst"], "moves_over_10mm": jumps["moves_over_10mm"]}
        if state in sf.CONTINUOUS and info["loop"]:
            summary["loop_seam_skirt_mm"] = float(np.linalg.norm(co_skirt[-1] - co_skirt[0], axis=1).max() * 1000)
            summary["loop_seam_trousers_mm"] = float(np.linalg.norm(co_legs[-1] - co_legs[0], axis=1).max() * 1000)
        if base is not None and f"{state}::skirt" in base.files:
            d = np.linalg.norm(co_skirt[:, ia] - base[f"{state}::skirt"][:, ib], axis=2) * 1000
            summary["vs_base_mm"] = {"max": float(d.max()), "mean": float(d.mean()), "hem_max": float(d[:, hem].max()),
                                     "hem_mean": float(d[:, hem].mean())}
            for key in ("g1_px", "g3_px"):
                bw = np.array([np.ptp(f[:, 0 if key == "g3_px" else 1]) for f in base[f"{state}::skirt"]]) * sf.GAME_PPM
                aw = np.array([r[key] for r in rows])
                summary["vs_base_mm"][f"wider_{key}"] = float((aw - bw).max())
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
        summary["frames"] = len(rows)
        report["states"][state] = {"summary": summary, "jump_pairs": jumps["pairs"], "frames": [
            {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in rows]}
        s = summary
        vb = s.get("vs_base_mm", {})
        sf.log(f"{TAG} {state:14s} n={len(rows):3d} low {s['skirt_low_mm']['min']:7.1f} "
               f"pairs {s['leg_pairs']['max']:4.0f} depth {s['leg_depth_mm']['max']:5.1f} "
               f"stretch {s['stretch_max']['max']:4.2f} ({s['stretch_mm_max']['max']:4.0f} mm) "
               f"sheet {s['sheet_cm2']['max']:6.1f} jump {s['jump']['worst']['excess_mm'] if s['jump']['worst'] else 0:6.1f} "
               f"hem-vs-base {vb.get('hem_max', 0):5.1f} wider {vb.get('wider_g1_px', 0):4.1f}/{vb.get('wider_g3_px', 0):4.1f} px "
               f"{time.time() - ts:.1f}s")
    sf.reset_pose(rig)
    if installed:
        sr.reset(rig)
    report["seconds"] = round(time.time() - t0, 1)
    sf.OUT.mkdir(parents=True, exist_ok=True)
    sf.write_json(sf.OUT / f"eval_{TAG}.json", report)
    np.savez_compressed(sf.OUT / f"skirt_{TAG}.npz", **arrays)
    sf.log("saved", sf.OUT / f"eval_{TAG}.json", report["seconds"], "s")


main()
