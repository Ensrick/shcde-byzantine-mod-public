"""Build an isolated, editable rough Byzantine Lord from the CC0 shared rig.

Invocation from the repository root:
  blender --background -t 1 --factory-startup \
    art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
    --python art/lord/build_lord.py

No native or Firefly art is read or written. This script only saves art/lord/.
"""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(HERE), str(ART / "tools"), str(ART / "hoplite" / "actions")]
import anim_cookbook as ac
import b1_common as b1
import gear_kit as gk
from carrier_slots import validate_contract

RIG = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
SCENE = bpy.context.scene
SCENE.render.fps = 30
SCENE.render.fps_base = 1
bpy.context.preferences.filepaths.save_version = 0


def mat(name, color, metal=0.0, rough=0.65):
    out = bpy.data.materials.new(name)
    out.diffuse_color = (*color, 1)
    out.use_nodes = True
    bsdf = out.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return out


PURPLE = mat("Lord_Imperial_Purple", (0.19, 0.075, 0.25), 0, 0.85)
DEEP_PURPLE = mat("Lord_Deep_Purple", (0.10, 0.035, 0.14), 0, 0.88)
CLOAK_RED = mat("Lord_Crimson_Cloak", (0.38, 0.055, 0.095), 0, 0.9)
GOLD = mat("Lord_Warm_Gold", (0.73, 0.52, 0.16), 0.73, 0.32)
DARK_GOLD = mat("Lord_Dark_Gold", (0.35, 0.20, 0.045), 0.52, 0.4)
STEEL = mat("Lord_Sword_Steel", (0.65, 0.70, 0.73), 0.85, 0.27)
LEATHER = mat("Lord_Sheath_Leather", (0.18, 0.065, 0.045), 0, 0.85)


def hide_old(name):
    obj = bpy.data.objects[name]
    obj.hide_render = True
    obj.hide_viewport = True


for name in (
    "Byzantine_Fitted_Helmet", "Byzantine_Left_Forearm_Shield",
    "Byzantine_Mail_Front_Slit_Liner", "Byzantine_Mail_Gorget",
    "Byzantine_Padded_Sleeve_L", "Byzantine_Padded_Sleeve_R",
    "Byzantine_Quilted_Cuirass", "Byzantine_Right_Hand_Spear",
    "Shield_Band_lower_Rivet", "Shield_Band_upper_Rivet",
    "Shield_Leather_Forearm_Band",
):
    hide_old(name)


def recolor(name, slots):
    obj = bpy.data.objects[name]
    obj.data = obj.data.copy()
    for i, material in slots.items():
        obj.data.materials[i] = material


recolor("Male_Peasant_Body", {0: PURPLE, 1: DARK_GOLD})
recolor("Male_Peasant_Arms", {0: PURPLE})
recolor("Male_Peasant_Legs", {0: DEEP_PURPLE})
recolor("Male_Peasant_Feet", {0: LEATHER})
recolor("Shared_Humanoid_Rectangular_Buckle", {0: GOLD})


def mesh(name, vertices, faces, materials, material_ids=None):
    data = bpy.data.meshes.new(name + "_Mesh")
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    SCENE.collection.objects.link(obj)
    for material in materials:
        data.materials.append(material)
    if material_ids:
        for poly, index in zip(data.polygons, material_ids):
            poly.material_index = index
    return obj


def skin(obj, groups):
    obj.parent = RIG
    gk.ensure_skinned(obj, RIG)
    for name, weights in groups.items():
        group = obj.vertex_groups.new(name=name)
        for index, weight in weights.items():
            group.add([index], weight, "REPLACE")
    return obj


def ring(name, z0, z1, rx, ry, material, n=20, bone="Head"):
    verts = []
    for z in (z0, z1):
        for i in range(n):
            angle = 2 * math.pi * i / n
            verts.append((rx * math.cos(angle), ry * math.sin(angle), z))
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    obj = mesh(name, verts, faces, [material])
    return skin(obj, {bone: {i: 1 for i in range(len(verts))}})


# Crown remains small enough to read as an imperial circlet, leaving the face exposed.
ring("Lord_Gold_Circlet", 1.585, 1.626, 0.145, 0.126, GOLD)
verts, faces = [], []
for i in range(12):
    angle = 2 * math.pi * i / 12
    next_angle = 2 * math.pi * (i + 1) / 12
    ztop = 1.675 if i % 3 == 0 else 1.647
    a = len(verts)
    verts.extend(((0.148 * math.cos(angle), 0.129 * math.sin(angle), 1.618),
                  (0.148 * math.cos(next_angle), 0.129 * math.sin(next_angle), 1.618),
                  (0.146 * math.cos(angle + math.pi / 12),
                   0.127 * math.sin(angle + math.pi / 12), ztop)))
    faces.append((a, a + 1, a + 2))
skin(mesh("Lord_Circlet_Points", verts, faces, [GOLD]),
     {"Head": {i: 1 for i in range(len(verts))}})

# A simple Byzantine ceremonial mantle with weighted shoulder-to-waist motion.
verts, faces, weights = [], [], {"spine_03": {}, "spine_02": {}, "pelvis": {}}
rows = [(1.385, 0.23, 0.12), (1.20, 0.31, 0.23),
        (0.96, 0.39, 0.30), (0.68, 0.45, 0.35)]
for r, (z, half_width, y) in enumerate(rows):
    for j in range(7):
        u = j / 6
        x = (2 * u - 1) * half_width
        billow = 0.025 * math.sin(math.pi * u) * (r / 3)
        index = len(verts)
        verts.append((x, y + billow, z + 0.018 * math.cos(math.pi * 2 * u)))
        if r == 0:
            weights["spine_03"][index] = 1
        elif r == 1:
            weights["spine_03"][index] = 0.55
            weights["spine_02"][index] = 0.45
        elif r == 2:
            weights["spine_02"][index] = 0.5
            weights["pelvis"][index] = 0.5
        else:
            weights["pelvis"][index] = 1
for r in range(3):
    for j in range(6):
        a = r * 7 + j
        faces.append((a, a + 1, a + 8, a + 7))
        faces.append((a + 7, a + 8, a + 1, a))
skin(mesh("Lord_Crimson_Mantle", verts, faces, [CLOAK_RED]), weights)
hem_vertices = verts[-7:] + [(x, y, z + 0.027) for x, y, z in verts[-7:]]
hem_faces = [(j, j + 1, j + 8, j + 7) for j in range(6)]
skin(mesh("Lord_Mantle_Gold_Hem", hem_vertices, hem_faces, [GOLD]),
     {"pelvis": {i: 1 for i in range(14)}})

# A narrow elliptical gorget follows the neck and shoulders. The first proof's
# 0.66m planar shelf covered the whole torso at game scale.
ring("Lord_Gold_Court_Collar", 1.258, 1.315, 0.192, 0.158, GOLD,
     n=28, bone="spine_03")


def sword_mesh(name, z_offset=0.0, scabbard=False):
    v, f, mids = [], [], []

    def box(x0, x1, y0, y1, z0, z1, mid):
        n = len(v)
        v.extend(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                  (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)))
        for face in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                     (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)):
            f.append(tuple(n + k for k in face))
            mids.append(mid)

    blade_half_width = .029 if scabbard else .048
    blade_tip = .77 if scabbard else .84
    guard_half_width = .10 if scabbard else .16
    box(-.027, .027, -.025, .025, -.16, .12, 2)
    box(-guard_half_width, guard_half_width, -.025, .025, .10, .145, 1)
    box(-blade_half_width, blade_half_width, -.014, .014, .145,
        blade_tip - .16, 2 if scabbard else 0)
    n = len(v)
    v.extend(((-blade_half_width, -.014, blade_tip - .16),
              (blade_half_width, -.014, blade_tip - .16), (0, -.014, blade_tip),
              (-blade_half_width, .014, blade_tip - .16),
              (blade_half_width, .014, blade_tip - .16), (0, .014, blade_tip)))
    f.extend(((n, n + 1, n + 2), (n + 5, n + 4, n + 3),
              (n, n + 2, n + 5, n + 3), (n + 1, n + 4, n + 5, n + 2)))
    mids.extend((2 if scabbard else 0,) * 4)
    v = [(x, y, z + z_offset) for x, y, z in v]
    return mesh(name, v, f, [STEEL, GOLD, LEATHER], mids)


held = sword_mesh("Lord_Drawn_Spathion", z_offset=1.0)
source = bpy.data.objects["Byzantine_Right_Hand_Spear"]
held.parent = RIG
held.parent_type = "BONE"
held.parent_bone = "hand_r"
held.matrix_parent_inverse = source.matrix_parent_inverse.copy()
held.matrix_basis = source.matrix_basis.copy()

sheathed = sword_mesh("Lord_Sheathed_Spathion", scabbard=True)
sheathed.parent = RIG
sheathed.parent_type = "BONE"
sheathed.parent_bone = "pelvis"
SCENE.frame_set(0)
bpy.context.view_layer.update()
sheathed.matrix_world = Matrix.Translation((0.245, 0.035, 0.97)) @ Matrix.Rotation(
    math.radians(176), 4, "Y")

# Death's late phases release the sword onto the ground. It follows the facing
# object, not the hand or pelvis, so the body can fall away from it.
dropped = sword_mesh("Lord_Dropped_Spathion")
dropped.parent = bpy.data.objects["Shared_Humanoid_Height"]
dropped.matrix_parent_inverse = Matrix.Identity(4)
dropped.matrix_basis = (Matrix.Translation((0.18, -0.35, 0.045)) @
                        Matrix.Rotation(math.radians(25), 4, "Z") @
                        Matrix.Rotation(math.radians(90), 4, "Y") @
                        Matrix.Rotation(math.radians(90), 4, "Z"))


def set_gear(armed, dropped_on_ground=False):
    held.hide_render = held.hide_viewport = not armed
    sheathed.hide_render = sheathed.hide_viewport = armed or dropped_on_ground
    dropped.hide_render = dropped.hide_viewport = not dropped_on_ground


ctx = b1.Ctx()
walk = b1.sample(ctx, bpy.data.actions["Walk_Loop_Shared_Upright"], list(range(32)))
idle = b1.sample(ctx, bpy.data.actions["Idle_Loop_Shared_Soldier"], [16])[0]
guard = b1.sample(ctx, bpy.data.actions["Byzantine_Spear_Guard_Idle"], [0])[0]


def copy_pose(pose):
    return {n: (q.copy(), l.copy()) for n, (q, l) in pose.items()}


def write(name, poses, cyclic=False):
    action = b1.write_action(ctx, name, list(range(1, len(poses) + 1)), poses)
    action["lord_rough"] = True
    action["carrier_phases"] = len(poses)
    action["cyclic"] = cyclic
    return action


write("Lord_Rough_Calm_Walk", walk, True)
armed_walk = []
for i, pose in enumerate(walk):
    row = copy_pose(pose)
    for n in ("upperarm_r", "lowerarm_r", "hand_r"):
        q, loc = row[n]
        row[n] = (q.slerp(guard[n][0], 0.68), loc)
    # Phase 5 doubles as the native keep-door standing guard sprite.
    settle = {8: 0.20, 9: 0.55, 10: 1.0, 11: 0.55, 12: 0.20}.get(i, 0.0)
    if settle:
        for n in b1.BODY:
            if n in ("upperarm_r", "lowerarm_r", "hand_r"):
                continue
            q, loc = row[n]
            row[n] = (q.slerp(idle[n][0], settle), loc.lerp(idle[n][1], settle))
    armed_walk.append(row)
write("Lord_Rough_Armed_Walk", armed_walk, True)


def posed(base, rotations=(), pelvis=(0, 0, 0), root_drop=0.0):
    b1.apply_pose(ctx, base)
    for name, axis, degrees in rotations:
        b1.rotate_local(RIG, name, Vector(axis), math.radians(degrees))
    if pelvis != (0, 0, 0):
        RIG.pose.bones["pelvis"].location += Vector(pelvis)
        bpy.context.view_layer.update()
    if root_drop:
        # The pelvis bone's local Z points partly opposite world Z. Lower the
        # root for a grounded kneel instead of trying to fix it with pelvis Z.
        RIG.pose.bones["root"].location.z -= root_drop
        bpy.context.view_layer.update()
    return b1.capture(RIG)


def interpolate_anchors(anchors, total):
    points = sorted(anchors)
    assert points[0] == 1 and points[-1] == total
    out = []
    for phase in range(1, total + 1):
        left = max(p for p in points if p <= phase)
        right = min(p for p in points if p >= phase)
        if left == right:
            out.append(copy_pose(anchors[left]))
        else:
            out.append(b1.interp([anchors[left], anchors[right]],
                                 (phase - left) / (right - left)))
    return out


greet = {
    1: posed(idle),
    7: posed(idle, (("upperarm_r", (0, 0, 1), -35),
                    ("lowerarm_r", (1, 0, 0), -40), ("Head", (0, 0, 1), 8))),
    13: posed(idle),
    21: posed(idle, (("upperarm_l", (0, 0, 1), 38),
                     ("lowerarm_l", (1, 0, 0), -42),
                     ("spine_03", (0, 0, 1), -7))),
    29: posed(idle),
    37: posed(idle, (("upperarm_l", (0, 0, 1), 32),
                     ("upperarm_r", (0, 0, 1), -32),
                     ("Head", (1, 0, 0), -8))),
    48: posed(idle),
}
write("Lord_Rough_Greet", interpolate_anchors(greet, 48), True)

attack_guard = posed(guard, (("upperarm_l", (0, 0, 1), 12),))
melee = {
    1: attack_guard,
    6: posed(attack_guard, (("upperarm_r", (1, 0, 0), -58),
                             ("lowerarm_r", (1, 0, 0), -42),
                             ("spine_02", (1, 0, 0), -12))),
    13: posed(attack_guard, (("upperarm_r", (1, 0, 0), 65),
                              ("spine_02", (1, 0, 0), 23)),
              (0, -0.055, -0.045)),
    18: posed(attack_guard, (("upperarm_r", (1, 0, 0), 35),)),
    22: attack_guard,
    27: posed(attack_guard, (("root", (0, 0, 1), 60),
                              ("upperarm_r", (0, 0, 1), -55))),
    29: posed(attack_guard, (("root", (0, 0, 1), 100),
                              ("upperarm_r", (1, 0, 0), 42)),
              (0, -0.07, 0)),
    35: posed(attack_guard, (("root", (0, 0, 1), 180),
                              ("upperarm_r", (1, 0, 0), 25))),
    41: posed(attack_guard, (("root", (0, 0, 1), 275),
                              ("upperarm_r", (1, 0, 0), -20))),
    47: attack_guard,
    55: posed(attack_guard, (("upperarm_r", (0, 0, 1), 48),
                              ("spine_02", (0, 0, 1), -23))),
    60: posed(attack_guard, (("upperarm_r", (0, 0, 1), -56),
                              ("spine_02", (0, 0, 1), 25)),
              (0, -0.065, -0.075)),
    65: posed(attack_guard, (("upperarm_r", (0, 0, 1), -25),)),
    70: attack_guard,
}
write("Lord_Rough_Melee", interpolate_anchors(melee, 70))

death = {
    1: attack_guard,
    5: posed(attack_guard, (("spine_02", (0, 0, 1), 16),
                             ("upperarm_r", (1, 0, 0), 24))),
    9: posed(idle, (("upperarm_r", (0, 0, 1), -40),
                    ("upperarm_l", (0, 0, 1), 40),
                    ("Head", (1, 0, 0), -13)),
             (0, 0, -0.05)),
    16: posed(idle, (("upperarm_r", (1, 0, 0), -76),
                     ("upperarm_l", (1, 0, 0), -76),
                     ("spine_02", (1, 0, 0), -15),
                     ("Head", (1, 0, 0), -18)),
              (0, 0.03, -0.12), root_drop=0.07),
    22: posed(idle, (("thigh_r", (1, 0, 0), 55),
                     ("thigh_l", (1, 0, 0), 55),
                     ("calf_r", (1, 0, 0), -92),
                     ("calf_l", (1, 0, 0), -92),
                     ("upperarm_r", (0, 0, 1), -42),
                     ("upperarm_l", (0, 0, 1), 42)),
              (0, -0.03, -0.27), root_drop=0.26),
    28: posed(idle, (("root", (0, 1, 0), 90),
                     ("thigh_r", (1, 0, 0), 30),
                     ("thigh_l", (1, 0, 0), -16),
                     ("calf_r", (1, 0, 0), -42),
                     ("calf_l", (1, 0, 0), 12),
                     ("upperarm_r", (0, 0, 1), -65),
                     ("upperarm_l", (0, 0, 1), 35),
                     ("Head", (1, 0, 0), 14)),
              root_drop=-0.34),
}
write("Lord_Rough_Defeat", interpolate_anchors(death, 28))

inspect = {
    1: posed(idle),
    7: posed(idle, (("Head", (0, 0, 1), -18),
                    ("upperarm_l", (1, 0, 0), -32),
                    ("lowerarm_l", (1, 0, 0), -48))),
    15: posed(idle, (("Head", (1, 0, 0), 10),
                     ("upperarm_r", (1, 0, 0), -35),
                     ("lowerarm_r", (1, 0, 0), -56))),
    22: posed(idle, (("Head", (0, 0, 1), 18),
                     ("spine_03", (0, 0, 1), 9))),
    30: posed(idle),
}
write("Lord_Rough_Inspect", interpolate_anchors(inspect, 30), True)

set_gear(False)
ac.play(RIG, bpy.data.actions["Lord_Rough_Calm_Walk"])
SCENE.frame_set(1)
SCENE.frame_start = 1
SCENE.frame_end = 32
contract = validate_contract()
report = {
    "base": "Byzantine_Spearman_UniformScale_CANDIDATE.blend",
    "model": "imperial purple tunic, crimson mantle, gold circlet and collar, Byzantine spathion",
    "slot_contract": contract,
    "actions": {name: {"frames": count,
                       "max_body_rotation_step_deg": b1.max_step_deg(
                           b1.sample(ctx, bpy.data.actions[name], range(1, count + 1)),
                           cyclic=name in ("Lord_Rough_Calm_Walk", "Lord_Rough_Greet",
                                           "Lord_Rough_Inspect"))[0]}
                for name, count in contract["action_frames"].items()},
    "visibility": "Call set_gear(sample.held_sword, sample.dropped_sword) before rendering each slot.",
}
(HERE / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
ac.play(RIG, bpy.data.actions["Lord_Rough_Calm_Walk"])
SCENE.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Lord_Rough.blend"), compress=True)
print("LORD_ROUGH_OK", json.dumps(report, sort_keys=True))
