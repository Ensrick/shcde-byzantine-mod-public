"""Two-layer proof for the Border Rider's ride pose, with a fixed native-scale pivot.

Run headlessly on the uniform-scale shared body after the full Hoplite render
is finished. Rebuilds the authored first Gallop pose procedurally, because
unused actions were purged from the saved mounted .blend. Writes isolated PNGs
to art/border_rider/_work/layer_proof/. This is not an atlas builder.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "horse"))
import horse_common as hc  # noqa: E402
sys.path.insert(0, str(HERE))
import render_private_frames as rf  # noqa: E402

OUT = HERE / "_work" / "layer_proof"
OUT.mkdir(parents=True, exist_ok=True)


def under(obj, root):
    parent = obj.parent
    while parent is not None:
        if parent == root:
            return True
        parent = parent.parent
    return False


def main():
    sc, kit, samples = rf.build_mounted_samples()
    RIG, HORSE, TT = sc.rig, sc.horse, sc.tt
    sample = samples[0]
    hc.play(HORSE, bpy.data.actions["Horse_Gallop"])
    hc.frame_set(0)
    rf.bm.apply_rider(sc, sample["pose"])
    kit["spear"].matrix_basis = sample["spear"]
    rf.bm.set_strap(kit["strap"], sample["strap"])
    rf.bm.set_reins(kit["reins"], sample["reins"])
    bpy.context.view_layer.update()
    hc.setup_render(True)
    scene = bpy.context.scene
    size = 256
    px_per_m = hc.GAME_PPM
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    all_meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    lower = {"Male_Peasant_Legs", "Male_Peasant_Feet"}
    horse_layer = [o for o in all_meshes if under(o, HORSE) or
                   o.name in ("BR_Tack", "BR_Reins") or (under(o, RIG) and o.name in lower)]
    rider_layer = [o for o in all_meshes if o not in horse_layer]
    assert bpy.data.objects["Horse"] in horse_layer
    assert any(o.name == "Male_Peasant_Body" for o in rider_layer)
    assert len(horse_layer) + len(rider_layer) == len(all_meshes)
    cam = hc.gk.ensure_camera("Border_Rider_Layer_Proof_Camera")
    for facing in (1, 3):
        TT.rotation_euler.z = hc.facing_turn(facing)
        bpy.context.view_layer.update()
        hc.gk.aim_camera(cam, (0, 0, 1.15), hc.GAME_DIR, size / px_per_m)
        for label, group in (("horse", horse_layer), ("rider", rider_layer), ("full", all_meshes)):
            allowed = set(group)
            for obj in all_meshes:
                obj.hide_render = obj not in allowed
            bpy.context.view_layer.update()
            hc.gk.render_png(cam, OUT / f"facing_{facing}_{label}.png", (size, size))
    for obj in all_meshes:
        obj.hide_render = False
    TT.rotation_euler.z = 0
    bpy.context.view_layer.update()
    print("## wrote private fixed-pivot proof to", OUT)


if __name__ == "__main__":
    main()
