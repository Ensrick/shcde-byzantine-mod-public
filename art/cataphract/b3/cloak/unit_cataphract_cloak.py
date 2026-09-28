"""The Cataphract with the team cloak and the long teardrop shield, for render_identity_sprites.py: unit_cataphract's
blocks, frames and posing (runtime/preview/tools, imported read only) with cat_shield's shield on the left arm and
cat_cloak's cloak added to every frame. Opt-in, for the author's review: unit_cataphract.py and the atlas's inputs
are unchanged. render_cloak_frames.py (this folder) puts this folder on the path and runs the renderer, so
`--unit cataphract_cloak` finds this module.

The shield: every frame unit_cataphract makes is made again with the shield's rein fist (cat_shield.rearm: the fist
moved out to his left, the left arm solved again, the reins to the moved fist), and the shield rides that forearm.
In a death the left arm is solved again in cat_deaths' own order (over the phases the fist holds the reins, before
the arms let go and the fall eases from them), and the shield drops clear when he lets go of the reins: from his
arm, with the arm's speed and the least throw out to his left that keeps it off the horse, its barding and saddle,
the reins, the rider, the mace, the arrow and the blood in every phase after, turning to lie face up on the ground.

The cloak: per group (a state and a family, or a death) the cloth is simulated once over the group's frames in time
order (cat_cloak.Cloak.simulate), from the scene as posed here (the shield one of its colliders), and cached:
  walk, gallop   the 32 samples (phase p is sample 2p, its in-between 2p + 1), a 0.8 s loop
  idle           phases 1-12, a loop, 6 updates each (1.8 s)
  melee          phases 1-18, a loop, 4 updates each (1.8 s)
  celebrate      phases 13-24 in order, 5 updates each, from a settled start
  deathA/deathB  phases 1-24 in order, 3 updates each (0.075 s), from a settled start
The cloak and the shield's face render neutral (the atlas's colour pass) and their materials carry team_colour, so
the mask pass marks them. With CLOAK_CHECKS=1 each group is checked over all its frames as posed here and written to
CHECKS_DIR/<state>_<family>.json (_work/checks/; cloak_review.py's check runs, _work/checks_all/): the cloak's
crossings with the horse, its barding, the saddle, the plume, the pennon, the weapon, the helmet, the rider and the
shield, and its lowest point above the ground; the shield's crossings with all of those, the reins and the cloak (in
a death the arrow and the blood too), its lowest point, and the rein arm's reach and wrist.

CloakShield is the whole of it as a mixin on a Cataphract posing: Posing here puts it on unit_cataphract's, and
unit_cataphract_kenchoo (CLOAK_AND_SHIELD) on the Kenchoo candidate's. With a cloth cache (cloth_cache: a folder,
fingerprint: the inputs' hash) the first process to simulate a group writes its cloth there and every later one
(the coat passes, the gold ID pass) reads it, so every pass renders the very same cloak (the simulation can differ
by a hair between processes).
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
for p in (str(REPO / "runtime" / "preview" / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import unit_cataphract as base  # noqa: E402

UNIT, FILE, BLEND, MAX_SLOT = base.UNIT, base.FILE, base.BLEND, base.MAX_SLOT
INPUTS = base.INPUTS + ("art/cataphract/b3/cloak/cat_cloak.py", "art/cataphract/b3/cloak/cat_shield.py",
                        "art/cataphract/b3/cloak/unit_cataphract_cloak.py")
FAMILY_OFFSET, GAITS, STATES, DEATHS = base.FAMILY_OFFSET, base.GAITS, base.STATES, base.DEATHS
BLOCKS, SHADOW_EXCLUDE, FACINGS, SAMPLES = base.BLOCKS, base.SHADOW_EXCLUDE, base.FACINGS, base.SAMPLES
split, frames = base.split, base.frames
UPDATES_PER_S = 40.0
CHECKS = os.environ.get("CLOAK_CHECKS") == "1"
CHECKS_DIR = HERE / "_work" / "checks"
# the shield's drop in a death: throws tried in this order, the least first (m/s, level; deg from straight out to his
# left, + toward the horse's head), until one keeps it clear in every phase after
THROW_SPEEDS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
THROW_AIMS = (0.0, 25.0, -25.0, 50.0, -50.0, 75.0, -75.0)
DROP_POINT = (0.0, 1.0)         # the shield comes to rest face up, its point toward the horse's tail (world, facing 3)


def group_keys(state, fam):
    """A group's frame keys in time order, the time from one to the next or round a loop (s), and whether it loops."""
    if state in GAITS:
        return [(state, fam, k // 2, bool(k % 2)) for k in range(SAMPLES)], SAMPLES / UPDATES_PER_S, True
    if state == "idle":
        return [("idle", fam, p, False) for p in range(1, 13)], 12 * 6 / UPDATES_PER_S, True
    if state == "melee":
        return [("melee", fam, p, False) for p in range(1, 19)], 18 * 4 / UPDATES_PER_S, True
    if state == "celebrate":
        return [("celebrate", fam, p, False) for p in range(13, 25)], 5 / UPDATES_PER_S, False
    return [("death", fam, p, False) for p in range(1, 25)], 3 / UPDATES_PER_S, False


def _shield_deaths(cd):
    """cat_deaths.Deaths with the shield's rein fist (its `shield`, set once its scene is built): the left arm solved
    again over the phases the fist holds the reins, so the arms' letting go and the fall ease from it."""
    class ShieldDeaths(cd.Deaths):
        shield = None

        def seated_arms(self, blk, frames, side):
            super().seated_arms(blk, frames, side)
            if side == "l":
                for f in frames:
                    f["pose"], f["rep"]["arm_l"] = self.shield.rearm(f["pose"], f["S"])
                    f["held_l"] = f["pose"].basis()
    return ShieldDeaths


class CloakShield:
    """A Cataphract posing (unit_cataphract's or unit_cataphract_kenchoo's) with the shield's rein fist, then the
    shield and the cloak for that frame (a mixin: class Posing(CloakShield, <base posing>))."""
    cloth_cache = None               # a folder for the cloth of each group, or None
    fingerprint = None               # the inputs' hash the cached cloth belongs to

    def __init__(self):
        super().__init__()
        self.cloak = self.shield = None
        self.cloth, self.reports = {}, {}
        self.plain = {}              # key -> the frame as unit_cataphract makes it (the review's "now")
        self.shield_m = {}           # key -> the shield's matrix
        self.arm_reps = {}           # key -> the rein arm's report with the shield's fist
        self.drops = {}              # death -> the shield's drop

    def shield_on(self):
        if self.shield is None:
            import cat_shield
            self.shield = cat_shield.Shield(self.st)
            self.shield.tint(None)
        return self.shield

    def cloak_on(self):
        if self.cloak is None:
            import cat_cloak
            self.cloak = cat_cloak.Cloak(self.st, self.shield_on())
        return self.cloak

    # ------------------------------------------------------------------------------------------ the frames
    def frame(self, block, phase, alt):
        state, fam = split(block)
        key = (state, fam, phase, bool(alt))
        super().frame(block, phase, alt)
        if state != "death":
            self.arm_states()
        return self.made[key]

    def arm_states(self):
        """Every state frame made so far, made again with the shield's rein fist: the left arm solved again on the
        frame's saddle, the reins to the moved fist, the shield on the forearm."""
        st, br = self.st, self.cc.br
        sh = self.shield_on()
        for key, made in list(self.made.items()):
            if key[0] == "death" or key in self.plain:
                continue
            action, frame, pose, props = made
            hp = st.set_horse(frame) if action is None else st.horse_pose(action, frame)
            S = br.saddle_frame(hp, st.s0, st.torso_rest)
            pose2, rep = sh.rearm(pose, S)
            reins = st.props(pose2, hp, S, props["fam"], props["weapon"])["reins"]
            self.plain[key] = made
            self.made[key] = (action, frame, pose2, dict(props, reins=reins))
            self.shield_m[key] = sh.matrix(pose2, S)
            self.arm_reps[key] = rep

    def _deaths(self):
        """cat_deaths' frames with the shield's rein fist (death A, then death B, on the Deaths scene, built first in
        this process), and the shield's drop."""
        if self.st is not None:
            raise SystemExit("the deaths need their own scene: render deathA and deathB in a process of their own")
        import cat_deaths as cd
        self.cd = cd
        self.dt = dt = _shield_deaths(cd)()             # its scene (its own Stage) first, then the shield on it
        self.st, self.me = dt.st, dt.me
        self.neutral()
        dt.shield = self.shield_on()
        for which in "AB":
            frames = dt.build(which)
            self.drop(which, frames)
            for f in frames:
                key = ("death", which, f["p"], False)
                self.made[key] = f
                self.shield_m[key] = f["shield"]
                self.arm_reps[key] = f["rep"].get("arm_l")
        print(f"## death frames made: {sum(1 for k in self.made if k[0] == 'death')}; shield drops {self.drops}",
              flush=True)

    def drop(self, which, frames):
        """The shield in a death: on the forearm while the fist holds the reins; then let go with the arm's speed and
        the least throw (THROW_SPEEDS, THROW_AIMS) that keeps it clear of the horse, its barding and saddle, the
        reins, the rider, the mace, the arrow and the blood in every later phase, turning to lie face up on the
        ground (cat_deaths.drop, as the mace)."""
        cd, sh, st, dt = self.cd, self.shield, self.st, self.dt
        hc = self.cc.hc
        let = cd.FALL[which]["let_go"]
        for f in frames:
            if f["p"] <= let:
                f["shield"] = sh.matrix(f["pose"], f["S"])
        c0, c1 = sh.centred(frames[let - 2]["shield"]), sh.centred(frames[let - 1]["shield"])
        v_arm = (c1.translation - c0.translation) / cd.DT
        later = [f for f in frames if f["p"] > let]
        trees = []
        for f in later:
            dt.show(f)
            objs = ([st.sc.horse_mesh, st.barding, st.skirt.obj, st.tack, st.reins, st.mace, st.plume.obj] + st.body
                    + [o for o in [dt.arrow] + list(dt.pools.values()) if not o.hide_render])
            trees.append(self.cc.tree_of(objs))
        _co, tris = hc.ac.world_mesh(sh.obj)
        tris = tris.tolist()
        rest = sh.flat(DROP_POINT)
        spin_t = min((cd.PHASES - let) * cd.DT * 0.45, 0.6)

        def lift(C):
            return max(0.0, hc.GROUND_Z - sh.lowest(sh.placed(C)))

        best = None
        for speed in THROW_SPEEDS:
            for aim in THROW_AIMS if speed else (0.0,):
                a = math.radians(aim)
                v0 = v_arm + Vector((math.cos(a), -math.sin(a), 0.0)) * speed
                ms = [sh.placed(cd.drop(c1, v0, (f["p"] - let) * cd.DT, spin_to=rest, spin_t=spin_t, lift_fn=lift))
                      for f in later]
                n = [len(BVHTree.FromPolygons(sh.points(m).tolist(), tris, all_triangles=True).overlap(t))
                     for m, t in zip(ms, trees)]
                if best is None or sum(n) < best[0]:
                    best = (sum(n), speed, aim, ms, n)
                if sum(n) == 0:
                    break
            if best[0] == 0:
                break
        total, speed, aim, ms, n = best
        for f, m in zip(later, ms):
            f["shield"] = m
        end = sh.points(ms[-1])
        self.drops[which] = {"let_go_after_phase": let, "throw_m_per_s": speed, "throw_aim_deg": aim,
                             "arm_speed_m_per_s": round(v_arm.length, 2), "crossings_after": total,
                             "rests_at_m": [round(float(v), 2) for v in end[:, :2].mean(axis=0)]}

    # ------------------------------------------------------------------------------------------ show
    def show_key(self, key):
        """The scene at one of the made frames, with the shield's rein fist and the shield."""
        if key[0] == "death":
            self.dt.show(self.made[key])
        else:
            self.st.show(*self.made[key])
        self.shield.obj.hide_render = False
        self.shield.show(self.shield_m[key])
        bpy.context.view_layer.update()

    def show_plain(self, key):
        """The frame as unit_cataphract makes it, without the shield and the cloak (the review's "now")."""
        self.st.show(*self.plain[key])
        self.shield.obj.hide_render = True
        if self.cloak is not None:
            for o in self.cloak.objects():
                o.hide_render = True
        bpy.context.view_layer.update()

    def pose_of(self, key):
        made = self.made[key]
        return made["pose"] if key[0] == "death" else made[2]

    def weapon(self, state, fam):
        return self.st.mace if state == "death" or fam == "A" else self.st.lance

    def cached(self, state, fam):
        """The cache file of a group's cloth (cloth_cache/<fingerprint's start>_<state>_<family>.npz), or None."""
        if self.cloth_cache is None or self.fingerprint is None:
            return None
        return Path(self.cloth_cache) / f"cloth_{self.fingerprint[:16]}_{state}_{fam}.npz"

    def simulate(self, state, fam):
        """The cloth over the group, from its frames as posed here (turntable at facing 3); read from the cloth cache
        when an earlier process simulated it from the same inputs, else simulated and written there."""
        keys, period, loop = group_keys(state, fam)
        cloak = self.cloak_on()
        tt = self.st.sc.tt
        spin = tt.rotation_euler.z
        tt.rotation_euler.z = 0.0
        path = self.cached(state, fam)
        if path is not None and path.is_file():
            with np.load(path) as data:                 # (closed at once: another process may move a part in)
                X = [data["X"][k] for k in range(len(keys))]
                report = json.loads(str(data["report"]))
            report["cache"] = path.name
        else:
            samples = []
            for key in keys:
                self.show_key(key)
                samples.append(cloak.sample(self.pose_of(key), self.weapon(state, fam), helmet=state == "death",
                                            plate=self.shield_m[key]))
            X, report = cloak.simulate(samples, period, loop=loop, carry="rider" if state == "death" else "both")
            if path is not None:                        # each process its own part, moved in whole
                path.parent.mkdir(parents=True, exist_ok=True)
                part = path.with_name(f"{path.stem}.{os.getpid()}.part.npz")
                np.savez(part, X=np.array(X), report=json.dumps(report), fingerprint=self.fingerprint)
                for _try in range(40):
                    try:
                        part.replace(path)
                        break
                    except PermissionError:
                        time.sleep(0.25)
        self.cloth[(state, fam)] = dict(zip(keys, X))
        self.reports[(state, fam)] = report
        print(f"## cloak {state} {fam}: {report}", flush=True)
        if CHECKS:
            self.check(state, fam, keys)
        tt.rotation_euler.z = spin

    # ------------------------------------------------------------------------------------------ checks
    def parts(self, state, fam):
        """What the cloak and the shield must not cut into, by name."""
        import cat_cloak
        st = self.st
        body = {o.name: o for o in st.body}
        out = {"horse": [st.sc.horse_mesh], "shell": [st.barding], "skirt": [st.skirt.obj], "tack": [st.tack],
               "plume": [st.plume.obj], "weapon": [self.weapon(state, fam)], "helmet": [st.helmet],
               "torso": [o for n, o in body.items() if n not in cat_cloak.HEAD_PARTS + cat_cloak.LEG_PARTS
                         + ("Cataphract_Helmet", "Male_Peasant_Arms")],
               "arms": [body["Male_Peasant_Arms"]], "legs": [o for n, o in body.items() if n in cat_cloak.LEG_PARTS]}
        if fam == "B" and state != "death":
            out["pennon"] = [st.pennant]
        if state == "death" and fam == "B":
            out["arrow"] = [self.dt.arrow]
        return out

    def check(self, state, fam, keys):
        """The cloak and the shield over the group's frames, as posed and simulated here: crossings (triangle pairs)
        per part and frame, and the lowest points above the ground; the rein arm's reach and wrist; written to
        _work/checks/<state>_<fam>.json."""
        cc = self.cc
        hc = cc.hc
        per, low, sper, slow, sclear = {}, [], {}, [], {"horse": [], "shell": [], "skirt": []}
        for key in keys:
            self.show_key(key)
            self.cloak.show(self.cloth[(state, fam)][key], self.pose_of(key))
            bpy.context.view_layer.update()
            parts = self.parts(state, fam)
            for name, objs in dict(parts, shield=[self.shield.obj]).items():
                objs = [o for o in objs if not o.hide_render]
                per.setdefault(name, []).append(cc.crossings([self.cloak.obj], cc.tree_of(objs)) if objs else 0)
            co, _t = hc.ac.world_mesh(self.cloak.obj)
            low.append(round(float(co[:, 2].min()) - hc.GROUND_Z, 3))
            sparts = dict(parts, reins=[self.st.reins], cloak=[self.cloak.obj])
            if state == "death":
                sparts["blood"] = list(self.dt.pools.values())
            for name, objs in sparts.items():
                objs = [o for o in objs if not o.hide_render]
                sper.setdefault(name, []).append(cc.crossings([self.shield.obj], cc.tree_of(objs)) if objs else 0)
            sco, _t = hc.ac.world_mesh(self.shield.obj)
            slow.append(round(float(sco[:, 2].min()) - hc.GROUND_Z, 3))
            if state != "death":                       # the lower third's clearance: the point's end of the board
                z0, z1 = sco[:, 2].min(), sco[:, 2].max()
                lower = sco[sco[:, 2] < z0 + (z1 - z0) / 3.0]
                for name in sclear:
                    tree = cc.tree_of(parts[name])
                    sclear[name].append(round(min(tree.find_nearest(Vector(q))[3] for q in lower), 4))
        worst = {k: max(v) for k, v in per.items()}
        sworst = {k: max(v) for k, v in sper.items()}
        import cat_cloak
        import cat_shield
        cloth = {k: getattr(cat_cloak, k) for k in ("ROWS", "COLS", "SEG", "HEM_SPAN", "THICK", "CLEAR", "PLATE_CLEAR",
                                                      "ITER", "DAMP", "FRICTION", "LOOP_CYCLES", "STEPS_PER_S", "SETTLE_S",
                                                      "SHAPE_HZ", "STIFF")}
        reps = [self.arm_reps.get(k) or {} for k in keys]
        held = [r for r in reps if not r.get("hanging") and "wrist_deg" in r]
        shield = {"carry": dict(self.shield.carry, hand=list(cat_shield.HAND), swivel=self.shield.swivel,
                                turn=cat_shield.TURN),
                  "crossings_max": sworst, "crossings_per_frame": sper, "lowest_above_ground_m_min": min(slow),
                  "lowest_above_ground_m": slow,
                  "lower_third_clear_m_min": {k: min(v) for k, v in sclear.items() if v},
                  "rein_arm": {"frames_holding": len(held),
                               "wrist_deg_max": round(max((r["wrist_deg"] for r in held), default=0.0), 1),
                               "short_mm_max": round(max((r["short_mm"] for r in held), default=0.0), 1)}}
        if state == "death":
            shield["drop"] = self.drops[fam]
        out = {"state": state, "family": fam, "frames": [list(k[2:]) for k in keys], "physics": self.reports[(state, fam)],
               "cloth": cloth,
               "crossings_max": worst, "crossings_per_frame": per, "lowest_above_ground_m_min": min(low),
               "lowest_above_ground_m": low, "shield": shield}
        path = CHECKS_DIR / f"{state}_{fam}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"## cloak checks {state} {fam}: {worst} low {min(low)}", flush=True)
        print(f"## shield checks {state} {fam}: {sworst} low {min(slow)} arm {shield['rein_arm']}", flush=True)

    def pose(self, block, phase, alt):
        state, fam = split(block)
        key = (state, fam, phase, bool(alt))
        self.frame(block, phase, alt)                  # the group's frames, made once
        if (state, fam) not in self.cloth:
            self.simulate(state, fam)
        self.show_key(key)
        for o in self.cloak.objects():
            o.hide_render = False
        self.cloak.show(self.cloth[(state, fam)][key], self.pose_of(key))
        bpy.context.view_layer.update()


class Posing(CloakShield, base.Posing):
    """unit_cataphract's posing with the shield's rein fist, then the shield and the cloak for that frame."""
