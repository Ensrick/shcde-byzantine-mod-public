"""The Cataphract on the Knight carrier, one private identity atlas holding both art families, for
render_unit_sprites.py.

The Knight draws even unit indices from family A and odd ones from family B (art/hoplite/CARRIER_KNIGHT.md):
cavalry's B3 Cataphract (art/cataphract/b3/) gives family A the mace and family B the lance with its pennant.
Every frame is made the way the builders make their review frames, with their own code imported read only: the
scene is cat_common.Stage on Sol's Cataphract outfit (the Quaternius horse in its lamellar caparison, the Border
Rider's seat and tack, sheffrator's helmet, the author's mace), the carry from the stored calibration
(data/ride.json), and
  walk, gallop   cat_ride.py's loop: the horse's Horse_Walk / Horse_Canter at 32 samples, the barding's panels and
                 the plume over the loop (Stage.gait_physics), the saddle's bounce, Stage.carry and Stage.props per
                 sample; phase p is sample 2p, its in-between 2p + 1
  idle           cat_idle.idle_frames
  celebrate      cat_celebrate.celebrate_frames (after the idle frames, as its builder does)
  melee          cataphract-helper's melee/cat_melee.py: Melee.frames, Melee.solve_arms and props per family
  deaths         cataphract-helper's deaths/cat_deaths.py: Deaths.build per death (A, then B), shown by
                 Deaths.show; shared by both families
One Stage per process (a second would add a second horse): cat_melee.Melee builds it when a melee block comes
first, and is bound to the Stage already built otherwise. The deaths' scene (cat_deaths.Deaths: its own Stage,
the arrow and the blood pools, the horse lifted off the ground) cannot share a process with the other blocks.
Blocks are named <state>_<family>, and deathA / deathB. Frames are computed once per group, in the builders'
order, and cached.
Team colour: the plume and family B's pennon (Stage.team_objects; their materials carry team_colour = 1) are neutral
in the colour pass (Stage.team_colour(None): the Stage starts in the reviews' sample colour) and red in
render_identity_sprites.py's mask pass; build the atlas with build_identity.ps1 -TeamColour.

Slots (CARRIER_KNIGHT.md; family B adds 720; slot = image - 1):
  walk       8 x phase + facing, phases 0-15, with the in-betweens (x): 0-127 / 720-847
  gallop     128 + 8 x phase + facing, with x: 128-255 / 848-975 (the Knight's ordinary move)
  idle       8 x phase + 376 + facing, phases 1-12: 384-479 / 1104-1199
  celebrate  8 x phase + 376 + facing, phases 13-24, as authored: 480-575 / 1200-1295 (the game requests
             one slot late, like the native art)
  melee      8 x phase + 568 + facing, phases 1-18: 576-719 / 1296-1439 (also the attack on a building)
  deathA     state 111: 8 x phase + 1432 + facing, phases 1-24: 1440-1631, both families
  deathB     states 112-116 (the arrow): 8 x phase + 1624 + facing: 1632-1823, both families

Button picture (system Python, after the atlas is built):
  py -3.13 runtime/preview/tools/unit_cataphract.py buttons [atlas root]
writes <root>/Cataphract/button.png from family A's walk, phase 0, facing 2.
"""
import math
import sys
from pathlib import Path

try:
    import bpy  # noqa: F401
except ImportError:          # unit_info.py and the button picture run in system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
B3 = REPO / "art" / "cataphract" / "b3"
BLEND = REPO / "art" / "outfits" / "outfit_cataphract.blend"
UNIT = "Cataphract"
FILE = "body_knight"
MAX_SLOT = 1823              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
# INPUTS[0] is the .blend; the others are what the frames are made from (all imported or read unchanged)
INPUTS = ("art/outfits/outfit_cataphract.blend", "art/cataphract/b3/cat_common.py", "art/cataphract/b3/cat_ride.py",
          "art/cataphract/b3/cat_idle.py", "art/cataphract/b3/cat_celebrate.py", "art/cataphract/b3/melee/cat_melee.py",
          "art/cataphract/b3/deaths/cat_deaths.py", "art/cataphract/b3/data/ride.json", "art/border_rider/br_common.py",
          "art/border_rider/build_mounted.py", "art/border_rider/data/mounted.json", "art/horse/horse_common.py",
          "art/horse/horse_gaits.py", "art/horse/Horse_Gaits.blend", "art/hoplite/actions/grip/power_grip_hand_local_b3.json",
          "art/tools/gear_kit.py", "art/cataphract/gear/cat_gear.py", "art/cataphract/b3/gear/cat_helmet.py")
FAMILY_OFFSET = {"A": 0, "B": 720}
GAITS = {"walk": ("Horse_Walk", 0), "gallop": ("Horse_Canter", 128)}     # cat_ride.GAITS: horse action, family A base
STATES = ("walk", "gallop", "idle", "celebrate", "melee")
DEATHS = {"deathA": ("A", 1432), "deathB": ("B", 1624)}                    # cat_deaths.BLOCKS: death, slot base
BLOCKS = [f"{state}_{fam}" for state in STATES for fam in "AB"] + list(DEATHS)
# left out of the ground shadow: the 3.3 m lance and its pennant, whose shadow would lie on the ground as a long
# line (the Hoplite pipeline leaves out its spear for the same reason), and the flat blood pools
SHADOW_EXCLUDE = ("Cataphract_Lance", "Cataphract_Pennant", "Cataphract_Blood_")
FACINGS = range(8)
SAMPLES = 32                 # cat_ride.N
BUTTON_SLOT = 2              # family A's walk, phase 0, facing 2


def split(block):
    """(state, family), or ("death", which death) for deathA / deathB."""
    if block in DEATHS:
        return "death", DEATHS[block][0]
    state, _, fam = block.rpartition("_")
    if state not in STATES or fam not in FAMILY_OFFSET:
        raise SystemExit(f"{block}: not a Cataphract block ({', '.join(BLOCKS)})")
    return state, fam


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block in DEATHS:
        return [(p, f, False, 8 * p + DEATHS[block][1] + f) for p in range(1, 25) for f in FACINGS]
    state, fam = split(block)
    off = FAMILY_OFFSET[fam]
    if state in GAITS:
        base = GAITS[state][1] + off
        return [(p, f, alt, base + 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if state == "melee":
        return [(p, f, False, 8 * p + 568 + off + f) for p in range(1, 19) for f in FACINGS]
    phases = range(1, 13) if state == "idle" else range(13, 25)
    return [(p, f, False, 8 * p + 376 + off + f) for p in phases for f in FACINGS]


class Posing:
    """Poses one frame through the builders' Stage; the .blend is never saved."""

    def __init__(self):
        sys.path[:0] = [str(B3), str(B3 / "melee"), str(B3 / "deaths")]
        import cat_common as cc
        self.cc = cc
        self.st = None           # the Stage, built on first use (see stage())
        self.me = None           # cat_melee.Melee on that Stage, for the melee
        self.dt = None           # cat_deaths.Deaths, whose scene only the deaths use
        self.made = {}           # (state, family, phase, in-between) -> (horse action or None, frame or basis, pose, props)

    def stage(self, melee=False):
        if self.dt is not None:
            raise SystemExit("the deaths' scene is set up in this process: render the other blocks in another one")
        if self.st is None:
            if melee:
                import cat_melee as ccm
                self.me = ccm.Melee()        # its __init__ builds the Stage and loads the calibration
                self.st = self.me.st
            else:
                self.st = self.cc.Stage()
                self.st.load_calibration()
            self.neutral()
        if melee and self.me is None:
            import cat_melee as ccm
            me = ccm.Melee.__new__(ccm.Melee)    # Melee.__init__ on the Stage already built
            me.st = self.st
            me.sc, me.rider = self.st.sc, self.st.rider
            me.digits = self.st.digits
            self.me = me
        return self.st

    def neutral(self):
        """The team-colour cloth neutral, as the atlas's colour pass needs it (Stage.team_colour(None)): the Stage
        starts in the reviews' sample team colour. The mask pass (render_identity_sprites.py) marks it."""
        if hasattr(self.st, "team_colour"):
            self.st.team_colour(None)

    def _ride(self):
        """cat_ride.main's frames, in its order: per gait, the barding's and the plume's physics over the loop, then
        family A's 32 samples, then family B's."""
        st, br = self.stage(), self.cc.br
        sc = st.sc
        for gait, (action, _base) in GAITS.items():
            phys = st.gait_physics(action)
            hps = [sc.horse_pose(action, k) for k in range(SAMPLES)]
            saddles = [br.saddle_frame(hp, st.s0, st.torso_rest) for hp in hps]
            absorb = br.absorb_pitch(saddles)
            for fam in "AB":
                for k in range(SAMPLES):
                    pose, _rep, _w = st.carry(saddles[k], absorb[k], fam)
                    props = st.props(pose, hps[k], saddles[k], fam, None)
                    props["skirt"], props["plume"] = phys["skirt"][k], phys["plume"][k]
                    self.made[(gait, fam, k // 2, bool(k % 2))] = (action, k, pose, props)
        print(f"## ride frames made: {sum(1 for k in self.made if k[0] in GAITS)}", flush=True)

    def _idle_celebrate(self):
        """cat_celebrate.main's frames: the idle's (cat_idle.idle_frames), then the celebrate's."""
        import cat_celebrate as ccel
        import cat_idle as ci
        st = self.stage()
        for f in ci.idle_frames(st):
            self.made[("idle", f["fam"], f["p"], False)] = ("Idle", f["frame"], f["pose"], f["props"])
        cel, _keys, _fh = ccel.celebrate_frames(st)
        for f in cel:
            self.made[("celebrate", f["fam"], f["p"], False)] = (f["horse"][0], f["horse"][1], f["pose"], f["props"])
        print(f"## idle and celebrate frames made: {sum(1 for k in self.made if k[0] in ('idle', 'celebrate'))}",
              flush=True)

    def _melee(self):
        """cat_melee.main's frames, in its order: family A, then family B (solved per family, props after)."""
        import cat_melee as ccm
        self.stage(melee=True)
        for fam in "AB":
            fr = self.me.solve_arms(self.me.frames(fam))
            ccm.props(self.me, fr)
            for f in fr:
                self.made[("melee", fam, f["p"], False)] = ("Idle", f["frame"], f["pose"], f["props"])
        print(f"## melee frames made: {sum(1 for k in self.made if k[0] == 'melee')}", flush=True)

    def _deaths(self):
        """cat_deaths.main's frames: death A, then death B, on the Deaths scene (built first in this process)."""
        if self.st is not None:
            raise SystemExit("the deaths need their own scene: render deathA and deathB in a process of their own")
        import cat_deaths as cd
        self.dt = cd.Deaths()
        self.st, self.me = self.dt.st, self.dt.me
        self.neutral()
        for which in "AB":
            for f in self.dt.build(which):
                self.made[("death", which, f["p"], False)] = f
        print(f"## death frames made: {sum(1 for k in self.made if k[0] == 'death')}", flush=True)

    def frame(self, block, phase, alt):
        state, fam = split(block)
        key = (state, fam, phase, bool(alt))
        if key not in self.made:
            (self._ride if state in GAITS else self._melee if state == "melee" else
             self._deaths if state == "death" else self._idle_celebrate)()
        return self.made[key]

    def describe(self, block, phase, alt):
        state, fam = split(block)
        if state in GAITS:
            return f"cat_ride {state}: {GAITS[state][0]} sample {2 * phase + (1 if alt else 0)}, family {fam}"
        if state == "death":
            return f"cat_deaths death {fam} phase {phase}, both families"
        return f"cat_{state} phase {phase}, family {fam}"

    def restore(self):
        pass

    def face(self, block, facing):
        # the review turntable carries the horse, the rider and the props together (br_common.Scene;
        # hc.facing_turn); pose() has built the scene by now
        self.st.sc.tt.rotation_euler.z = math.radians((3 - facing) * 45)

    def pose(self, block, phase, alt):
        f = self.frame(block, phase, alt)
        if split(block)[0] == "death":
            self.dt.show(f)
        else:
            self.st.show(*f)


def buttons(root):
    """The Map Editor picture: a 96 x 76 window over the rider and the horse's head, from BUTTON_SLOT's frame."""
    import csv
    from PIL import Image
    folder = root / UNIT / FILE
    rows = {(int(r["slot"]), int(r["alt"])): r for r in
            csv.DictReader(open(folder / "frames.tsv", encoding="utf-8"), delimiter="\t")}
    r = rows[(BUTTON_SLOT, 0)]
    page = Image.open(folder / f"page{r['page']}.png").convert("RGBA")
    x, y, w, h = int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])
    top = page.height - (y + h)
    frame = page.crop((x, top, x + w, top + h))
    px, py = float(r["pivot_x"]) * w, h - float(r["pivot_y"]) * h            # the ground point, from the top-left
    left, top = round(px - 48), round(py - BUTTON_TOP)
    canvas = Image.new("RGBA", (96, 76), (0, 0, 0, 0))
    canvas.alpha_composite(frame, dest=(max(-left, 0), max(-top, 0)), source=(max(left, 0), max(top, 0)))
    out = root / UNIT / "button.png"
    if out.exists():
        n = 1
        while out.with_name(f"button.bak.v{n}.png").exists():
            n += 1
        out.rename(out.with_name(f"button.bak.v{n}.png"))
    canvas.save(out)
    print(f"{UNIT}: {out} from slot {BUTTON_SLOT}")


BUTTON_TOP = 118             # the window's top, px above the ground point: the rider's head just inside it

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "buttons":
    buttons(Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "runtime" / "preview" / "out" / "identity_units")
