"""hoplite-actions' shared motions (art/shared_motions/: the ladder climb and the fall off a ladder, the moat dig and
fill) in each unit's own kit, for unit_vanguard_motions.py and unit_sentinel_motions.py (render_unit_sprites.py).

A Blender renders one motion's blocks, the ladder's or the dig's, on the unit's outfit (art/outfits/outfit_<unit>.blend,
opened read only and never saved). The scene is set up the way that motion's builder sets it up in its main(), with its
own code imported read only (sm_common, sm_ladder, sm_dig; each takes the unit from the command line after "--" when
imported, so it is imported with that argument):
  ladder  the B3 context with the B2 palm grip, the mirrored left power grip, the base stance; the climb and the fall
          from data/ladder.json, the fall rested on the ground for this outfit (sm_ladder.ground_fit); the kit stowed
          as sm_ladder.STOW has it; the guide ladder built and hidden (the game draws its own); the fall's gear hook
          (sm_ladder.land_gear: the gear on his back comes off in one piece and lands beside him)
  dig     the B3 context with the B2 palm grip, the base stance; the phases and the shovel (the Vanguard: the Hoplite
          B3 dig as saved, sm_dig.from_b3; the Sentinel: data/dig_sentinel.json); the kit stowed and dropped as
          sm_dig has it, moved out until it clears him (sm_dig.fit_out, fit_swing); the shovel and soil hook
          (sm_dig.soil)
The fall's gear lands at a world place computed with the turntable at rest (sm_common.FallGear), so every fall frame
is posed and hooked with the turntable at rest and turned to its facing after, which keeps the landed gear beside
him in every facing.

Slots (art/hoplite/CARRIER_SKIRMISHER.md, CARRIER_ARCHER.md; slot = image - 1):
  ladder_climb  880 + 8 x phase + facing, phases 1-12: 888-983 (both carriers)
  ladder_fall   base + 8 x (phase - 1) + (facing + 4) mod 8, phases 1-8: the game shows the fall turned by four
                facings (the climber faces the wall and falls towards the viewer); Skirmisher base 2364, Archer 984
  dig           8 x phase + base + facing: the Skirmisher 760, phases 1-15 (768-887); the Archer 1040, phases 1-16
                (1048-1175); fill plays the same frames backwards
"""
import importlib
import sys
from pathlib import Path

try:
    import bpy
except ImportError:          # unit_info.py reads the block lists with system Python
    bpy = None

REPO = Path(__file__).resolve().parents[3]
SM = REPO / "art" / "shared_motions"
CARRIERS = {"vanguard": {"fall": 2364, "dig": (760, 15)}, "sentinel": {"fall": 984, "dig": (1040, 16)}}
GROUP = {"ladder_climb": "ladder", "ladder_fall": "ladder", "dig": "dig"}
BLOCKS = list(GROUP)
FACINGS = range(8)
# the shared inputs: the builders and their data, the kits they read and this posing module (INPUTS per unit adds the
# outfit first)
COMMON_INPUTS = ("runtime/preview/tools/unit_shared_motions.py",
                 "art/shared_motions/sm_common.py", "art/shared_motions/sm_ladder.py", "art/shared_motions/sm_dig.py",
                 "art/shared_motions/data/ladder.json", "art/varangian/b3/var_common.py",
                 "art/hoplite/actions/b1_common.py", "art/hoplite/actions/b2_common.py", "art/hoplite/actions/b3_common.py",
                 "art/hoplite/actions/b3_dig.py", "art/hoplite/actions/b2_dig.py")
UNIT_INPUTS = {"vanguard": ("art/vanguard/Vanguard_Actions.blend", "art/hoplite/actions/b3/dig.json",
                            "art/vanguard/gear/vanguard_gear.py", "art/vanguard/gear/kits.py",
                            "art/vanguard/gear/sulitsa.py", "art/vanguard/gear/magpie.py", "art/vanguard/gear/shield.py",
                            "art/vanguard/gear/bundle_socket.json", "art/vanguard/gear/idles.py",
                            "art/vanguard/gear/war_helmet.py", "art/vanguard/gear/war_helmet_fit.json",
                            "art/vanguard/gear/outfit_look.py", "art/vanguard/gear/scabbard.py",
                            "art/vanguard/gear/scabbard_fit.json", "art/vanguard/gear/grip_socket.json",
                            "art/vanguard/gear/right_hold.py"),
               "sentinel": ("art/sentinel/Sentinel_Actions.blend", "art/shared_motions/data/dig_sentinel.json",
                            "art/sentinel/gear/sentinel_gear.py", "art/shared_gear/recurve_bow/recurve_bow.py",
                            # look 2's stowed kit (sentinel-bow, 184b445): Faolan's helmet, the hip quiver per motion
                            "art/sentinel/gear/look2_stowed.py", "art/sentinel/gear/faolan_helmet.py",
                            "art/sentinel/gear/hip_quiver.py", "art/sentinel/gear/data/stowed_place.json",
                            "art/sentinel/gear/data/helmet_fit.json")}


def frames(unit, block):
    """(phase, facing, in-between, slot) for every frame of a block."""
    if block == "ladder_climb":
        return [(p, f, False, 880 + 8 * p + f) for p in range(1, 13) for f in FACINGS]
    if block == "ladder_fall":
        base = CARRIERS[unit]["fall"]
        return [(p, f, False, base + 8 * (p - 1) + (f + 4) % 8) for p in range(1, 9) for f in FACINGS]
    if block == "dig":
        base, n = CARRIERS[unit]["dig"]
        return [(p, f, False, 8 * p + base + f) for p in range(1, n + 1) for f in FACINGS]
    raise SystemExit(f"{block}: not a shared-motion block ({', '.join(BLOCKS)})")


def builder(name, unit):
    """sm_ladder or sm_dig, imported for `unit` (each reads its unit from the arguments after "--" at import)."""
    sys.path.insert(0, str(SM))
    saved = sys.argv
    sys.argv = [saved[0], "--", unit]
    try:
        return importlib.import_module(name)
    finally:
        sys.argv = saved


class Posing:
    """Poses one frame of a shared motion in the unit's kit; the .blend is never saved."""

    def __init__(self, unit):
        sys.path.insert(0, str(SM))
        import sm_common as sm
        self.unit, self.sm, self.group = unit, sm, None
        self.b1, self.b2, self.vc = sm.b1, sm.b2, sm.vc
        self.ctx = self.b1.Ctx()
        assert self.ctx.uniform, "open the unit's outfit (art/outfits/outfit_<unit>.blend)"
        self.b2.attach_spear_to_palm(self.ctx)          # both builders' main() start so

    def setup(self, group):
        if self.group == group:
            return
        if self.group is not None:
            raise SystemExit(f"the {self.group}'s scene is set up in this Blender: render the {group} in another one")
        self.group = group
        (self._ladder if group == "ladder" else self._dig)()

    def _ladder(self):
        """sm_ladder.main up to its renders."""
        sl = builder("sm_ladder", self.unit)
        sm, b1, vc, ctx = self.sm, self.b1, self.vc, self.ctx
        vc.left_power_grip(ctx)
        refs = b1.references(ctx)
        body = vc.Body(ctx, refs)
        actions, _stored = sm.load_actions(sm.DATA / "ladder.json")
        self.climb = actions["Shared_Ladder_Climb"]
        self.fall, moved = sl.ground_fit(ctx, actions["Shared_Ladder_Fall"])
        print(f"## ladder: fall rested on the ground for this outfit, mm {moved}", flush=True)
        b1.apply_pose(ctx, body.base)
        kit = sm.stow_kit(ctx, self.unit, *sl.STOW[self.unit])
        sm.build_ladder(ctx).hide_render = True         # the guide ladder is for the review; the game draws its own
        self.rest = ctx.turntable.rotation_euler.z
        self.gear = sl.land_gear(ctx, kit, self.fall)

    def _dig(self):
        """sm_dig.main up to its renders."""
        sd = builder("sm_dig", self.unit)
        sm, b1, vc, ctx = self.sm, self.b1, self.vc, self.ctx
        refs = b1.references(ctx)
        body = vc.Body(ctx, refs)
        if self.unit == "vanguard":
            phases, shovel_mats, _grip = sd.from_b3(ctx)
        else:
            actions, stored = sm.load_actions(sm.DATA / f"{sd.NAME}.json")
            phases = actions["Shared_Dig_Sentinel"]
            flat = stored["meta"]["shovel_armature_4x4_row_major"]
            from mathutils import Matrix
            shovel_mats = [Matrix([f[0:4], f[4:8], f[8:12], f[12:16]]) for f in flat]
        b1.apply_pose(ctx, body.base)
        kit = sm.drop(ctx, sm.stow_kit(ctx, self.unit, *sd.STOW[self.unit], hip=sd.HIP), sd.DROP[self.unit])
        back = [kit[k] for k in sm.BACK_GEAR[self.unit] if k in kit]
        moved = sd.fit_out(ctx, body.base, back, phases, sm.uvec(fwd=-1.0))
        swung = sd.fit_swing(ctx, body.base, kit["quiver"], phases, sm.uvec(fwd=-0.5, right=1.0)) if "quiver" in kit else 0.0
        print(f"## dig: back gear moved out {moved} m, quiver swung {swung} deg", flush=True)
        _shovel, self.extras = sd.soil(ctx, shovel_mats)
        self.dig = phases

    def describe(self, block, phase, alt):
        source = {"ladder_climb": "Shared_Ladder_Climb", "ladder_fall": "Shared_Ladder_Fall",
                  "dig": "Hoplite_B3_Dig_Phases" if self.unit == "vanguard" else "Shared_Dig_Sentinel"}[block]
        return f"{source} phase {phase}"

    def restore(self):
        pass

    def pose(self, block, phase, alt):
        self.setup(GROUP[block])
        b1, ctx = self.b1, self.ctx
        if block == "ladder_climb":
            b1.apply_pose(ctx, self.climb[phase - 1])
            self.gear.restore()                         # the gear on his back
        elif block == "ladder_fall":
            ctx.turntable.rotation_euler.z = self.rest  # the landing is a world place at rest; turned after
            bpy.context.view_layer.update()
            b1.apply_pose(ctx, self.fall[phase - 1])
            self.gear(phase - 1)
        else:
            b1.apply_pose(ctx, self.dig[phase - 1])
            self.extras(phase - 1)
        bpy.context.view_layer.update()
