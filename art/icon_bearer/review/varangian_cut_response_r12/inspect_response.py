"""Reopen native inputs and measure anchor-relative free-cloth response."""
import bpy, json, math, hashlib, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame, source_phases
HERE = Path(__file__).resolve().parent
p = Path(bpy.data.filepath)
body = json.loads((p.parent/'body_receipt.json').read_text())
receipt = json.loads((p.parent/'receipt.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest() == receipt['candidate_sha256']
sc = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
standard = bpy.data.objects['IB_Icon_Standard']
clock = body['retiming']
records = []
for rec in receipt['native_cloths']:
    solver = bpy.data.objects[rec.get('solver', rec['object'])]
    cm = next(m for m in solver.modifiers if m.type == 'CLOTH')
    solver.hide_viewport = False; solver.hide_set(False)
    cm.show_viewport = False
    obj = bpy.data.objects[rec['object']]
    obj.hide_viewport = False; obj.hide_set(False)
    if obj != solver:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH': mod.show_viewport = False
    else:
        cm.show_viewport = True
    cage_count = 3 if rec['kind'] == 'IB_Banner' else 1
    count = len(solver.data.vertices) if rec['kind']=='cape' else len(solver.data.vertices) - 8*cage_count
    group = solver.vertex_groups[cm.settings.vertex_group_mass]
    pinned = {v.index for v in solver.data.vertices if any(g.group == group.index and g.weight > .99999 for g in v.groups)}
    ids = [i for i in range(count) if i not in pinned]
    assert ids
    settings = {name:getattr(cm.settings, name) for name in ('mass','quality','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','tension_damping','compression_damping','shear_damping','bending_damping','pin_stiffness','goal_default','goal_spring','goal_friction')}
    records.append({'object':obj,'solver':solver,'cm':cm,'ids':ids,'count':count,'settings':settings,'rows':[]})
for source_frame in source_phases(clock):
    f = map_frame(source_frame, clock)
    sc.frame_set(math.floor(f), subframe=f%1); bpy.context.view_layer.update()
    for r in records:
        o, cm = r['object'], r['cm']
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); mesh = ev.to_mesh()
        anchor = rig.matrix_world @ rig.pose.bones['spine_03'].matrix if 'Cape' in o.name else standard.matrix_world
        inverse = anchor.inverted()
        coords = np.array([tuple(inverse @ ev.matrix_world @ mesh.vertices[i].co) for i in r['ids']]); ev.to_mesh_clear()
        if not r['rows']: r['entry'] = coords.copy()
        displacement = np.linalg.norm(coords-r['entry'], axis=1)
        r['rows'].append({'source_frame':source_frame,'native_frame':f,'anchor_relative_rms_mm':float(np.sqrt(np.mean(displacement**2))*1000),'anchor_relative_max_mm':float(displacement.max()*1000),'actual_air_damping':cm.settings.air_damping,'actual_wind_weight':cm.settings.effector_weights.wind})
out = {'scene_sha256':receipt['candidate_sha256'],'clock':clock,'cloths':[{'object':r['object'].name,'solver':r['solver'].name,'free_vertices':len(r['ids']),'settings':r['settings'],'rows':r['rows'],'peak_anchor_relative_rms_mm':max(x['anchor_relative_rms_mm'] for x in r['rows']),'end_anchor_relative_rms_mm':r['rows'][-1]['anchor_relative_rms_mm']} for r in records], 'limits':'Anchor-relative position diagnostics at 38 source phases isolate rigid anchor travel, but include changing body contacts. Not a natural-motion or visual-acceptance test.'}
dest = HERE / ('baseline_response.json' if 'settle_r11' in p.name else 'candidate_response.json')
dest.write_text(json.dumps(out, indent=2)+'\n')
print('## response summary',[(r['object'],r['peak_anchor_relative_rms_mm'],r['end_anchor_relative_rms_mm'],r['settings']) for r in out['cloths']],flush=True)
