"""Item 2: the horse's gaits (walk, canter, gallop) and its standing idle, on the real-size horse.

Run on Horse_RealSize.blend from the repository root (run_horse.ps1 runs it):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/horse/Horse_RealSize.blend \
      --python art/horse/horse_gaits.py

Every gait is one cycle of 32 samples evenly in time: the carriers' 16 phases (even samples) and their 16
x in-betweens (odd samples). Sample 0 is the source's frame 0.

- Walk and gallop: the source's Walk (35 frames) and Gallop (18 frames; its frame-18 keys are set to
  frame 0's values, because the right hind's were 115 mm off), resampled.
- Canter: not in the pack, so it is derived from the gallop. Each leg keeps the gallop's own motion,
  retimed to the three-beat canter on the left lead like the gallop, beats a quarter cycle apart: right
  hind; left hind with right fore; left fore; then the leading fore alone and a suspension. The hind
  hooves are down 36 % of the cycle, the fore 30 % (near the gallop's 23-34 %). The body,
  neck, head and tail keep the gallop's motion, shifted by the offset that needs the least body dip
  (searched). The swinging legs ride with the body: each leg's hoof target moves with the Body bone
  between the two sample times.
- Hooves: the source's planted hooves slide (walk: the fore hooves ride the ground at 0.9 m/s, the
  hind at 1.44 m/s). Every planted hoof is locked to one ground that moves backwards at the gait's
  constant speed: its toe (the hoof bone's tip) moves at that speed, and its lowest point rests 1 mm
  above the ground. The correction is eased through the swing (smootherstep), so the swing arcs keep
  their shape, and no hoof goes below the ground. The legs follow through their IK.
- Stride: the fore legs are nearly straight when standing (99.7 % of their reach). The stride per
  cycle is therefore set so that the fore hooves keep the source's stance length: the source fore
  hooves' ground speed for the walk and gallop, and the gallop's fore stance length over the fore duty
  for the canter.
- Reach: where a leg still cannot reach its hoof, the whole body dips (the Body bone moves down),
  smoothed over time; the hind legs absorb it.
- Idle: the source's Idle (100 frames) as 32 samples. Its left fore stamps once and returns to the same
  spot; nothing else moves at the hooves.

Writes data/gaits.json (timing, strides, checks) and Horse_Gaits.blend with these actions:
- Horse_<Gait>: frame k = sample k, 0-32, and frame 32 = frame 0;
- Horse_<Gait>_Phases and Horse_<Gait>_X: frame n = carrier phase n and its x in-between (the idle:
  Horse_Idle_Phases, frame n = phase n, 1-32).
"""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import horse_common as hc  # noqa: E402

N = 32                      # samples per cycle: 16 phases + 16 x
FINE = 4                    # the locking works on N x FINE samples
K = N * FINE
SEARCH_K = 64
CANTER_BEAT = 0.25          # right hind; + 0.25 left hind with right fore; + 0.5 left fore
CANTER_DUTY = {"HR": 0.36, "HL": 0.36, "FR": 0.30, "FL": 0.30}
OFFSETS = [round(-0.25 + 0.025 * i, 3) for i in range(21)]
REACH_MARGIN = 0.002        # a leg reaches to within 2 mm of its full length before the body dips
GAITS = {"walk": ("Walk", 0, 35), "gallop": ("Gallop", 0, 18)}
IDLE = ("Idle", 0, 100)
LEGS = {
    "FL": {"ik": "IKFrontLeg.L", "hoof": "FF.L", "tip": "FrontLowerLeg.L", "chain": ("FrontUpperLeg.L", "FrontLowerLeg.L"),
           "group": ("FrontShoulder.L", "FrontUpperLeg.L", "FrontLowerLeg.L", "IKFrontLeg.L", "FF.L", "PoleTarget.L")},
    "FR": {"ik": "IKFrontLeg.R", "hoof": "FF.R", "tip": "FrontLowerLeg.R", "chain": ("FrontUpperLeg.R", "FrontLowerLeg.R"),
           "group": ("FrontShoulder.R", "FrontUpperLeg.R", "FrontLowerLeg.R", "IKFrontLeg.R", "FF.R", "PoleTarget.R")},
    "HL": {"ik": "IKBackLeg.L", "hoof": "FFB.L", "tip": "BackLowerLeg.L", "chain": ("BackLeg.L", "BackUpperLeg.L", "BackLowerLeg.L"),
           "group": ("BackShoulder.L", "BackLeg.L", "BackUpperLeg.L", "BackLowerLeg.L", "IKBackLeg.L", "FFB.L",
                     "PoleTargetBack.L")},
    "HR": {"ik": "IKBackLeg.R", "hoof": "FFB.R", "tip": "BackLowerLeg.R", "chain": ("BackLeg.R", "BackUpperLeg.R", "BackLowerLeg.R"),
           "group": ("BackShoulder.R", "BackLeg.R", "BackUpperLeg.R", "BackLowerLeg.R", "IKBackLeg.R", "FFB.R",
                     "PoleTargetBack.R")},
}
FORE = ("FL", "FR")


# --------------------------------------------------------------------------- poses

def capture(rig):
    return {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}


def apply(rig, pose):
    ad = rig.animation_data
    if ad and ad.action:
        ad.action = None
    for name, m in pose.items():
        rig.pose.bones[name].matrix_basis = m
    bpy.context.view_layer.update()


def moved(rig, pose, bone, delta):
    """A copy of `pose` with root bone `bone` moved by `delta` (armature space, m)."""
    rest = rig.data.bones[bone].matrix_local.to_3x3()
    loc, rot, sca = pose[bone].decompose()
    out = dict(pose)
    out[bone] = Matrix.LocRotScale(loc + rest.transposed() @ Vector(delta), rot, sca)
    return out


class Source:
    """Poses of one source action at cycle fractions (cached), with the Body bone's position."""

    def __init__(self, rig, action, first, cycle):
        self.rig, self.action, self.first, self.cycle = rig, action, first, cycle
        self.cache = {}

    def at(self, phi):
        key = round(phi % 1.0, 6)
        if key not in self.cache:
            hc.play(self.rig, self.action)
            hc.frame_set(self.first + key * self.cycle)
            self.cache[key] = (capture(self.rig), Vector(self.rig.pose.bones["Body"].head))
        return self.cache[key]


def hoof_vertices(mesh):
    """Per hoof, the vertices whose strongest weight is on the hoof bone."""
    names = {g.index: g.name for g in mesh.vertex_groups}
    out = {h: [] for h in LEGS}
    by_bone = {leg["hoof"]: h for h, leg in LEGS.items()}
    for v in mesh.data.vertices:
        if len(v.groups):
            g = max(v.groups, key=lambda e: e.weight)
            h = by_bone.get(names[g.group])
            if h:
                out[h].append(v.index)
    return {h: np.array(v) for h, v in out.items()}


def track(rig, mesh, hooves, poses):
    """Per hoof and sample: the toe (hoof bone tip) and the hoof's lowest point (z)."""
    toes = {h: np.zeros((len(poses), 3)) for h in LEGS}
    lows = {h: np.zeros(len(poses)) for h in LEGS}
    for k, pose in enumerate(poses):
        apply(rig, pose)
        co = hc.mesh_points(mesh)
        for h, leg in LEGS.items():
            toes[h][k] = np.array(rig.pose.bones[leg["hoof"]].tail)
            lows[h][k] = float(co[hooves[h], 2].min())
    return toes, lows


def reach(rig):
    """Per leg: the gap between the IK chain's tip and its hoof target (mm), the root-to-target distance
    as a share of the chain's length, and the drop of the body that would bring the target in reach (m)."""
    out = {}
    pbs = rig.pose.bones
    for h, leg in LEGS.items():
        target = pbs[leg["ik"]].head
        root = pbs[leg["chain"][0]].head
        length = sum(rig.data.bones[b].length for b in leg["chain"])
        v = target - root
        horiz, vert = Vector((v.x, v.y, 0.0)).length, -v.z
        limit = length - REACH_MARGIN
        drop = 0.0
        if v.length > limit:
            drop = vert - math.sqrt(max(limit * limit - horiz * horiz, 0.0))
        out[h] = ((pbs[leg["tip"]].tail - target).length * 1000.0, v.length / length, max(drop, 0.0))
    return out


def smootherstep(u):
    return u * u * u * (u * (u * 6 - 15) + 10)


# --------------------------------------------------------------------------- stance, locking and reach

def runs(flags):
    n = len(flags)
    if all(flags):
        return [(0, n)]
    start = next(i for i in range(n) if not flags[i])
    out, i = [], 0
    while i < n:
        j = (start + i) % n
        if flags[j]:
            k = 0
            while k < n and flags[(j + k) % n]:
                k += 1
            out.append((j, k))
            i += k
        else:
            i += 1
    return out


def measure_windows(toes, z_stand):
    """The longest cyclic run per hoof with its toe within STANCE_MM of its standing height."""
    return {h: max(runs(list(p[:, 2] - z_stand[h] < hc.STANCE_MM / 1000.0)), key=lambda r: r[1])
            for h, p in toes.items()}


def stance_speeds(toes, windows):
    """Per hoof: the planted toe's fitted ground speed, as distance per cycle (m)."""
    n = len(next(iter(toes.values())))
    out = {}
    for h, (s, length) in windows.items():
        idx = [(s + i) % n for i in range(length)]
        out[h] = float(np.polyfit(np.arange(length), toes[h][idx, 1], 1)[0]) * n
    return out


def lock(rig, mesh, hooves, poses, windows, stride):
    """Planted toes ride one ground moving +Y by `stride` per cycle; planted hooves rest their lowest
    point on the ground (CONTACT_Z); the correction is eased through each swing, and no swinging hoof
    goes below the ground."""
    n = len(poses)
    toes, lows = track(rig, mesh, hooves, poses)
    step = stride / n
    corr = {}
    for h, (s, length) in windows.items():
        c, low = toes[h], lows[h]
        mid = s + (length - 1) / 2.0
        i0 = int(math.floor(mid))
        a = c[i0 % n] + (c[(i0 + 1) % n] - c[i0 % n]) * (mid - i0)        # the source's mid-stance toe
        d = np.zeros((n, 3))
        for i in range(length):
            k = (s + i) % n
            d[k] = [a[0] - c[k][0], a[1] + (i - (length - 1) / 2.0) * step - c[k][1], hc.CONTACT_Z - low[k]]
        lo, gap = (s + length - 1) % n, n - length
        for j in range(1, gap + 1):
            k = (s + length - 1 + j) % n
            d[k] = d[lo] * (1.0 - smootherstep(j / (gap + 1))) + d[s % n] * smootherstep(j / (gap + 1))
            d[k][2] = max(d[k][2], hc.CONTACT_Z - low[k])
        corr[h] = d
    out = []
    for k, pose in enumerate(poses):
        for h, leg in LEGS.items():
            pose = moved(rig, pose, leg["ik"], corr[h][k])
        out.append(pose)
    return out


def periodic_smooth(values, spread=3, sigma=2.0):
    """A smooth periodic curve at or above `values`: a running maximum over +-spread samples, then a
    Gaussian of `sigma` samples."""
    n = len(values)
    peak = np.array([max(values[(k + j) % n] for j in range(-spread, spread + 1)) for k in range(n)])
    offsets = np.arange(-4 * int(sigma) - 1, 4 * int(sigma) + 2)
    w = np.exp(-0.5 * (offsets / sigma) ** 2)
    w /= w.sum()
    return np.array([sum(w[i] * peak[(k + o) % n] for i, o in enumerate(offsets)) for k in range(n)])


def required_drop(rig, poses):
    drops = []
    for pose in poses:
        apply(rig, pose)
        drops.append(max(r[2] for r in reach(rig).values()))
    return np.array(drops)


def dip(rig, poses, rounds=3):
    """Lower the whole body (Body bone) where a leg cannot reach its hoof, smoothed over time."""
    total = np.zeros(len(poses))
    for _ in range(rounds):
        need = required_drop(rig, poses)
        if need.max() < 0.0005:
            break
        add = periodic_smooth(need)
        total += add
        poses = [moved(rig, p, "Body", (0.0, 0.0, -float(a))) for p, a in zip(poses, add)]
    return poses, total


# --------------------------------------------------------------------------- the canter

def warp(psi, duty_src, duty_dst):
    """Leg-local phase since touchdown in the canter -> in the gallop (stance and swing stretched apart)."""
    if psi < duty_dst:
        return psi * duty_src / duty_dst
    return duty_src + (psi - duty_dst) * (1.0 - duty_src) / (1.0 - duty_dst)


def canter_poses(src, timing_src, timing_dst, offset, n):
    poses = []
    for k in range(n):
        phi = k / n
        pose, body = src.at(phi + offset)
        pose = dict(pose)
        for h, leg in LEGS.items():
            td_s, duty_s = timing_src[h]
            td_d, duty_d = timing_dst[h]
            leg_pose, leg_body = src.at(td_s + warp((phi - td_d) % 1.0, duty_s, duty_d))
            for b in leg["group"]:
                pose[b] = leg_pose[b]
            pose = moved(src.rig, pose, leg["ik"], body - leg_body)    # the hoof target rides with the body
        poses.append(pose)
    return poses


def timing_of(windows, n):
    return {h: ((s / n) % 1.0, length / n) for h, (s, length) in windows.items()}


def windows_of(timing, n):
    return {h: (int(round(td * n)) % n, int(round(duty * n))) for h, (td, duty) in timing.items()}


# --------------------------------------------------------------------------- checks and actions

def checks(rig, mesh, hooves, fine, samples, windows, stride, body_dip):
    toes, lows = track(rig, mesh, hooves, fine)
    n = len(fine)
    slip, rest = 0.0, 0.0
    for h, (s, length) in windows.items():
        idx = [(s + i) % n for i in range(length)]
        want = toes[h][idx[0], :2] + np.outer(np.arange(length), [0.0, stride / n])
        slip = max(slip, float(np.linalg.norm(toes[h][idx, :2] - want, axis=1).max()) * 1000)
        rest = max(rest, float(np.abs(lows[h][idx] - hc.CONTACT_Z).max()) * 1000)
    miss, share = {h: 0.0 for h in LEGS}, {h: [9.0, 0.0] for h in LEGS}
    for pose in fine:
        apply(rig, pose)
        for h, (m, r, _d) in reach(rig).items():
            miss[h] = max(miss[h], m)
            share[h] = [min(share[h][0], r), max(share[h][1], r)]
    meshes, low = [], []
    for pose in samples:
        apply(rig, pose)
        co = hc.mesh_points(mesh)
        meshes.append(co)
        low.append(float(co[:, 2].min()))
    steps = [float(np.linalg.norm(meshes[(i + 1) % len(meshes)] - meshes[i], axis=1).max()) * 1000
             for i in range(len(meshes))]
    return {"planted_toe_slip_mm_max": round(slip, 2), "planted_hoof_off_ground_mm_max": round(rest, 2),
            "ik_miss_mm_max": {h: round(v, 2) for h, v in miss.items()},
            "reach_share": {h: [round(v, 3) for v in r] for h, r in share.items()},
            "body_dip_mm": {"max": round(float(body_dip.max()) * 1000, 1), "mean": round(float(body_dip.mean()) * 1000, 1)},
            "lowest_point_mm": round((min(low) - hc.GROUND_Z) * 1000, 1),
            "step_mm": {"min": round(min(steps), 1), "median": round(float(np.median(steps)), 1),
                        "max": round(max(steps), 1), "seam": round(steps[-1], 1)}}


def write_action(rig, name, frames, poses):
    keys, prev = {}, {}
    for f, pose in zip(frames, poses):
        for b, m in pose.items():
            loc, rot, sca = m.decompose()
            if b in prev and prev[b].dot(rot) < 0.0:
                rot.negate()
            prev[b] = rot
            for i in range(3):
                keys.setdefault((f'pose.bones["{b}"].location', i), []).extend((f, loc[i]))
                keys.setdefault((f'pose.bones["{b}"].scale', i), []).extend((f, sca[i]))
            for i in range(4):
                keys.setdefault((f'pose.bones["{b}"].rotation_quaternion', i), []).extend((f, rot[i]))
    action = hc.ac.write_keys(name, rig, keys, interpolation="LINEAR")
    action.use_fake_user = True
    return action


def replay_error(rig, action, frames, poses):
    worst = 0.0
    for f, pose in zip(frames, poses):
        apply(rig, pose)
        want = hc.bone_points(rig)
        hc.play(rig, action)
        hc.frame_set(f)
        worst = max(worst, float(np.linalg.norm(hc.bone_points(rig) - want, axis=1).max()))
    return round(worst * 1000, 4)


def close_loop(action, first, last):
    """Set every F-curve's key at `last` to its value at `first`; returns the largest change."""
    worst = 0.0
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    v0 = fc.evaluate(first)
                    for kp in fc.keyframe_points:
                        if abs(kp.co[0] - last) < 1e-4:
                            delta = v0 - kp.co[1]
                            worst = max(worst, abs(delta))
                            kp.co[1] += delta
                            kp.handle_left[1] += delta
                            kp.handle_right[1] += delta
                    fc.update()
    return worst


def main():
    rig, mesh = bpy.data.objects[hc.RIG], bpy.data.objects[hc.MESH]
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = hc.FPS, 1.0
    hooves = hoof_vertices(mesh)
    hc.play(rig, bpy.data.actions["Idle"])
    hc.frame_set(0)
    z_stand = {h: float(rig.pose.bones[leg["hoof"]].tail.z) for h, leg in LEGS.items()}
    fixed = close_loop(bpy.data.actions["Gallop"], 0.0, 18.0)
    report = {"samples_per_cycle": N, "fine_samples": K, "hoof_vertices": {h: len(v) for h, v in hooves.items()},
              "gallop_frame18_fix_max_channel_change": round(fixed, 4), "gaits": {}}
    results, fore_travel = {}, {}
    for gait, (name, first, cycle) in GAITS.items():
        src = Source(rig, bpy.data.actions[name], first, cycle)
        fine = [src.at(k / K)[0] for k in range(K)]
        toes, _lows = track(rig, mesh, hooves, fine)
        windows = measure_windows(toes, z_stand)
        speeds = stance_speeds(toes, windows)
        stride = float(np.mean([speeds[h] for h in FORE]))
        fore_travel[gait] = float(np.mean([speeds[h] * windows[h][1] / K for h in FORE]))
        locked, body_dip = dip(rig, lock(rig, mesh, hooves, fine, windows, stride))
        results[gait] = (locked, windows, stride, body_dip)
        report["gaits"][gait] = {"source": {"action": name, "frames": [first, first + cycle]},
                                 "timing": {h: [round(td, 4), round(d, 4)] for h, (td, d) in timing_of(windows, K).items()},
                                 "stride_m": round(stride, 3),
                                 "source_ground_speed_per_hoof_m_per_cycle": {h: round(v, 3) for h, v in speeds.items()}}
    # the canter, from the gallop
    gsrc = Source(rig, bpy.data.actions["Gallop"], 0, 18)
    t_src = timing_of(results["gallop"][1], K)
    rh = t_src["HR"][0]
    starts = {"HR": 0.0, "HL": CANTER_BEAT, "FR": CANTER_BEAT, "FL": 2 * CANTER_BEAT}
    t_dst = {h: ((rh + starts[h]) % 1.0, CANTER_DUTY[h]) for h in LEGS}
    c_stride = fore_travel["gallop"] / CANTER_DUTY["FL"]
    search = []
    for off in OFFSETS:
        poses = canter_poses(gsrc, t_src, t_dst, off, SEARCH_K)
        locked = lock(rig, mesh, hooves, poses, windows_of(t_dst, SEARCH_K), c_stride)
        need = required_drop(rig, locked)
        search.append({"offset": off, "drop_mm_max": round(float(need.max()) * 1000, 1),
                       "drop_mm_mean": round(float(need.mean()) * 1000, 1)})
    best = min(search, key=lambda r: (r["drop_mm_max"] + r["drop_mm_mean"], abs(r["offset"])))
    windows = windows_of(t_dst, K)
    locked, body_dip = dip(rig, lock(rig, mesh, hooves, canter_poses(gsrc, t_src, t_dst, best["offset"], K), windows,
                                     c_stride))
    results["canter"] = (locked, windows, c_stride, body_dip)
    report["gaits"]["canter"] = {"source": {"action": "Gallop", "frames": [0, 18], "derived": True},
                                 "timing": {h: [round(td, 4), round(d, 4)] for h, (td, d) in t_dst.items()},
                                 "stride_m": round(c_stride, 3), "gallop_fore_stance_m": round(fore_travel["gallop"], 3),
                                 "body_offset": best["offset"], "offset_search": search}
    # checks and actions
    order = ("walk", "canter", "gallop")
    for gait in order:
        fine, windows, stride, body_dip = results[gait]
        samples = fine[::FINE]
        g = report["gaits"][gait]
        g["checks"] = checks(rig, mesh, hooves, fine, samples, windows, stride, body_dip)
        g["footfalls_in_phases"] = {h: {"touchdown_phase": round((s / K) * 16, 2), "on_ground_phases": round(length / K * 16, 2)}
                                    for h, (s, length) in windows.items()}
        g["speed_at_0p8s_cycle_m_s"] = round(stride / (hc.CYCLE_UPDATES / hc.UPDATES_PER_S), 3)
        title = gait.capitalize()
        cyc = write_action(rig, f"Horse_{title}", list(range(N + 1)), samples + [samples[0]])
        ph = write_action(rig, f"Horse_{title}_Phases", list(range(16)), samples[0::2])
        xs = write_action(rig, f"Horse_{title}_X", list(range(16)), samples[1::2])
        g["replay_mm"] = {"cycle": replay_error(rig, cyc, list(range(N + 1)), samples + [samples[0]]),
                          "phases": replay_error(rig, ph, list(range(16)), samples[0::2]),
                          "x": replay_error(rig, xs, list(range(16)), samples[1::2])}
    # the idle
    isrc = Source(rig, bpy.data.actions[IDLE[0]], IDLE[1], IDLE[2])
    idle = [isrc.at(k / N)[0] for k in range(N)]
    toes, lows = track(rig, mesh, hooves, idle)
    lifts = {h: round(float((toes[h][:, 2] - z_stand[h]).max()) * 1000, 1) for h in LEGS}
    drift = {h: round(float(np.linalg.norm(toes[h][:, :2] - toes[h][0, :2], axis=1).max()) * 1000, 1) for h in LEGS}
    meshes = []
    for pose in idle:
        apply(rig, pose)
        meshes.append(hc.mesh_points(mesh))
    steps = [float(np.linalg.norm(meshes[(i + 1) % N] - meshes[i], axis=1).max()) * 1000 for i in range(N)]
    iph = write_action(rig, "Horse_Idle_Phases", list(range(1, N + 1)), idle)
    icy = write_action(rig, "Horse_Idle", list(range(N + 1)), idle + [idle[0]])
    report["idle"] = {"source": {"action": IDLE[0], "frames": [IDLE[1], IDLE[1] + IDLE[2]]},
                      "hoof_lift_mm_max": lifts, "hoof_drift_mm_max": drift,
                      "lowest_hoof_mm": round((min(float(v.min()) for v in lows.values()) - hc.GROUND_Z) * 1000, 1),
                      "step_mm": {"min": round(min(steps), 1), "median": round(float(np.median(steps)), 1),
                                  "max": round(max(steps), 1), "seam": round(steps[-1], 1)},
                      "replay_mm": {"phases": replay_error(rig, iph, list(range(1, N + 1)), idle),
                                    "cycle": replay_error(rig, icy, list(range(N + 1)), idle + [idle[0]])}}
    hc.play(rig, bpy.data.actions["Horse_Walk"])
    hc.frame_set(0)
    hc.write_json(hc.DATA / "gaits.json", report)
    bpy.ops.wm.save_as_mainfile(filepath=str(hc.HERE / "Horse_Gaits.blend"), compress=True)
    for gait in order:
        g = report["gaits"][gait]
        print("## gait", gait, "stride", g["stride_m"], "checks", g["checks"], "replay", g["replay_mm"])
    print("## canter offset", best)
    print("## idle", report["idle"])


if __name__ == "__main__":
    main()
