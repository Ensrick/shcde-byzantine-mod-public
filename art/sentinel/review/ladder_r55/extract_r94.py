"""Read the author-approved Vanguard R94 ladder climb (one rung, 12 native phases).

R94 ("Excellent! What else do we need?") runs on the 66-bone review rig
Vanguard_R73_Original_Motion_Review_Rig: the same 65 bones, lengths and parents as the
Sentinel's Shared_Humanoid_CC0_Rig, but a different rest pose and placement. So this
exports bone matrices, not local channels, plus evaluated vertices of the shared body
meshes for a transfer test, and the ladder guide.

Everything is exported in the frame of Shared_Humanoid_Height, the upright base. The R94
rig hangs from R93_Ladder_Lean, the shared ladder convention's 30 deg lean (Vanguard
ladder_r93/README.md), so its own rig space is the leaned frame; the first export used that
frame and dropped the lean (author: "The ladder is vertical ... It has to be tilted").

  blender -b -t 2 <R94 scene> --python-exit-code 1 --python extract_r94.py
"""
import hashlib, json
from pathlib import Path
import bpy

HERE = Path(__file__).resolve().parent
SHA = '45e29d189196e2fb5a9c8399610edbecef24d7e43e57094b263ee94473f48c9b'
RIG = 'Vanguard_R73_Original_Motion_Review_Rig'
ACTION = 'Vanguard_R94_Lower_Free_Left_Shoulder_Climb'
TEST_MESHES = ('Male_Peasant_Legs', 'Male_Peasant_Arms', 'Male_Peasant_Feet')
RUNG_FRAMES = 144  # 2 rungs over frames 1-289 at 60 fps


def rows(m):
    return [list(r) for r in m]


def main():
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == SHA
    rig = bpy.data.objects[RIG]
    act = bpy.data.actions[ACTION]
    rig.animation_data.action = act
    sc = bpy.context.scene
    lo, hi = act.frame_range
    std = [b.name for b in rig.data.bones if not b.name.startswith('VANGUARD_')]
    base = bpy.data.objects['Shared_Humanoid_Height'].matrix_world
    inv = base.inverted()                      # everything in the upright base frame
    lean = inv @ rig.matrix_world              # rig space -> base frame (includes the 30 deg lean)
    lean_deg = __import__('math').degrees(lean.to_quaternion().angle)
    phases, tests = [], {}
    for j in range(13):  # 12 phases of the first rung, plus the start of the next
        f = lo + RUNG_FRAMES * j / 12
        sc.frame_set(int(f), subframe=f - int(f))
        bpy.context.view_layer.update()
        phases.append({'frame': f, 'bones': {n: rows(lean @ rig.pose.bones[n].matrix) for n in std}})
        if j in (0, 3, 6, 9):
            dg = bpy.context.evaluated_depsgraph_get()
            t = {}
            for name in TEST_MESHES:
                ob = bpy.data.objects[name]
                ev = ob.evaluated_get(dg)
                me = ev.to_mesh()
                t[name] = [list(inv @ ob.matrix_world @ v.co) for v in me.vertices][::25]
                ev.to_mesh_clear()
            tests[str(j)] = t
    lad = bpy.data.objects['R93_Ladder_Guide']
    dg = bpy.context.evaluated_depsgraph_get()
    ev = lad.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    ladder = {'verts': [list(inv @ lad.matrix_world @ v.co) for v in me.vertices],
              'tris': [list(t.vertices) for t in me.loop_triangles]}
    ev.to_mesh_clear()
    out = {'source_scene_sha256': SHA, 'action': ACTION, 'rig': RIG, 'fps': sc.render.fps,
           'frame': 'Shared_Humanoid_Height (upright base); rig lean included', 'lean_deg': lean_deg,
           'lean_matrix': rows(lean),
           'frame_range': [lo, hi], 'rung_frames': RUNG_FRAMES,
           'author_verdict': 'Excellent! What else do we need? (Vanguard R94, commit 0c3627a3)',
           'phases': phases, 'mesh_tests': tests, 'ladder_base_space': ladder,
           'rest_rig_space': {n: rows(rig.data.bones[n].matrix_local) for n in std}}
    (HERE / 'r94_motion.json').write_text(json.dumps(out) + '\n', encoding='utf-8')
    print('R55 EXTRACT', len(phases), 'phases; lean deg', round(lean_deg, 2), flush=True)


main()
