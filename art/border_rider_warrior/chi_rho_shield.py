"""A small round shield with a gold Chi-Rho on a team-coloured field, for the Border Rider (the author, 2026-09-27: "Let's
put the Chi-Rho symbol on small round shields, for the Sentinels and the Border Riders"; "Make it gold with team colored
behind it"; "Actually, probably just put it on the riders"; DESIGN.md 061b01a). Our own procedural model: the Chi-Rho is
a public-domain symbol and nothing is downloaded. Opt-in: only this folder's review builds it.

Shield space: the middle of the board's back at the origin, the face toward +Z, the Chi-Rho upright along +Y (the P's loop
at the top).
- The board: 0.56 m across (R), 14 mm thick, its face domed 15 mm; the face in the team colour (its material and the
  object carry team_colour = 1: albedo TEAM_BASE for the atlas's colour pass, tinted for the reviews), the back wood.
- The Chi-Rho in gold paint 2 mm proud of the face, its strokes W wide (3.4 px at 57.37 px/m): the X's two diagonals,
  the P's upright and its loop at the top right. Gold with a little sheen; not team colour.
- An iron rim round the edge and a small iron boss where the strokes cross, at the metal standard (metallic 0.9,
  roughness 0.3, Cycles' base at half its brightness).
- On the back two forearm loops and a carrying strap (leather).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

R, T, DOME = 0.28, 0.014, 0.015            # m: radius, board thickness, the face's dome
W, PROUD = 0.060, 0.002                     # the Chi-Rho's stroke width; how far it stands off the face
X_REACH = 0.175                             # the X's arms end at (±X_REACH, ±X_REACH)
P_SPAN = (-0.235, 0.235)                    # the P's upright, bottom to top (y)
P_LOOP = ((0.0, 0.155), 0.100, 0.080)       # the loop's centre line: an ellipse's centre, x and y radii (its right half)
BOSS = (0.042, 0.032)                       # radius, height
RIM = 0.009                                 # the rim's tube radius
TEAM_BASE, TEAM_STRENGTH = 0.67, 0.76       # neutral cloth albedo; the team mask's red factor (the game's shader)
RED, BLUE = (0.800, 0.109, 0.219), (0.058, 0.572, 0.831)      # the game's palettes 1 and 2
# (linear base, metallic, roughness, Cycles tone)
LOOK = {"gold": ((0.62, 0.40, 0.08), 0.5, 0.4, 0.55), "iron": ((0.42, 0.43, 0.45), 0.9, 0.3, 0.5),
        "wood": ((0.30, 0.18, 0.08), 0.0, 0.7, 1.0), "leather": ((0.12, 0.07, 0.04), 0.0, 0.6, 1.0)}


def _srgb(c):
    return 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c


def _linear(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def tint_of(team):
    """The face's colour in game for a team (linear): the shader multiplies the neutral pixels by (1 - m) + m x team."""
    if team is None:
        return (TEAM_BASE,) * 3
    return tuple(_linear(_srgb(TEAM_BASE) * ((1.0 - TEAM_STRENGTH) + TEAM_STRENGTH * t)) for t in team)


def face_z(x, y):
    """The face's height above the back at (x, y) (the dome)."""
    r2 = min(1.0, (x * x + y * y) / (R * R))
    return T + DOME * (1.0 - r2)


def _material(name, rgb, metallic, rough, tone):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*[v * tone for v in rgb], 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = metallic, rough
    mat.diffuse_color = (*rgb, 1.0)
    mat.metallic, mat.roughness = metallic, rough
    return mat


def _strip(bm, pts, width, mat):
    """A painted stroke along the centre line `pts` (x, y), `width` wide, a thin solid following the face."""
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a = Vector(pts[max(i - 1, 0)])
        b = Vector(pts[min(i + 1, len(pts) - 1)])
        t = (b - a).normalized()
        n = Vector((-t.y, t.x))
        for side, out in ((1, left), (-1, right)):
            q = Vector((x, y)) + n * side * width / 2
            z = face_z(q.x, q.y)
            out.append((bm.verts.new((q.x, q.y, z + PROUD)), bm.verts.new((q.x, q.y, z - 0.002))))
    for k in range(len(pts) - 1):
        (l0t, l0b), (l1t, l1b), (r0t, r0b), (r1t, r1b) = left[k], left[k + 1], right[k], right[k + 1]
        for quad in ((l0t, r0t, r1t, l1t), (l0b, l1b, r1b, r0b), (l0t, l1t, l1b, l0b), (r0t, r0b, r1b, r1t)):
            f = bm.faces.new(quad)
            f.material_index = mat
    for (lt, lb), (rt, rb) in ((left[0], right[0]), (left[-1], right[-1])):
        f = bm.faces.new((lt, lb, rb, rt))
        f.material_index = mat


def _line(a, b, n=14):
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]


def build(name="BR_Chi_Rho_Shield", team=RED):
    """The shield as an object in the scene (shield space), its face tinted for `team` (None: neutral)."""
    bm = bmesh.new()
    face, gold, iron, wood, leather = range(5)
    segs, rings = 64, 8
    # the board: the domed face (rings), the flat back, the edge
    centre = bm.verts.new((0.0, 0.0, face_z(0, 0)))
    grid = []
    for j in range(1, rings + 1):
        r = R * j / rings
        grid.append([bm.verts.new((r * math.cos(a), r * math.sin(a), face_z(r * math.cos(a), r * math.sin(a))))
                     for a in (2 * math.pi * k / segs for k in range(segs))])
    for k in range(segs):
        bm.faces.new((centre, grid[0][k], grid[0][(k + 1) % segs])).material_index = face
    for j in range(rings - 1):
        for k in range(segs):
            bm.faces.new((grid[j][k], grid[j + 1][k], grid[j + 1][(k + 1) % segs], grid[j][(k + 1) % segs])).material_index = face
    back = [bm.verts.new((v.co.x, v.co.y, 0.0)) for v in grid[-1]]
    for k in range(segs):
        bm.faces.new((grid[-1][k], back[k], back[(k + 1) % segs], grid[-1][(k + 1) % segs])).material_index = wood
    bm.faces.new(list(reversed(back))).material_index = wood
    # the Chi-Rho
    _strip(bm, _line((-X_REACH, -X_REACH), (X_REACH, X_REACH)), W, gold)
    _strip(bm, _line((-X_REACH, X_REACH), (X_REACH, -X_REACH)), W, gold)
    _strip(bm, _line((0.0, P_SPAN[0]), (0.0, P_SPAN[1])), W, gold)
    (cx, cy), rx, ry = P_LOOP
    _strip(bm, [(cx + rx * math.cos(a), cy + ry * math.sin(a))
                for a in (math.pi / 2 - math.pi * k / 16 for k in range(17))], W, gold)
    # the rim and the boss
    import br_common as br
    ring = [Vector((R * math.cos(a), R * math.sin(a), T * 0.6)) for a in (2 * math.pi * k / segs for k in range(segs + 1))]
    br.add_tube(bm, ring, RIM, segments=6, mat_index=iron)
    geom = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=BOSS[0])
    for v in geom["verts"]:                                  # squashed to a dome on the face; its lower half inside
        v.co.z = v.co.z * BOSS[1] / BOSS[0] + face_z(0, 0) - 0.004
    for f in {f for v in geom["verts"] for f in v.link_faces}:
        f.material_index = iron
    # the back: two forearm loops across the forearm (it runs along x, under the Chi-Rho's upright; they stand off the
    # board to reach it, ARM["out"]) and a carrying strap
    for x in (-0.07, 0.07):
        br.add_box(bm, (x, 0.0, -0.016), (0.035, 0.16, 0.032), mat_index=leather)
    br.add_box(bm, (0.0, 0.0, -0.004), (0.02, 0.46, 0.008), mat_index=leather)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    mats = [_material(f"{name}_Face_Team", tint_of(team), 0.0, 0.6, 1.0)] + \
           [_material(f"{name}_{k.capitalize()}", *LOOK[k]) for k in ("gold", "iron", "wood", "leather")]
    for m in mats:
        me.materials.append(m)
    mats[0]["team_colour"] = 1.0
    obj = bpy.data.objects.new(name, me)
    obj["team_colour"] = 1.0
    bpy.context.scene.collection.objects.link(obj)
    return obj


def tint(obj, team):
    """The face in a team's colour as the game would show it, or neutral (None: the atlas's colour pass)."""
    mat = next(m for m in obj.data.materials if m.get("team_colour"))
    rgb = tint_of(team)
    mat.diffuse_color = (*rgb, 1.0)
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1.0)


def frame(centre, face_normal, up):
    """Shield space placed with its middle at `centre`, its face toward `face_normal`, the Chi-Rho's top toward `up`."""
    z = Vector(face_normal).normalized()
    y = (Vector(up) - z * Vector(up).dot(z)).normalized()
    x = y.cross(z)
    return Matrix.Translation(Vector(centre)) @ Matrix((x, y, z)).transposed().to_4x4()


# Where he carries it (the spear stays slung over his back while he rides and shoots, so the back is taken):
# - "saddle": riding, shooting and falling, hung from the back of the saddle on the horse's left haunch, behind his leg
#   and the bow case (it hides neither from his left; searched 2026-09-27), in the frame of the horse's Torso2 bone (+x
#   the horse's right, +y forward, +z up): its middle, face and top;
# - "arm": in melee, on his left forearm through its loops, the fist free for the reins: its middle this far along the
#   forearm from the elbow, the forearm's axis this far behind its back, the face out to his left turned down this far
#   (deg; turned up, the lower rim swings out), the Chi-Rho upright across the forearm.
SADDLE = {"centre": (-0.33, -0.58, 0.05), "face": (-1.0, 0.0, 0.1), "up": (0.0, 0.1, 1.0)}
ARM = {"along": 0.6, "out": 0.08, "tilt": 0.0}
# In Sol's melee the rein fist (build_actions.REINS_HAND) sits in front of his belly, the forearm across it, where a
# 0.56 m shield on the forearm would cut through him. With the shield his left arm holds the reins out beside his left
# side instead (a render-time override of that arm only): the wrist at "wrist" in the saddle frame (x left, y back, z
# up), the elbow toward "pole" (out, back and down), the hand straight on the forearm (the grip file's straight wrist)
# and turned about its own axis so the grip runs up and forward, where the reins pass through it. (Searched with ARM over
# his 18 melee phases, 2026-09-27: the shield clears his body, his upper arm at the strikes, the horse, the saddle, the
# bow case and the spear in every one.)
HOLD = {"wrist": (0.25, -0.31, 0.34), "pole": (0.6, 0.6, -1.0)}


def carry(obj, sc, where):
    """Seat the shield (shield space) at the pose on screen and parent it so it follows: "saddle" to the horse's Torso2,
    "arm" to his left forearm (seated at a pose with the fist on the reins)."""
    import br_common as br
    if where == "saddle":
        s = SADDLE
        torso = sc.horse.matrix_world @ sc.horse.pose.bones["Torso2"].matrix
        obj.matrix_world = torso @ frame(s["centre"], s["face"], s["up"])
        br.parent_keep(obj, sc.horse, "Torso2")
        return obj
    rig = sc.rig
    bone = rig.pose.bones["lowerarm_l"]
    head, tail = rig.matrix_world @ bone.head, rig.matrix_world @ bone.tail
    axis = (tail - head).normalized()
    turn = sc.tt.matrix_world.to_3x3().normalized()           # (the review's turntable: his left and up)
    left, up = turn @ Vector((1.0, 0.0, 0.0)), turn @ Vector((0.0, 0.0, 1.0))
    out = (left - axis * left.dot(axis)).normalized()
    top = axis.cross(out)
    if top.dot(up) < 0:
        top = -top
    tilt = math.radians(ARM["tilt"])
    face, top = out * math.cos(tilt) - top * math.sin(tilt), top * math.cos(tilt) + out * math.sin(tilt)
    obj.matrix_world = frame(head.lerp(tail, ARM["along"]) + face * ARM["out"], face, top)
    br.parent_keep(obj, rig, "lowerarm_l")
    return obj


def rein_arm(act, pose, S):
    """His left arm on `pose` held for the shield (HOLD) in saddle frame S; `act` is Sol's build_actions.Actions.
    Returns the arm's report as his Rider._arm does."""
    import br_common as br
    rs = S.to_3x3()
    short, bend = br.hinge_limb(pose, "upperarm_l", "lowerarm_l", S @ Vector(HOLD["wrist"]), rs @ Vector(HOLD["pole"]),
                                act.sc.signs["upperarm_l"])
    straight = act.sc.grip["l"]["straight"]
    base = (pose.m["lowerarm_l"] @ pose.rel["hand_l"]).to_3x3() @ straight.to_matrix()
    if getattr(act, "shield_roll", None) is None:       # (found once: the grip's axis up and forward)
        want = (rs @ Vector((0.0, -0.5, 1.0))).normalized()
        grip = act.sock_l.to_3x3() @ Vector((0.0, 0.0, 1.0))
        act.shield_roll = max(range(0, 360, 10),
                              key=lambda r: (base @ Matrix.Rotation(math.radians(r), 3, "Y") @ grip).dot(want))
    rot = base @ Matrix.Rotation(math.radians(act.shield_roll), 3, "Y")
    pose.set("hand_l", Matrix.Translation(pose.head("hand_l")) @ rot.to_4x4())
    return {"short_mm": short * 1000, "elbow_deg": bend, "wrist_deg": br.wrist_bend(pose, "l", straight)}


def hold_for_melee():
    """Sol's melee poses (build_actions.Actions.melee_pose) with the left arm re-solved for the shield (rein_arm); his
    reins then run to that fist. His files are only read."""
    import build_actions as ba
    melee_pose = ba.Actions.melee_pose

    def with_shield(self, p, S, prm_keys):
        pose, rep = melee_pose(self, p, S, prm_keys)
        rep["arm_l"] = rein_arm(self, pose, S)
        return pose, rep
    ba.Actions.melee_pose = with_shield
