"""The Sentinel (Sol, art/sentinel/Sentinel_Actions.blend) on the Archer carrier, for render_unit_sprites.py.

Slots from art/hoplite/CARRIER_ARCHER.md:
  walk      8 x phase + facing, phases 0-15, with the in-betweens (x): 0-127
  run       8 x phase + 128 + facing, the same way: 128-255
  celebrate the game asks for 639 + 4 x phase + facing / 2 (643-690, three slots past the stock art at
            640-687). Our frames go where it asks, phase p and facing pair h = facing / 2 at
            643 + 4 (p - 1) + h, rendered at facing 2h + 1 (right, front, left, back); phase 12 of pairs 1-3
            would land on 688-690, the idle's, so those three go 48 lower, at 640-642, where the
            ByzantineUnits plugin draws them in state 7
  idle      phase + 687, phases 1-16, front facing only (facing 3): 688-703 (alert and rest idles alike)
  rest      phase + 703, phases 1-15, front only: 704-718 (the old sit, stand and rest block)
  melee     8 x phase + 784 + facing, phases 1-12: 792-887
  fall      from a ladder, 984 + 8 (phase - 1) + (facing + 4) mod 8: the game shows it turned by four
  deaths    8 x phase + base + facing, phases 1-24, bases 1168 (111, arrow), 1360 (113, forward), 1552 (114-116,
            back)
Actions, frames and props as Sol's reports and review scripts have them (walk_report.json, run_report.json,
idle_report.json, standing_rest_report.json, celebrate_report.json, melee_b3_report.json, deaths_report.json;
core_common.gear_core, render_core.py, render_idle.py, render_standing_rest.py, render_celebrate.py,
render_melee_b3.py, render_deaths.py). Each block shows exactly its own props and hides every other
Sentinel_* prop, so a prop the file keeps visible (the low bow carry) cannot leak into another state.

The author's gear (art/sentinel/gear/NOTES.md) is put on when the file opens, before any block, in memory only:
sentinel_gear.dress() gives every bow the recurve bow and its braced string, the arrows and the quiver the
model's arrows, the hand axe iedalton's and the helmet its steel, and turns the bows Sol held on the older B2 palm
socket onto the fist (SENTINEL_GEAR=procedural keeps Sol's props).

The shot is cavalry's B3 redo (art/sentinel/b3/build_shot.py, 369ca61), which saves no poses: its solve
runs again here, exactly as its main() does (Sentinel.solve for each height), and each frame is shown by its
Sentinel.show (pose, bow, arrow, the string rebuilt through the nocking point: over the recurves while slack,
straight to the tips once drawn). One block, "shot", holds all 41 frames per facing:
  draw 1-8                   8 x phase + 248 + facing (256-319), the level height's draw (the game has one)
  aim level 1                8 + 312 + facing (320-327)
  release level 1-8          8 x phase + 376 + facing (384-447)
  aim up 1-4, release up     8 x phase + 440 + facing (448-479), 8 x phase + 472 + facing (480-543)
  aim down 1-4, release down 8 x phase + 536 + facing (544-575), 8 x phase + 568 + facing (576-639)
Its facings turn build_shot's review turntable, which carries the body and the bow, arrow and string.

Not here: the ladder climb and dig are hoplite-actions' shared motions (unit_sentinel_motions.py, into the same
raw folder and atlas), whose shared fall also takes the place of this module's "fall" in the atlas, so the fall
follows the shared climb in the same kit.
"""
import json
import math
import sys
from pathlib import Path

try:
    import bpy
except ImportError:          # unit_info.py reads the block list with system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "art" / "sentinel"
BLEND = FOLDER / "Sentinel_Actions.blend"
UNIT = "Sentinel"
FILE = "body_archer"
MAX_SLOT = 1751              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
# INPUTS[0] is the .blend; the others are the reports the maps come from
INPUTS = ("art/sentinel/Sentinel_Actions.blend", "art/sentinel/deaths_report.json", "art/sentinel/walk_report.json",
          "art/sentinel/run_report.json", "art/sentinel/idle_report.json", "art/sentinel/standing_rest_report.json",
          "art/sentinel/celebrate_report.json", "art/sentinel/melee_b3_report.json", "art/sentinel/b3/build_shot.py",
          "art/border_rider/br_common.py", "art/horse/horse_common.py", "art/sentinel/gear/sentinel_gear.py",
          "art/shared_gear/recurve_bow/recurve_bow.py",
          # look 2 (the default from 85baebf; sentinel-bow): the hip quiver, Faolan's helmet with its lappets, the shot
          # anchored at the jaw, the celebrate's raised arm, and Sol's cadence-matched grounded jog for the run (its
          # git-ignored actions file, pinned by gear/data/look2_run.json)
          "art/sentinel/gear/look2_run.py", "art/sentinel/gear/hip_quiver.py", "art/sentinel/gear/faolan_helmet.py",
          "art/sentinel/gear/look2_shot.py", "art/sentinel/gear/data/look2_run.json",
          "art/sentinel/gear/data/helmet_fit.json", "art/sentinel/gear/data/draw_anchor.json",
          "art/sentinel/gear/data/celebrate_raise.json", "art/sentinel/gear/data/celebrate_lift.json",
          "art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend",
          "art/sentinel/jog_candidate/build_double_cadence.py")
SHADOW_EXCLUDE = ("Sentinel_Death_Blood",)             # the flat blood pool casts nothing
FACINGS = range(8)
FRONT = 3
IDLE_SLOTS = range(688, 704)
DEATHS = {"death_arrow": ("arrow", 1168), "death_forward": ("forward", 1360), "death_back": ("back", 1552)}
BLOCKS = ["walk", "run", "celebrate", "idle", "rest", "melee", "fall", *DEATHS, "shot"]
# the shot's frames in order: (height, part, phase, slot base); slot = 8 x phase + base + facing
SHOT = ([("level", "draw", p, 248) for p in range(1, 9)] + [("level", "aim", 1, 312)] +
        [("level", "release", p, 376) for p in range(1, 9)] +
        [("up", "aim", p, 440) for p in range(1, 5)] + [("up", "release", p, 472) for p in range(1, 9)] +
        [("down", "aim", p, 536) for p in range(1, 5)] + [("down", "release", p, 568) for p in range(1, 9)])
SHOT_SHOWS = ("Sentinel_Bow", "Sentinel_Arrow", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver",
              "Sentinel_B3_String")          # (build_shot makes its string when the shot is first solved)

# the props each state shows; every other Sentinel_* mesh is hidden
LOW = ("Sentinel_Bow_Low_Carry", "Sentinel_Bowstring_Low_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
CARRY = ("Sentinel_Bow_Carry", "Sentinel_Bowstring_Carry", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver")
SHOWS = {
    "walk": LOW, "run": LOW, "idle": CARRY,
    "rest": ("Sentinel_Bow_Standing_Rest", "Sentinel_Bowstring_Standing_Rest", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver"),
    "celebrate": ("Sentinel_Bow_Celebrate", "Sentinel_Bowstring_Celebrate", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver"),
    "melee": ("Sentinel_Shield_Held_Melee", "Sentinel_Hand_Axe", "Sentinel_Hip_Quiver"),
    "death": ("Sentinel_Death_Bow", "Sentinel_Death_Bowstring", "Sentinel_Shield_Back", "Sentinel_Hip_Quiver"),
}
# (rig action, prop, prop action) per block
ACTIONS = {
    "walk": ("Sentinel_Walk", None, None), "run": ("Sentinel_Run", None, None),
    "idle": ("Sentinel_Idle_Shared", None, None),
    "rest": ("Sentinel_Standing_Rest", "Sentinel_Bow_Standing_Rest", "Sentinel_Bow_Standing_Rest_Path"),
    "celebrate": ("Sentinel_Celebrate", "Sentinel_Bow_Celebrate", "Sentinel_Bow_Celebrate_Path"),
    "melee": ("Sentinel_Melee", "Sentinel_Shield_Held_Melee", "Sentinel_Shield_Held_Melee_Path"),
}


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block in ("walk", "run"):
        base = 0 if block == "walk" else 128
        return [(p, f, alt, base + 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block == "celebrate":
        out = []
        for p in range(1, 13):
            for h in range(4):
                slot = 643 + 4 * (p - 1) + h
                if slot in IDLE_SLOTS:       # phase 12, pairs 1-3: 688-690 are the idle's; packed at 640-642
                    slot -= 48
                out.append((p, 2 * h + 1, False, slot))
        return out
    if block == "idle":
        return [(p, FRONT, False, p + 687) for p in range(1, 17)]
    if block == "rest":
        return [(p, FRONT, False, p + 703) for p in range(1, 16)]
    if block == "melee":
        return [(p, f, False, 8 * p + 784 + f) for p in range(1, 13) for f in FACINGS]
    if block == "fall":
        return [(p, f, False, 984 + 8 * (p - 1) + (f + 4) % 8) for p in range(1, 9) for f in FACINGS]
    if block in DEATHS:
        return [(p, f, False, DEATHS[block][1] + 8 * p + f) for p in range(1, 25) for f in FACINGS]
    if block == "shot":                  # "phase" is the frame's number in SHOT, 1-41
        return [(i, f, False, 8 * phase + base + f) for i, (_h, _part, phase, base) in enumerate(SHOT, 1) for f in FACINGS]
    raise SystemExit(f"{block}: not a Sentinel block ({', '.join(BLOCKS)})")


class ShotSolve:
    """build_shot.py's main() up to its renders: the grip search on the level shot, then each height's frames
    (Sentinel.solve: the body, both arms, the props and, with the author's bow, the arrow's rest on the fist);
    show() is its Sentinel.show()."""

    def __init__(self):
        sys.path.insert(0, str(FOLDER / "b3"))
        import build_shot as bs
        self.bs = bs
        # the solve starts from the file as saved, the body's turntable at rest, as build_shot.py's main() does: made
        # after another block's frames, the turntable still stood at that block's last facing, and the grip search
        # chose another low hold (a 90 deg turn gave 18 clear nocks and 40 clear lows instead of 13 and 49)
        bpy.data.objects["Shared_Humanoid_Height"].rotation_euler.z = 0.0
        bpy.context.view_layer.update()
        sen = self.sen = bs.Sentinel()
        base = bs.shot_phases("level")
        prm = sen.search_grip(base, [sen.body_pose(s, pt)[0] for _b, _p, s, pt in base])
        self.frames = {}
        for height in ("level", "up", "down"):
            frames, _rest = sen.solve(height, prm)
            self.frames[height] = {(f["block"], f["phase"]): f for f in frames}
        self.tt = sen.tt

    def show(self, height, part, phase):
        self.sen.show(self.frames[height][(part, phase)])


class Posing:
    """Poses one frame the way Sol's review scripts do; the .blend is never saved."""

    def __init__(self):
        import anim_cookbook as ac
        self.ac = ac
        # the author's gear on Sol's props, before any block (see above); in memory only, as the .blend is never
        # saved. build_shot's Sentinel calls dress() again for the shot, which changes nothing more.
        if str(FOLDER / "gear") not in sys.path:
            sys.path.insert(0, str(FOLDER / "gear"))
        import sentinel_gear
        self.worn = sentinel_gear.dress()
        print(f"## gear worn: {self.worn or 'none, the procedural props'}", flush=True)
        self.rig = bpy.data.objects["Shared_Humanoid_CC0_Rig"]
        self.deaths = json.loads((FOLDER / "deaths_report.json").read_text(encoding="utf-8"))["kinds"]
        self.active = None
        self.shot = None                 # the B3 shot's solve, made when a shot frame is first posed
        self.restore()

    def kind(self, block):
        return "ladder" if block == "fall" else DEATHS[block][0]

    def describe(self, block, phase, alt):
        if block in ACTIONS:
            return ACTIONS[block][0]
        if block == "shot":
            height, part, p, _base = SHOT[phase - 1]
            return f"build_shot.py {height} {part} {p}"
        return self.deaths[self.kind(block)]["action"]

    def face(self, block, facing):
        """The shot turns build_shot's review turntable (body, bow, arrow and string); the others the body's. Once
        the shot is solved its turntable carries the body's, so a later block sets it back to rest."""
        turn = math.radians((3 - facing) * 45)
        if block == "shot":
            self.shot.tt.rotation_euler.z = turn
            return
        if self.shot is not None:
            self.shot.tt.rotation_euler.z = 0.0
        bpy.data.objects["Shared_Humanoid_Height"].rotation_euler.z = turn

    def show(self, names):
        """Only `names` of the Sentinel_* meshes render (those made later too, as the shot's string)."""
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name.startswith("Sentinel_"):
                o.hide_render = o.name not in names

    def restore(self):
        self.show(CARRY)
        self.active = None

    def pose(self, block, phase, alt):
        scene = bpy.context.scene
        if block == "shot":
            if self.shot is None:
                self.shot = ShotSolve()
            self.show(SHOT_SHOWS)
            height, part, p, _base = SHOT[phase - 1]
            self.shot.show(height, part, p)
            return
        if block in ACTIONS:
            action, prop, prop_action = ACTIONS[block]
            if self.active != block:
                self.ac.play(self.rig, bpy.data.actions[action])
                if prop:
                    self.ac.play(bpy.data.objects[prop], bpy.data.actions[prop_action])
                self.active = block
            self.show(SHOWS[block])
            scene.frame_set(2 * phase + (2 if alt else 1) if block in ("walk", "run") else phase)
            return
        # render_deaths.py: the carried bow hidden, its falling copy shown, the arrow for the arrow death,
        # the blood pool from phase 22, growing (none for the fall from a ladder)
        spec = self.deaths[self.kind(block)]
        if self.active != block:
            self.ac.play(self.rig, bpy.data.actions[spec["action"]])
            self.ac.play(bpy.data.objects["Sentinel_Death_Bow"], bpy.data.actions[spec["bow_action"]])
            self.active = block
        names = list(SHOWS["death"])
        if block == "death_arrow":
            names.append("Sentinel_Death_Arrow")
        if block != "fall" and phase >= 22:
            names.append("Sentinel_Death_Blood")
        self.show(names)
        blood = bpy.data.objects["Sentinel_Death_Blood"]
        blood.location = spec["blood_at"]
        blood.scale = (0.55 + 0.225 * max(0, phase - 22),) * 3
        scene.frame_set(phase)
