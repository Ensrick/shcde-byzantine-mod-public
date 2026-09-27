"""Fit the PolyNex war helmet (war_helmet.py) on the Vanguard's head bone: the smallest uniform scale, and the place
near his helmet's own (the brim band's centre where his bowl's rim is centred), at which no part of it comes nearer
than MARGIN to his head (CC0_Head_Only: his face with his nose and chin under the visor, the back of his skull, his
jaw and neck; its stray single vertices left out), his eyes or his eyebrows, in any of POSES.

His head is sampled over its whole surface, not only at its vertices (SPACING apart on every triangle), so the
visor's flat plate cannot pass through a large triangle of his face unseen. The helmet is rigid on the head bone, so
each pose's samples are brought into the bone's frame and the fit clears them all at once (his jaw and neck move
against the bone). Candidates are tried from the smallest scale, and at each scale from the least move; the first
that clears everything is the fit. The outfit is measured for the record in each pose.

Writes art/vanguard/gear/war_helmet_fit.json, which war_helmet.install reads.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/fit_war_helmet.py
"""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402
import gear_kit as gk  # noqa: E402
import vanguard_gear  # noqa: E402
import war_helmet  # noqa: E402

MARGIN = 0.004                 # m between his face or skull and the helmet
SPACING = 0.0025               # m between the samples on his head's surface
VOXEL = 0.0015                 # m: samples this close in the head bone's frame (over the poses) count once
SCALES = np.arange(1.30, 2.21, 0.02)
UPS = np.arange(-0.04, 0.0401, 0.005)          # m along the head bone's +Y (up the neck to the crown)
FORWARDS = np.arange(-0.04, 0.0401, 0.005)     # m along the bone's +Z (out of his face)
POSES = (("idle A01", "Vanguard_Idle_Javelin", 1), ("walk 04", "Vanguard_Walk_Javelin", 9),
         ("throw 12", "Vanguard_Throw", 12), ("throw 20", "Vanguard_Throw", 20),
         ("thrust 12", "Vanguard_Sword_Thrust", 12), ("death back 14", "Vanguard_Death_Back", 14))


def parts_of(obj):
    """The evaluated mesh's loose parts as lists of vertex indices, largest first."""
    co, tr = gk.world_mesh(obj)
    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in co]
    bm.verts.index_update()
    for t in tr:
        try:
            bm.faces.new([verts[i] for i in t])
        except ValueError:
            pass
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
    return co, tr, sorted(parts, key=len, reverse=True)


def tree(co, tr, keep=None):
    tr = np.asarray(tr)
    if keep is not None:
        mask = np.zeros(len(co), bool)
        mask[keep] = True
        tr = tr[mask[tr].all(axis=1)]
    return BVHTree.FromPolygons(np.asarray(co).tolist(), tr.tolist(), all_triangles=True)


def surface(co, tr, keep):
    """Points over the triangles of the `keep` vertices, SPACING apart or closer, with the vertices themselves."""
    co, tr = np.asarray(co), np.asarray(tr)
    mask = np.zeros(len(co), bool)
    mask[keep] = True
    tr = tr[mask[tr].all(axis=1)]
    a, b, cc = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]
    longest = np.max([np.linalg.norm(b - a, axis=1), np.linalg.norm(cc - b, axis=1), np.linalg.norm(a - cc, axis=1)], axis=0)
    n = np.maximum(1, np.ceil(longest / SPACING)).astype(int)
    out = [co[keep]]
    for k in np.unique(n):
        sel = n == k
        ij = np.array([(i, j) for i in range(k + 1) for j in range(k + 1 - i)], float) / k
        out.append((a[sel][:, None, :] + ij[None, :, :1] * (b[sel] - a[sel])[:, None, :]
                    + ij[None, :, 1:] * (cc[sel] - a[sel])[:, None, :]).reshape(-1, 3))
    return np.vstack(out)


def clearance(helmet_tree, points):
    """The least distance (m) from `points` to the helmet's surface."""
    best = 9.0
    for p in points:
        hit = helmet_tree.find_nearest(Vector(p), 0.05)
        if hit[0] is not None:
            best = min(best, hit[3])
    return best


def main():
    scene = bpy.context.scene
    vanguard_gear.install("sample")
    rig, bone = c.RIG, c.RIG.pose.bones[war_helmet.BONE]
    c.ac.play(rig, bpy.data.actions["Vanguard_Idle_Javelin"])
    c.ac.play(c.JAVELIN, bpy.data.actions["Vanguard_Idle_Javelin_Javelin_Path"])
    scene.frame_set(1)
    head = bpy.data.objects["CC0_Head_Only"]
    H = rig.matrix_world @ bone.matrix
    Hi = H.inverted()
    assert abs(H.to_scale().length - 3 ** 0.5) < 1e-4, H.to_scale()      # the bone frame is unscaled
    # his helmet's bowl rim, in the bone's frame: where the war helmet's brim band goes
    old = bpy.data.objects[war_helmet.HELMET]
    oco, _otr = gk.world_mesh(old)
    bowl = sorted({v for p in old.data.polygons if old.data.materials[p.material_index].name == "Sol_Vanguard_Helmet"
                   for v in p.vertices})
    bw = np.array(oco)[bowl]
    rim = bw[bw[:, 2] < bw[:, 2].min() + 0.012]
    rim_bone = Hi @ Vector(rim.mean(axis=0).tolist())
    # his head (every part of the head mesh but its stray single vertices), eyes and eyebrows, sampled in each pose
    # and brought into the head bone's frame
    _co, _tr, parts = parts_of(head)
    whole = [i for p in parts if len(p) >= 10 for i in p]
    samples, per_pose = [], {}
    for label, action, frame in POSES:
        c.ac.play(rig, bpy.data.actions[action])
        scene.frame_set(frame)
        Hp = np.array((rig.matrix_world @ bone.matrix).inverted())
        co, tr = gk.world_mesh(head)
        pts = [surface(co, tr, whole)]
        for name in ("CC0_Eyes", "CC0_Eyebrows"):
            eco, _etr = gk.world_mesh(bpy.data.objects[name])
            pts.append(np.asarray(eco))
        pts = np.vstack(pts)
        per_pose[label] = pts
        samples.append((np.hstack([pts, np.ones((len(pts), 1))]) @ Hp.T)[:, :3])
    samples = np.vstack(samples)
    _u, first = np.unique(np.floor(samples / VOXEL).astype(np.int64), axis=0, return_index=True)
    skin_bone = samples[np.sort(first)]
    print(f"## his head: {len(samples)} samples over {len(POSES)} poses, {len(skin_bone)} in the bone's frame")
    # the helmet's surface in its own (model) frame, once; a candidate brings the samples into that frame, where
    # distances are the world's divided by the scale
    obj = war_helmet.install(1.0, tuple(rim_bone))
    me = war_helmet.model()
    model_tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
    R = np.array(war_helmet.MODEL_TO_BONE)
    cands = sorted((float(s), abs(float(up)) + abs(float(fwd)), float(up), float(fwd))
                   for s in SCALES for up in UPS for fwd in FORWARDS)
    recent, best, tested = [], None, 0
    for s, _d, up, fwd in cands:
        tested += 1
        offset = np.array(rim_bone) + np.array((0.0, up, fwd))
        q = (skin_bone - offset) @ R / s
        hit_at = None
        for i in recent + list(range(len(q))):
            if model_tree.find_nearest(Vector(q[i].tolist()), MARGIN / s)[0] is not None:
                hit_at = i
                break
        if hit_at is None:
            best = (s, up, fwd)
            break
        if hit_at not in recent:
            recent = [hit_at] + recent[:63]
    assert best is not None, "no fit up to the largest scale"
    s, up, fwd = best
    offset = rim_bone + Vector((0.0, up, fwd))
    # the record over the poses: his head (every sample), and the outfit
    outfit = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name.startswith(
        ("Byzantine_Mail", "Sol_Lamellar", "Byzantine_Padded", "Male_Peasant_Body"))]
    rows = {}
    for label, action, frame in POSES:
        c.ac.play(rig, bpy.data.actions[action])
        scene.frame_set(frame)
        war_helmet.place(obj, s, tuple(offset))
        hco, htr = gk.world_mesh(obj)
        ht = tree(hco, htr)
        co, tr = gk.world_mesh(head)
        row = {"head_clearance_mm": round(clearance(ht, per_pose[label]) * 1000, 1),
               "head_crossing_pairs": len(ht.overlap(tree(co, tr, whole)))}
        for o in outfit:
            oco, otr = gk.world_mesh(o)
            n = len(ht.overlap(tree(oco, otr)))
            if n:
                row.setdefault("outfit_crossing_pairs", {})[o.name] = n
        rows[label] = row
    c.ac.play(rig, bpy.data.actions["Vanguard_Idle_Javelin"])
    scene.frame_set(1)
    war_helmet.place(obj, s, tuple(offset))
    size = np.ptp(np.asarray(gk.world_mesh(obj)[0]), axis=0)
    report = {"scale": round(s, 4), "offset_m": [round(v, 5) for v in offset],
              "bone": war_helmet.BONE, "margin_m": MARGIN, "spacing_m": SPACING,
              "placed": "the brim band's centre at his bowl's rim centre, moved %.3f m up and %.3f m forward"
                        % (up + 0.0, fwd + 0.0),
              "rim_centre_bone_m": [round(v, 5) for v in rim_bone],
              "head_clearance_mm_at_idle": rows["idle A01"]["head_clearance_mm"],
              "head_clearance_mm_least": min(r["head_clearance_mm"] for r in rows.values()),
              "size_m_at_idle": [round(float(v), 4) for v in size],
              "head_samples_in_bone_frame": len(skin_bone), "candidates_tested": tested, "per_pose": rows}
    (HERE / "war_helmet_fit.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## fit", json.dumps(report))


main()
