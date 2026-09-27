"""Fit Faolan's helmet (prepare_helmet.py, faolan_helmet.py) on the Sentinel's head, for look 2. Read only; writes
art/sentinel/gear/data/helmet_fit.json, which faolan_helmet.py reads.

The lead (2026-09-27): "Fit it on his own head: face showing, the nasal bar over the nose. Nothing of his head may
come through, and there must be no empty space."

- His head (CC0_Head_Only, every part but its stray vertices, sampled SPACING apart over its whole surface), eyes and
  eyebrows, in every POSES frame, brought into the head frame (HF, faolan_helmet.HF): the helmet is rigid on the head
  bone, and his jaw, neck and face move a little against it.
- The rim: for a placement (the rim's centre and its front's tilt) each head sample above the rim asks the rim's
  scale at its angle about the helmet's axis to keep it MARGIN inside the inner shell at its height; the rim's scale
  round the circle (k, 2 deg steps, the same on both sides) is the least smooth curve over what all samples ask. The
  helmet's height scale sz is k's mean, so the model keeps its proportions on average.
- The placement: the rim's front between BROW_ABOVE of his eyebrows' top, his eyebrows and eyes below it (his face
  shows); of all PLACES, the one whose rim stands least off his head round the circle (the mean gap between the
  band's lower edge and his head, within GAP_BAND above it), a tenth of the rim's height over his eyebrows added so
  that of near equals the lower sits.
- The nasal: turned about its top edge toward his face, the least turn that brings it within NASAL_MARGIN of his
  nose, which it then lies over; none if it is that close already.

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/sentinel/gear/fit_helmet.py -Tag fit_helmet
"""

import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "tools"))
import faolan_helmet as fh  # noqa: E402
import anim_cookbook as ac  # noqa: E402

MARGIN = 0.003                  # m between his head and the helmet's inner shell
NASAL_MARGIN = 0.003            # m between his nose and the nasal
SPACING = 0.0025                # m between samples on his head's surface
VOXEL = 0.0015                  # m: samples this close in HF (over the poses) count once
GAP_BAND = 0.010                # m above the rim where the gap is measured
BROW_ABOVE = (0.0, 0.010)       # m: the rim's front above his eyebrows' top
STEP_DEG = 2.0
SMOOTH_DEG = 6.0
PLACES = {"y": np.arange(-0.030, 0.0301, 0.004), "z_front": None, "pitch_deg": np.arange(-8.0, 12.01, 2.0)}
POSES = [("Sentinel_Idle_Shared", range(1, 17, 3)), ("Sentinel_Walk", range(1, 33, 4)), ("Sentinel_Run", range(1, 33, 4)),
         ("Sentinel_Standing_Rest", range(1, 16, 3)), ("Sentinel_Celebrate", range(1, 13, 2)),
         ("Sentinel_Melee", range(1, 13, 2))]


def surface(co, tr, keep):
    """Points over the triangles of the `keep` vertices, SPACING apart or closer, with the vertices themselves
    (art/vanguard/gear/fit_war_helmet.py's)."""
    co, tr = np.asarray(co), np.asarray(tr)
    mask = np.zeros(len(co), bool)
    mask[keep] = True
    tr = tr[mask[tr].all(axis=1)]
    a, b, c = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]
    longest = np.max([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)], axis=0)
    n = np.maximum(1, np.ceil(longest / SPACING)).astype(int)
    out = [co[keep]]
    for k in np.unique(n):
        sel = n == k
        ij = np.array([(i, j) for i in range(k + 1) for j in range(k + 1 - i)], float) / k
        out.append((a[sel][:, None, :] + ij[None, :, :1] * (b[sel] - a[sel])[:, None, :]
                    + ij[None, :, 1:] * (c[sel] - a[sel])[:, None, :]).reshape(-1, 3))
    return np.vstack(out)


def parts_of(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    stack.append(y)
        parts.append(comp)
    bm.free()
    return sorted(parts, key=len, reverse=True)


def head_samples(rig):
    """His head, eyes and eyebrows over POSES in HF: (all samples, eyebrows' samples, eyes' samples)."""
    scene = bpy.context.scene
    head = bpy.data.objects["CC0_Head_Only"]
    whole = [i for p in parts_of(head.data) if len(p) >= 10 for i in p]
    alls, brows, eyes = [], [], []
    for action, frames in POSES:
        ac.play(rig, bpy.data.actions[action])
        for f in frames:
            scene.frame_set(f)
            Hi = np.array(fh.head_frame(rig).inverted())
            co, tr = ac.world_mesh(head)
            pts = surface(co, tr, whole)
            b = ac.world_mesh(bpy.data.objects["CC0_Eyebrows"])[0]
            e = ac.world_mesh(bpy.data.objects["CC0_Eyes"])[0]
            to = lambda p: (np.hstack([p, np.ones((len(p), 1))]) @ Hi.T)[:, :3]   # noqa: E731
            alls.append(to(np.vstack([pts, b, e])))
            brows.append(to(b))
            eyes.append(to(e))
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()

    def unique(a):
        a = np.vstack(a)
        _u, first = np.unique(np.floor(a / VOXEL).astype(np.int64), axis=0, return_index=True)
        return a[np.sort(first)]
    return unique(alls), unique(brows), unique(eyes)


def inner_profile(me):
    """The inner shell's distance from the helmet's axis (model units) on a grid: angles every STEP_DEG, heights
    every 0.01 unit from the rim to its top. Returns (table [angle, height], heights)."""
    P = np.array([v.co[:] for v in me.vertices])
    parts = parts_of(me)
    outer, inner = parts[0], parts[1]
    if np.ptp(P[inner][:, 0]) > np.ptp(P[outer][:, 0]):
        outer, inner = inner, outer
    keep = set(inner)
    faces = [p.vertices[:] for p in me.polygons if all(v in keep for v in p.vertices)]
    tree = BVHTree.FromPolygons(P.tolist(), faces)
    heights = np.arange(0.0, P[inner][:, 2].max() - 0.02, 0.01)
    phis = np.arange(0.0, 360.0, STEP_DEG)
    table = np.zeros((len(phis), len(heights)))
    for i, phi in enumerate(phis):
        a = math.radians(phi)
        d = Vector((math.sin(a), -math.cos(a), 0.0))
        for j, z in enumerate(heights):
            hit = tree.ray_cast(Vector((0.0, 0.0, max(z, 0.002))), d, 5.0)
            table[i, j] = hit[3] if hit[0] is not None else np.nan
    # (a missed ray near the top: the last good value)
    for i in range(len(phis)):
        row = table[i]
        for j in range(1, len(row)):
            if np.isnan(row[j]):
                row[j] = row[j - 1]
    return table, heights


def smooth_over(need):
    """A smooth curve round the circle just over `need` (per STEP_DEG): the most over each SMOOTH_DEG either side,
    smoothed over about half that, then raised where it still falls short (a few smoothing passes, the last shortfall
    added)."""
    n = len(need)
    w = int(round(SMOOTH_DEG / STEP_DEG))
    idx = (np.arange(n)[:, None] + np.arange(-w, w + 1)[None, :]) % n
    k = need[idx].max(axis=1)
    sig = max(1.0, w / 2.0)
    half = int(math.ceil(3 * sig))
    ker = np.exp(-0.5 * (np.arange(-half, half + 1) / sig) ** 2)
    ker /= ker.sum()

    def smooth(v):
        return np.convolve(np.concatenate([v[-half:], v, v[:half]]), ker, mode="valid")
    k = smooth(k)
    for _ in range(3):
        k = smooth(np.maximum(k, need))
    return k + max(0.0, float((need - k).max()))


def rim_need(S, table, heights, sz):
    """For samples S (helmet frame, m): the scale each angle bin needs (m per unit) and the head's reach just above
    the rim per bin (m)."""
    n = table.shape[0]
    phi = fh.angle(S[:, 0], S[:, 1])
    r = np.hypot(S[:, 0], S[:, 1])
    z = S[:, 2]
    above = z > -MARGIN
    b = np.floor(phi / STEP_DEG).astype(int) % n
    hz = np.clip(np.maximum(z, 0.0) / sz, 0.0, heights[-1])
    j = np.minimum((hz / 0.01).astype(int), len(heights) - 2)
    t = hz / 0.01 - j
    rin = table[b, j] * (1 - t) + table[b, j + 1] * t
    need = np.zeros(n)
    np.maximum.at(need, b[above], (r[above] + MARGIN) / rin[above])
    reach = np.full(n, np.nan)
    band = (z >= 0.0) & (z <= GAP_BAND)
    tmp = np.zeros(n)
    np.maximum.at(tmp, b[band], r[band])
    has = np.zeros(n, bool)
    has[b[band]] = True
    reach[has] = tmp[has]
    return need, reach


def symmetric(v):
    """Both sides alike: each angle and its mirror (360 - angle) the larger of the two."""
    n = len(v)
    mirror = np.array([v[(-i) % n] for i in range(n)])
    return np.fmax(v, mirror)


def to_helmet(S, y, z0, pitch):
    """HF samples into the helmet frame (m, unscaled) for a placement."""
    M = np.array((Matrix.Translation((0.0, y, z0)) @ Matrix.Rotation(math.radians(-pitch), 4, "X")).inverted())
    return S @ M[:3, :3].T + M[:3, 3]


def main():
    t0 = time.time()
    rig = bpy.data.objects[fh.RIG]
    S, brows, eyes = head_samples(rig)
    print(f"## his head: {len(S)} samples in HF over {sum(len(list(f)) for _a, f in POSES)} frames ({time.time() - t0:.0f} s)",
          flush=True)
    me = fh.model()
    P = np.array([v.co[:] for v in me.vertices])
    table, heights = inner_profile(me)
    rim_in = table[:, 0]
    front_out = float(-P[(P[:, 2] > -0.005) & (P[:, 2] < 0.05) & (np.abs(P[:, 0]) < 0.05), 1].min())   # the band's front
    brow_top = float(brows[:, 2].max())
    # only what can meet the helmet: the head above the eyes' middle (the nasal is fitted after)
    S_top = S[S[:, 2] > float(eyes[:, 2].mean())]
    best = None
    rows = 0
    tried = []
    for pitch in PLACES["pitch_deg"]:
        for y in PLACES["y"]:
            for dz in np.arange(BROW_ABOVE[0], BROW_ABOVE[1] + 1e-9, 0.002):
                z_front = brow_top + dz
                sz = 0.14
                for _ in range(3):
                    # the rim's centre height from its front's: the front edge's radius is about k(0) * the band's front
                    z0 = z_front - sz * front_out * math.sin(math.radians(pitch))
                    Sh = to_helmet(S_top, y, z0, pitch)
                    need, reach = rim_need(Sh, table, heights, sz)
                    k = smooth_over(symmetric(need))
                    sz = float(k.mean())
                # his eyebrows and eyes under the rim
                Bh, Eh = to_helmet(brows, y, z0, pitch), to_helmet(eyes, y, z0, pitch)
                if Bh[:, 2].max() > 0.0 or Eh[:, 2].max() > -0.004:
                    continue
                gap = k * rim_in - reach
                # the least gap; of near equals the lower rim (a tenth of its height over his eyebrows added)
                score = float(np.nanmean(gap)) + 0.1 * dz
                rows += 1
                tried.append((score, float(pitch), float(y), 1000 * dz, float(np.nanmax(gap)), sz))
                if best is None or score < best["score"]:
                    best = {"score": score, "pitch": float(pitch), "y": float(y), "z0": float(z0), "z_front": z_front,
                            "sz": sz, "k": k, "need": need, "gap": gap}
    assert best is not None, "no placement keeps his eyes and eyebrows under the rim"
    for score, pitch, y, dz_mm, worst, sz in sorted(tried)[:8]:
        print(f"##   mean gap {1000 * score:.1f} mm (most {1000 * worst:.1f}): pitch {pitch:+.0f} deg, y {y:+.3f}, "
              f"rim front {dz_mm:.0f} mm above his eyebrows, sz {sz:.4f}")
    print(f"## {rows} placements; best: pitch {best['pitch']:+.1f} deg, centre y {best['y']:+.3f} z {best['z0']:.4f}, "
          f"rim front {1000 * (best['z_front'] - brow_top):.1f} mm above his eyebrows, sz {best['sz']:.4f}, mean gap "
          f"{1000 * best['score']:.1f} mm ({time.time() - t0:.0f} s)", flush=True)
    f = {"k": [round(float(v), 6) for v in best["k"]], "sz": round(best["sz"], 6),
         "centre_hf_m": [0.0, round(best["y"], 5), round(best["z0"], 5)], "pitch_deg": best["pitch"]}
    # the nasal: its triangles against the head's samples below the rim, turned toward his face in 0.25 deg steps
    Sh_all = to_helmet(S, best["y"], best["z0"], best["pitch"])
    nm = fh.nasal_mask(P)
    tris = [p.vertices[:] for p in me.polygons if any(nm[i] for i in p.vertices)]
    base = fh.deform(P, f)
    top = base[nm][base[nm][:, 2].argmax()]
    inner_y = float(base[nm & (P[:, 2] > -0.06), 1].max())           # the bar's inner face at its top
    pivot = [inner_y, float(top[2])]
    near = Sh_all[(Sh_all[:, 2] < 0.01) & (np.abs(Sh_all[:, 0]) < 0.04) & (Sh_all[:, 1] < inner_y + 0.03)]

    def clearance(bend):
        g = dict(f, nasal={"bend_deg": bend, "pivot_m": pivot})
        Q = fh.deform(P, g)
        tree = BVHTree.FromPolygons(Q.tolist(), tris)
        best_d = 9.0
        for p in near:
            hit = tree.find_nearest(Vector(p), 0.05)
            if hit[0] is not None:
                best_d = min(best_d, hit[3])
        return best_d
    c0 = clearance(0.0)
    bend = 0.0
    if c0 > NASAL_MARGIN + 0.002:
        b = 0.0
        while b < 30.0:
            c = clearance(b + 0.25)
            if c < NASAL_MARGIN:
                break
            b += 0.25
        bend = b
    elif c0 < NASAL_MARGIN:
        b = 0.0
        while b > -30.0 and clearance(b) < NASAL_MARGIN:
            b -= 0.25
        bend = b
    f["nasal"] = {"bend_deg": bend, "pivot_m": [round(v, 5) for v in pivot]}
    c1 = clearance(bend)
    print(f"## nasal: {1000 * c0:.1f} mm off his nose as modelled; turned {bend:+.2f} deg: {1000 * c1:.1f} mm", flush=True)
    # the record
    Q = fh.deform(P, f)
    tree = BVHTree.FromPolygons(Q.tolist(), [p.vertices[:] for p in me.polygons])
    least = 9.0
    for p in Sh_all[Sh_all[:, 2] > -0.10]:
        hit = tree.find_nearest(Vector(p), 0.03)
        if hit[0] is not None:
            least = min(least, hit[3])
    gap = best["gap"]
    ang = np.arange(0.0, 360.0, STEP_DEG)
    sides = (ang >= 45) & (ang <= 315)
    Bh = to_helmet(brows, best["y"], best["z0"], best["pitch"])
    nas = Q[nm]
    ridge = Sh_all[(np.abs(Sh_all[:, 0]) < 0.008) & (Sh_all[:, 2] < 0.0)]
    tip = ridge[ridge[:, 1].argmin()]
    report = dict(f)
    report.update({
        "note": "fit_helmet.py: the rim's scale k (m per model unit) every 2 deg from his front (0) toward his left (90); "
                "sz the height scale; the rim's centre in HF (the Head bone's frame, x his left, y back, z up) and its "
                "front's tilt up; the nasal turned about its top edge toward his face",
        "margin_m": MARGIN, "nasal_margin_m": NASAL_MARGIN, "spacing_m": SPACING, "frames": sum(len(list(fr)) for _a, fr in POSES),
        "head_samples": int(len(S)),
        "least_clearance_mm": round(least * 1000, 2),
        "nasal_clearance_mm": {"as_modelled": round(c0 * 1000, 2), "fitted": round(c1 * 1000, 2)},
        "rim_gap_mm": {"mean": round(float(np.nanmean(gap)) * 1000, 1), "max": round(float(np.nanmax(gap)) * 1000, 1),
                       "sides_and_back_mean": round(float(np.nanmean(gap[sides])) * 1000, 1),
                       "front_mean": round(float(np.nanmean(gap[~sides])) * 1000, 1),
                       "every_10_deg": [None if np.isnan(g) else round(float(g) * 1000, 1) for g in gap[::5]]},
        "rim_front_above_eyebrows_mm": round((best["z_front"] - brow_top) * 1000, 1),
        "eyebrows_top_below_rim_mm": round(-float(Bh[:, 2].max()) * 1000, 1),
        "k_range": [round(float(best["k"].min()), 5), round(float(best["k"].max()), 5)],
        "size_m": {"width": round(float(np.ptp(Q[:, 0])), 4), "depth_without_nasal": round(float(np.ptp(Q[~nm, 1])), 4),
                   "rim_to_point": round(float(Q[:, 2].max()), 4)},
        "nasal_tip_m": [round(float(v), 4) for v in nas[nas[:, 2].argmin()]],
        "nose_tip_m": [round(float(v), 4) for v in tip],
    })
    out = HERE / "data" / "helmet_fit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", out)
    for key in ("centre_hf_m", "pitch_deg", "sz", "k_range", "least_clearance_mm", "nasal_clearance_mm", "rim_gap_mm",
                "rim_front_above_eyebrows_mm", "eyebrows_top_below_rim_mm", "size_m", "nasal_tip_m", "nose_tip_m"):
        print(f"## {key}: {json.dumps(report[key])}")


main()
