"""The Vanguard (Sol, art/vanguard/Vanguard_Actions.blend) on the Bedouin Skirmisher carrier, for
render_unit_sprites.py.

Slots from art/hoplite/CARRIER_SKIRMISHER.md: walk and run slot = base + 8 x phase + facing, phases 0-15, with
the in-betweens (x) in the same slots; every other block slot = 8 x phase + base + facing, phases from 1.
Phase-to-frame maps and kits from Sol's reports (walk_report.json, run_report.json, idle_report.json,
deaths_report.json, vanguard_report.json): walk and run primary phase p is action frame 2p + 1 and its
in-between 2p + 2; idle, throw and melee phase p is frame p (the swing's frames are 17-32); death phase p is
frame p. Props per action as Sol's review scripts set them (core_common.gear, render_vanguard.gear for the
throw, render_melee_b3.py for the rebuilt sword attacks, render_core.py's deaths; the throw's javelin on
Vanguard_Throw_Javelin_Path), with one change for the game:
the thrown javelin is hidden from phase 20, where the carrier releases it and the game draws its own
projectile (Sol's review keeps it to phase 24).

Not in Sol's set: dig and fill (768-887), the ladder climb (888-983) and the fall from a ladder (2364-2427),
which come from hoplite-actions' shared motions through unit_vanguard_motions.py into the same raw folder and
atlas. Celebrate plays the idle's loop A, so it comes with the idle.

The author's gear (hoplite-actions, art/vanguard/gear/NOTES.md) is put on in memory by Posing, unless
VANGUARD_GEAR=procedural: the sulitsa, the Magpie and mypPi's kite shield (its leather and wood team colour,
neutral here for the colour pass; the identity renderer's mask pass marks them), the metal's look (helmet steel,
lamellar tamed), the spares on their new socket, the throw from the ready hold with the javelin in hand, and each
death's falling props rebuilt for the models and the socket (in Sol's kit per death). The prepared model files in
art/vanguard/gear/_source/prepared/ must exist.

Look 2 (VANGUARD_LOOK=2; NOTES.md, "Look 2" and "The relaxed idles") adds, all at render time: the war helmet, the
lamellar to the belt, the coat's team colour, the browns, the spares angled in the fist, the belt scabbard with the
sword in it in the javelin kits, the ready javelin carried at his right side in the guard and the aimed throw. Its
idles.build() makes loop B relaxed in each kit (the sword kit's loop B, phases 17-32, is drawn from
Vanguard_Idle_Sword_Relaxed) and the three relaxed-idle clips, the idle_clip_* blocks above the carrier's slots
(CLIPS; runtime/units/IDLE_CLIPS.md).
"""
import json
import os
import sys
from pathlib import Path

try:
    import bpy
except ImportError:          # unit_info.py reads the block list with system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
FOLDER = REPO / "art" / "vanguard"
BLEND = FOLDER / "Vanguard_Actions.blend"
UNIT = "Vanguard"
FILE = "body_skirmisher"
MAX_SLOT = 2427              # the file's highest slot (PreviewCatalog, spriteLoader.addGMFile)
# committed inputs the refresh checks and records: the actions, and the reports the maps come from
INPUTS = ("art/vanguard/Vanguard_Actions.blend", "art/vanguard/deaths_report.json", "art/vanguard/walk_report.json",
          "art/vanguard/run_report.json", "art/vanguard/idle_report.json", "art/vanguard/vanguard_report.json",
          "art/vanguard/gear/vanguard_gear.py", "art/vanguard/gear/kits.py", "art/vanguard/gear/sulitsa.py",
          "art/vanguard/gear/magpie.py", "art/vanguard/gear/shield.py", "art/vanguard/gear/bundle_socket.json",
          "art/hoplite/actions/b2_common.py", "art/vanguard/gear/right_hold.py",       # kits' wrist and right arm
          # look 2 (VANGUARD_LOOK=2): the javelin kit's idles, the war helmet, the outfit, the scabbard, the grip
          "art/vanguard/gear/idles.py", "art/vanguard/gear/war_helmet.py", "art/vanguard/gear/war_helmet_fit.json",
          "art/vanguard/gear/outfit_look.py", "art/vanguard/gear/scabbard.py", "art/vanguard/gear/scabbard_fit.json",
          "art/vanguard/gear/grip_socket.json",
          "art/vanguard/gear/melee.py")                  # look 2's sword attacks, rewritten at render time (c7dfe46)
# name prefixes left out of the ground shadow: the thin javelins (as the Hoplite's spear) and the flat blood pool
SHADOW_EXCLUDE = ("Vanguard_Javelin", "Vanguard_Death_Javelin", "Vanguard_Death_Spare", "Vanguard_Death_Blood")
FACINGS = range(8)
RELEASE_PHASE = 20

GAITS = {"walk_javelin": ("Vanguard_Walk_Javelin", "javelin", 0),
         "walk_sword": ("Vanguard_Walk_Sword", "sword", 128),
         "run_javelin": ("Vanguard_Run_Javelin", "javelin", 256),
         "run_sword": ("Vanguard_Run_Sword", "sword", 384)}
IDLES = {"idle_javelin": ("Vanguard_Idle_Javelin", "javelin", 976),
         "idle_sword": ("Vanguard_Idle_Sword", "sword", 1232)}
DEATHS = {"death_arrow": ("arrow", 1744), "death_back": ("back", 1936), "death_forward": ("forward", 2164)}
MELEE_BASE, THROW_BASE = 504, 1488
# look 2's relaxed-idle clips (hoplite-actions' idles.py; runtime/units/IDLE_CLIPS.md): action, kit, first slot and
# phases. Their slots are above the carrier's 2427, so an atlas with them is built with build_identity.ps1 -MaxSlot
# 3195, for ByzantineUnits 0.1.23 and later; the closing frame each action carries (loop B's first pose) is left out.
CLIPS = {"idle_clip_spin": ("Vanguard_Idle_Javelin_Spin", "javelin", 2428, 16),
         "idle_clip_glance": ("Vanguard_Idle_Sword_Glance", "sword", 2684, 32),
         "idle_clip_swing": ("Vanguard_Idle_Sword_Swing", "sword", 2940, 32)}
CLIP_MAX_SLOT = 3195
BLOCKS = [*GAITS, "melee", *IDLES, "throw", *DEATHS, *CLIPS]


def frames(block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block in GAITS:
        base = GAITS[block][2]
        return [(p, f, alt, base + 8 * p + f) for p in range(16) for alt in (False, True) for f in FACINGS]
    if block in IDLES:
        return [(p, f, False, IDLES[block][2] + 8 * p + f) for p in range(1, 33) for f in FACINGS]
    if block == "melee":
        return [(p, f, False, MELEE_BASE + 8 * p + f) for p in range(1, 33) for f in FACINGS]
    if block == "throw":
        return [(p, f, False, THROW_BASE + 8 * p + f) for p in range(1, 33) for f in FACINGS]
    if block in DEATHS:
        return [(p, f, False, DEATHS[block][1] + 8 * p + f) for p in range(1, 25) for f in FACINGS]
    if block in CLIPS:
        _action, _kit, first, n = CLIPS[block]
        return [(p, f, False, first + 8 * (p - 1) + f) for p in range(1, n + 1) for f in FACINGS]
    raise SystemExit(f"{block}: not a Vanguard block ({', '.join(BLOCKS)})")


class Posing:
    """Poses one frame the way Sol's review scripts do. Only objects' visibility and actions change, in
    memory; the .blend is never saved."""

    def __init__(self):
        import anim_cookbook as ac
        self.ac = ac
        obj = bpy.data.objects
        self.rig = obj["Shared_Humanoid_CC0_Rig"]
        self.shield = obj["Vanguard_Kite_Shield"]
        self.melee_shield = obj["Vanguard_Kite_Shield_Melee"]      # the rebuilt sword attacks' own (e4f62b8)
        self.sword = obj["Vanguard_Sword"]
        self.javelin = obj["Vanguard_Javelin_Throw"]
        self.spares = [obj[f"Vanguard_Javelin_Left_{c}"] for c in "ABC"]
        self.copies = {k: obj["Vanguard_Death_" + k.capitalize()] for k in ("shield", "sword", "javelin", "spare_b", "spare_c")}
        self.arrow = obj["Vanguard_Death_Arrow"]
        self.blood = obj["Vanguard_Death_Blood"]
        self.deaths = json.loads((FOLDER / "deaths_report.json").read_text(encoding="utf-8"))["kinds"]
        self.javelin_action = self.javelin.animation_data.action if self.javelin.animation_data else None
        # the author's gear (the module's notes); Sol's kit per death: the arrow death with the javelins, the
        # others with the sword
        self.worn, self.idles, self.scabbard = None, None, None
        if os.environ.get("VANGUARD_GEAR", "model") == "model":
            if str(FOLDER / "gear") not in sys.path:
                sys.path.insert(0, str(FOLDER / "gear"))
            import vanguard_gear
            import kits
            self.worn = vanguard_gear.install("neutral")
            for kind, sol in self.deaths.items():
                spec = kits.death(kind, "javelin3" if sol["kit"] == "javelin" else "sword")
                self.deaths[kind] = {**sol, "action": spec["action"], "prop_actions": spec["props"],
                                     "blood_at": spec["blood_at"]}
            print(f"## gear worn: {json.dumps(self.worn, default=str)[:400]}", flush=True)
            if vanguard_gear.LOOK == "2":
                # look 2's relaxed idles, in memory (idles.py): loop B relaxed in each kit (the javelin kit's is
                # already the guard's, idles.install_guard) and the three clips; the belt scabbard's sheathed sword
                # shows where no other sword does, set here for each pose as its render_pre handler sets it
                import idles
                import scabbard
                self.idles, self.scabbard = idles.build(), scabbard
                print(f"## look 2 idles built: {self.idles}", flush=True)
        self.active = None
        self.restore()

    def idle_action(self, block, phase):
        """The action and frame of an idle phase: the kit's idle, or in look 2 the sword kit's loop B (phases 17-32)
        from Vanguard_Idle_Sword_Relaxed (idles.py; the sword pointed down at his side)."""
        action, kit, _base = IDLES[block]
        if self.idles is not None and kit == "sword" and phase > 16:
            return "Vanguard_Idle_Sword_Relaxed", phase - 16
        return action, phase

    def describe(self, block, phase, alt):
        if block in IDLES:
            action, frame = self.idle_action(block, phase)
            return action if frame == phase else f"{action} frame {frame}"
        if block in CLIPS:
            return CLIPS[block][0]
        if block in GAITS:
            return GAITS[block][0]
        if block == "melee":
            return "Vanguard_Sword_Thrust" if phase <= 16 else "Vanguard_Sword_Swing"
        if block == "throw":
            return "Vanguard_Throw"
        return self.deaths[DEATHS[block][0]]["action"]

    def restore(self):
        """Everything as the file keeps it between actions: the kit props shown, the death copies hidden."""
        for o in self.copies.values():
            o.hide_render = True
        self.arrow.hide_render = True
        self.blood.hide_render = True
        self.melee_shield.hide_render = True
        for o in (self.shield, self.sword, self.javelin, *self.spares):
            o.hide_render = False
        self.active = None

    def kit(self, kit):
        """core_common.gear: the javelin kit carries the throwing javelin in the right hand and two spares in
        the shield hand; the sword kit the sword and no javelins."""
        self.shield.hide_render = False
        self.sword.hide_render = kit == "javelin"
        self.javelin.hide_render = kit != "javelin"
        for o in self.spares:
            o.hide_render = kit != "javelin" or o == self.spares[0]

    def play(self, action_name, javelin_path=None, shield_path=None):
        if self.active != (action_name, javelin_path, shield_path):
            self.ac.play(self.rig, bpy.data.actions[action_name])
            if javelin_path:
                self.ac.play(self.javelin, bpy.data.actions[javelin_path])
            if shield_path:
                self.ac.play(self.melee_shield, bpy.data.actions[shield_path])
            self.active = (action_name, javelin_path, shield_path)

    def pose(self, block, phase, alt):
        self._pose(block, phase, alt)
        if self.scabbard is not None:
            self.scabbard.sync()

    def _pose(self, block, phase, alt):
        scene = bpy.context.scene
        if block in GAITS or block in IDLES or block in CLIPS:
            if block in CLIPS:
                if self.idles is None:
                    raise SystemExit(f"{block}: the relaxed-idle clips are look 2's (VANGUARD_LOOK=2)")
                action, kit, _first, n = CLIPS[block]
                if self.idles.get(action) != n + 1:        # n phases and the closing frame
                    raise SystemExit(f"{block}: {action} has {self.idles.get(action)} frames, not {n} + 1")
                frame = phase
            elif block in IDLES:
                kit = IDLES[block][1]
                action, frame = self.idle_action(block, phase)
            else:
                action, kit, _base = GAITS[block]
                frame = 2 * phase + (2 if alt else 1)
            self.play(action, action + "_Javelin_Path" if kit == "javelin" else None)
            scene.frame_set(frame)
            self.kit(kit)
        elif block == "melee":
            # render_melee_b3.py (the rebuilt attacks, e4f62b8): the sword, the melee kite shield on its own
            # path, the other shield and every javelin hidden
            self.play("Vanguard_Sword_Thrust" if phase <= 16 else "Vanguard_Sword_Swing",
                      shield_path="Vanguard_Kite_Shield_Melee_Path")
            scene.frame_set(phase)
            self.shield.hide_render = True
            self.melee_shield.hide_render = False
            self.sword.hide_render = False
            for o in (self.javelin, *self.spares):
                o.hide_render = True
        elif block == "throw":
            # render_vanguard.gear for the throw: the throwing javelin in the right hand, two spares left.
            # The javelin follows its own path action; the file keeps the idle's path on it.
            self.play("Vanguard_Throw", "Vanguard_Throw_Javelin_Path")
            scene.frame_set(phase)
            self.shield.hide_render = False
            self.sword.hide_render = True
            self.spares[0].hide_render = True
            self.spares[1].hide_render = self.spares[2].hide_render = False
            self.javelin.hide_render = phase >= RELEASE_PHASE
        else:
            # render_core.py's deaths: the kit props hidden, their falling copies shown, the arrow for the
            # arrow death, the blood pool from phase 22, growing
            spec = self.deaths[DEATHS[block][0]]
            if self.active != (spec["action"], None):
                self.ac.play(self.rig, bpy.data.actions[spec["action"]])
                for o in self.copies.values():
                    o.hide_render = True
                for key, action_name in spec["prop_actions"].items():
                    self.ac.play(self.copies[key], bpy.data.actions[action_name])
                self.active = (spec["action"], None)
            for o in (self.shield, self.sword, self.javelin, *self.spares):
                o.hide_render = True
            for key in spec["prop_actions"]:
                self.copies[key].hide_render = False
            self.arrow.hide_render = DEATHS[block][0] != "arrow"
            self.blood.location = spec["blood_at"]
            scene.frame_set(phase)
            self.blood.hide_render = phase < 22
            self.blood.scale = (0.55 + 0.225 * max(0, phase - 22),) * 3
