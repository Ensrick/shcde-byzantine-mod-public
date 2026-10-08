"""Read-only audit of actual rejected native cloth, goals and force fields."""
import bpy,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[4]
out=Path(bpy.data.filepath).parent
rep=json.loads((out/'receipt.json').read_text(encoding='utf-8'))
rows=[]
for rr in rep['native_cloths']:
    o=bpy.data.objects[rr.get('solver',rr['object'])]
    m=next(m for m in o.modifiers if m.type=='CLOTH')
    s=m.settings;c=m.collision_settings
    group=o.vertex_groups[s.vertex_group_mass]
    weights={}
    for v in o.data.vertices:
        w=next((g.weight for g in v.groups if g.group==group.index),0)
        weights[str(round(w,5))]=weights.get(str(round(w,5)),0)+1
    keys=('quality','mass','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness',
          'tension_damping','compression_damping','shear_damping','bending_damping','pin_stiffness','vertex_group_mass','vertex_group_intern','use_dynamic_mesh')
    eff=s.effector_weights
    rows.append({'object':o.name,'settings':{k:getattr(s,k,None) for k in keys},'pin_weights':weights,
                 'collision':{k:getattr(c,k,None) for k in ('use_collision','collision_quality','distance_min','use_self_collision','self_distance_min')},
                 'force_weights':{'all':eff.all,'wind':eff.wind,'gravity':eff.gravity,'collection':eff.collection.name if eff.collection else None},
                 'fields':[{'name':f.name,'parent':f.parent.name if f.parent else None,'type':f.field.type,'strength':f.field.strength,'flow':f.field.flow,'noise':f.field.noise,'matrix_world':[list(v) for v in f.matrix_world]} for f in eff.collection.objects if f.field.type!='NONE'] if eff.collection else []})
result={'source_sha256':rep['candidate_sha256'],'native_cloths':rows}
(root/'art/icon_bearer/review/victory_r8/rejected_physics_inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
for r in rows:print('## physics inventory',json.dumps(r),flush=True)
