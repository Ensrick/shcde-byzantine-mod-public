"""Headless source inventory; avoid shadowing Python's standard inspect module."""
import bpy, json
from pathlib import Path
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
case = json.loads((H/'case.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/case['source']))
s = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
rows = []
for o in s.objects:
    if not any(n.lower() in o.name.lower() for n in ('axe','belt','buckle')): continue
    r = {'name':o.name,'type':o.type,'hidden':o.hide_render,'parent':o.parent.name if o.parent else None,
         'bone':o.parent_bone,'parent_type':o.parent_type,
         'modifiers':[(m.name,m.type,getattr(m,'object',None).name if getattr(m,'object',None) else None) for m in o.modifiers],
         'constraints':[(c.name,c.type) for c in o.constraints],
         'curves':[(f.data_path,f.array_index,len(f.keyframe_points)) for f in o.animation_data.action.fcurves] if o.animation_data and o.animation_data.action else [],
         'samples':[]}
    for f in (1,49,97,161,225,289,353,385):
        s.frame_set(f)
        p = rig.matrix_world@rig.pose.bones['pelvis'].matrix
        r['samples'].append({'frame':f,'world':[list(row) for row in o.matrix_world], 'pelvis_local':[list(row) for row in p.inverted()@o.matrix_world]})
    rows.append(r)
r = {'rig':rig.name,'bones':[b.name for b in rig.pose.bones], 'objects':rows}
(H/'inspection.json').write_text(json.dumps(r,indent=2)+'\n')
print('R81_INVENTORY',json.dumps([{k:v for k,v in row.items() if k!='samples'} for row in rows]),flush=True)
