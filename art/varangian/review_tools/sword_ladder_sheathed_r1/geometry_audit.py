import bpy,json,sys,numpy as np
from pathlib import Path
H=Path(__file__).absolute().parent
exec(compile((H/'inventory.py').read_text(),str(H/'inventory.py'),'exec'))
def mesh(o):
    c=np.array([list(v.co) for v in o.data.vertices]); mat=[]
    for i,m in enumerate(o.data.materials):
        ids=sorted(set(v for p in o.data.polygons if p.material_index==i for v in p.vertices))
        a=c[ids];mat.append(dict(material=m.name,min=a.min(0).tolist(),max=a.max(0).tolist(),count=len(ids)))
    return dict(name=o.name,min=c.min(0).tolist(),max=c.max(0).tolist(),scale=list(o.matrix_world.to_scale()),materials=mat)
r=[mesh(bpy.data.objects[n]) for n in ('Varangian_Core_sword_shield_Weapon','Vanguard_Sword','Vanguard_Belt_Scabbard','Vanguard_r5_Scabbard_Suspension')]
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];r.append(dict(rig_world=[list(x) for x in rig.matrix_world],pelvis=[list(x) for x in rig.pose.bones['pelvis'].matrix],rest_pelvis=[list(x) for x in rig.data.bones['pelvis'].matrix_local]))
(O/'geometry_audit.json').write_text(json.dumps(r,indent=2));print('GEOMETRY',json.dumps(r),flush=True)
