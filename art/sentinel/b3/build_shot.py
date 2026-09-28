"""The Sentinel's shot on foot, redone (B3): the Archer carrier's draw, aim and release
(art/hoplite/CARRIER_ARCHER.md), level, up and down.

The Sentinel wears the Hoplite's look as Sol dressed it (art/outfits/outfit_sentinel.blend, by way of
art/sentinel/Sentinel_Actions.blend, which is only read, never saved). The bow and arrow are the author's
recurve bow (art/sentinel/gear/NOTES.md: the CGTrader "Recurve Bow" by formidabelt), swapped onto Sol's
props by art/sentinel/gear/sentinel_gear.py, and the hip quiver holds three of its arrows; SENTINEL_GEAR=procedural
keeps Sol's bow, thick review arrow and quiver instead. The small round shield on the back is Sol's; his held
shield and hand axe stay hidden, and the bowstring is rebuilt every frame through the nocking point.

Whole-body motion: the feet are set side-on (left foot toward the target) for the whole shot; the hips and
the chest turn until the shoulders line up with the arrow and the head faces the target; the draw goes to
the jaw with the left shoulder leading; at the loose the string snaps home and the draw hand flies back
past the ear; the follow-through holds, then the bow comes down and the hand goes back to the quiver for the
next arrow. Up and down shots bend the upper body sideways at the waist, the arms keeping their line.

One grip on the bow throughout (grip-wrap's B3 power grip mirrored, as the Border Rider's), the draw hand
closed on the string like on a thin shaft. Each phase is one sprite frame; both arms are solved over the
whole sequence at once (dynamic programming) for straight wrists and no elbow pops.

Carrier (delay 2: 3 updates per table entry):
- draw (state 4): slots 256-319, 8 phases, table 1 x4, 2 x3, 3-8 x2;
- aim (state 5): level 320-327 (phase 1 only); up 448-479 and down 544-575, 4 phases, 1,1,2,2,3,3,4,4;
- release (state 6): level 384-447, up 480-543, down 576-639, 8 phases, table 1, 2 x2, 3 x3, 4 x4, 5 x5,
  6, 7, 8 x6; the arrow leaves when the counter reaches phase 6 (the game flies its own).

Run from the repository root:
  blender --background -t 2 --factory-startup --python-exit-code 1 art/sentinel/Sentinel_Actions.blend \
      --python art/sentinel/b3/build_shot.py -- level [up down] [norender] [still]
then:  py -3 art/horse/sheet.py shot_<height> art/sentinel/b3
"still" also renders full draw for the old/new bow sheet (art/sentinel/b3/compare_bow.py).
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ART = HERE.parent.parent
sys.path.insert(0, str(ART / "border_rider"))
sys.path.insert(0, str(ART / "sentinel" / "gear"))
import br_common as br  # noqa: E402  (the humanoid pose tools: Pose, two-bone IK, wrist bend, B3 grip)
import grip_enclosure as ge  # noqa: E402  (art/tools, on the path through br_common)
import sentinel_gear as sg  # noqa: E402  (the bow and arrows: the author's recurve bow, or Sol's props)

hc = br.hc
hc.WORK, hc.REVIEW = HERE / "_work", HERE / "review"      # this process renders into art/sentinel/b3/
DATA = HERE / "data"
UP = Vector((0.0, 0.0, 1.0))
TARGET = Vector((0.0, -1.0, 0.0))        # the unit faces -Y: the arrow flies that way (tilted up or down)

DELAY = 3
DRAW_TABLE = [1] * 4 + [2] * 3 + [p for p in range(3, 9) for _ in range(2)]
AIM_TABLE = {"level": [1], "up": [1, 1, 2, 2, 3, 3, 4, 4], "down": [1, 1, 2, 2, 3, 3, 4, 4]}
RELEASE_TABLE = [1, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 7, 8, 8, 8, 8, 8, 8]
SLOTS = {"level": ("320-327", "384-447"), "up": ("448-479", "480-543"), "down": ("544-575", "576-639")}
PITCH = {"level": 0.0, "up": 25.0, "down": -20.0}   # deg: the up shot at wall height, the down shot below

# the stance: the feet side-on to the target line, planted for the whole shot
FEET_YAW, SPREAD, TOE_OUT, KNEE_OUT = -80.0, 0.42, 8.0, 0.3
ANCHOR_REST = Vector((-0.115, -0.04, 1.495))  # on the jaw toward the right ear, 4.5 cm off it (the rest pose's
                                              # head; the review arrow's big fletching clears the cheek)
REACH = 0.47                                 # left shoulder to the bow grip at full draw: the arm nearly straight
# Sol's meshes in this script's frames: the bow's grip centre at the origin, +Y toward the target, +Z the
# upper limb (string ends at -Y 0.21); the arrow's nock at the origin, +Z to the head (0.87 m, 34 mm thick)
SOL_BOW = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0.0, 0.10, 0.0))
STRING_ENDS = (Vector((0.0, -0.21, 0.48)), Vector((0.0, -0.21, -0.48)))
BRACE = 0.21
ARROW_PASS = 0.05       # the arrow crosses the bow this far above the grip's centre (it rests on the bow hand)
SOL_ARROW = Matrix.Translation((0.0, 0.0, 0.09))
QUIVER_TOP = 0.30                            # the fletchings above the quiver's mouth (quiver frame)
# The switch (art/sentinel/gear/NOTES.md): the author's recurve bow and arrow, framed as Sol's meshes so SOL_BOW and
# SOL_ARROW hold for both, or Sol's procedural props with SENTINEL_GEAR=procedural. The model's bow is strung from
# its own string nocks over its recurves (brace 0.12 m); its arrow lies beside the riser on the archer's left
# (the bow frame's -X, as a Mediterranean loose has it), on the top of the bow hand, its cock feather away from
# the bow. Sol's arrow crosses the bow's centre line.
MODEL = sg.GEAR["source"] == "model"
if MODEL:                                    # the review sheets show the steel (sentinel_gear.metal_look)
    sg.review_specular(hc)
ARROW_SIDE = -1.0
ARROW_ROLL = -90.0 if MODEL else 0.0         # deg about the nocked arrow from up: the cock feather to the left
ARMS = "Male_Peasant_Arms"

GRIP_ROLLS = [float(r) for r in range(0, 360, 15)]
FULL_CANTS = (0.0, 10.0, 20.0, 30.0)
# the nock and the low hold may face the bow between the target and the chest's front (yaw), point it
# down (droop) and cant it; each is searched for the one grip
NOCK = [(y, dr, c) for y in (0.0, -20.0, -40.0) for dr in (15.0, 30.0, 45.0) for c in (0.0, 20.0, 40.0)]
ELBOW_UP = 1.5          # per cm the draw elbow sits below the anchor's height (less 6 cm) while it pulls
ELBOW_CLEAR = (0.16, 2.0)   # the bow elbow keeps 16 cm from the arrow's line; cost per cm nearer
LOW = [(y, dr, c, u) for y in (0.0, -45.0, -90.0) for dr in (35.0, 50.0, 65.0) for c in (-30.0, 0.0, 30.0, 60.0)
       for u in (0.0, 0.08, 0.16)]
SWIVELS = [float(s) for s in range(-180, 180, 15)]
ROLLS = [float(r) for r in range(0, 360, 15)]
ELBOW_KEEP, ROLL_KEEP, WRIST_SOFT = 2.0, 0.12, 13.0

# per phase: hips and chest turn (deg, + to the left; the feet are at FEET_YAW), chest lean, the head's turn
# from the target and its look down, the pelvis drop and its shift toward the target (m); the bow hand
# (low hold, nock, draw e from nock to full, loose, follow) and the draw hand (quiver, arrow up, to the bow,
# string e, release, follow, down to the quiver); the arrow (hidden, hand, bow, string)
DRAW = [
    dict(hips=-64, chest=-70, lean=10, head=-10, down=12, drop=0.03, shift=-0.02, left=("low",), right=("quiver",), arrow="hidden"),
    dict(hips=-64, chest=-70, lean=10, head=-10, down=14, drop=0.03, shift=-0.02, left=("low",), right=("arrow_up",), arrow="hand"),
    dict(hips=-67, chest=-78, lean=8, head=-8, down=20, drop=0.03, shift=-0.01, left=("rise", 0.7), right=("to_bow",), arrow="bow"),
    dict(hips=-70, chest=-83, lean=6, head=-8, down=14, drop=0.03, shift=0.0, left=("nock",), right=("string", 0.0), arrow="string"),
    # raise, then draw: the bow arm reaches its line first and the string comes back along the arrow
    dict(hips=-72, chest=-87, lean=4, head=-10, down=5, drop=0.03, shift=0.0, left=("draw", 0.7), right=("string", 0.15), arrow="string"),
    dict(hips=-74, chest=-90, lean=3, head=-12, down=1, drop=0.03, shift=0.01, left=("draw", 0.95), right=("string", 0.55), arrow="string"),
    dict(hips=-75, chest=-92, lean=3, head=-12, down=0, drop=0.03, shift=0.01, left=("draw", 1.0), right=("string", 0.88), arrow="string"),
    dict(hips=-75, chest=-94, lean=3, head=-12, down=0, drop=0.03, shift=0.01, left=("draw", 1.0), right=("string", 1.0), arrow="string"),
]
HOLD = dict(hips=-75, chest=-94, lean=3, head=-12, down=0, drop=0.03, shift=0.01, left=("draw", 1.0), right=("string", 1.0),
            arrow="string")
RELEASE = [
    dict(HOLD),
    dict(HOLD, chest=-94.5, right=("string", 1.01)),
    dict(HOLD, chest=-95, right=("string", 1.02)),
    dict(HOLD, chest=-95.5, right=("string", 1.03)),
    dict(HOLD, chest=-96, right=("string", 1.04)),
    dict(HOLD, chest=-98, left=("loose",), right=("release",), arrow="hidden"),
    dict(HOLD, chest=-96, lean=4, left=("follow",), right=("follow",), arrow="hidden"),
    dict(hips=-66, chest=-74, lean=9, head=-10, down=8, drop=0.03, shift=-0.02, left=("low_back",), right=("down",),
         arrow="hidden"),
]


def shot_phases(height):
    """The shot's unique phases (sprite frames) in order: (block, phase, spec, pitch)."""
    p = PITCH[height]
    out = [("draw", i + 1, s, 0.0) for i, s in enumerate(DRAW)]
    if height == "level":
        out.append(("aim", 1, dict(HOLD), 0.0))
    else:
        out += [("aim", k, dict(HOLD), p * k / 4.0) for k in range(1, 5)]
    for k, s in enumerate(RELEASE, 1):
        out.append(("release", k, s, p if k < 8 else 0.0))
    return out


def smooth(t):
    return t * t * (3.0 - 2.0 * t)


def blend(a, b, w):
    ta, qa, _ = a.decompose()
    tb, qb, _ = b.decompose()
    return Matrix.Translation(ta.lerp(tb, w)) @ qa.slerp(qb, w).to_matrix().to_4x4()


def adiff(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def frame_z(point, z, roll_deg, ref):
    """A frame at `point` with +Z along `z`, turned `roll_deg` about it from the reference axis `ref`."""
    z = Vector(z).normalized()
    x = Vector(ref) - z * Vector(ref).dot(z)
    if x.length < 1e-6:
        x = z.orthogonal()
    x.normalize()
    x = Quaternion(z, math.radians(roll_deg)) @ x
    return Matrix.Translation(Vector(point)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def bow_axes(d, cant):
    """The bow's axes: its back along the shot `d`, its top canted `cant` deg to the archer's right."""
    up = (UP - d * UP.dot(d)).normalized()
    z_b = Quaternion(d, math.radians(cant)) @ up
    y_b = (d - z_b * d.dot(z_b)).normalized()
    return Matrix((y_b.cross(z_b), y_b, z_b)).transposed()


def tree_of(objs):
    cos, tris, off = [], [], 0
    for o in objs:
        co, tr = hc.ac.world_mesh(o)
        cos.append(co)
        tris.append(tr + off)
        off += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(tris).tolist(), all_triangles=True)


def crossings_away(obj, tree_objs, points, radius):
    """Triangle pairs where `obj` crosses the `tree_objs` meshes, leaving out their triangles within
    `radius` of any of `points` (the fists closed on what they hold)."""
    cos, tris, off = [], [], 0
    for o in tree_objs:
        co, tr = hc.ac.world_mesh(o)
        centres = co[tr].mean(axis=1)
        far = np.all([np.linalg.norm(centres - np.array(p), axis=1) > radius for p in points], axis=0)
        cos.append(co)
        tris.append(tr[far] + off)
        off += len(co)
    tree = BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(tris).tolist(), all_triangles=True)
    co, tr = hc.ac.world_mesh(obj)
    return len(BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True).overlap(tree))


class Sentinel:
    def __init__(self):
        self.rig = rig = bpy.data.objects[br.RIG]
        if rig.animation_data:
            rig.animation_data.action = None            # Sol's shot action stays in the file, unused here
        for pb in rig.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        for name in ("Sentinel_Shield_Held", "Sentinel_Hand_Axe", "Sentinel_Bowstring", "Ground"):
            bpy.data.objects[name].hide_render = bpy.data.objects[name].hide_viewport = True
        bpy.context.view_layer.update()
        self.H = rig.matrix_world.copy()                 # armature space to the turntable's (0.5 mm down)
        self.grip = br.load_grip()
        self.pose0 = br.Pose(rig).fk({})
        self.signs = br.hinge_signs(self.pose0)
        self.rest_rot = {n: self.pose0.m[n].to_3x3() for n in self.pose0.order}
        self.digits = {n: q.to_matrix().to_4x4() for s in "lr" for n, q in self.grip[s]["digits"].items()}
        self.sock_l, self.sock_r = self.grip["l"]["socket"], self.grip["r"]["socket"]
        hl = self.pose0.m["hand_l"]
        palm = hl.inverted() @ (0.5 * (self.pose0.head("hand_l") + self.pose0.head("middle_01_l")))
        axis = self.sock_l.to_3x3() @ Vector((0.0, 0.0, 1.0))
        v = palm - self.sock_l.translation
        self.palm_l = (v - axis * v.dot(axis)).normalized()
        # the props
        self.bow = bpy.data.objects["Sentinel_Bow"]
        self.arrow = bpy.data.objects["Sentinel_Arrow"]
        self.quiver = bpy.data.objects["Sentinel_Hip_Quiver"]
        self.shield = bpy.data.objects["Sentinel_Shield_Back"]
        # the file also holds the later states' own bows and strings (carry, low carry, celebrate, rest, deaths),
        # saved visible or not by their builds: only this shot's props render
        for o in bpy.data.objects:
            if o.name.startswith("Sentinel_") and o not in (self.bow, self.arrow, self.quiver, self.shield):
                o.hide_render = o.hide_viewport = True
        self.bow.hide_render = self.bow.hide_viewport = False
        self.ends, self.brace, self.arrow_pass = STRING_ENDS, BRACE, Vector((0.0, 0.0, ARROW_PASS))
        if MODEL:                                          # the author's gear (never saved: this file is read only)
            sg.dress()                                     # the bow, arrows, quiver, axe and the helmet's steel
            self.ends, self.brace = sg.string_nocks(), sg.brace()      # (bow space is this script's bow frame)
        self.quiver_rest = self.H.inverted() @ self.quiver.matrix_world
        self.pelvis_rest = self.pose0.m["pelvis"].copy()
        self.bow_pts = [SOL_BOW @ v.co for v in self.bow.data.vertices]
        self.bow_tris = [(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in self.bow.data.polygons
                         for i in range(1, len(p.vertices) - 1)]
        for obj in (self.bow, self.arrow):
            obj.parent, obj.parent_type, obj.parent_bone = None, "OBJECT", ""
        self.string = br.mesh_object("Sentinel_B3_String", bmesh.new(), br.material("sentinel_b3_string", "string"))
        if MODEL:
            sg.metal_look()                                # (the string's new material too: its viewport values)
        self.tt = hc.review_turntable([bpy.data.objects[br.HUMAN_TT], self.bow, self.arrow, self.string])
        self.body = [o for o in hc.humanoid_meshes() if not o.name.startswith("Sentinel_") and not o.hide_render]
        self.torso = [o for o in self.body if o.name not in ("Male_Peasant_Arms", "Byzantine_Padded_Sleeve_L",
                                                             "Byzantine_Padded_Sleeve_R")] + [self.quiver, self.shield]
        # the planted feet (armature space): the rest feet spread along the target line, toes a little out,
        # the whole stance turned side-on
        self.feet, self.foot_fwd = {}, {}
        turn = Matrix.Rotation(math.radians(FEET_YAW), 4, "Z")
        for side, s in (("l", 1.0), ("r", -1.0)):
            f0 = self.pose0.m[f"foot_{side}"]
            ankle = f0.translation
            widen = Matrix.Translation((s * (SPREAD / 2.0 - abs(ankle.x)), 0.0, 0.0))
            toe = Matrix.Translation(ankle) @ Matrix.Rotation(math.radians(s * TOE_OUT), 4, "Z") @ Matrix.Translation(-ankle)
            self.feet[side] = turn @ widen @ toe @ f0
            t = self.pose0.tail(f"ball_{side}") - self.pose0.head(f"foot_{side}")
            t.z = 0.0
            self.foot_fwd[side] = ((turn @ toe).to_3x3() @ t).normalized()

    # ------------------------------------------------------------------ the body
    def body_pose(self, spec, pitch):
        """Feet planted side-on, the hips and chest turned, the head to the target; the chest and head bend
        sideways by the shot's pitch. Returns the Pose (arms still on the rest pose) and a report."""
        pose = br.Pose(self.rig).fk(self.digits)
        tilt = Quaternion(Vector((1.0, 0.0, 0.0)), -math.radians(pitch))
        move = Matrix.Translation(TARGET * spec["shift"] + Vector((0.0, 0.0, -spec["drop"])))
        pose.set("pelvis", move @ Matrix.Rotation(math.radians(spec["hips"]), 4, "Z") @ self.pose0.m["pelvis"])
        q = tilt @ Quaternion(UP, math.radians(spec["chest"])) @ Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(spec["lean"]))
        delta = (q.to_matrix() @ self.rest_rot["spine_03"] @ pose.m["spine_03"].to_3x3().inverted()).to_quaternion()
        for b, w in (("spine_01", 0.30), ("spine_02", 0.35), ("spine_03", 0.35)):
            pose.rotate(b, Quaternion().slerp(delta, w))
        q = tilt @ Quaternion(UP, math.radians(spec["head"])) @ Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(spec["down"]))
        delta = (q.to_matrix() @ self.rest_rot["Head"] @ pose.m["Head"].to_3x3().inverted()).to_quaternion()
        for b in ("neck_01", "Head"):
            pose.rotate(b, Quaternion().slerp(delta, 0.5))
        rep = {}
        for side, s in (("l", 1.0), ("r", -1.0)):
            f = self.feet[side]
            fwd = self.foot_fwd[side]
            out = Vector((-fwd.y, fwd.x, 0.0)) * s
            short, knee = br.hinge_limb(pose, f"thigh_{side}", f"calf_{side}", f.translation, fwd + out * KNEE_OUT,
                                        self.signs[f"thigh_{side}"])
            pose.set(f"foot_{side}", Matrix.Translation(pose.head(f"foot_{side}")) @ f.to_3x3().to_4x4())
            rep[f"leg_{side}"] = {"short_mm": short * 1000, "knee_deg": knee,
                                  "ankle_off_mm": (pose.head(f"foot_{side}") - f.translation).length * 1000}
        return pose, rep

    def chest_rot(self, pose):
        return pose.m["spine_03"].to_3x3() @ self.rest_rot["spine_03"].inverted()

    def arm(self, pose, side, hand, swivel):
        """Two-bone IK of one arm to the hand frame `hand` (hand bone, armature space), the elbow's pole
        turned `swivel` deg about the shoulder-wrist line from out, back and down in the chest's frame."""
        s = 1.0 if side == "l" else -1.0
        wrist = hand.translation
        axis = (wrist - pose.head(f"upperarm_{side}")).normalized()
        pole = Quaternion(axis, math.radians(swivel)) @ (self.chest_rot(pose) @ Vector((s * 0.6, 0.8, -0.35)))
        short, elbow = br.hinge_limb(pose, f"upperarm_{side}", f"lowerarm_{side}", wrist, pole, self.signs[f"upperarm_{side}"])
        pose.set(f"hand_{side}", Matrix.Translation(pose.head(f"hand_{side}")) @ hand.to_3x3().to_4x4())
        return {"short_mm": short * 1000, "elbow_deg": elbow, "wrist_deg": br.wrist_bend(pose, side, self.grip[side]["straight"])}

    def bow_in_hand(self, roll):
        """The bow's frame in hand_l's frame: the grip socket turned `roll` deg about the grip from where the
        string side faces the palm."""
        palm_s = self.sock_l.to_3x3().inverted() @ self.palm_l
        base = math.atan2(palm_s.y, palm_s.x) - math.atan2(-1.0, 0.0)
        return self.sock_l @ Matrix.Rotation(base + math.radians(roll), 4, "Z")

    # ------------------------------------------------------------------ the bow's frames
    def anchor(self, pose):
        return pose.m["Head"] @ self.pose0.m["Head"].inverted() @ ANCHOR_REST

    def arm_cost(self, side, body_pose, pose, hand):
        """What an arm pays beyond this script's own costs: nothing (look 2's draw: gear/look2_shot.py)."""
        return 0.0

    def full_bow(self, pose, d, cant):
        """Full draw: the arrow along `d` from the anchor over the bow hand (ARROW_PASS above the grip); the
        grip where the bow arm reaches (REACH). Returns the bow's frame and the draw length."""
        a = self.anchor(pose)
        axes = bow_axes(d, cant)
        v = a - axes.col[2] * ARROW_PASS - pose.head("upperarm_l")
        b = v.dot(d)
        s = -b + math.sqrt(max(b * b - (v.length_squared - REACH ** 2), 0.0))
        return Matrix.Translation(a + d * s - axes.col[2] * ARROW_PASS) @ axes.to_4x4(), s

    def chest_front(self, pose):
        f = self.chest_rot(pose) @ Vector((0.0, -1.0, 0.0))
        f.z = 0.0
        return f.normalized()

    @staticmethod
    def facing(yaw, droop):
        """The target line turned `yaw` deg about the vertical (negative: toward the chest's front) and
        pointed `droop` deg down."""
        return Quaternion(UP, math.radians(yaw)) @ (Quaternion(Vector((1.0, 0.0, 0.0)), math.radians(droop)) @ TARGET)

    def nock_bow(self, pose, yaw, droop, cant):
        """The nock: the bow arm half down toward the target, the bow's back facing `yaw` from the target and
        `droop` down (the arrow pointed at the ground ahead)."""
        grip = pose.head("upperarm_l") + TARGET * 0.22 + self.chest_front(pose) * 0.16 - UP * 0.30
        return Matrix.Translation(grip) @ bow_axes(self.facing(yaw, droop), cant).to_4x4()

    def low_bow(self, pose, yaw, droop, cant, up):
        """The low hold: the grip in front of the left hip, the upper limb forward, the bow's back facing
        `yaw` from the target and `droop` down."""
        grip = pose.head("pelvis") + self.chest_front(pose) * 0.16 + TARGET * 0.26 + UP * (0.10 + up)
        return Matrix.Translation(grip) @ bow_axes(self.facing(yaw, droop), cant).to_4x4()

    def left_frame(self, pose, spec, pitch, prm):
        mode = spec["left"][0]
        d = Quaternion(Vector((1.0, 0.0, 0.0)), -math.radians(pitch)) @ TARGET
        low = self.low_bow(pose, *prm["low"])
        nock = self.nock_bow(pose, *prm["nock"])
        full, _s = self.full_bow(pose, d, prm["full_cant"])
        if mode == "low":
            return low
        if mode == "rise":
            return blend(low, nock, spec["left"][1])
        if mode == "nock":
            return nock
        if mode == "draw":
            return blend(nock, full, spec["left"][1])
        if mode == "loose":                              # the bow arm pushes on, the bow rolls forward
            return Matrix.Translation(d * 0.015 - UP * 0.02) @ full @ Matrix.Rotation(math.radians(-10.0), 4, "X")
        if mode == "follow":
            return Matrix.Translation(-UP * 0.05) @ full @ Matrix.Rotation(math.radians(-18.0), 4, "X")
        return blend(full, low, 0.72)                    # low_back: on its way down

    # ------------------------------------------------------------------ the draw hand's targets
    def quiver_frame(self, pose):
        return pose.m["pelvis"] @ self.pelvis_rest.inverted() @ self.quiver_rest

    def draw_length(self, pose, pitch, prm):
        d = Quaternion(Vector((1.0, 0.0, 0.0)), -math.radians(pitch)) @ TARGET
        return self.full_bow(pose, d, prm["full_cant"])[1]

    def right_point(self, pose, spec, pitch, bow, prm):
        """Where the draw fist closes (its grip socket) and the direction of what it holds."""
        mode = spec["right"][0]
        q = self.quiver_frame(pose)
        qz = q.to_3x3().col[2].normalized()
        top = q @ Vector((0.0, 0.0, QUIVER_TOP))
        z_b = bow.to_3x3().col[2].normalized()
        d = bow.to_3x3().col[1].normalized()
        if mode == "quiver":
            return top, qz
        if mode == "arrow_up":
            return top + qz * 0.22 + self.chest_front(pose) * 0.06, qz
        if mode == "to_bow":
            return bow @ Vector((0.0, -BRACE - 0.06, 0.10)), z_b
        if mode == "string":                               # (the hand keeps the path set by Sol's 0.21 m brace:
            e = spec["right"][1]                           # the model's string, braced at 0.12 m, follows it)
            length = self.draw_length(pose, pitch, prm)
            return bow @ Vector((0.0, -(BRACE + e * (length - BRACE)), ARROW_PASS)), z_b
        a = self.anchor(pose)
        out = d.cross(UP).normalized()                     # the archer's right, across the arrow line
        if mode == "release":
            return a - d * 0.11 + out * 0.03 + UP * 0.01, z_b
        if mode == "follow":
            return a - d * 0.17 + out * 0.05 - UP * 0.06, z_b
        return top.lerp(a - d * 0.20 + out * 0.08 - UP * 0.10, 0.30) + qz * 0.05, qz   # down: back toward the quiver

    # ------------------------------------------------------------------ searches and solves
    def search_grip(self, phases, poses):
        """One turn of the bow in the fist for the whole shot: for each turn, the low hold's droop, cant and
        height, the nock's cant and the full draw's cant, each for its straightest bow wrist (and the bow
        clear of the body); the turn whose worst is lowest wins."""
        trees = {}

        def contact(i, bow):
            if i not in trees:
                self.apply(poses[i])
                trees[i] = tree_of(self.torso)
            pts = [bow @ v for v in self.bow_pts]
            return len(BVHTree.FromPolygons(pts, self.bow_tris, all_triangles=True).overlap(trees[i]))

        def arm_cost(i, bow, roll):
            inv = self.bow_in_hand(roll).inverted()
            return min(r["wrist_deg"] + 60.0 * (r["short_mm"] > 1.0)
                       for sw in SWIVELS[::2] for r in [self.arm(poses[i].clone(), "l", bow @ inv, sw)])

        idx = {(b, p): i for i, (b, p, _s, _pt) in enumerate(phases)}
        i_low, i_nock, i_full, i_back = idx[("draw", 1)], idx[("draw", 4)], idx[("draw", 8)], idx[("release", 8)]
        i_low2 = idx[("draw", 2)]
        full_back = self.full_bow(poses[i_back], TARGET, 0.0)[0]
        low_hits = {h: contact(i_low, self.low_bow(poses[i_low], *h)) + contact(i_low2, self.low_bow(poses[i_low2], *h))
                    + contact(i_back, blend(full_back, self.low_bow(poses[i_back], *h), 0.72)) for h in LOW}
        nock_hits = {h: contact(i_nock, self.nock_bow(poses[i_nock], *h)) for h in NOCK}
        p8 = poses[i_full]
        full_m, draw = self.full_bow(p8, TARGET, 0.0)
        print("## full draw: anchor", tuple(round(v, 3) for v in self.anchor(p8)), "left shoulder",
              tuple(round(v, 3) for v in p8.head("upperarm_l")), "grip", tuple(round(v, 3) for v in full_m.translation),
              "draw", round(draw, 3), "clear nocks", sum(1 for v in nock_hits.values() if v == 0), "clear lows",
              sum(1 for v in low_hits.values() if v == 0))
        draws = []
        for roll in GRIP_ROLLS:
            full = min((arm_cost(i_full, self.full_bow(poses[i_full], TARGET, c)[0], roll), c) for c in FULL_CANTS)
            nock = min((arm_cost(i_nock, self.nock_bow(poses[i_nock], *h), roll) + 40.0 * nock_hits[h], h) for h in NOCK)
            draws.append((max(full[0], nock[0]), roll, full, nock))
            print("## grip", roll, "full", round(full[0], 1), full[1], "nock", round(nock[0], 1), nock[1])
        best = None
        for _w, roll, full, nock in sorted(draws)[:6]:     # the low hold for the six grips that draw best
            low = min((max(arm_cost(i_low, self.low_bow(poses[i_low], *h), roll),
                           arm_cost(i_back, blend(self.full_bow(poses[i_back], TARGET, full[1])[0],
                                                  self.low_bow(poses[i_back], *h), 0.72), roll)) + 40.0 * low_hits[h], h)
                      for h in LOW)
            worst = max(full[0], nock[0], low[0])
            print("## grip", roll, "low", round(low[0], 1), low[1], "worst", round(worst, 1))
            if best is None or worst < best[0]:
                best = (worst, roll, full[1], nock[1], low[1])
        worst, roll, full_cant, nock, low = best
        return {"roll": roll, "full_cant": full_cant, "nock": nock, "low": low, "worst_wrist_cost": round(worst, 1)}

    def solve_arms(self, phases, poses, prm):
        """Both arms over the phase sequence (twice round, the second kept, so the loop closes): per phase
        the elbow swivel (and the draw fist's turn on what it holds); the path with the least total of wrist
        bends (steep past WRIST_SOFT), fist turns and elbow moves beyond the wrist's (ELBOW_KEEP per cm)."""
        n = len(phases)
        inv = self.bow_in_hand(prm["roll"]).inverted()
        bows, draw_pts = [], []
        for (_b, _p, spec, pitch), pose in zip(phases, poses):
            bows.append(self.left_frame(pose, spec, pitch, prm))
        nodes = {"l": [], "r": []}
        for i, ((_b, _p, spec, pitch), pose, bow) in enumerate(zip(phases, poses, bows)):
            point, z = self.right_point(pose, spec, pitch, bow, prm)
            draw_pts.append((point, z))
            mode = spec["right"]
            lift = {"string": min(1.0, mode[-1] / 0.8) if mode[0] == "string" else 0.0, "release": 1.0,
                    "follow": 0.7}.get(mode[0], 0.0) * ELBOW_UP
            high = self.anchor(pose).z - 0.06
            # the bow arm's elbow turned down and out of the arrow's (and the string's) path
            clear = spec["left"][0] in ("loose", "follow") or (spec["left"][0] == "draw" and spec["left"][1] >= 0.3)
            line_p, line_d = self.anchor(pose), bow.to_3x3().col[1].normalized()
            for side in "lr":
                row = []
                for roll in ((0.0,) if side == "l" else ROLLS):
                    hand = bow @ inv if side == "l" else frame_z(point, z, roll, TARGET) @ self.sock_r.inverted()
                    for sw in SWIVELS:
                        pc = pose.clone()
                        r = self.arm(pc, side, hand, sw)
                        sh = pc.head(f"upperarm_{side}")
                        bend = r["wrist_deg"] + 5.0 * max(r["wrist_deg"] - WRIST_SOFT, 0.0)
                        if side == "r" and lift:           # the draw elbow up behind, in line with the arrow
                            bend += lift * 100.0 * max(high - pc.head("lowerarm_r").z, 0.0)
                        if side == "l" and clear:
                            v = pc.head("lowerarm_l") - line_p
                            bend += ELBOW_CLEAR[1] * 100.0 * max(ELBOW_CLEAR[0] - (v - line_d * v.dot(line_d)).length, 0.0)
                        bend += self.arm_cost(side, pose, pc, hand)
                        row.append((roll, sw, hand, bend + 60.0 * (r["short_mm"] > 1.0),
                                    pc.head(f"lowerarm_{side}") - sh, pc.head(f"hand_{side}") - sh))
                nodes[side].append(row)
        out = {}
        for side in "lr":
            seq = nodes[side] + nodes[side]
            acc, back = np.array([s[3] for s in seq[0]]), []
            for a, b in zip(seq, seq[1:]):
                ea, ha = np.array([tuple(s[4]) for s in a]), np.array([tuple(s[5]) for s in a])
                eb, hb = np.array([tuple(s[4]) for s in b]), np.array([tuple(s[5]) for s in b])
                past = np.linalg.norm(eb[None] - ea[:, None], axis=2) - np.linalg.norm(hb[None] - ha[:, None], axis=2)
                ra, rb = np.array([s[0] for s in a]), np.array([s[0] for s in b])
                total = (acc[:, None] + ELBOW_KEEP * 100.0 * np.maximum(past, 0.0)
                         + ROLL_KEEP * np.abs((rb[None] - ra[:, None] + 180.0) % 360.0 - 180.0))
                back.append(np.argmin(total, axis=0))
                acc = total.min(axis=0) + np.array([s[3] for s in b])
            path = [int(np.argmin(acc))]
            for bk in reversed(back):
                path.append(int(bk[path[-1]]))
            path = list(reversed(path))[n:]
            out[side] = [seq[n + i][j] for i, j in enumerate(path)]
        reports = []
        for i, pose in enumerate(poses):
            rep = {}
            for side in "lr":
                _roll, sw, hand, _c, e, h = out[side][i]
                rep[f"arm_{side}"] = self.arm(pose, side, hand, sw)
                rep[f"elbow_{side}"], rep[f"wrist_pt_{side}"] = e, h
                rep[f"swivel_{side}"] = sw
            reports.append(rep)
        return bows, draw_pts, reports

    # ------------------------------------------------------------------ the scene
    def apply(self, pose):
        for n, m in pose.basis().items():
            self.rig.pose.bones[n].matrix_basis = m
        bpy.context.view_layer.update()

    def props(self, pose, spec, bow, point, prm, pitch):
        """The bow, the arrow and the string's nocking point for one phase (armature space)."""
        hand_r = pose.m["hand_r"]
        fist = (hand_r @ self.sock_r).translation
        mode = spec["arrow"]
        arrow = None
        d = bow.to_3x3().col[1].normalized()
        if mode == "hand":                               # out of the quiver, swinging forward and down
            qz = self.quiver_frame(pose).to_3x3().col[2].normalized()
            aim = (-qz * 0.6 + self.chest_front(pose) * 0.55 + TARGET * 0.35).normalized()
            arrow = frame_z(fist - aim * 0.05, aim, 0.0, TARGET)
        elif mode == "bow":
            aim = (bow @ self.arrow_pass - fist).normalized()
            arrow = frame_z(fist - aim * 0.05, aim, ARROW_ROLL, UP)
        elif mode == "string":                           # over the bow hand, on the arrow pass
            aim = (bow @ self.arrow_pass - fist).normalized()
            arrow = frame_z(fist, aim, ARROW_ROLL, UP)
        nock = fist if spec["right"][0] == "string" else bow @ Vector((0.0, -self.brace, 0.0))
        return {"bow": bow, "arrow": arrow, "nock": nock}

    # ------------------------------------------------------------------ one height, one frame (main() and the atlas)
    def solve(self, height, prm):
        """The height's frames in order, each {"block", "phase", "spec", "pose", "rep", "bow", "arrow", "nock"}: the
        body, both arms solved over the sequence, and the props; for the model, the arrow's rest found on the way.
        runtime/preview/tools/unit_sentinel.py builds the atlas's shot frames from this and show()."""
        phases = shot_phases(height)
        poses, body_reps = [], []
        for _b, _p, spec, pitch in phases:
            pose, rep = self.body_pose(spec, pitch)
            poses.append(pose)
            body_reps.append(rep)
        bows, draw_pts, reps = self.solve_arms(phases, poses, prm)
        rest_rep = None
        if MODEL:                                      # the arrow's crossing: on the fist, beside the riser
            full = next(i for i, (b, p, _s, _pt) in enumerate(phases) if (b, p) == ("draw", 8))
            self.arrow_pass, rest_rep = self.arrow_rest(poses[full], bows[full])
        frames = []
        for (block, phase, spec, pitch), pose, bow, (point, _z), rep, brep in zip(phases, poses, bows, draw_pts, reps,
                                                                                   body_reps):
            f = {"block": block, "phase": phase, "pose": pose, "rep": {**rep, **brep}, "spec": spec}
            f.update(self.props(pose, spec, bow, point, prm, pitch))
            frames.append(f)
        return frames, rest_rep

    def show(self, f):
        """One of solve()'s frames on the scene: the pose, the bow, the arrow, and the string rebuilt through the
        nocking point (for the model, over the recurves while slack, straight to the tips once drawn)."""
        self.apply(f["pose"])
        self.bow.matrix_basis = self.H @ f["bow"] @ SOL_BOW
        self.arrow.hide_render = f["arrow"] is None
        if f["arrow"] is not None:
            self.arrow.matrix_basis = self.H @ f["arrow"] @ SOL_ARROW
        if MODEL:
            pts, k = self.string_points(f["bow"].inverted() @ f["nock"])
            world = self.H @ f["bow"]
            br.replace_mesh(self.string, string_bm([world @ p for p in pts], k, world.to_3x3() @ Vector((1.0, 0.0, 0.0))))
        else:
            top, bottom = (self.H @ f["bow"] @ e for e in STRING_ENDS)
            br.replace_mesh(self.string, br.string_mesh(top, self.H @ f["nock"], bottom))
        bpy.context.view_layer.update()

    # ------------------------------------------------------------------ the model's string and arrow rest
    def string_points(self, nock):
        """The model's string (bow frame) from the upper string nock over the recurve to the nocking point `nock`
        and on to the lower one; and the nocking point's index."""
        return sg.string_path(nock)

    def arrow_rest(self, pose, bow):
        """Where the model's arrow crosses the bow (bow frame): beside the riser on the archer's left, its shaft
        on the top of the bow hand's fist. The fist holds the bow the same way in every phase, so one pose serves."""
        self.apply(pose)
        co, _tr = hc.ac.world_mesh(bpy.data.objects[ARMS])
        inv = np.array((self.H @ bow).inverted())
        local = co @ inv[:3, :3].T + inv[:3, 3]
        g = sg.model_data()
        r = g["arrow"]["shaft_diameter_m"] / 2.0
        x = ARROW_SIDE * (g["variants"][sg.VARIANT]["at_arrow_pass"]["half_width_x"] + r + 0.0005)
        under = local[(np.abs(local[:, 0] - x) < r + 0.003) & (np.abs(local[:, 1]) < 0.03)
                      & (local[:, 2] > 0.0) & (local[:, 2] < 0.15)]
        if not len(under):
            print("## arrow rest: no fist under the arrow's line; it crosses at ARROW_PASS")
            return Vector((x, 0.0, ARROW_PASS)), {"fist_top_m": None}
        top = float(under[:, 2].max())
        return Vector((x, 0.0, top + r + 0.0005)), {"side_m": round(x, 4), "fist_top_m": round(top, 4),
                                                    "pass_m": round(top + r + 0.0005, 4)}

    def rest_gaps(self, f, r):
        """The nocked arrow where it crosses the bow: the gap (mm) between its shaft and the bow hand's skin, and
        between its shaft and the bow, within 4 cm of the crossing (negative: into it)."""
        m = self.H @ f["arrow"]
        o, d = np.array(m.translation), np.array(m.to_3x3().col[2].normalized())
        p = np.array(self.H @ f["bow"] @ self.arrow_pass)
        out = {}
        for key, obj in (("hand", bpy.data.objects[ARMS]), ("bow", self.bow)):
            co, _tr = hc.ac.world_mesh(obj)
            near = co[np.linalg.norm(co - p, axis=1) < 0.04]
            v = near - o
            gap = np.linalg.norm(v - np.outer(v @ d, d), axis=1) - r
            out[key] = round(float(gap.min()) * 1000, 1) if len(near) else None
        return out


if sg.LOOK == "2":            # look 2, for the author's review: the full draw anchored at his jaw, clear of his head,
    import look2_shot         # helmet and skirt (art/sentinel/gear/look2_shot.py); look 1 is the shot as above
    look2_shot.patch(Sentinel)


def string_bm(points, k, across):
    """br_common.string_mesh through more points: from the upper nock over the recurve to the nocking point
    (index k) and on to the lower nock; the square section kept square to `across` (the string plane's normal)."""
    bm = bmesh.new()
    br.add_tube(bm, points[:k + 1], 0.0045, segments=4, ups=[across] * (k + 1))
    br.add_tube(bm, points[k:], 0.0045, segments=4, ups=[across] * (len(points) - k))
    return bm


def grip_shell(bow):
    """The model's grip for the enclosure gate: the leather's outer face alone (the gate casts from the grip's
    axis, and the leather is a 3 mm shell over the wooden riser), as a temporary object on the bow's matrix."""
    me = bow.data
    leather = {i for i, m in enumerate(me.materials) if m.name.startswith("recurve_bow_grip_leather")}
    bm = bmesh.new()
    bm.from_mesh(me)
    inner = [f for f in bm.faces if f.material_index not in leather
             or Vector((f.calc_center_median().x, f.calc_center_median().y + 0.10, 0.0)).dot(f.normal) <= 0.0]
    bmesh.ops.delete(bm, geom=inner, context="FACES")
    shell = bpy.data.meshes.new("Sentinel_Gate_Grip_Shell")
    bm.to_mesh(shell)
    bm.free()
    shell["gear_model"] = sg.rb.KEY
    obj = bpy.data.objects.new("Sentinel_Gate_Grip_Shell", shell)
    bpy.context.scene.collection.objects.link(obj)
    obj.hide_render = True
    obj.matrix_world = bow.matrix_world.copy()
    bpy.context.view_layer.update()
    return obj


def fist_gate(sen):
    """grip_enclosure's gate for the bow hand on the bow's grip (the pose on show): is the grip held in the fist?"""
    prop = grip_shell(sen.bow) if MODEL else sen.bow
    rep = ge.check_enclosure(sen.rig, bpy.data.objects[ARMS], prop, side="l", grip_center_local_m=(0.0, -0.10, 0.0),
                             shaft_axis_local=(0.0, 0.0, 1.0), grip_half_span_m=0.04)
    if MODEL:
        shell = prop.data
        bpy.data.objects.remove(prop, do_unlink=True)
        bpy.data.meshes.remove(shell)
    return {"pass": rep["passes_enclosure_gate"],
            "failed": [k for k, v in rep["criteria"].items() if not v],
            "palm_gap_mm": round(rep["palm"]["palmar_gap_m"] * 1000, 2),
            "palm_overlap_mm": round(rep["palm"]["overlap_m"] * 1000, 2),
            "finger_overlap_mm": {d: round(e["overlap_m"] * 1000, 2) for d, e in rep["digits"].items()},
            "finger_pad_gap_mm": {d: round(min(e["proximal_pad_gap_m"], e["middle_pad_gap_m"]) * 1000, 2)
                                  for d, e in rep["digits"].items()},
            "coverage_deg": round(rep["coverage"]["palm_and_fingers_deg"], 1),
            "knuckle_row_deg": round(rep["knuckle_axis_error_deg"], 2),
            "grip_radius_mm_flat_vertex": [round(rep["shaft"]["flat_radius_m"] * 1000, 2),
                                           round(rep["shaft"]["vertex_radius_m"] * 1000, 2)],
            "summary": ge.summary_lines(rep)}


def frame_box(name, centre, half):
    """Eight loose vertices round `centre`: a close-up's framing for hc.render_views (it renders nothing)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(Vector(centre) + Vector((sx, sy, sz)) * half) for sx in (-1, 1) for sy in (-1, 1)
                    for sz in (-1, 1)], [], [])
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def still(sen, frames, show, checks):
    """Full draw (draw 8) for compare_bow.py's old/new sheet: the review sheet's three views, then close-ups of the
    bow, the bow hand from the front and from behind (the arrow's side) and the draw hand; into _work/still_<gear>/."""
    i = next(k for k, f in enumerate(frames) if (f["block"], f["phase"]) == ("draw", 8))
    f = frames[i]
    gear = sg.GEAR["source"]
    state = f"still_{gear}"
    everything = lambda: sen.body + [sen.bow, sen.arrow, sen.string, sen.quiver, sen.shield]  # noqa: E731
    views = hc.render_views(state, 1, lambda _k: show(i), everything, ["draw 8"], tag="body", turntable=sen.tt)["views"]
    boxes = {"bow_hand": frame_box("Still_Frame_Bow_Hand", sen.H @ (f["pose"].m["hand_l"] @ sen.sock_l).translation, 0.09),
             "draw_hand": frame_box("Still_Frame_Draw_Hand", sen.H @ (f["pose"].m["hand_r"] @ sen.sock_r).translation, 0.11)}
    three_q = hc.THREE_Q_DIR
    for name, direction, ppm, framed in (
            ("bow", three_q, 300.0, lambda: [sen.bow, sen.string, sen.arrow]),
            ("bow_hand", three_q, 1000.0, lambda: [boxes["bow_hand"]]),
            ("bow_hand_back", (-1.0, 0.25, -0.35), 1000.0, lambda: [boxes["bow_hand"]]),
            ("draw_hand", three_q, 800.0, lambda: [boxes["draw_hand"]])):
        hc.THREE_Q_DIR = direction
        try:
            v = hc.render_views(state, 1, lambda _k: show(i), framed, ["draw 8"], views=("3q",), tag=name,
                                ppm={"3q": ppm}, turntable=sen.tt)["views"]["3q"]
        finally:
            hc.THREE_Q_DIR = three_q
        v["direction"] = list(direction)
        views[name] = v
    for box in boxes.values():
        bpy.data.objects.remove(box, do_unlink=True)
    at = {k: (v[i] if isinstance(v, list) else v) for k, v in checks["crossings_per_phase"].items()}
    hc.write_json(hc.WORK / state / "still.json", {"gear": gear, "phase": "draw 8", "views": views,
                                                    "crossings": at, "crossings_max": checks["crossings_max"],
                                                    "crossings_per_phase": checks["crossings_per_phase"],
                                                    "bow": checks.get("bow"),
                                                    "arrow_rest_gaps_mm": checks["arrow_rest_gaps_mm"].get("draw 8"),
                                                    "fist_gate": checks["fist_gate_draw_8"],
                                                    "draw_length_m": checks["draw_length_m"]})
    print("## still", state, {k: v["paths"][0] for k, v in views.items()})


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["level"]
    render = "norender" not in argv
    heights = [a for a in argv if a in PITCH]
    sen = Sentinel()
    report = {"source": "art/sentinel/Sentinel_Actions.blend (Sol's outfit and props, read only)", "heights": {}}
    old = DATA / "shot.json"
    if old.exists():                                   # rebuilding some heights keeps the others' records
        report = json.loads(old.read_text(encoding="utf-8"))
    print("## gear", sg.GEAR["source"], "brace", round(sen.brace, 4), "string ends", [tuple(round(v, 4) for v in e) for e in sen.ends])
    base = shot_phases("level")
    base_poses = [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base]
    prm = sen.search_grip(base, base_poses)
    print("## grip chosen", prm)
    for height in heights:
        frames, rest_rep = sen.solve(height, prm)
        print("## arrow rest", rest_rep)

        def show(i, frames=frames):
            sen.show(frames[i])

        # checks
        labels = [f"{f['block']} {f['phase']}" for f in frames]
        cross = {"bow_body": [], "arrow_body": [], "string_body": [], "arrow_bow": [], "quiver_body": []}
        rest_gaps = {}
        r_arrow = sg.model_data()["arrow"]["shaft_diameter_m"] / 2.0 if MODEL else 0.017
        for i, f in enumerate(frames):
            show(i)
            grip = (f["pose"].m["hand_l"] @ sen.sock_l).translation
            fist = (f["pose"].m["hand_r"] @ sen.sock_r).translation
            cross["bow_body"].append(crossings_away(sen.bow, sen.body + [sen.quiver, sen.shield], [sen.H @ grip], 0.12))
            # (while it is being drawn out, the arrow is still in the quiver)
            cross["arrow_body"].append(0 if sen.arrow.hide_render else
                                       crossings_away(sen.arrow, sen.body + ([sen.shield] if f["spec"]["arrow"] == "hand"
                                                                             else [sen.quiver, sen.shield]),
                                                      [sen.H @ fist, sen.H @ grip], 0.12))
            # the string past the fists; the arrow through the bow; the quiver's arrows past the draw fist
            cross["string_body"].append(crossings_away(sen.string, sen.body + [sen.quiver, sen.shield],
                                                       [sen.H @ fist, sen.H @ grip], 0.12))
            cross["arrow_bow"].append(0 if sen.arrow.hide_render else hc.ac.overlap_pairs(sen.arrow, sen.bow))
            cross["quiver_body"].append(crossings_away(sen.quiver, sen.body, [sen.H @ fist], 0.12))
            if f["spec"]["arrow"] == "string":
                rest_gaps[labels[i]] = sen.rest_gaps(f, r_arrow)
        full = labels.index("draw 8")
        show(full)
        gate = fist_gate(sen)
        print("## fist gate, draw 8:", gate["pass"], gate["failed"], *gate["summary"], sep="\n## ")
        for i in range(len(frames)):                       # (for the log: what each prop crosses, and where on it)
            for key, obj in (("arrow_body", sen.arrow), ("bow_body", sen.bow), ("string_body", sen.string)):
                if not cross[key][i]:
                    continue
                show(i)
                co, tr = hc.ac.world_mesh(obj)
                ptree = BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)
                inv = obj.matrix_world.inverted()
                for o in sen.body + [sen.quiver, sen.shield]:
                    c2, t2 = hc.ac.world_mesh(o)
                    pairs = ptree.overlap(BVHTree.FromPolygons(c2.tolist(), t2.tolist(), all_triangles=True))
                    if pairs:
                        zs = [(inv @ Vector(co[tr[k]].mean(axis=0).tolist())).z for k, _j in pairs]
                        print("## crossing", key, labels[i], o.name, len(pairs), round(min(zs), 2), round(max(zs), 2))
        seq = frames + frames[:1]
        past = {x: [round(100.0 * ((b["rep"][f"elbow_{x}"] - a["rep"][f"elbow_{x}"]).length
                                   - (b["rep"][f"wrist_pt_{x}"] - a["rep"][f"wrist_pt_{x}"]).length), 1)
                    for a, b in zip(seq, seq[1:])] for x in "lr"}
        release_at = next(i for i, f in enumerate(frames) if f["block"] == "release" and f["phase"] == 6)
        checks = {
            "phases": labels,
            "wrist_deg_per_phase": {x: [round(f["rep"][f"arm_{x}"]["wrist_deg"], 1) for f in frames] for x in "lr"},
            "wrist_deg_max": {x: round(max(f["rep"][f"arm_{x}"]["wrist_deg"] for f in frames), 1) for x in "lr"},
            "elbow_deg": {x: [round(min(f["rep"][f"arm_{x}"]["elbow_deg"] for f in frames), 1),
                              round(max(f["rep"][f"arm_{x}"]["elbow_deg"] for f in frames), 1)] for x in "lr"},
            "arms_short_mm_max": {x: round(max(f["rep"][f"arm_{x}"]["short_mm"] for f in frames), 1) for x in "lr"},
            "legs": {"short_mm_max": round(max(f["rep"][f"leg_{x}"]["short_mm"] for f in frames for x in "lr"), 1),
                     "knee_deg": [round(min(f["rep"][f"leg_{x}"]["knee_deg"] for f in frames for x in "lr"), 1),
                                  round(max(f["rep"][f"leg_{x}"]["knee_deg"] for f in frames for x in "lr"), 1)],
                     "ankle_off_mm_max": round(max(f["rep"][f"leg_{x}"]["ankle_off_mm"] for f in frames for x in "lr"), 1)},
            "elbow_past_wrist_cm_per_step": past,
            "elbow_past_wrist_cm_max": {x: max(v) for x, v in past.items()},
            "crossings_per_phase": cross,
            "crossings_max": {k: max(v) for k, v in cross.items()},
            "draw_length_m": round(sen.draw_length(frames[7]["pose"], 0.0, prm), 3),
            "pitch_deg": PITCH[height],
            "arrow_leaves": f"release phase 6 (frame {release_at + 1} of the sheet)",
            "grip": prm,
            "bow": bow_record(sen),
            "arrow_rest": rest_rep,
            "arrow_rest_gaps_mm": rest_gaps,
            "fist_gate_draw_8": {k: v for k, v in gate.items() if k != "summary"}}
        print("## checks", height, {k: v for k, v in checks.items() if k not in ("phases", "crossings_per_phase",
                                                                                  "elbow_past_wrist_cm_per_step")})
        print("## per phase", height, labels, cross, past,
              {x: [round(f["rep"][f"arm_{x}"]["short_mm"]) for f in frames] for x in "lr"})
        report["heights"][height] = {"checks": checks,
                                     "slots": {"draw": "256-319", "aim": SLOTS[height][0], "release": SLOTS[height][1]}}
        if "still" in argv and height == "level":
            still(sen, frames, show, checks)
        if not render:
            continue
        state = f"shot_{height}"
        meshes = lambda: sen.body + [sen.bow, sen.arrow, sen.string, sen.quiver, sen.shield]  # noqa: E731
        n_draw = 8
        blocks = []
        for name, sel in (("draw 1-8", range(0, n_draw)), (f"aim ({height}) and release", range(n_draw, len(frames)))):
            sel = list(sel)
            b = hc.render_views(state, len(sel), lambda i, sel=sel: show(sel[i]), meshes, [labels[i] for i in sel],
                                tag=f"p{sel[0]:02d}", turntable=sen.tt)
            b["heading"] = name
            blocks.append(b)
        aim = [n_draw - 1 + k for k in AIM_TABLE[height]]
        order = [k - 1 for k in DRAW_TABLE] + aim + [n_draw + len(set(AIM_TABLE[height])) + k - 1 for k in RELEASE_TABLE]
        movie = hc.render_mp4(state, len(frames), show, meshes, [(i, DELAY) for i in order] * 2, state, turntable=sen.tt)
        hc.write_sheet_manifest(state, blocks, TITLES[height], notes(height, checks, prm), movie, per_row=12)
    if render:
        hc.write_json(DATA / "shot.json", report)
    print("## done")


TITLES = {"level": "Sentinel shot, level (B3): Archer draw 1-8, aim 1, release 1-8",
          "up": "Sentinel shot, up (B3): Archer draw 1-8, aim up 1-4, release up 1-8",
          "down": "Sentinel shot, down (B3): Archer draw 1-8, aim down 1-4, release down 1-8"}
if MODEL:
    TITLES = {k: v.replace(" (B3):", " (B3), the author's recurve bow:") for k, v in TITLES.items()}


def bow_record(sen):
    """Which bow and arrow the run used, for shot.json and the sheet's notes."""
    if not MODEL:
        return {"gear": "procedural", "bow": "Sol's procedural bow, 0.96 m", "brace_m": BRACE,
                "arrow": "Sol's review arrow, 0.87 m, 34 mm thick", "quiver": "Sol's, three wooden stubs"}
    g = sg.model_data()
    v = g["variants"][sg.VARIANT]
    return {"gear": "model", "source": g["source"], "bow_variant": sg.VARIANT, "scale": v["scale"],
            "bow_tip_to_tip_m": v["tip_to_tip_m"], "grip_leather_m": v["grip_leather_m"],
            "brace_m": round(sen.brace, 4),
            "string": "ours (9 mm, br_common), from the model's string nocks over the recurves to the nocking point",
            "arrow_length_m": g["arrow"]["length_m"], "arrow_shaft_m": g["arrow"]["shaft_diameter_m"],
            "quiver": ("Sol's case holding three of the model's arrows" if sg.GEAR["quiver"] == "model"
                       else "Sol's, three wooden stubs")}


def notes(height, c, prm):
    aim, release = SLOTS[height]
    if MODEL:
        b = c["bow"]
        gaps = [g for g in c["arrow_rest_gaps_mm"].values()]
        gear = (f"The author's recurve bow (CGTrader \"Recurve Bow\" by formidabelt), {b['bow_tip_to_tip_m']:.2f} m tip to tip, "
                f"strung from its own nocks over the recurves (brace {b['brace_m']:.2f} m); its {b['arrow_length_m']:.2f} m "
                f"arrow lies on the bow fist, left of the riser. {b['quiver'].replace('case', 'quiver')}; Sol's back shield.")
        rest = (f" The nocked arrow: shaft to the fist {min(g['hand'] for g in gaps)} to {max(g['hand'] for g in gaps)} mm, "
                f"to the bow {min(g['bow'] for g in gaps)} mm or more. Bow fist, grip gate at full draw: "
                + ("pass." if c["fist_gate_draw_8"]["pass"] else f"fails {', '.join(c['fist_gate_draw_8']['failed'])}."))
    else:
        gear, rest = "Sol's bow, arrow (34 mm thick), quiver and back shield.", ""
    x = c["crossings_max"]
    return [
        f"Carrier: Archer. Draw 256-319 (8 phases, table 1 x4, 2 x3, 3-8 x2), aim {aim} "
        f"({'phase 1' if height == 'level' else '4 phases, 1,1,2,2,3,3,4,4'}), release {release} (8 phases, 1, 2 x2, 3 x3, "
        "4 x4, 5 x5, 6, 7, 8 x6); 3 updates per entry. The arrow leaves on release phase 6; the game flies its own.",
        "Whole body: feet set side-on (left foot to the target) for the whole shot; hips and chest turn until the shoulders "
        "line up with the arrow; the head faces the target; the draw to the jaw with the left shoulder leading; the loose "
        "snaps the string home, the hand flies back past the ear; follow-through, then down to the quiver for the next arrow."
        + ("" if height == "level" else f" Aimed {'up' if height == 'up' else 'down'} {abs(c['pitch_deg']):.0f} deg by "
           "bending sideways at the waist, the arms keeping their line."),
        f"One grip on the bow throughout (turned {prm['roll']:.0f} deg in the fist), canted {prm['full_cant']:.0f} deg at full "
        f"draw ({c['draw_length_m']} m to the jaw), nocked in front of the chest; the draw hand closes on the string like on "
        f"a thin shaft (grip-wrap's B3 power grip). {gear}",
        f"Wrists from straight, worst phase: bow hand {c['wrist_deg_max']['l']} deg, draw hand {c['wrist_deg_max']['r']} deg. "
        f"Elbow moves past the wrist's between phases: at most {c['elbow_past_wrist_cm_max']['l']} / "
        f"{c['elbow_past_wrist_cm_max']['r']} cm. Arms short: {c['arms_short_mm_max']['l']} / {c['arms_short_mm_max']['r']} mm; "
        f"legs short {c['legs']['short_mm_max']} mm, feet planted within {c['legs']['ankle_off_mm_max']} mm.",
        f"Crossings, worst phase: bow/body {x['bow_body']}, arrow/body {x['arrow_body']}, string/body {x['string_body']}, "
        f"arrow/bow {x['arrow_bow']}, quiver/body {x['quiver_body']} (the fists on what they hold left out).{rest}",
        "Movie timing: the game's tables, one frame per update at 40 per second, twice."]


if __name__ == "__main__":
    main()
