import bpy, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ART=HERE.parents[1]
def state():
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    return {'rig':{'matrix':list(map(list,rig.matrix_world)),'bones':{b.name:list(map(list,b.matrix_local)) for b in rig.data.bones}},
      'objects':{o.name:{'type':o.type,'vertices':len(o.data.vertices) if o.type=='MESH' else 0,'faces':len(o.data.polygons) if o.type=='MESH' else 0,'materials':[s.material.name if s.material else None for s in o.material_slots],'parent':o.parent.name if o.parent else None,'bone':o.parent_bone,'hide':o.hide_render,'matrix':list(map(list,o.matrix_world)),'modifiers':[(m.type,getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers]} for o in bpy.data.objects}}
out={}
for label,path in [('sentinel',ART/'sentinel/Sentinel_Actions.blend'),('hoplite',ART/'hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend')]:
    bpy.ops.wm.open_mainfile(filepath=str(path));out[label]=state()
(HERE/'probe.json').write_text(json.dumps(out,indent=2))
for label,s in out.items():
    print(label,[(n,o['vertices'],o['materials'],o['hide']) for n,o in s['objects'].items() if o['type']=='MESH' and not n.startswith('Sentinel_')],flush=True)
print('bone difference',max(abs(out['sentinel']['rig']['bones'][n][i][j]-M[i][j]) for n,M in out['hoplite']['rig']['bones'].items() for i in range(4) for j in range(4)),flush=True)
