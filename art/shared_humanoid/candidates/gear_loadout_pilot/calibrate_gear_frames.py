"""Write gear_frames.json (Sol's attachment-manifest schema v1) from the approved spearman.

Adds the body and prop sockets the swap demo needs beyond Sol's right_palm_shaft_grip:
  left_forearm_shield_strap  (left_forearm)  from the approved shield + fitted band
  upper_back_shield_sling    (upper_spine)   shield slung on the back, solved for clearance
  head_helmet_seat           (head)          from the approved fitted helmet
  shield_strap_center, helmet_seat, axe_haft_grip, mace_haft_grip   (prop sockets)
Frames follow Sol's spear convention: +Z = the item's long axis / up (towards the head of a
weapon), +Y = the face or edge. Run on the approved .blend; it saves nothing there.
"""
import json
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("SHCDE_REPO", Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "art" / "tools"))
import attachment_sockets as sockets  # noqa: E402
import gear_kit as gk  # noqa: E402

OUT = HERE / "out" / "gear"
OUT.mkdir(parents=True, exist_ok=True)
anatomy = json.loads((REPO / "art/hoplite/shared_spearman/anatomy_map.json").read_text(encoding="utf-8"))
sol = sockets.load_manifest(REPO / "art/shared_humanoid/candidates/attachment_socket_pilot/attachment_frames.json")
rig = bpy.data.objects[anatomy["rig"]]
assert not rig.animation_data or rig.animation_data.action is None
O = bpy.data.objects
shield, helmet = O["Byzantine_Left_Forearm_Shield"], O["Byzantine_Fitted_Helmet"]
rw = rig.matrix_world


def bone(role):
    return anatomy["roles"][role]["bone"]


# ---- shield on the forearm: strap point = forearm axis where it passes through the fitted band
band_co, _ = gk.world_mesh(O["Shield_Leather_Forearm_Band"])
band_center = Vector(band_co.mean(0))
fa, fb = rw @ rig.pose.bones["lowerarm_l"].head, rw @ rig.pose.bones["lowerarm_l"].tail
ab = fb - fa
strap_world = fa + ab * max(0.0, min(1.0, (band_center - fa).dot(ab) / ab.length_squared))
shield_rigid = gk.orthonormal(shield.matrix_world, "Z", "Y")          # approved placement, true shape
strap_mesh = shield_rigid.inverted() @ strap_world
L_shield = gk.frame(strap_mesh, (0, 0, 1), (0, -1, 0))                # +Z board up, +Y front face
F_shield = shield_rigid @ L_shield
forearm_local = gk.body_local_from_world(rig, bone("left_forearm"), F_shield)

# ---- helmet: seat 0.10 m up the Head bone (about eye level); +Z up, +Y the way the face looks
head = rig.pose.bones[bone("head")]
seat = rw @ (head.matrix @ Vector((0.0, 0.10, 0.0)))
F_helmet = gk.frame(seat, (0, 0, 1), (0, -1, 0))
L_helmet = gk.orthonormal(helmet.matrix_world, "Z", "Y").inverted() @ F_helmet
head_local = gk.body_local_from_world(rig, bone("head"), F_helmet)

# ---- back sling: board top at shoulder height, the bottom tilted out so the legs clear it in
# the walk. For each tilt the board is pushed out from the back until it clears at the standing
# pose (+10 mm); the smallest tilt that also clears sampled idle/walk/thrust frames wins.
shield_pts = [L_shield.inverted() @ v.co for v in shield.data.vertices]
tris = [tuple(p.vertices) for p in shield.data.polygons]
board_top = max(p.z for p in shield_pts)
strap_z = 1.46 - board_top
CLEAR = ("Male_Peasant_Body", "Byzantine_Quilted_Cuirass", "Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L",
         "Byzantine_Padded_Sleeve_R", "CC0_Head_Only", "Male_Peasant_Legs", "Male_Peasant_Feet")
trees = [gk.world_bvh(O[n]) for n in CLEAR]
hits = [t.ray_cast(Vector((0.0, 1.0, strap_z)), Vector((0.0, -1.0, 0.0)), 2.0) for t in trees[:2]]
surface = min((h for h in hits if h[0] is not None), key=lambda h: h[3])[0]
spine = rig.pose.bones[bone("upper_spine")]
st_inv = (rw @ spine.matrix).inverted()
standing_basis = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
samples = []                                                  # (label, spine world delta, body trees)
for name, step, last in (("Byzantine_Spear_Guard_Idle", 6, 60), ("Byzantine_Walk_Carry", 2, 32),
                         ("Byzantine_Spear_Underarm_Thrust", 3, 36)):
    act = bpy.data.actions[name]
    ad = rig.animation_data_create()
    ad.action, ad.action_slot = act, act.slots[0]
    for f in range(0, last + 1, step):
        bpy.context.scene.frame_set(f)
        samples.append((f"{name.split('_')[2]} f{f}", (rw @ spine.matrix) @ st_inv, [gk.world_bvh(O[n]) for n in CLEAR]))
rig.animation_data_clear()
for pb in rig.pose.bones:
    pb.matrix_basis = standing_basis[pb.name]
bpy.context.view_layer.update()
choice, tried = None, []
for tilt in range(0, 32, 2):
    rot = Matrix.Rotation(math.radians(tilt), 3, "X")         # top leans in, bottom (-Z) swings to +Y (away)
    offset = None
    for step in range(120):
        d = 0.0025 * step
        F = gk.frame(surface + Vector((0.0, d, 0.0)), rot @ Vector((0, 0, 1)), rot @ Vector((0, 1, 0)))
        tree = BVHTree.FromPolygons([F @ p for p in shield_pts], tris)
        if all(not tree.overlap(t) for t in trees):
            offset = d + 0.010
            break
    if offset is None:
        continue
    F = gk.frame(surface + Vector((0.0, offset, 0.0)), rot @ Vector((0, 0, 1)), rot @ Vector((0, 1, 0)))
    world = [F @ p for p in shield_pts]
    worst = 0
    for label, delta, body_trees in samples:
        tree = BVHTree.FromPolygons([delta @ p for p in world], tris)
        worst = max(worst, sum(len(tree.overlap(t)) for t in body_trees))
    tried.append((tilt, round(offset, 4), worst))
    if worst == 0:
        choice = (tilt, offset, F)
        break
print("## back sling tilt search (tilt deg, offset m, worst intersecting pairs over sampled frames):", tried)
if choice is None:
    tilt, offset, _w = min(tried, key=lambda r: r[2])
    rot = Matrix.Rotation(math.radians(tilt), 3, "X")
    choice = (tilt, offset, gk.frame(surface + Vector((0.0, offset, 0.0)), rot @ Vector((0, 0, 1)),
                                     rot @ Vector((0, 1, 0))))
back_tilt, offset, F_back = choice
back_local = gk.body_local_from_world(rig, bone("upper_spine"), F_back)

# ---- axe / mace haft grips: rotate about +Z so the blade (+Y) faces his forward when held in
# Sol's right_palm_shaft_grip at the standing pose
grip = sol["body_sockets"]["right_palm_shaft_grip"]
F_grip = gk.orthonormal(sockets.body_socket_world(rig, bone(grip["bone_role"]), grip), "Z", "Y")
fwd = F_grip.to_3x3().inverted() @ Vector((0.0, -1.0, 0.0))
alpha = math.atan2(fwd.y, fwd.x)
phi = math.atan2(math.cos(alpha), math.sin(alpha))
blade = Matrix.Rotation(phi, 4, "Z")


def entry(role, matrix, description):
    return {"bone_role": role, "description": description, **gk.frame_entry(matrix)}


def pentry(obj_name, matrix, description):
    return {"object": obj_name, "description": description, **gk.frame_entry(matrix)}


manifest = {
    "schema_version": 1,
    "status": "gear-swap demo candidate (scratch); not approved for production",
    "units": "meters",
    "quaternion_order": "wxyz",
    "body_sockets": {
        "left_forearm_shield_strap": entry(
            "left_forearm", forearm_local,
            "Forearm axis where it passes through the shield's fitted strap band; +Z board up, +Y shield front."),
        "upper_back_shield_sling": entry(
            "upper_spine", back_local,
            f"Shield slung on the back: board top near 1.46 m, bottom tilted out {back_tilt} deg, strap point "
            f"{offset * 1000:.0f} mm behind the back surface; clear of the body at the standing pose (+10 mm) and "
            "at sampled idle/walk/thrust frames; +Y (shield front) faces backwards."),
        "head_helmet_seat": entry(
            "head", head_local,
            "Helmet seat 0.10 m up the Head bone (about eye level); +Z up, +Y the way the face looks."),
    },
    "prop_sockets": {
        "shield_strap_center": pentry(
            shield.name, L_shield, "Where the forearm passes through the strap band; +Z board up, +Y front face."),
        "helmet_seat": pentry(helmet.name, L_helmet, "Matches head_helmet_seat for the approved fitted helmet."),
        "axe_haft_grip": pentry("Gear_Axe", Matrix.Translation((0, 0, 0.12)) @ blade,
                                "Haft centreline 0.12 m above the butt; +Z towards the head; blade faces forward in "
                                "right_palm_shaft_grip at the standing pose."),
        "mace_haft_grip": pentry("Gear_Mace", Matrix.Translation((0, 0, 0.10)) @ blade,
                                 "Haft centreline 0.10 m above the butt; +Z towards the head."),
    },
    "calibration": {
        "source_blend": "art/hoplite/shared_spearman/shared_spearman.blend",
        "pose": "saved standing pose (no action)",
        "shield_strap_point_world_m": [round(v, 5) for v in strap_world],
        "back_board_top_world_m": 1.46, "back_offset_from_surface_m": round(offset, 4),
        "back_tilt_deg": back_tilt, "back_tilt_search": tried,
        "blade_turn_about_z_deg": round(math.degrees(phi), 3),
    },
}
path = OUT / "gear_frames.json"
path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
check = sockets.load_manifest(path)
print("## wrote", path, "body sockets", list(check["body_sockets"]), "prop sockets", list(check["prop_sockets"]))
print("## strap point on forearm", tuple(round(v, 4) for v in strap_world), "back offset %.3f m" % offset,
      "blade turn %.1f deg" % math.degrees(phi))
