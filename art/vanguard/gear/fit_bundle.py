"""The shield-hand bundle's new socket (the lead, 2026-09-27: "Move the bundle's socket so the spares clear the
board, the sleeve and each other"), for mypPi's kite shield (shield.py) and the sulitsa with its grip binding.

Sol's socket (attachment_frames_vanguard.json, left_palm_javelin_bundle) stood the spares just in front of the
wrist, against the old flat board. The new shield is curved: its board runs 10 mm behind the arm socket's
plane at the middle and 56 mm behind it at the edges, so there the spares ran through the board and the
padded sleeve. A grid search (every place and direction of the row of three slots, 33 mm apart, the shafts
along the shield's height, upright or tilted 8 degrees either way, over 13 poses of the idle, walk, run and
throw) found:
  - no place between the board and the sleeve: the sleeve reaches the board;
  - no place in the curled left fist: it sits so close to his body that spares in it cross his legs in the
    stride and his helmet in the throw;
  - room beyond the wrist, behind the board's edge. PLACE is the place there nearest the fist: the row
    runs from the back of his hand (slot B, about 25 mm off it) out to the board's edge (slot C), 12 cm
    behind the board;
  - one exception everywhere: in Sol's throw's follow-through (phases 24-30) the shield presses against his
    side, and every place behind it meets his hip. The best place anywhere keeps 10 mm less than a shaft's
    radius off it; PLACE keeps 12.6 mm less (the shaft's axis on the hip's surface).
The three slots are the bundle's: A, the middle (Sol's throw took its javelin from it; the rebuilt throw,
kits.throw_action, starts with it in the right hand, so A is no longer shown), and B and C 33 mm either side
(sulitsa.SPREAD), the spares.

Writes art/vanguard/gear/bundle_socket.json: the socket in the left hand's frame (the frames file's form),
where PLACE came from, and the spares' (B and C) clearance to the board, the left sleeve, the forearm, the body
and the hand over the idle, walk, run and the rebuilt throw (javelin kits). kits.py puts the spares on it for
every render.

  blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend \
      --python art/vanguard/gear/fit_bundle.py
"""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import core_common as c  # noqa: E402  (puts art/tools on the path)
import gear_kit as gk  # noqa: E402
import magpie  # noqa: E402
import shield  # noqa: E402
import sulitsa  # noqa: E402

OUT = HERE / "bundle_socket.json"
# in the kite shield's frame (X across the board, Y out of its face, Z up) at the idle's first pose: the middle
# slot's grip, the direction from C to B (the bundle's +X) in the XY plane from X, and the shafts along Z
PLACE = {"centre_m": (0.250, -0.120, 0.013), "row_deg": 230.0}
SLOTS = {"A": 0.0, "B": 0.033, "C": -0.033}
# the shaft's radius along it: the grip binding (prepare_sulitsa.BINDING) and the shaft
RADIUS = ((-0.060, 0.056, 0.0155), 0.0127)
ALONG = np.arange(-0.74, 0.94, 0.02)
POSES = ([("idle", "Vanguard_Idle_Javelin", f) for f in range(1, 33, 2)]
         + [("walk", "Vanguard_Walk_Javelin", f) for f in range(1, 34, 2)]
         + [("run", "Vanguard_Run_Javelin", f) for f in range(1, 34, 2)]
         + [("throw", "Vanguard_Throw", f) for f in range(1, 33)])
DIGITS = ("hand", "thumb", "index", "middle", "ring", "pinky")


def radius(z):
    lo, hi, r = RADIUS[0]
    return r if lo <= z <= hi else RADIUS[1]


def placed(shield):
    """The new bundle frame in the world: PLACE in the shield's frame now."""
    a = math.radians(PLACE["row_deg"])
    x, z = Vector((math.cos(a), math.sin(a), 0.0)), Vector((0.0, 0.0, 1.0))
    local = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    local.translation = PLACE["centre_m"]
    return shield.matrix_world @ local


def tree(objs, mask=None):
    cos, trs, base = [], [], 0
    for o in objs:
        co, tr = gk.world_mesh(o)
        if mask is not None:
            tr = tr[mask[tr].all(axis=1)]
        cos.append(co)
        trs.append(tr + base)
        base += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(trs).tolist(), all_triangles=True)


def clearance(obj, xoff, t):
    """Least (distance from the slot's axis to the surface - the shaft's radius there), mm."""
    m = obj.matrix_world
    best = 9.0
    for z in ALONG:
        hit = t.find_nearest(m @ Vector((xoff, 0.0, float(z))), 0.3)
        if hit[0] is not None:
            best = min(best, hit[3] - radius(float(z)))
    return round(best * 1000, 1)


def main():
    scene = bpy.context.scene
    sulitsa.install(), magpie.install(), shield.install("sample")      # the models, the spares on Sol's socket
    import kits
    kits.throw_action()                            # the rebuilt throw (the spares are left on Sol's socket here)
    rig, hand = c.RIG, c.RIG.pose.bones["hand_l"]
    c.ac.play(rig, bpy.data.actions["Vanguard_Idle_Javelin"])
    c.ac.play(c.JAVELIN, bpy.data.actions["Vanguard_Idle_Javelin_Javelin_Path"])
    c.gear("javelin")
    scene.frame_set(1)
    new = placed(c.SHIELD)
    old = c.SPARES[0].matrix_world.copy()
    scale = old.to_scale()
    want = Matrix.LocRotScale(new.translation, new.to_quaternion(), scale)
    local = (rig.matrix_world @ hand.matrix).inverted() @ want
    for s in c.SPARES:
        s.matrix_basis = (s.matrix_world @ s.matrix_basis.inverted()).inverted() @ want
    bpy.context.view_layer.update()

    arms = bpy.data.objects["Male_Peasant_Arms"]
    names = {g.index: g.name for g in arms.vertex_groups}
    heavy = [names.get(max(v.groups, key=lambda e: e.weight).group, "") if len(v.groups) else ""
             for v in arms.data.vertices]
    arm_l = np.array([h.endswith("_l") and h.split("_")[0] not in DIGITS for h in heavy])
    hand_l = np.array([h.endswith("_l") and h.split("_")[0] in DIGITS for h in heavy])
    sleeve = bpy.data.objects["Byzantine_Padded_Sleeve_L"]
    skip = {c.SHIELD.name, arms.name, sleeve.name, c.JAVELIN.name, c.SWORD.name, *(s.name for s in c.SPARES)}
    body = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and o.name not in skip
            and o.name != "Ground" and not o.name.startswith(("Vanguard_Death", "SM_", "Vanguard_Kite_Shield_Melee"))]
    rows, worst = {}, {}
    for state, action, f in POSES:
        c.ac.play(rig, bpy.data.actions[action])
        scene.frame_set(f)
        trees = {"shield": tree([c.SHIELD]), "sleeve": tree([sleeve]), "forearm": tree([arms], arm_l),
                 "body": tree(body), "hand": tree([arms], hand_l)}
        row = {}
        for k, xoff in SLOTS.items():
            if k == "A":
                continue                                  # no longer shown (the module's notes)
            row[k] = {name: clearance(c.SPARES[0], xoff, t) for name, t in trees.items()}
            for name, v in row[k].items():
                worst[name] = min(worst.get(name, 9e9), v)
        rows[f"{state} {f}"] = row
    report = {
        "socket": {"bone_role": "left_hand", "bone": "hand_l",
                   "description": "The spares' bundle by the shield hand, beyond the wrist behind the board's edge "
                                  "(art/vanguard/gear/fit_bundle.py); slot A its middle, B (by the hand) and C 33 mm "
                                  "either side along its X, the shafts along its Z.",
                   "translation_m": [round(v, 6) for v in local.translation],
                   "rotation_wxyz": [round(v, 7) for v in local.to_quaternion().normalized()],
                   "scale": [round(v, 5) for v in local.to_scale()]},
        "replaces": {"file": "art/vanguard/attachment_frames_vanguard.json", "entry": "left_palm_javelin_bundle",
                     **{k: c.FRAMES["body_sockets"]["left_palm_javelin_bundle"][k] for k in ("translation_m", "rotation_wxyz")}},
        "placement": {"frame": "the kite shield (shield.py) at the idle's first pose: X across the board, Y out of "
                               "its face, Z up", **{k: list(v) if isinstance(v, tuple) else v for k, v in PLACE.items()},
                      "slots_m": SLOTS, "moved_m": round((want.translation - old.translation).length, 4),
                      "turned_deg": round(math.degrees(old.to_quaternion().rotation_difference(want.to_quaternion()).angle), 1)},
        "clearance": "mm from each slot's axis to the nearest surface less the shaft's radius there (15.5 mm on "
                     "the grip binding, 12.7 mm elsewhere); negative is a crossing. The hand holds them, so it "
                     "crosses them.",
        "worst_mm": worst,
        "per_pose_mm": rows}
    if OUT.exists():
        n = 1
        while OUT.with_name(f"{OUT.name}.bak.v{n}").exists():
            n += 1
        OUT.rename(OUT.with_name(f"{OUT.name}.bak.v{n}"))
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## socket", json.dumps(report["socket"]))
    print("## moved", report["placement"]["moved_m"], "m, turned", report["placement"]["turned_deg"], "deg")
    print("## worst clearance (mm)", json.dumps(worst))
    print("## wrote", OUT)


main()
