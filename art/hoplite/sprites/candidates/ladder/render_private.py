"""Headless Cycles render for Hoplite's private 96-frame ladder climb.

Loads the same uniform base, Cycles lighting, team regions, camera, and shadow
finisher as the installed Hoplite. Only the in-memory render rig changes: the
oval shield is strapped to spine_03 and the spear is hidden. No .blend is saved.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
ACTIONS = REPO / "art" / "hoplite" / "actions"
SPRITES = REPO / "art" / "hoplite" / "sprites"
TOOLS = REPO / "runtime" / "preview" / "tools"
sys.path[:0] = [str(ACTIONS), str(SPRITES), str(TOOLS), str(REPO / "art" / "varangian" / "b3")]

import b1_common as b1  # noqa: E402
import b2_common as b2  # noqa: E402
import b3_common  # noqa: F401,E402; selects the approved B3 power grip
import carrier  # noqa: E402
import render_sprites as rs  # noqa: E402
from render_hoplite_b3 import patch_renderer  # noqa: E402
from var_common import left_power_grip  # noqa: E402

BLOCK = "ladder_private"
FILE = "body_pikeman_ladder"


def shield_on_spine(ctx, back_fwd, centre_z):
    """Match b4_ladder_climb.py's exact back socket on the render copy."""
    shield = ctx.props[b2.SHIELD]
    centre = Vector((0.0, -back_fwd, centre_z))
    z = Vector((0.0, 0.0, 1.0))
    y = Vector((0.0, 1.0, 0.0))  # painted face outward, behind the climber
    socket = Matrix.Translation(centre) @ Matrix((y.cross(z), y, z)).transposed().to_4x4()
    wanted_world = socket @ b2.L(b2.STRAP_PROP).inverted()
    pb = ctx.rig.pose.bones["spine_03"]
    bone_tail = ctx.rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, pb.bone.length, 0.0))
    shield.parent, shield.parent_type, shield.parent_bone = ctx.rig, "BONE", "spine_03"
    shield.matrix_parent_inverse = Matrix()
    shield.matrix_basis = bone_tail.inverted() @ wanted_world
    bpy.context.view_layer.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "out")
    args, passthrough = parser.parse_known_args(argv)
    out = args.out.resolve()
    cfg_path = out / "sprite_config_ladder.json"
    assert cfg_path.is_file(), f"run prepare.py first: {cfg_path}"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    meta = json.loads((out / "action.json").read_text(encoding="utf-8"))["meta"]
    assert cfg["blocks"][BLOCK]["action"] == "Hoplite_B4_Ladder_Phases"
    assert abs(meta["shield_back_fwd_m"] + 0.33) < 1e-9
    assert abs(meta["shield_centre_z_m"] - 1.52) < 1e-9

    patch_renderer(rs, b1, b2)  # accepts hidden spear in geometry pass
    carrier.BLOCKS[BLOCK] = dict(first=0, last=95, base=-8,
                                 phases=range(1, 13), facings=range(8), alt=False)
    original_slot_name = carrier.slot_name

    def private_slot_name(block, phase, facing):
        if block == BLOCK:
            return f"{FILE}-{carrier.slot(block, phase, facing)}"
        return original_slot_name(block, phase, facing)

    carrier.slot_name = private_slot_name
    original_attach = b2.attach_spear_to_palm

    def stow_kit(ctx, height=None):
        moved = original_attach(ctx, height)
        if not getattr(ctx, "_private_ladder_kit", False):
            left_power_grip(ctx)
            shield_on_spine(ctx, meta["shield_back_fwd_m"], meta["shield_centre_z_m"])
            ctx._private_ladder_kit = True
        ctx.props[b2.SPEAR].hide_render = True
        bpy.context.view_layer.update()
        return moved

    b2.attach_spear_to_palm = stow_kit
    sys.argv = [sys.argv[0], "--", "--config", str(cfg_path), "--out", str(out / "raw"),
                "--blocks", BLOCK, *passthrough]
    rs.main()


if __name__ == "__main__":
    main()
