"""The Fire Siphoner (Sol, art/fire_siphoner/Fire_Siphoner_Actions.blend) on the Fire Thrower (Arabian
grenadier) carrier, for render_unit_sprites.py.

Slots from art/hoplite/CARRIER_FIRE_THROWER.md: walk slot = 8 x phase + facing, phases 0-15, with the
in-betweens (x) in the same slots; melee 8 x phase + 120 + facing and the throw (our aim) 8 x phase + 376 +
facing, phases 1-32; the idle block phase + 639, phases 1-40, front facing only (facing 3); deaths
8 x phase + base + facing, phases 1-24, bases 672 (state 111, arrow), 864 (113) and 1056 (112, 114-116).
Actions, frames and props as Sol's reports and review scripts have them (walk_report.json, alert_report.json,
melee_report.json, deaths_report.json, fire_siphoner_report.json; render_core.py, render_fire_siphoner.py,
render_deaths.py): walk primary phase p is frame 2p + 1 and its in-between 2p + 2; alert, rest, aim and melee
phase p is frame p (the rest's frames are 16-40); the deaths put Sol's arrow, back and forward falls in
680-871, 872-1063 and 1064-1255, with the siphon copy falling on its own action and the blood pool from
phase 18. The idle block takes the alert for phases 1-15 and the rest for 16-40 (Sol joins them exactly at
16).

The look at render time, as icon-helper's review scripts have it (art/fire_siphoner/fs_look.py; the .blend is
not edited): metal_look() makes the helmet polished brass and the coat's plates and shoulder guards softer
brass (the metal standard), and b2_arrow() puts the Hoplite B2 arrow the author prefers (14 mm thick, 0.58 m
showing) in place of Sol's in the arrow death.
"""
import json
import sys
from pathlib import Path

try:
    import bpy
except ImportError:          # unit_info.py reads the block list with system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "art" / "fire_siphoner"
BLEND = FOLDER / "Fire_Siphoner_Actions.blend"
UNIT = "FireSiphoner"
FILE = "body_arab_grenadier"
MAX_SLOT = 1255              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
# INPUTS[0] is the .blend; the others are the reports the maps come from
INPUTS = ("art/fire_siphoner/Fire_Siphoner_Actions.blend", "art/fire_siphoner/deaths_report.json",
          "art/fire_siphoner/walk_report.json", "art/fire_siphoner/alert_report.json",
          "art/fire_siphoner/melee_report.json", "art/fire_siphoner/fire_siphoner_report.json",
          "art/fire_siphoner/fs_look.py", "art/hoplite/actions/b2_death.py")
SHADOW_EXCLUDE = ("Fire_Siphoner_Death_Blood",)       # the flat blood pool casts nothing
FACINGS = range(8)
FRONT = 3
DEATHS = {"death_arrow": ("arrow", 672), "death_back": ("back", 864), "death_forward": ("forward", 1056)}
BLOCKS = ["walk", "melee", "aim", "idle", *DEATHS]


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block == "walk":
        return [(p, f, alt, 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block == "melee":
        return [(p, f, False, 8 * p + 120 + f) for p in range(1, 33) for f in FACINGS]
    if block == "aim":
        return [(p, f, False, 8 * p + 376 + f) for p in range(1, 33) for f in FACINGS]
    if block == "idle":
        return [(p, FRONT, False, p + 639) for p in range(1, 41)]
    if block in DEATHS:
        return [(p, f, False, DEATHS[block][1] + 8 * p + f) for p in range(1, 25) for f in FACINGS]
    raise SystemExit(f"{block}: not a Fire Siphoner block ({', '.join(BLOCKS)})")


class Posing:
    """Poses one frame the way Sol's review scripts do; the .blend is never saved."""

    def __init__(self):
        import anim_cookbook as ac
        self.ac = ac
        obj = bpy.data.objects
        self.rig = obj["Shared_Humanoid_CC0_Rig"]
        self.siphon = obj["Sol_Hand_Siphon"]
        self.copy = obj["Fire_Siphoner_Death_Siphon"]
        self.arrow = obj["Fire_Siphoner_Death_Arrow_Prop"]
        self.blood = obj["Fire_Siphoner_Death_Blood"]
        self.deaths = json.loads((FOLDER / "deaths_report.json").read_text(encoding="utf-8"))["kinds"]
        if str(FOLDER) not in sys.path:
            sys.path.insert(0, str(FOLDER))
        import fs_look
        print(f"## metal look (metallic, roughness before) {fs_look.metal_look()}", flush=True)
        print(f"## B2 arrow {fs_look.b2_arrow(self.rig, self.arrow)}", flush=True)
        self.active = None
        self.restore()

    def action(self, block, phase):
        if block == "walk":
            return "Fire_Siphoner_Walk"
        if block == "melee":
            return "Fire_Siphoner_Melee"
        if block == "aim":
            return "Fire_Siphoner_Aim"
        if block == "idle":
            return "Fire_Siphoner_Alert" if phase < 16 else "Fire_Siphoner_Rest"
        return self.deaths[DEATHS[block][0]]["action"]

    def describe(self, block, phase, alt):
        return self.action(block, phase)

    def restore(self):
        self.siphon.hide_render = False
        for o in (self.copy, self.arrow, self.blood):
            o.hide_render = True
        self.active = None

    def pose(self, block, phase, alt):
        scene = bpy.context.scene
        name = self.action(block, phase)
        if block in DEATHS:
            spec = self.deaths[DEATHS[block][0]]
            if self.active != name:
                self.ac.play(self.rig, bpy.data.actions[name])
                self.ac.play(self.copy, bpy.data.actions[spec["prop_action"]])
                self.active = name
            # render_deaths.py: the held siphon hidden, its copy falling, the arrow for the arrow death,
            # the blood pool from phase 18, growing
            self.siphon.hide_render = True
            self.copy.hide_render = False
            self.arrow.hide_render = DEATHS[block][0] != "arrow"
            self.blood.location = spec["blood_at"]
            scene.frame_set(phase)
            self.blood.hide_render = phase < 18
            self.blood.scale = (0.45 + 0.11 * max(0, phase - 18),) * 3
            return
        if self.active != name:
            self.ac.play(self.rig, bpy.data.actions[name])
            self.active = name
        scene.frame_set(2 * phase + (2 if alt else 1) if block == "walk" else phase)
        self.siphon.hide_render = False
