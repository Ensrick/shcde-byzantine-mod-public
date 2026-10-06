"""R51b step 1: label every vertex of the faithful capture's 'Rider' collider by its dominant rig bone.

Author decision on the R51 loop failure (2026-10-06): "why can't it just ignore his leg?" -> re-bake with the rider's
legs/boots removed from the cloth collision set. Leg = dominant deform weight on a bone in the thigh_l / thigh_r
subtrees of 'Shared_Humanoid_CC0_Rig' (thigh, calf, foot, toes and their twist helpers), on any rider collider mesh.
Rebuilds the Rider collider in capture.py's exact order (lamellar, liner, greaves/boots, hands) at gallop phase 0 and
asserts it equals capture.npz's collider_Rider[0], so the labels index the existing capture (no re-capture: horse,
saddle and armour inputs stay byte-identical). Writes D:/.../rider_collider_labels.npz and rider_labels.json.
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend <BR reference scene> -Script <this> -Tag claude_mameluke_r51_labels
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import numpy as np
import mameluke_scene as ms

W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
receipt = json.loads((HERE / 'capture_receipt.json').read_text())
cap = np.load(W / 'capture.npz')
m = ms.build(receipt['variant'])
by, rig = m['by_name'], m['rig']
SRC = {o.name: n for n, o in by.items()}


def subtree(name):
    out = []; stack = [rig.data.bones[name]]
    while stack:
        b = stack.pop(); out.append(b.name); stack.extend(b.children)
    return out


thighs = sorted(b.name for b in rig.data.bones if b.name.startswith('thigh_') and b.parent and not b.parent.name.startswith('thigh_'))
assert len(thighs) == 2, thighs
side_of = {}
for t in thighs:
    for b in subtree(t): side_of[b] = 'l' if t.endswith('_l') else 'r'
head_x = {s: float((rig.matrix_world @ rig.data.bones[t].head_local).x) for t, s in zip(thighs, ['l' if t.endswith('_l') else 'r' for t in thighs])}
m['pose'](0., 'riding', upper_t=float(receipt['upper'].split('(s, ')[1].split(')')[0]))
dg = bpy.context.evaluated_depsgraph_get()
pos = []; obj = []; side = []; dominant = []; per_object = {}
for k, name in enumerate(receipt['collider_sources']['Rider']):
    o = bpy.data.objects[name]; e = o.evaluated_get(dg); me = e.to_mesh(preserve_all_data_layers=True, depsgraph=dg)
    gnames = [g.name for g in o.vertex_groups]
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices])
    lab = []
    for v in me.vertices:
        best = max(((gnames[g.group], g.weight) for g in v.groups if g.group < len(gnames) and gnames[g.group] in rig.data.bones), key=lambda x: x[1], default=(None, 0.))
        dominant.append(best[0] or ''); lab.append(side_of.get(best[0], ''))
    e.to_mesh_clear()
    pos.append(q); obj.extend([k] * len(q)); side.extend(lab)
    per_object[name] = {'source': SRC.get(name, name), 'vertices': len(q), 'leg_l': lab.count('l'), 'leg_r': lab.count('r'),
                        'parent': o.parent.name if o.parent else None, 'parent_bone': o.parent_bone}
pos = np.concatenate(pos)
err = float(np.abs(pos - cap['collider_Rider'][0]).max())
assert pos.shape == cap['collider_Rider'][0].shape and err < 1e-5, ('Rider collider order/pose differs from the capture', pos.shape, err)
side = np.array(side); legs = side != ''
np.savez_compressed(W / 'rider_collider_labels.npz', object_index=np.array(obj), side=side, leg=legs, dominant_bone=np.array(dominant))
info = {'thigh_roots': thighs, 'thigh_head_world_x': head_x, 'leg_bones': sorted(side_of), 'per_object': per_object,
        'rider_vertices': int(len(pos)), 'leg_vertices': int(legs.sum()), 'capture_match_max_error_m': err,
        'leg_vertex_bbox_phase0': {s: [pos[side == s].min(0).round(3).tolist(), pos[side == s].max(0).round(3).tolist()] for s in 'lr' if (side == s).any()}}
(HERE / 'rider_labels.json').write_text(json.dumps(info, indent=1))
print('## rider labels', json.dumps({k: info[k] for k in ('thigh_roots', 'thigh_head_world_x', 'leg_vertices', 'capture_match_max_error_m')}),
      json.dumps(per_object), flush=True)
