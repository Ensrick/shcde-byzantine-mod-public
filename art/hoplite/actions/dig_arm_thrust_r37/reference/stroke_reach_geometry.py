"""Read-only straight-reach evidence for one R37 stroke; no solver or save."""
import hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

H = Path(__file__).resolve().parents[1]
ROOT = H.parents[3]
M36 = H.parent / 'dig_complete_r36_motion'
sys.path.insert(0, str(H))
from motion_controller import ToolCycle

recipe = json.loads((H / 'recipe_a.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT / recipe['seed_scene']))
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
W = rig.matrix_world.copy()
tool = bpy.data.objects['B3_Shovel']
T0 = tool.matrix_world.copy()
G = {s: T0.inverted() @ W @ rig.pose.bones['hand_' + s].matrix for s in 'lr'}
lengths = {s: ((W @ rig.pose.bones['lowerarm_' + s].matrix).translation -
               (W @ rig.pose.bones['upperarm_' + s].matrix).translation).length for s in 'lr'}
lower = {s: ((W @ rig.pose.bones['hand_' + s].matrix).translation -
             (W @ rig.pose.bones['lowerarm_' + s].matrix).translation).length for s in 'lr'}
controller = ToolCycle(T0, G, [v.co for v in tool.data.vertices if v.index >= 32], recipe)
Ta, Tb = (controller.sample(recipe['phase_times'][n])[0] for n in ('ready', 'shove'))
translation = Tb.translation - Ta.translation
bpy.ops.wm.open_mainfile(filepath=str(M36 / 'out/hoplite_complete_r36_ao.blend'))
scene, rig = bpy.context.scene, bpy.data.objects['Shared_Humanoid_CC0_Rig']
rows = []
for frame, name in ((61, 'AO_contact_body'), (139, 'AO_buried_body')):
    scene.frame_set(frame)
    for s in 'lr':
        S = (rig.matrix_world @ rig.pose.bones['upperarm_' + s].matrix).translation
        A, B = ((T @ G[s]).translation for T in (Ta, Tb))
        def flex(reach):
            c = (lengths[s] ** 2 + lower[s] ** 2 - reach ** 2) / (2 * lengths[s] * lower[s])
            return 180 - math.degrees(math.acos(max(-1, min(1, c))))
        da, db = (A-S).length, (B-S).length
        rows.append({'body': name, 'side': s, 'shoulder': list(S),
                     'ready_wrist': list(A), 'buried_wrist': list(B),
                     'ready_reach_m': da, 'buried_reach_m': db,
                     'length_sum_m': lengths[s] + lower[s],
                     'ready_reachable': da <= lengths[s] + lower[s],
                     'buried_reachable': db <= lengths[s] + lower[s],
                     'ready_flex_deg': flex(da), 'buried_flex_deg': flex(db),
                     'initial_reach_derivative_dot': (A-S).normalized().dot(translation)})
out = H / 'out/stroke_reach_a.json'
if out.exists():
    raise ValueError('Fresh read-only evidence destination required')
out.write_text(json.dumps({'schema': 'r37_straight_reach_geometry/1',
    'scope': 'Distances only; no joint or equipment acceptance',
    'recipe_sha256': hashlib.sha256((H/'recipe_a.json').read_bytes()).hexdigest(),
    'stroke_translation_m': list(translation), 'rows': rows}, indent=2) + '\n')
print('R37_REACH_GEOMETRY', out, flush=True)
