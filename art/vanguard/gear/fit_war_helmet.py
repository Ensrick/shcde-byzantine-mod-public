"""Fit the PolyNex war helmet (war_helmet.py) on the Vanguard's head bone: the smallest uniform scale, and the place
near his helmet's own (the brim band's centre where his bowl's rim is centred), at which no part of it passes into
his head (CC0_Head_Only: his face, the back of his skull, his jaw and neck; its stray single vertices left
out), his eyes and eyebrows, with a margin of MARGIN. The outfit is measured for the record, over the idle, walk,
throw, sword thrust and a death.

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
    # his helmet's bowl rim, in the bone's frame: where the war helmet's brim band goes
    old = bpy.data.objects[war_helmet.HELMET]
    oco, _otr = gk.world_mesh(old)
    bowl = sorted({v for p in old.data.polygons if old.data.materials[p.material_index].name == "Sol_Vanguard_Helmet"
                   for v in p.vertices})
    bw = np.array(oco)[bowl]
    rim = bw[bw[:, 2] < bw[:, 2].min() + 0.012]
    rim_bone = Hi @ Vector(rim.mean(axis=0).tolist())
    # his head: every part of the head mesh but its stray single vertices, and his eyes and eyebrows
    co, tr, parts = parts_of(head)
    whole = [i for p in parts if len(p) >= 10 for i in p]
    skin = [np.asarray(co)[whole]]
    for name in ("CC0_Eyes", "CC0_Eyebrows"):
        eco, _etr = gk.world_mesh(bpy.data.objects[name])
        skin.append(np.asarray(eco))
    skin = np.vstack(skin)
    obj = war_helmet.install(1.0, tuple(rim_bone))
    # the helmet's surface in its own (model) frame, once; each candidate brings his skin into that frame, where
    # distances are the world's divided by the scale
    me = war_helmet.model()
    mco = [v.co.copy() for v in me.vertices]
    model_tree = BVHTree.FromPolygons(mco, [p.vertices[:] for p in me.polygons])
    skin_h = np.hstack([skin, np.ones((len(skin), 1))])
    best, tested = None, 0
    for s in SCALES:
        for up in UPS:
            for fwd in FORWARDS:
                offset = rim_bone + Vector((0.0, float(up), float(fwd)))
                W = H @ war_helmet.local(float(s), tuple(offset))
                q = (np.array(W.inverted()) @ skin_h.T).T[:, :3]
                tested += 1
                gap = 9.0
                for p in q[::2]:
                    hit = model_tree.find_nearest(Vector(p.tolist()), MARGIN / s)
                    if hit[0] is not None:
                        gap = min(gap, hit[3] * s)
                        break
                if gap >= MARGIN:
                    cand = (float(s), abs(up) + abs(fwd), float(up), float(fwd))
                    if best is None or cand[:2] < best[:2]:
                        best = cand
        if best is not None and s > best[0] + 0.06:
            break
    assert best is not None, "no fit up to the largest scale"
    s, _d, up, fwd = best
    offset = rim_bone + Vector((0.0, up, fwd))
    war_helmet.place(obj, s, tuple(offset))
    hco, htr = gk.world_mesh(obj)
    gap = clearance(tree(hco, htr), skin)
    # the record over the poses: his head, and the outfit
    outfit = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name.startswith(
        ("Byzantine_Mail", "Sol_Lamellar", "Byzantine_Padded", "Male_Peasant_Body"))]
    rows = {}
    for label, action, frame in POSES:
        c.ac.play(rig, bpy.data.actions[action])
        scene.frame_set(frame)
        hco, htr = gk.world_mesh(obj)
        ht = tree(hco, htr)
        co, tr = gk.world_mesh(head)
        row = {"head_clearance_mm": round(clearance(ht, np.asarray(co)[whole][::2]) * 1000, 1),
               "head_crossing_pairs": len(ht.overlap(tree(co, tr, whole)))}
        for o in outfit:
            oco, otr = gk.world_mesh(o)
            n = len(ht.overlap(tree(oco, otr)))
            if n:
                row.setdefault("outfit_crossing_pairs", {})[o.name] = n
        rows[label] = row
    size = np.ptp(np.asarray(gk.world_mesh(obj)[0]), axis=0)
    report = {"scale": round(s, 4), "offset_m": [round(v, 5) for v in offset],
              "bone": war_helmet.BONE, "margin_m": MARGIN,
              "placed": "the brim band's centre at his bowl's rim centre, moved %.3f m up and %.3f m forward" % (up, fwd),
              "rim_centre_bone_m": [round(v, 5) for v in rim_bone],
              "head_clearance_mm_at_idle": round(gap * 1000, 1),
              "size_m_at_idle": [round(float(v), 4) for v in size],
              "candidates_tested": tested, "per_pose": rows}
    (HERE / "war_helmet_fit.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## fit", json.dumps(report))


main()
