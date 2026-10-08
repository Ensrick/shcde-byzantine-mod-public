"""Read actual solver state and preserve a read-only diagnosis beside the scene."""
import bpy,json,sys,struct
from pathlib import Path
import numpy as np
out=Path(bpy.data.filepath).parent
r=json.loads((out/'receipt.json').read_text())
rows=[]
keys=('mass','quality','use_pressure','uniform_pressure_force','pressure_factor','use_internal_springs','use_sewing_springs',
      'use_dynamic_mesh','vertex_group_mass','vertex_group_structural_stiffness','vertex_group_shrink','shrink_min','shrink_max','time_scale')
for rr in r['native_cloths'][1:]:
    o=bpy.data.objects[rr['object']];m=next(x for x in o.modifiers if x.type=='CLOTH')
    rows.append({'object':o.name,'settings':{k:getattr(m.settings,k,None) for k in keys},
                 'material_properties':{p.identifier:getattr(m.settings,p.identifier) for p in m.settings.bl_rna.properties if ('stiffness' in p.identifier or 'damping' in p.identifier) and p.type in {'FLOAT','INT','BOOLEAN','STRING'}},
                 'rest_key':m.settings.rest_shape_key.name,'modifiers':[(x.name,x.type,x.show_render,x.show_viewport) for x in o.modifiers],
                 'animation_curves':[(f.data_path,f.array_index) for f in o.animation_data.action.fcurves] if o.animation_data and o.animation_data.action else []})
data={'scene_use_gravity':bpy.context.scene.use_gravity,'scene_gravity':list(bpy.context.scene.gravity),
      'rows':rows,'scene_sha256':r['candidate_sha256']}
(out/'solver_inventory.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print('## solver state',json.dumps(data),flush=True)
