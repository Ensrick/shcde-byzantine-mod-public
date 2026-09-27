"""Preview one shared rider shot sprite over standing and galloping horse layers.

Run headlessly on the uniform-scale shared body. The Horse Archer carrier has
only one rider shot slot family, so its upper body must work with either horse
state. This renders one held-draw pose against five lower-body contexts at the
same 256 px canvas/pivot. It does not modify an atlas or the game.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import br_common as br  # noqa: E402
import build_mounted as bm  # noqa: E402
import build_actions as ba  # noqa: E402

hc = br.hc
OUT = HERE / "_work" / "shared_shot_proof"
OUT.mkdir(parents=True, exist_ok=True)


def main():
    actor = ba.Actions()
    sc = actor.sc
    kit = actor.kit
    hp_ref = sc.horse_pose("Horse_Idle_Phases", 1)
    S_ref = br.saddle_frame(hp_ref, actor.s0, actor.torso_rest)
    saved = json.loads((HERE / "data" / "actions.json").read_text(encoding="utf-8"))
    keys = {int(k): {name: val for name, val in row.items() if not name.startswith("_")}
            for k, row in saved["states"]["shot"]["keys"].items()}
    phase = 20                         # held draw; arrow is still on the string
    pose, rep, _draw, roll_b, sel = actor.shot_pose_local(
        phase, S_ref, 0.0, keys, None, bm.tree_of([sc.horse_mesh]))
    actor.solve_right([{"pose": pose, "rep": rep, "S": S_ref, "sel": sel}])
    bow = kit["bow"]
    bow_frame = pose.m["hand_l"] @ actor.rider.bow_in_hand(roll_b)
    nock = (pose.m["hand_r"] @ actor.sock_r).translation
    direction = bow_frame.to_3x3().col[1].normalized()
    arrow = actor.arrow
    string = actor.string
    spear = kit["spear"]
    strap = kit["strap"]
    spear.hide_render = strap.hide_render = True    # test the shared bow/body join only
    all_meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    lower_names = {"Male_Peasant_Legs", "Male_Peasant_Feet"}
    horse_layer = [o for o in all_meshes if o in (sc.horse_mesh, kit["tack"], kit["reins"]) or
                   o.name in lower_names]
    rider_layer = [o for o in all_meshes if o not in horse_layer]
    assert sc.horse_mesh in horse_layer and bow in rider_layer and arrow in rider_layer
    cam = hc.gk.ensure_camera("Border_Rider_Shared_Shot_Proof_Camera")
    hc.setup_render(True)
    size = 256
    bpy.context.scene.render.resolution_x = size
    bpy.context.scene.render.resolution_y = size

    def draw(label, objects):
        allowed = set(objects)
        for obj in all_meshes:
            obj.hide_render = obj not in allowed
        bpy.context.view_layer.update()
        hc.gk.render_png(cam, OUT / label, (size, size))

    for facing in (1, 3):
        sc.tt.rotation_euler.z = hc.facing_turn(facing)
        bpy.context.view_layer.update()
        hc.gk.aim_camera(cam, (0, 0, 1.15), hc.GAME_DIR, size / hc.GAME_PPM)
        bm.apply_rider(sc, pose)
        bow.matrix_world = sc.tt.matrix_world @ bow_frame
        top, bottom = bow_frame @ actor.ends[0], bow_frame @ actor.ends[1]
        br.replace_mesh(string, br.string_mesh(top, nock, bottom))
        arrow.matrix_basis = ba.br_frame(nock, direction)
        draw(f"facing_{facing}_rider_shared.png", rider_layer)
        cases = (("standing", "Horse_Idle_Phases", 1),
                 ("gallop_00", "Horse_Gallop", 0),
                 ("gallop_08", "Horse_Gallop", 8),
                 ("gallop_16", "Horse_Gallop", 16),
                 ("gallop_24", "Horse_Gallop", 24))
        for label, action, frame in cases:
            hp = sc.horse_pose(action, frame)
            S = br.saddle_frame(hp, actor.s0, actor.torso_rest)
            lower, _rep = actor.rider.body(S)
            bm.apply_rider(sc, lower)
            draw(f"facing_{facing}_{label}_horse.png", horse_layer)
    print("## shared-shot private proof written to", OUT)


if __name__ == "__main__":
    main()
