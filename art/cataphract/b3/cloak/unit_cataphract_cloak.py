"""The Cataphract with the team cloak, for render_identity_sprites.py: unit_cataphract's blocks, frames and posing
(runtime/preview/tools, imported read only) with cat_cloak's cloak added to every frame. Opt-in, for the author's
review: unit_cataphract.py and the atlas's inputs are unchanged. render_cloak_frames.py (this folder) puts this
folder on the path and runs the renderer, so `--unit cataphract_cloak` finds this module.

Per group (a state and a family, or a death) the cloth is simulated once over the group's frames in time order
(cat_cloak.Cloak.simulate), from the scene as unit_cataphract poses it, and cached:
  walk, gallop   the 32 samples (phase p is sample 2p, its in-between 2p + 1), a 0.8 s loop
  idle           phases 1-12, a loop, 6 updates each (1.8 s)
  melee          phases 1-18, a loop, 4 updates each (1.8 s)
  celebrate      phases 13-24 in order, 5 updates each, from a settled start
  deathA/deathB  phases 1-24 in order, 3 updates each (0.075 s), from a settled start
The cloak renders neutral (the atlas's colour pass) and its material carries team_colour, so the mask pass marks it.
With CLOAK_CHECKS=1 each group's cloak is checked over all its frames as simulated here (the crossings with the
horse, its barding, the saddle, the plume, the pennon, the weapon, the helmet and the rider; its lowest point above
the ground) and written to _work/checks/<state>_<family>.json.
"""
import json
import os
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
for p in (str(REPO / "runtime" / "preview" / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import unit_cataphract as base  # noqa: E402

UNIT, FILE, BLEND, MAX_SLOT = base.UNIT, base.FILE, base.BLEND, base.MAX_SLOT
INPUTS = base.INPUTS + ("art/cataphract/b3/cloak/cat_cloak.py", "art/cataphract/b3/cloak/unit_cataphract_cloak.py")
FAMILY_OFFSET, GAITS, STATES, DEATHS = base.FAMILY_OFFSET, base.GAITS, base.STATES, base.DEATHS
BLOCKS, SHADOW_EXCLUDE, FACINGS, SAMPLES = base.BLOCKS, base.SHADOW_EXCLUDE, base.FACINGS, base.SAMPLES
split, frames = base.split, base.frames
UPDATES_PER_S = 40.0
CHECKS = os.environ.get("CLOAK_CHECKS") == "1"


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


class Posing(base.Posing):
    """unit_cataphract's posing, then the cloak for that frame."""

    def __init__(self):
        super().__init__()
        self.cloak = None
        self.cloth, self.reports = {}, {}

    def cloak_on(self):
        if self.cloak is None:
            import cat_cloak
            self.cloak = cat_cloak.Cloak(self.st)
        return self.cloak

    def show_key(self, key):
        """The scene at one of the made frames, as unit_cataphract poses it."""
        if key[0] == "death":
            self.dt.show(self.made[key])
        else:
            self.st.show(*self.made[key])

    def pose_of(self, key):
        made = self.made[key]
        return made["pose"] if key[0] == "death" else made[2]

    def weapon(self, state, fam):
        return self.st.mace if state == "death" or fam == "A" else self.st.lance

    def simulate(self, state, fam):
        """The cloth over the group, from its frames as unit_cataphract makes them (turntable at facing 3)."""
        keys, period, loop = group_keys(state, fam)
        cloak = self.cloak_on()
        tt = self.st.sc.tt
        spin = tt.rotation_euler.z
        tt.rotation_euler.z = 0.0
        samples = []
        for key in keys:
            self.show_key(key)
            samples.append(cloak.sample(self.pose_of(key), self.weapon(state, fam), helmet=state == "death"))
        X, report = cloak.simulate(samples, period, loop=loop, carry="rider" if state == "death" else "both")
        self.cloth[(state, fam)] = dict(zip(keys, X))
        self.reports[(state, fam)] = report
        print(f"## cloak {state} {fam}: {report}", flush=True)
        if CHECKS:
            self.check(state, fam, keys)
        tt.rotation_euler.z = spin

    def parts(self, state, fam):
        """What the cloak must not cut into, by name."""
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
        """The cloak over the group's frames, as simulated: crossings (triangle pairs) per part and frame, and its
        lowest point above the ground; written to _work/checks/<state>_<fam>.json."""
        cc = self.cc
        hc = cc.hc
        per, low = {}, []
        for key in keys:
            self.show_key(key)
            self.cloak.show(self.cloth[(state, fam)][key], self.pose_of(key))
            bpy.context.view_layer.update()
            for name, objs in self.parts(state, fam).items():
                objs = [o for o in objs if not o.hide_render]
                per.setdefault(name, []).append(cc.crossings([self.cloak.obj], cc.tree_of(objs)) if objs else 0)
            co, _t = hc.ac.world_mesh(self.cloak.obj)
            low.append(round(float(co[:, 2].min()) - hc.GROUND_Z, 3))
        worst = {k: max(v) for k, v in per.items()}
        import cat_cloak
        cloth = {k: getattr(cat_cloak, k) for k in ("ROWS", "COLS", "SEG", "HEM_SPAN", "THICK", "CLEAR", "ITER", "DAMP",
                                                      "FRICTION", "LOOP_CYCLES", "STEPS_PER_S", "SETTLE_S", "SHAPE_HZ",
                                                      "STIFF")}
        out = {"state": state, "family": fam, "frames": [list(k[2:]) for k in keys], "physics": self.reports[(state, fam)],
               "cloth": cloth,
               "crossings_max": worst, "crossings_per_frame": per, "lowest_above_ground_m_min": min(low),
               "lowest_above_ground_m": low}
        path = HERE / "_work" / "checks" / f"{state}_{fam}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"## cloak checks {state} {fam}: {worst} low {min(low)}", flush=True)

    def pose(self, block, phase, alt):
        state, fam = split(block)
        key = (state, fam, phase, bool(alt))
        self.frame(block, phase, alt)                  # the group's frames, made once
        if (state, fam) not in self.cloth:
            self.simulate(state, fam)
        super().pose(block, phase, alt)
        self.cloak.show(self.cloth[(state, fam)][key], self.pose_of(key))
        bpy.context.view_layer.update()
