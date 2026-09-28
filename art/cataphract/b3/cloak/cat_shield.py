"""The Cataphract's long teardrop shield (the author, 2026-09-27; DESIGN.md): sheffrator's shield, prepared by
prepare_shield.py into art/cataphract/b3/gear/_source/prepared/shield.blend, carried on the rider's left arm.
Opt-in with the cloak (unit_cataphract_cloak.py): cat_common, the builders and the atlas's unit module are unchanged.

The model and everything made from it stay in the git-ignored gear/_source/ (the repository keeps only renders of
downloaded models, CREDITS.md): strip_models() before any .blend save (these tools save none).

The carry (CARRY): the shield rides the left forearm, as a shield's straps hold it (its arm pad on the forearm),
its face turned out to his left and a little forward, its point down past the horse's left shoulder. The rein fist
that carries it is moved out to his left (HAND) and the arm solved again (rearm), so the forearm runs outside his
thigh; the reins follow the fist. The shield is fitted once in the rider's seated pose and then carried by the
forearm: at the same point along it, turned with the saddle and by half (TURN) the least turn that takes the
forearm's line at rest to its line in the frame (the forearm's roll about its own line, which the arm's solve leaves
free, does not turn it). In a death it drops clear when he lets go of the reins (unit_cataphract_cloak.py).
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
PREPARED = HERE.parent / "gear" / "_source" / "prepared"
SHIELD_FILE = PREPARED / "shield.blend"
KEY = "sheffrator_shield"
MODEL_LENGTH = 1.0046                   # m: the model's board from the point to the top (shield.json, board)
# the carry, in the rider's seated pose: the arm pad's centre this far along the forearm from the elbow and this far
# out from its axis (along the face's normal), the face's normal and the shield's up (world, the unit facing -y),
# and the shield's length (the model's 1.00 m scaled). The face turns out to his left and a little forward and up,
# so the board leans in at the top and its point hangs out over the barding. `out` keeps the board's back off his
# rein fist where the melee's wind-ups turn it (at 0.10 his knuckles touch it in melee A). The length is the longest
# that fits in 5 cm steps on the Quaternius horse: at 1.35 m the point touches the barding's skirt at the gallop's
# sample 13 (family A); at 1.30 m it clears the skirt by 6 mm. On the Kenchoo horse, with his legs riding outside
# its barding (art/cataphract/b3/kenchoo_barding.py), the face turns up a little more (0.16, from 0.10) so the
# board's lower half clears his wider left leg and its stirrup leather in melee A's wind-up; every state frame of
# both families (walk, gallop, idle, celebrate, melee): no crossing with the horse, the barding, the saddle, the
# reins, the helmet or any part of him, the point 16 cm off the skirt in the gallop.
CARRY = {"along": 0.75, "out": 0.12, "normal": (1.0, -0.3, 0.16), "up": (0.0, -0.02, 1.0), "length": 1.30}
# the rein fist that carries the shield: moved out to his left and a little down (the saddle frame: x left, y back,
# z up) so the forearm runs outside his thigh through the shield's straps; the elbow at the ride's calibrated rein
# swivel (data/ride.json) in every frame
HAND = (0.18, 0.0, -0.05)
# the share of the forearm's turn (from its line at rest) the shield follows: all of it swings the point into his
# thigh as the rein arm draws in on the melee's wind-up; half keeps it clear and still turns it with the arm
TURN = 0.5
SWIVELS = [float(s) for s in range(-180, 181, 15)]
_MODELS = {}


def shield_mesh():
    """The prepared shield's mesh (the model's frame: metres, Z up, the point down, the face toward -Y), appended
    once per process with its materials and packed textures."""
    if KEY not in _MODELS:
        if not SHIELD_FILE.exists():
            raise FileNotFoundError(f"{SHIELD_FILE} is missing: run art/cataphract/b3/cloak/prepare_shield.py "
                                    "(art/cataphract/b3/cloak/README.md)")
        with bpy.data.libraries.load(str(SHIELD_FILE), link=False) as (src, dst):
            dst.meshes = list(src.meshes)
        me = dst.meshes[0]
        me.use_fake_user = False
        _MODELS[KEY] = me
        print(f"## gear {KEY}: {me.name} from {SHIELD_FILE.name} ({me.get('gear_source')})")
    return _MODELS[KEY]


def info():
    return json.loads((PREPARED / "shield.json").read_text(encoding="utf-8"))


def strip_models():
    """Before saving any .blend: every object on the shield's model mesh gets an empty mesh, then the model's
    meshes, materials and images leave bpy.data."""
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and obj.data.get("gear_model") == KEY:
            obj.data = bpy.data.meshes.new(obj.name + "_Stripped")
    for blocks in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get("gear_model") == KEY]:
            blocks.remove(block)
    _MODELS.clear()


def rearm(rider, pose, S, swivel=None):
    """The pose with the rein fist moved by HAND (the saddle frame S) and the left arm solved again for it: the elbow
    at `swivel`, or (None) at the swivel with the straightest wrist. Returns (pose, the arm's report, swivel)."""
    hand = Matrix.Translation(S.to_3x3() @ Vector(HAND)) @ pose.m["hand_l"]
    rs = S.to_3x3()
    if swivel is None:
        best = None
        for sw in SWIVELS:
            rep = rider._arm(pose.clone(), "l", hand, rs, sw)
            key = (rep["short_mm"] > 1.0, rep["wrist_deg"])
            if best is None or key < best[0]:
                best = (key, sw)
        swivel = best[1]
    out = pose.clone()
    rep = rider._arm(out, "l", hand, rs, swivel)
    return out, rep, swivel


class Shield:
    """The shield as an object on the review turntable (every facing carries it), its carry on the left forearm, its
    team colour, and its plate for the cloak's collisions."""

    def __init__(self, st, carry=None):
        self.st, self.sc = st, st.sc
        self.carry = dict(CARRY, **(carry or {}))
        me = shield_mesh()
        self.obj = bpy.data.objects.new("Cataphract_Shield", me)
        bpy.context.scene.collection.objects.link(self.obj)
        self.obj.parent = self.sc.tt
        self.obj.matrix_parent_inverse = Matrix.Identity(4)
        self.obj["team_colour"] = 1.0
        meta = info()
        self.pad = Vector(meta["arm_pad"]["centre"])
        self.outline = np.array(meta["board"]["outline_xz"])     # the board in its plane (model x, z)
        self.y_range = (meta["mesh"]["lo"][1], meta["mesh"]["hi"][1])  # the boss in front to the straps behind
        self.centre = Vector(((meta["board"]["lo"][0] + meta["board"]["hi"][0]) / 2, 0.0,
                              (meta["board"]["lo"][2] + meta["board"]["hi"][2]) / 2))
        self.scale = self.carry["length"] / MODEL_LENGTH
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        self.co = co.reshape(-1, 3)
        # the rider's seated pose (family A's carry on the saddle at rest) with the shield's rein fist
        ref0, _rep, _w = st.carry(st.s0, 0.0, "A")
        self.S0 = st.s0.copy()
        self.ref, self.ref_arm, self.swivel = rearm(st.rider, ref0, self.S0, st.calib["reins"]["swivel"])
        self.fit()

    def rearm(self, pose, S):
        """A frame's pose with the shield's rein fist (the swivel fitted at rest). Returns (pose, the arm's report)."""
        out, rep, _sw = rearm(self.st.rider, pose, S, self.swivel)
        return out, rep

    def fit(self):
        """The shield's placement on the forearm, from the rider's seated pose."""
        c = self.carry
        elbow, wrist = self.ref.head("lowerarm_l"), self.ref.head("hand_l")
        n = Vector(c["normal"]).normalized()
        u = Vector(c["up"])
        u = (u - n * u.dot(n)).normalized()
        a = u.cross(n)                                      # the model's +x: its across axis
        # model axes -> world: +x -> a, -y -> n (the face), +z -> u
        rot = Matrix((a, -n, u)).transposed().to_4x4()
        pad = elbow.lerp(wrist, c["along"]) + n * c["out"]
        world = Matrix.Translation(pad) @ rot @ Matrix.Scale(self.scale, 4) @ Matrix.Translation(-self.pad)
        self.line0 = (self.S0.to_3x3().inverted() @ (wrist - elbow)).normalized()
        self.local = self.forearm(self.ref, self.S0).inverted() @ world

    def forearm(self, pose, S):
        """The frame the shield rides in: at the carry's point along the forearm, turned with the saddle S and by
        TURN of the least turn from the forearm's line at rest to its line now (both in the saddle's frame)."""
        e, w = pose.head("lowerarm_l"), pose.head("hand_l")
        rs = S.to_3x3()
        now = (rs.inverted() @ (w - e)).normalized()
        turn = Quaternion().slerp(self.line0.rotation_difference(now), TURN).to_matrix()
        return Matrix.Translation(e.lerp(w, self.carry["along"])) @ (rs @ turn).to_4x4()

    def matrix(self, pose, S):
        """The shield's matrix (the turntable's space) on the forearm of `pose`, on saddle frame S."""
        return self.forearm(pose, S) @ self.local

    def show(self, m):
        self.obj.matrix_basis = m

    def tint(self, team):
        """The face in a team's colour as the game would show it (the shader multiplies the sRGB sprite by
        (1 - s) + s x team, s = 0.76; here in linear, near enough for the close-ups), or neutral (None: the atlas)."""
        s = 0.76
        k = (1.0, 1.0, 1.0) if team is None else tuple(((1.0 - s) + s * t) ** 2.2 for t in team)
        for mat in self.obj.data.materials:
            if mat is not None and mat.get("team_colour"):
                mat.node_tree.nodes["tint"].inputs[7].default_value = (*k, 1.0)

    # ------------------------------------------------------------------------------------------ for a drop
    def points(self, m):
        """The mesh's vertices placed by matrix m (numpy, world)."""
        mm = np.array(m)
        return self.co @ mm[:3, :3].T + mm[:3, 3]

    def lowest(self, m):
        return float(self.points(m)[:, 2].min())

    def centred(self, m):
        """m as (the board's centre frame, unscaled) for a drop, and back: centred(m) -> C; placed(C) -> m."""
        C = m @ Matrix.Translation(self.centre) @ Matrix.Scale(1.0 / self.scale, 4)
        t, q, _s = C.decompose()
        return Matrix.Translation(t) @ q.to_matrix().to_4x4()

    def placed(self, C):
        return C @ Matrix.Scale(self.scale, 4) @ Matrix.Translation(-self.centre)

    def flat(self, heading):
        """The board's centre frame lying face up on the ground, its point toward `heading` (world, level)."""
        h = Vector((heading[0], heading[1], 0.0)).normalized()
        down = Vector((0.0, 0.0, -1.0))                     # model +y (the back) down: the face up
        x = down.cross(-h)                                  # model +z (the top) away from the point
        return Matrix((x, down, -h)).transposed()


def plate(shield, m):
    """The shield for the cloak's collider at matrix m: the matrix (numpy 4x4, model units in, world out), the
    board's outline in its plane (model x, z: a convex hull, counter-clockwise) and the depth it spans (model y)."""
    return {"m": np.array(m), "outline": shield.outline, "y": shield.y_range, "scale": shield.scale}


if __name__ == "__main__":
    sys.exit("cat_shield.py is a module (unit_cataphract_cloak.py, cloak_review.py)")
