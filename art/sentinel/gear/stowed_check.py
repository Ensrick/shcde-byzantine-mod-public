"""Look 2 in the shared motions (look2_stowed.py) checked. Read only: no .blend is saved.

  pin     on art/sentinel/Sentinel_Actions.blend: the helmet, its skirt, the hip quiver and its strap as dress() makes
          them, at rest, to _work/stowed_check/actions.json
  ladder  on art/outfits/outfit_sentinel.blend, the scene set up as unit_sentinel_motions.py sets it up for a render:
  dig     the same four made by look2_stowed against actions.json (armature space at rest, and the skin's weights);
          then every phase of the climb and the fall, or of the dig: the skirt's and the helmet's crossings (triangle
          pairs) with his body and the kit (the shield, the slung bow and string, the quiver and its strap, the dig's
          shovel), the quiver's, the strap's with his arms, his arms into his head or helmet, and the lowest point of
          the helmet, skirt and quiver against the ground; to _work/stowed_check/<group>.json

  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
      -Script art/sentinel/gear/stowed_check.py -Tag stowed_pin -ScriptArgs pin
  pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/outfits/outfit_sentinel.blend \
      -Script art/sentinel/gear/stowed_check.py -Tag stowed_ladder -ScriptArgs ladder     (or dig)
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
MODE = next((a for a in ("pin", "ladder", "dig") if a in sys.argv), "ladder")
sys.argv = [a for a in sys.argv if a not in ("pin", "ladder", "dig")]    # (the builders read their unit after "--")
sys.path[:0] = [str(REPO / "runtime" / "preview" / "tools"), str(REPO / "art" / "hoplite" / "actions"),
                str(REPO / "art" / "hoplite" / "sprites"), str(REPO / "art" / "tools"), str(HERE)]
import sentinel_gear as sg  # noqa: E402
import faolan_helmet as fh  # noqa: E402
import hip_quiver as hq  # noqa: E402
import look2_stowed  # noqa: E402
import anim_cookbook as ac  # noqa: E402

OUT = HERE.parent / "_work" / "stowed_check"
BODY = ["Male_Peasant_Body", "Male_Peasant_Arms", "Male_Peasant_Legs", "Male_Peasant_Feet", "Byzantine_Quilted_Cuirass",
        "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R", "Byzantine_Mail_Gorget",
        "Byzantine_Mail_Front_Slit_Liner", "CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows"]
ARMS = ["Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R"]
BLOCKS = {"ladder": [("ladder_climb", range(1, 13)), ("ladder_fall", range(1, 9))], "dig": [("dig", range(1, 17))]}
KIT = {}


def tree(obj):
    co, tr = ac.world_mesh(obj)
    return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True), co


def pairs(a, others):
    ta = tree(a)[0]
    out = {}
    for o in others:
        if o is None or o is a or o.hide_render:
            continue
        n = len(ta.overlap(tree(o)[0]))
        if n:
            out[o.name] = n
    return out


def strap_pairs(strap, others):
    """pairs() for the strap, each crossing named by where along it it is: "front" from the case's upper end up his
    front to the top of his left shoulder, "back" from there down his back (the strap's rings run in that order)."""
    co, tr = ac.world_mesh(strap)
    ts = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
    rings = len(co) // 4
    top = int(np.argmax(co[::4, 2]))                  # the ring over his shoulder, highest of all
    out = {}
    for o in others:
        if o is None or o.hide_render:
            continue
        for i, _j in ts.overlap(tree(o)[0]):
            side = "front" if min(tr[i]) // 4 <= top else "back"
            key = f"{o.name} {side}"
            out[key] = out.get(key, 0) + 1
    return out if rings else {}


def parts():
    """The helmet, the skirt, the hip quiver and its strap."""
    quiver = KIT.get("hip_quiver") or KIT.get("quiver") or bpy.data.objects.get(hq.QUIVER)
    return {"helmet": bpy.data.objects[fh.NAME], "skirt": bpy.data.objects[fh.SKIRT_NAME], "quiver": quiver,
            "strap": bpy.data.objects[hq.STRAP_NAME]}


def at_rest_record():
    """Each part at rest in armature space (its evaluated vertices) and its skin's weights."""
    rig = bpy.data.objects[fh.RIG]
    back = look2_stowed.at_rest(rig)
    Winv = np.array(rig.matrix_world.inverted())
    out = {}
    for key, obj in parts().items():
        co, _tr = ac.world_mesh(obj)
        co = co @ Winv[:3, :3].T + Winv[:3, 3]
        names = {g.index: g.name for g in obj.vertex_groups}
        weights = [{names[g.group]: round(g.weight, 6) for g in v.groups} for v in obj.data.vertices]
        out[key] = {"name": obj.name, "mesh": obj.data.name, "parent_bone": obj.parent_bone,
                    "co": np.round(co, 6).tolist(), "weights": weights if names else None}
    back()
    return out


def compare(mine, theirs):
    """The helmet and skirt should be the actions file's; the quiver hangs at the motion's place, and the strap is
    laid from it (so its part over his shoulders, 0.25 m or more from the case, should be the same)."""
    out = {}
    for key, a in theirs.items():
        b = mine[key]
        ca, cb = np.array(a["co"]), np.array(b["co"])
        row = {"vertices": [len(ca), len(cb)], "parent_bone": [a["parent_bone"], b["parent_bone"]]}
        if ca.shape == cb.shape:
            row["max_mm"] = round(float(np.abs(ca - cb).max()) * 1000, 4)
        if key == "strap":                           # each of its points 0.25 m or more from the case: the nearest
            q = np.array(theirs["quiver"]["co"]).mean(axis=0)       # of ours
            far = ca[np.linalg.norm(ca - q, axis=1) > 0.25]
            d = np.sqrt(((far[:, None, :] - cb[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
            row["away_from_case_max_mm"] = round(float(d.max()) * 1000, 4)
        if key == "quiver":
            row["centre_moved_mm"] = round(float(np.linalg.norm(ca.mean(axis=0) - cb.mean(axis=0))) * 1000, 1)
        if a["weights"] is not None and b["weights"] is not None and len(a["weights"]) == len(b["weights"]):
            row["weights_max"] = round(max((abs(wa.get(n, 0.0) - wb.get(n, 0.0)) for wa, wb in zip(a["weights"], b["weights"])
                                            for n in set(wa) | set(wb)), default=0.0), 6)
        out[key] = row
    return out


def lowest_mm(obj):
    import b1_common as b1
    return round((float(tree(obj)[1][:, 2].min()) - b1.GROUND_Z) * 1000, 1)


def wrap_dress_stowed():
    """sentinel_gear.dress_stowed (which calls look2_stowed in look 2) with the kit kept for the checks."""
    plain = sg.dress_stowed

    def dress_stowed(kit):
        done = plain(kit)
        KIT.clear()
        KIT.update(kit)
        return done
    sg.dress_stowed = dress_stowed


def motions():
    import unit_sentinel_motions as usm
    wrap_dress_stowed()
    posing = usm.Posing()
    first = BLOCKS[MODE][0][0]
    posing.pose(first, 1, False)                       # the scene set up, the kit stowed
    mine = at_rest_record()
    theirs = json.loads((OUT / "actions.json").read_text(encoding="utf-8"))
    report = {"kit": {k: o.name for k, o in KIT.items()}, "same_as_actions_file": compare(mine, theirs)}
    print("## against Sentinel_Actions.blend's", json.dumps(report["same_as_actions_file"]), flush=True)
    body = [bpy.data.objects.get(n) for n in BODY]
    shovel = [o for o in bpy.data.objects if "shovel" in o.name.lower() and o.type == "MESH" and o.users_scene]
    for block, phases in BLOCKS[MODE]:
        rows = []
        for p in phases:
            posing.pose(block, p, False)
            bpy.context.view_layer.update()
            pt = parts()
            kit = [o for k, o in KIT.items() if k not in ("hip_quiver", "quiver")] + shovel
            row = {"phase": p,
                   "skirt": pairs(pt["skirt"], body + kit + [pt["quiver"], pt["strap"]]),
                   "helmet": pairs(pt["helmet"], body[:9] + kit + [pt["quiver"]]),
                   "quiver": pairs(pt["quiver"], body + kit),
                   "strap": strap_pairs(pt["strap"], [bpy.data.objects[n] for n in ARMS] + kit),
                   "arms_head": sum(sum(pairs(bpy.data.objects[a], [bpy.data.objects[n] for n in (
                       "CC0_Head_Only", "CC0_Eyes", "CC0_Eyebrows")]).values()) for a in ARMS),
                   "arms_helmet": sum(sum(pairs(bpy.data.objects[a], [pt["helmet"]]).values()) for a in ARMS),
                   "lowest_mm": {k: lowest_mm(o) for k, o in pt.items()}}
            rows.append(row)
            print(f"## {block} {p}: skirt {row['skirt']} helmet {row['helmet']} quiver {row['quiver']} strap {row['strap']} "
                  f"arms into head {row['arms_head']}, helmet {row['arms_helmet']}; lowest {row['lowest_mm']}", flush=True)
        report[block] = rows
    return report


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if MODE == "pin":
        assert sg.LOOK == "2", "look 2 only"
        sg.dress()
        (OUT / "actions.json").write_text(json.dumps(at_rest_record()), encoding="utf-8")
        print("## pinned the actions file's look 2 parts", flush=True)
        return
    report = motions()
    (OUT / f"{MODE}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", OUT / f"{MODE}.json", flush=True)


if __name__ == "__main__":
    main()
