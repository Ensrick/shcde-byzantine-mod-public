"""Read-only native source audit before any fitting or full export."""
from pathlib import Path
import bpy, hashlib, json, sys

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work'
W.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(R / 'art/cataphract/review/relaxed_idle_r109'))
import native as n
read = lambda p: json.loads(p.read_text(encoding='utf8'))
inputs = read(H / 'inputs.json')
out = H / 'native_source_audit.json'
assert not out.exists()
results = []
for item in inputs['actions']:
    source = R / item['scene']
    assert n.sha(source) == item['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source))
    s = bpy.context.scene
    s.frame_set(s.frame_start); bpy.context.view_layer.update()
    visible = [o for o in s.objects if o.type == 'MESH' and not o.hide_render and not o.hide_get() and o.name != 'Ground']
    rigs = [o for o in s.objects if o.type == 'ARMATURE']
    row = {'action': item['action'], 'scene_sha256': item['sha256'],
           'scene_frame_range': [s.frame_start, s.frame_end], 'fps': s.render.fps / s.render.fps_base,
           'visible_meshes': len(visible), 'visible': [o.name for o in visible],
           'active_actions': {o.name: o.animation_data.action.name for o in s.objects if o.animation_data and o.animation_data.action},
           'rigs': {o.name: {'rest_sha256': n.c.digest({b.name: n.c.matrix(b.matrix_local) for b in o.data.bones}),
                             'bones': len(o.data.bones)} for o in rigs},
           'armor': [], 'hand': None, 'source_unchanged': n.sha(source) == item['sha256']}
    for suffix in ['Full_Original_Torso', 'Full_Original_boots']:
        obs = [o for o in s.objects if suffix in o.name]
        assert len(obs) == 1, (item['action'], suffix, [o.name for o in obs])
        o = obs[0]
        row['armor'].append({'name': o.name, 'vertices': len(o.data.vertices), 'polygons': len(o.data.polygons),
                              'mesh_sha256': n.c.mesh_hash(o), 'groups': [g.name for g in o.vertex_groups]})
    hand = bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
    row['hand'] = {'mesh_sha256': n.c.mesh_hash(hand), 'vertices': len(hand.data.vertices),
                   'raw_coordinates_sha256': n.c.digest([list(v.co) for v in hand.data.vertices]),
                   'modifiers': [{'name': m.name, 'type': m.type} for m in hand.modifiers]}
    assert len(visible) > 20 and len(rigs) >= 2 and row['source_unchanged']
    results.append(row)
    (W / 'source_audit_progress.json').write_text(json.dumps({'complete': [x['action'] for x in results], 'total': len(inputs['actions'])}, indent=2) + '\n', encoding='utf8')
    print('## R115 audited', item['action'], len(visible), 'visible surfaces', flush=True)
out.write_text(json.dumps({'status': 'READ-ONLY native inventory; not motion/contact or game certification',
                           'inputs_sha256': n.sha(H / 'inputs.json'), 'actions': results,
                           'all_source_files_unchanged': True}, indent=2) + '\n', encoding='utf8')
print('## R115 native source audit complete', len(results), flush=True)
