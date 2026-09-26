"""Item 3: the Border Rider mounted on the horse's walk and gallop (review of the seat and the kit).

Run on the uniform-scale base from the repository root (run_border_rider.ps1 runs it; the base is only
read, never saved):
  blender --background -t 2 --factory-startup --python-exit-code 1 \
      art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend \
      --python art/border_rider/build_mounted.py
then:  py -3 art/horse/sheet.py mounted_walk art/border_rider  (and mounted_gallop)

Calibrated once (data/mounted.json keeps the numbers):
- the seat height, on the horse's rest pose: the rider's crotch 4 mm above the saddle's seat;
- the bow hold: the shot's one grip and low hold (br_common.BOW_GRIP, found by build_actions.py's
  search), so riding to shooting does not jump; the elbow swivel with the straightest left wrist over
  the rest pose and 8 gait samples;
- the right fist on the thigh: where along the thigh, its turn, how far on its side and the elbow
  swivel, for the straightest wrist over the same samples.
Then per gait, 32 samples (the carriers' 16 phases + 16 x): the horse's gait action, the rider posed on
it (br_common), the slung spear simulated over the loop, the strap and reins rebuilt, checks, renders,
and Border_Rider_Mounted.blend with the actions Border_Rider_<Gait> (frame k = sample k, 32 = 0) and
Border_Rider_<Gait>__BR_Spear. The strap and reins are meshes rebuilt per frame by this script; the
saved file holds them at the walk's sample 0.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import br_common as br  # noqa: E402

hc = br.hc
sys.path.insert(0, str(br.ART / "horse"))
import horse_gaits as hg  # noqa: E402

GAITS = (("walk", "Horse_Walk"), ("gallop", "Horse_Gallop"))
SWIVELS = list(range(-120, 121, 15))
CLOSEUPS = (0, 8, 16, 24)
CLOSE_VIEWS = {"outside": (Vector((-1.0, 0.1, -0.25)), "from the outside"),
               "front": (Vector((-0.2, 1.0, -0.3)), "from the front")}
ALONG, YAWS = (0.25, 0.35, 0.45), (-45, -20, 0, 20, 45)


def tree_of(objs):
    cos, tris, off = [], [], 0
    for o in objs:
        co, tr = hc.ac.world_mesh(o)
        cos.append(co)
        tris.append(tr + off)
        off += len(co)
    co, tr = np.vstack(cos), np.vstack(tris)
    return BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True)


def tree_away(objs, point, radius):
    """The surface of `objs` without its triangles within `radius` of `point` (a fist on what it holds)."""
    cos, tris, off = [], [], 0
    for o in objs:
        co, tr = hc.ac.world_mesh(o)
        far = np.linalg.norm(co[tr].mean(axis=1) - np.array(point), axis=1) > radius
        cos.append(co)
        tris.append(tr[far] + off)
        off += len(co)
    return BVHTree.FromPolygons(np.vstack(cos).tolist(), np.vstack(tris).tolist(), all_triangles=True)


def bow_crossings(bow, matrix, trees):
    """Triangle pairs where the bow placed at `matrix` crosses the surfaces in `trees`."""
    pts = [matrix @ v.co for v in bow.data.vertices]
    tris = [(p.vertices[0], p.vertices[i], p.vertices[i + 1]) for p in bow.data.polygons
            for i in range(1, len(p.vertices) - 1)]
    mesh = BVHTree.FromPolygons(pts, tris, all_triangles=True)
    return sum(len(mesh.overlap(t)) for t in trees)


class Rider:
    def __init__(self, sc):
        self.sc = sc
        self.pose0 = br.Pose(sc.rig).fk({})
        self.rest_rot = {n: self.pose0.m[n].to_3x3() for n in self.pose0.order}
        self.digits = {n: q.to_matrix().to_4x4() for n, q in sc.grip["l"]["digits"].items()}
        self.pelvis = br.PELVIS.copy()
        self.stirrup = br.STIRRUP.copy()
        self.roll, self.swivel_l, self.swivel_r = 0.0, 0.0, 0.0
        self.along_r, self.yaw_r, self.roll_r = 0.35, 0.0, 0.0
        self.tilt = br.BOW_TILT
        self.hold = (br.BOW_TILT, 0.0, 0.0, 0.0)     # the riding hold: tilt, turn (deg), up and back (m)
        hl = self.pose0.m["hand_l"]
        # the fist's palm side, in the left hand's frame: from the grip axis toward the metacarpals
        sock = sc.grip["l"]["socket"]
        palm = hl.inverted() @ (0.5 * (self.pose0.head("hand_l") + self.pose0.head("middle_01_l")))
        axis = sock.to_3x3() @ Vector((0.0, 0.0, 1.0))
        v = palm - sock.translation
        self.palm_l = (v - axis * v.dot(axis)).normalized()
        hr = self.pose0.m["hand_r"].inverted()
        wrist, knuckle = hr @ self.pose0.head("hand_r"), hr @ self.pose0.head("middle_01_r")
        self.fingers_r = (knuckle - wrist).normalized()
        bend = (hr @ self.pose0.head("middle_03_r")) - knuckle
        self.palm_r = (bend - self.fingers_r * bend.dot(self.fingers_r)).normalized()
        self.contact_r = 0.5 * (wrist + knuckle) + self.palm_r * 0.03

    def bow_in_hand(self, roll):
        """Bow matrix in hand_l's frame: the grip socket turned about the grip axis by `roll` (deg) from
        the roll at which the string side faces the palm."""
        sock = self.sc.grip["l"]["socket"]
        palm_s = sock.to_3x3().inverted() @ self.palm_l
        base = math.atan2(palm_s.y, palm_s.x) - math.atan2(-1.0, 0.0)
        return sock @ Matrix.Rotation(base + math.radians(roll), 4, "Z")

    def solve(self, S, hp, absorb=0.0):
        """The riding pose for saddle frame S (horse pose hp), the chest pitched forward `absorb` rad more
        (the bounce): Pose, report and the bow's matrix."""
        pose, rep = self.body(S, absorb=absorb)
        bow = self.riding_bow(S, absorb)
        rep["arm_l"] = self._arm(pose, "l", bow @ self.bow_in_hand(self.roll).inverted(), S.to_3x3(), self.swivel_l)
        rep["arm_r"] = self._arm(pose, "r", self.thigh_hand(pose), S.to_3x3(), self.swivel_r)
        return pose, rep, bow

    def body(self, S, lean=None, twist=0.0, look=(0.0, None), absorb=0.0, digits=None):
        """Seat, legs, chest and head for saddle frame S (arms still on the rest pose). `lean` and `twist`
        in deg (twist + turns the chest left), `look` = the head's yaw and pitch (deg) in the horse's frame.
        Returns (Pose, report)."""
        pose = br.Pose(self.sc.rig).fk(self.digits if digits is None else digits)
        rs = S.to_3x3()
        pose.set("pelvis", Matrix.Translation(S @ self.pelvis) @ (rs @ self.rest_rot["pelvis"]).to_4x4())
        q_s = rs.to_quaternion()
        lean = math.radians(br.LEAN if lean is None else lean) + absorb
        turn = Quaternion(Vector((0, 0, 1)), math.radians(twist)) @ Quaternion(Vector((1, 0, 0)), lean)
        want = (Quaternion().slerp(q_s, 1.0 - br.STEADY) @ turn).to_matrix() @ self.rest_rot["spine_03"]
        delta = (want @ pose.m["spine_03"].to_3x3().inverted()).to_quaternion()
        for b, w in (("spine_01", 0.30), ("spine_02", 0.35), ("spine_03", 0.35)):
            pose.rotate(b, Quaternion().slerp(delta, w))
        yaw, pitch = look[0], br.HEAD_DOWN if look[1] is None else look[1]
        want = (Quaternion(Vector((0, 0, 1)), math.radians(yaw)) @ Quaternion(Vector((1, 0, 0)), math.radians(pitch))).to_matrix() @ self.rest_rot["Head"]
        delta = (want @ pose.m["Head"].to_3x3().inverted()).to_quaternion()
        for b in ("neck_01", "Head"):
            pose.rotate(b, Quaternion().slerp(delta, 0.5))
        rep = {}
        for side, s in (("l", 1.0), ("r", -1.0)):
            toe, pitch = math.radians(br.TOE_OUT), math.radians(br.FOOT_PITCH)
            f = rs @ Vector((s * math.sin(toe) * math.cos(pitch), -math.cos(toe) * math.cos(pitch), -math.sin(pitch)))
            ball = S @ Vector((s * self.stirrup.x, self.stirrup.y, self.stirrup.z))
            ankle = ball - f * pose.length[f"foot_{side}"]
            pole = rs @ Vector((s * br.KNEE_POLE.x, br.KNEE_POLE.y, br.KNEE_POLE.z))
            short, knee = br.hinge_limb(pose, f"thigh_{side}", f"calf_{side}", ankle, pole, self.sc.signs[f"thigh_{side}"])
            rest_y = self.rest_rot[f"foot_{side}"].col[1].normalized()
            r_foot = rest_y.rotation_difference(f).to_matrix() @ self.rest_rot[f"foot_{side}"]
            pose.set(f"foot_{side}", Matrix.Translation(pose.head(f"foot_{side}")) @ r_foot.to_4x4())
            rep[f"leg_{side}"] = {"short_mm": short * 1000, "knee_deg": knee,
                                  "ball_off_mm": (pose.head(f"ball_{side}") - ball).length * 1000}
        return pose, rep

    def riding_bow(self, S, absorb=0.0):
        """The bow's frame in the riding hold, the shot's low hold (build_actions.hold_bow): near LEFT_HAND
        beside the horse's left shoulder, moved up and back, tilted (upper limb in toward the rider) and
        turned about the saddle's up axis."""
        rs = S.to_3x3()
        tilt, yaw, up, fwd = self.hold
        grip = S @ (br.LEFT_HAND + Vector((0.0, fwd, up)))
        tilt = math.radians(tilt)
        turn = Quaternion(rs.col[2].normalized(), math.radians(yaw))
        z_b = turn @ (rs @ Vector((-math.sin(tilt), 0.0, math.cos(tilt))))
        y_b = turn @ (rs @ Vector((0.0, -1.0, 0.0)))
        y_b = (y_b - z_b * y_b.dot(z_b)).normalized()
        bow = Matrix.Translation(grip) @ Matrix((y_b.cross(z_b), y_b, z_b)).transposed().to_4x4()
        if absorb:                                   # the bow hand rides the chest's bounce (80 %)
            pivot = S @ self.pelvis
            turn = Quaternion(rs.col[0].normalized(), 0.8 * absorb).to_matrix().to_4x4()
            bow = Matrix.Translation(pivot) @ turn @ Matrix.Translation(-pivot) @ bow
        return bow

    def thigh_hand(self, pose):
        """The right fist resting on the right thigh (hand_r's frame)."""
        th0, th1 = pose.head("thigh_r"), pose.tail("thigh_r")
        along = (th1 - th0).normalized()
        up = (Vector((0, 0, 1)) - along * along.z).normalized()
        contact = th0 + (th1 - th0) * self.along_r + up * 0.075
        fwd = Quaternion(up, math.radians(self.yaw_r)) @ (along - up * along.dot(up)).normalized()
        m_loc = Matrix((self.fingers_r, self.palm_r, self.fingers_r.cross(self.palm_r))).transposed()
        down = Quaternion(fwd, math.radians(self.roll_r)) @ -up          # the fist may rest partly on its side
        m_w = Matrix((fwd, down, fwd.cross(down))).transposed()
        r_hand = m_w @ m_loc.inverted()
        return Matrix.Translation(contact - r_hand @ self.contact_r) @ r_hand.to_4x4()

    def _arm(self, pose, side, hand, rs, swivel):
        s = 1.0 if side == "l" else -1.0
        wrist = hand.translation
        axis = (wrist - pose.head(f"upperarm_{side}")).normalized()
        pole = Quaternion(axis, math.radians(swivel)) @ (rs @ Vector((s * 0.6, 0.8, -0.35)))
        short, elbow = br.hinge_limb(pose, f"upperarm_{side}", f"lowerarm_{side}", wrist, pole,
                                     self.sc.signs[f"upperarm_{side}"])
        pose.set(f"hand_{side}", Matrix.Translation(pose.head(f"hand_{side}")) @ hand.to_3x3().to_4x4())
        return {"short_mm": short * 1000, "elbow_deg": elbow,
                "wrist_deg": br.wrist_bend(pose, side, self.sc.grip[side]["straight"])}


def apply_rider(sc, pose):
    for n, m in pose.basis().items():
        sc.rig.pose.bones[n].matrix_basis = m
    bpy.context.view_layer.update()


def crotch_gap(sc, S):
    seat = S.translation
    low = 9.0
    for o in sc.body:
        co, _ = hc.ac.world_mesh(o)
        sel = co[(np.abs(co[:, 0] - seat.x) < 0.06) & (np.abs(co[:, 1] - seat.y) < 0.14)]
        if len(sel):
            low = min(low, float(sel[:, 2].min()))
    return low - seat.z


def crossings(objs, tree):
    n = 0
    for o in objs:
        co, tr = hc.ac.world_mesh(o)
        n += len(BVHTree.FromPolygons(co.tolist(), tr.tolist(), all_triangles=True).overlap(tree))
    return n


def placed(obj, matrix):
    obj.matrix_world = matrix
    bpy.context.view_layer.update()
    return obj


def hang(origin, down):
    """A frame at `origin` whose -Z runs along `down` (a hanging case or quiver)."""
    z = -Vector(down).normalized()
    x = Vector((1.0, 0.0, 0.0))
    x = (x - z * x.dot(z)).normalized()
    return Matrix.Translation(Vector(origin)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()


def set_strap(obj, path):
    bm = bmesh.new()
    br.add_band(bm, *path, width=0.034, thick=0.007)
    br.replace_mesh(obj, bm)


def set_reins(obj, reins):
    bm = bmesh.new()
    for r in reins:
        br.add_tube(bm, r, 0.0065, segments=4)
    br.replace_mesh(obj, bm)


def render_closeups(sc, state, show, grips, labels):
    """The left fist on the bow: 300 px tiles, 0.36 m across, clipped to 0.35 m either side of the grip."""
    rows = []
    hc.setup_render(True)
    for name, (d, text) in CLOSE_VIEWS.items():
        cam = hc.gk.ensure_camera(f"BR_Close_{name}")
        paths = []
        for i, k in enumerate(CLOSEUPS):
            show(k)
            hc.gk.aim_camera(cam, grips[k], d, 0.36)
            cam.data.clip_start, cam.data.clip_end = 30.0 - 0.35, 30.0 + 0.35
            path = hc.WORK / state / f"close_{name}_{i:02d}.png"
            hc.gk.render_png(cam, path, (300, 300))
            paths.append(str(path))
        rows.append({"label": ["left fist on the bow", text, "0.36 m across"], "paths": paths,
                     "labels": [labels[k] for k in CLOSEUPS]})
    return {"heading": "new grip: the left fist on the bow's grip, reins in the same fist", "custom_rows": rows,
            "labels": [labels[k] for k in CLOSEUPS]}


def setup():
    """The scene, the rider and the saddle socket at the horse's rest (shared with build_actions.py)."""
    sc = br.Scene()
    rider = Rider(sc)
    hr = sc.horse_rest()
    back_z = sc.back_height(br.SADDLE_Y)
    s0 = Matrix.Translation((0.0, br.SADDLE_Y, back_z + br.CLOTH + br.SEAT))
    calib = {"back_height_m": round(back_z, 4), "grip_mirror_check_mm": sc.mirror_mm,
             "grip_file": sc.grip["file"], "stirrup_m": list(rider.stirrup)}
    return sc, rider, hr, hr["Torso2"], back_z, s0, calib


def calibrate(sc, rider, hr, torso_rest, s0, calib):
    """Seat height, bow hold and right fist (see the module notes); returns the bow object."""
    horse_tree = tree_of([sc.horse_mesh])
    # 1. seat height: the crotch just above the seat
    for _ in range(3):
        pose, _rep, _bow = rider.solve(s0, hr)
        apply_rider(sc, pose)
        rider.pelvis.z += 0.004 - crotch_gap(sc, s0)
    calib["pelvis_above_seat_m"] = round(rider.pelvis.z, 4)
    # 2. the bow hold and 3. the right fist, judged on the rest pose and 8 samples of the two gaits
    bow = br.build_bow()
    bow.parent = sc.tt
    probe = [(s0, hr)]
    for _gait, action in GAITS:
        for k in (0, 8, 16, 24):
            hp = sc.horse_pose(action, k)
            probe.append((br.saddle_frame(hp, s0, torso_rest), hp))
    sc.horse_rest()

    def worst(key):
        reps = [rider.solve(S, hp)[1][key] for S, hp in probe]
        return max(r["short_mm"] for r in reps) > 1.0, max(r["wrist_deg"] for r in reps)

    # the bow is held as in the shot (its one grip and low hold), so riding to shooting does not jump; only
    # the elbow swivel is searched here
    g = br.BOW_GRIP
    rider.tilt, rider.roll = g["tilt"], g["roll"]
    rider.hold = (g["tilt"], g["yaw"], g["up"], g["fwd"])
    search = []
    for sw in SWIVELS:
        rider.swivel_l = sw
        search.append((*worst("arm_l"), sw))
    search.sort()
    far, wrist, rider.swivel_l = search[0]
    pose, _rep, bow_m = rider.solve(s0, hr)
    apply_rider(sc, pose)
    grip = (pose.m["hand_l"] @ sc.grip["l"]["socket"]).translation
    hits = bow_crossings(bow, bow_m, [horse_tree, tree_away(sc.body, grip, 0.12)])
    calib["bow_hold"] = {"from": "the shot's grip and low hold (br_common.BOW_GRIP)", "tilt_deg": rider.tilt,
                         "turn_deg": g["yaw"], "up_m": g["up"], "back_m": g["fwd"], "roll_deg": rider.roll,
                         "elbow_swivel_deg": rider.swivel_l, "wrist_deg": round(wrist, 2),
                         "bow_crossings_at_rest": hits, "out_of_reach": far}
    rs_search = []
    for along in ALONG:
        rider.along_r = along
        for yaw in YAWS:
            rider.yaw_r = yaw
            for roll in (-40, -20, 0, 20, 40):
                rider.roll_r = roll
                for sw in SWIVELS:
                    rider.swivel_r = sw
                    rs_search.append((*worst("arm_r"), along, yaw, roll, sw))
    rs_search.sort()
    far, wrist_r, rider.along_r, rider.yaw_r, rider.roll_r, rider.swivel_r = rs_search[0]
    calib["right_fist"] = {"along_thigh": rider.along_r, "fingers_turned_deg": rider.yaw_r, "on_its_side_deg": rider.roll_r,
                           "elbow_swivel_deg": rider.swivel_r, "wrist_deg": round(wrist_r, 2), "out_of_reach": far}
    print("## calibration", calib)
    return bow


def load_calibration(rider, calib):
    """Set the rider from a saved calibration (data/mounted.json)."""
    rider.pelvis.z = calib["pelvis_above_seat_m"]
    b, r = calib["bow_hold"], calib["right_fist"]
    rider.tilt, rider.roll, rider.swivel_l = b["tilt_deg"], b["roll_deg"], b["elbow_swivel_deg"]
    rider.hold = (b["tilt_deg"], b.get("turn_deg", 0.0), b.get("up_m", 0.0), b.get("back_m", 0.0))
    rider.along_r, rider.yaw_r, rider.roll_r, rider.swivel_r = (r["along_thigh"], r["fingers_turned_deg"],
                                                                r["on_its_side_deg"], r["elbow_swivel_deg"])


def build_kit(sc, rider, hr, back_z, bow=None, string=True):
    """The props, placed on the rider's and the horse's rest poses and bone-parented, plus the slung
    spear's anchors and the bit's rings (in the horse's Head bone frame)."""
    if bow is None:
        bow = br.build_bow(string=string)
        bow.parent = sc.tt
    rest = br.Pose(sc.rig).fk({})
    apply_rider(sc, rest)
    anchors = br.spear_anchors(tree_of([bpy.data.objects["Male_Peasant_Body"]]), rest)
    head_co, _ = hc.ac.world_mesh(bpy.data.objects["CC0_Head_Only"])
    top = head_co[head_co[:, 2] > head_co[:, 2].max() - 0.02]
    cap = placed(br.build_cap(), Matrix.Translation((float(top[:, 0].mean()), float(top[:, 1].mean()) + 0.01,
                                                     float(head_co[:, 2].max()) - 0.062)))
    br.parent_keep(cap, sc.rig, "Head")
    quiver = placed(br.build_quiver(), hang((-0.235, 0.09, 0.93), (-0.18, 0.50, -0.85)))
    br.parent_keep(quiver, sc.rig, "pelvis")
    case = placed(br.build_bow_case(), hang((0.235, 0.09, 0.93), (0.18, 0.50, -0.85)))
    br.parent_keep(case, sc.rig, "pelvis")
    placed(bow, rest.m["hand_l"] @ rider.bow_in_hand(rider.roll))
    br.parent_keep(bow, sc.rig, "hand_l")
    br.STIRRUP.x, br.STIRRUP.y, br.STIRRUP.z = rider.stirrup
    tack = br.build_tack(back_z)
    br.parent_keep(tack, sc.horse, "Torso2")
    spear = br.build_spear()
    spear.parent = sc.tt
    spear.rotation_mode = "QUATERNION"
    strap = br.mesh_object("BR_Spear_Strap", bmesh.new(), br.material("br_strap", "strap"), parent=sc.tt)
    reins = br.mesh_object("BR_Reins", bmesh.new(), br.material("br_strap", "strap"), parent=sc.tt)
    head_rest = hr["Head"]
    bit = {s: head_rest.inverted() @ (head_rest @ Vector((0.0, 0.85 * sc.horse.data.bones["Head"].length, 0.0))
                                      + Vector((s * 0.05, 0.0, -0.04))) for s in (1, -1)}
    kit = {"cap": cap, "quiver": quiver, "case": case, "bow": bow, "tack": tack, "spear": spear, "strap": strap,
           "reins": reins, "anchors": anchors, "bit": bit}
    kit["objects"] = [sc.horse_mesh, tack, spear, strap, reins, cap, quiver, case, bow]
    return kit


def main():
    sc, rider, hr, torso_rest, back_z, s0, calib = setup()
    bow = calibrate(sc, rider, hr, torso_rest, s0, calib)
    kit = build_kit(sc, rider, hr, back_z, bow)
    spear, strap, reins, quiver, case = kit["spear"], kit["strap"], kit["reins"], kit["quiver"], kit["case"]
    anchors, bit = kit["anchors"], kit["bit"]
    everything = lambda: kit["objects"] + sc.body  # noqa: E731

    report = {"calibration": calib, "gaits": {}}
    for gait, action in GAITS:
        state = f"mounted_{gait}"
        horse_poses = [sc.horse_pose(action, k) for k in range(br.N)]
        saddles = [br.saddle_frame(hp, s0, torso_rest) for hp in horse_poses]
        absorb = br.absorb_pitch(saddles)
        samples = []
        for hp, S, th in zip(horse_poses, saddles, absorb):
            pose, rep, bow_m = rider.solve(S, hp, th)
            samples.append({"hp": hp, "pose": pose, "rep": rep, "bow": bow_m, "S": S, "absorb_deg": math.degrees(th)})
        lines = [br.spear_rest_line(s["pose"], anchors) for s in samples]
        spears, sway = br.simulate_spear([p for p, _d in lines], [d for _p, d in lines],
                                         [s["pose"].m["spine_03"].to_3x3().col[0].copy() for s in samples])
        for s, m in zip(samples, spears):
            s["spear"] = m
            s["strap"] = br.strap_path(s["pose"], anchors, m)
            s["reins"] = br.rein_path(s["hp"]["Head"] @ bit[1], s["hp"]["Head"] @ bit[-1], s["bow"].translation, s["bow"])

        def show(i, action=action, samples=samples):
            hc.play(sc.horse, bpy.data.actions[action])
            hc.frame_set(i)
            apply_rider(sc, samples[i]["pose"])
            spear.matrix_basis = samples[i]["spear"]
            set_strap(strap, samples[i]["strap"])
            set_reins(reins, samples[i]["reins"])
            bpy.context.view_layer.update()

        # checks
        legs = [o for o in sc.body if o.name in ("Male_Peasant_Legs", "Male_Peasant_Feet")]
        cross = {"legs_horse": [], "spear_horse": [], "spear_rider": [], "quiver_horse": [], "case_horse": [],
                 "bow_horse": [], "bow_rider": []}
        for i in range(br.N):
            show(i)
            ht = tree_of([sc.horse_mesh])
            rt = tree_of(sc.body)
            cross["legs_horse"].append(crossings(legs, ht))
            cross["spear_horse"].append(crossings([spear], ht))
            cross["spear_rider"].append(crossings([spear], rt))
            cross["quiver_horse"].append(crossings([quiver], ht))
            cross["case_horse"].append(crossings([case], ht))
            grip = (samples[i]["pose"].m["hand_l"] @ sc.grip["l"]["socket"]).translation
            cross["bow_horse"].append(bow_crossings(bow, samples[i]["bow"], [ht]))
            cross["bow_rider"].append(bow_crossings(bow, samples[i]["bow"], [tree_away(sc.body, grip, 0.12)]))
        reps = [s["rep"] for s in samples]
        lengths = [sum((Vector(b) - Vector(a)).length for a, b in zip(r, r[1:])) for s in samples for r in s["reins"]]
        checks = {"seat": "the pelvis rides the saddle socket exactly (by construction)",
                  "ball_off_stirrup_mm_max": round(max(r[f"leg_{x}"]["ball_off_mm"] for r in reps for x in "lr"), 2),
                  "legs_short_mm_max": round(max(r[f"leg_{x}"]["short_mm"] for r in reps for x in "lr"), 2),
                  "knee_bend_deg": [round(min(r[f"leg_{x}"]["knee_deg"] for r in reps for x in "lr"), 1),
                                    round(max(r[f"leg_{x}"]["knee_deg"] for r in reps for x in "lr"), 1)],
                  "arms_short_mm_max": {x: round(max(r[f"arm_{x}"]["short_mm"] for r in reps), 2) for x in "lr"},
                  "wrist_deg_max": {x: round(max(r[f"arm_{x}"]["wrist_deg"] for r in reps), 2) for x in "lr"},
                  "elbow_bend_deg": {x: [round(min(r[f"arm_{x}"]["elbow_deg"] for r in reps), 1),
                                         round(max(r[f"arm_{x}"]["elbow_deg"] for r in reps), 1)] for x in "lr"},
                  "crossings_max": {k: max(v) for k, v in cross.items()},
                  "spear_sway_deg": [round(min(sway), 2), round(float(np.mean(sway)), 2), round(max(sway), 2)],
                  "chest_absorb_deg": [round(min(s["absorb_deg"] for s in samples), 2),
                                       round(max(s["absorb_deg"] for s in samples), 2)],
                  "rein_length_m": [round(min(lengths), 3), round(max(lengths), 3)]}
        report["gaits"][gait] = {"horse_action": action, "checks": checks}
        print("## checks", gait, checks)
        # renders
        labels = [str(p) for p in range(16)]
        bp = hc.render_views(state, 16, lambda i: show(2 * i), everything, labels, tag="phase", turntable=sc.tt)
        bx = hc.render_views(state, 16, lambda i: show(2 * i + 1), everything, [f"{p}x" for p in range(16)], tag="x",
                             turntable=sc.tt)
        bp["heading"], bx["heading"] = "phases 0-15", "x frames (halfway to the next phase)"
        blocks = [bp, bx]
        if gait == "walk":
            blocks.append(render_closeups(sc, state, show, [s["bow"].translation for s in samples],
                                          [f"{k // 2}" if k % 2 == 0 else f"{k // 2}x" for k in range(br.N)]))
        movie = hc.render_mp4(state, br.N, show, everything, [(k, 1) for k in range(br.N)] * 5, state, turntable=sc.tt)
        c = checks
        notes = [
            f"Rider: the uniform-scale base without armour, helmet or shield (felt cap), on the horse's {gait} "
            f"(art/horse/Horse_Gaits.blend, {action}). Seat: the pelvis rides a saddle socket on the horse's Torso2 bone, "
            f"{calib['pelvis_above_seat_m'] * 1000:.0f} mm above the seat; chest cancels {br.STEADY:.0%} of the saddle's pitch "
            f"and roll and absorbs the bounce ({c['chest_absorb_deg'][0]} to {c['chest_absorb_deg'][1]} deg, damped spring); "
            f"head level.",
            f"Feet: ball of the foot on the stirrup tread ({c['ball_off_stirrup_mm_max']} mm off), knees bent "
            f"{c['knee_bend_deg'][0]}-{c['knee_bend_deg'][1]} deg; legs cross the horse's surface in up to "
            f"{c['crossings_max']['legs_horse']} triangle pairs (inner thighs on the barrel, under the saddle flaps).",
            f"Left fist: grip-wrap's B3 power grip mirrored (hands mirror within {calib['grip_mirror_check_mm']} mm) on the "
            f"bow's grip, reins in the same fist; the bow held as in the shot (the same turn in the fist, across the front, "
            f"tilted {calib['bow_hold']['tilt_deg']:.0f} deg), so riding to shooting does not jump; wrist within "
            f"{c['wrist_deg_max']['l']} deg of straight. Right fist on the thigh, wrist {c['wrist_deg_max']['r']} deg.",
            f"Slung spear (2.40 m) on a strap across the chest: damped pendulum ({br.SPRING_HZ} Hz, damping {br.DAMPING}) "
            f"from its upper tie, driven by the chest; sway {c['spear_sway_deg'][0]}-{c['spear_sway_deg'][2]} deg from its "
            f"rest line. Crossings: spear/horse {c['crossings_max']['spear_horse']}, spear/rider "
            f"{c['crossings_max']['spear_rider']}, quiver/horse {c['crossings_max']['quiver_horse']}, bow case/horse "
            f"{c['crossings_max']['case_horse']}; bow/horse {c['crossings_max']['bow_horse']}, bow/rider "
            f"{c['crossings_max']['bow_rider']} (the fist on its grip left out).",
            "Kit: composite bow in the left hand, quiver at the right hip, empty bow case at the left hip, saddle with "
            "cloth and flaps, stirrups, reins. Carrier: Horse Archer, horse and rider on one layer each in the ride "
            "block (0-127 + x); split into the two layers at sprite time.",
            "Movie timing: the cycle at 0.8 s (32 updates), five times."]
        hc.write_sheet_manifest(state, blocks, f"Border Rider mounted, {gait}: 16 phases + 16 x frames per cycle",
                                notes, movie, per_row=16)
        results_actions(sc, spear, gait, samples)
    hc.write_json(br.DATA / "mounted.json", report)
    # the file: the walk showing, strap and reins at the walk's sample 0
    hc.play(sc.horse, bpy.data.actions["Horse_Walk"])
    hc.play(sc.rig, bpy.data.actions["Border_Rider_Walk"])
    hc.play(spear, bpy.data.actions["Border_Rider_Walk__BR_Spear"])
    hc.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=str(br.HERE / "Border_Rider_Mounted.blend"), compress=True)
    print("## saved")


def results_actions(sc, spear, gait, samples):
    title = gait.capitalize()
    poses = [s["pose"].basis() for s in samples]
    hg.write_action(sc.rig, f"Border_Rider_{title}", list(range(br.N + 1)), poses + [poses[0]])
    keys, prev = {}, None
    for f, m in enumerate([s["spear"] for s in samples] + [samples[0]["spear"]]):
        loc, rot, sca = m.decompose()
        if prev is not None and prev.dot(rot) < 0:
            rot.negate()
        prev = rot
        for i in range(3):
            keys.setdefault(("location", i), []).extend((f, loc[i]))
        for i in range(4):
            keys.setdefault(("rotation_quaternion", i), []).extend((f, rot[i]))
    act = hc.ac.write_keys(f"Border_Rider_{title}__BR_Spear", spear, keys, interpolation="LINEAR")
    act.use_fake_user = True
    sc.rig.animation_data.action = None          # the next gait is posed by hand
    spear.animation_data.action = None


if __name__ == "__main__":
    main()
