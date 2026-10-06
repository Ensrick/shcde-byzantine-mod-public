"""Actual rider cloth/components, grip/sole landmarks and contact evidence."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'cosmetics_r12'))
import gear
source,report=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
assert not report.exists()
bpy.ops.wm.open_mainfile(filepath=str(source))
for o in bpy.context.scene.objects:
    o.hide_viewport=False
    o.hide_set(False)
bpy.context.view_layer.update()
scene=bpy.context.scene
bank=json.loads(scene['r12_bank'])


def data(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in m.vertices];f=[tuple(t.vertices) for t in m.loop_triangles]
    e.to_mesh_clear()
    return p,f


body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
p,f=data(body)
components=[]
image=next(n.image for n in body.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image
           and 'cloth UV mask candidate' in n.image.name)
pixels=np.array(image.pixels[:]).reshape(image.size[1],image.size[0],4)
mask_uv=body.data.uv_layers[0]
for ids in gear.components(body.data,weld=True):
    pts=np.array([tuple(p[i]) for i in ids])
    weights={g.name:sum(w.weight for i in ids for w in body.data.vertices[i].groups if w.group==g.index) for g in body.vertex_groups}
    loops=[l for l in body.data.loops if l.vertex_index in ids]
    samples=[float(pixels[min(image.size[1]-1,int((mask_uv.data[l.index].uv.y%1)*image.size[1])),
                           min(image.size[0]-1,int((mask_uv.data[l.index].uv.x%1)*image.size[0])),0]) for l in loops]
    components.append(dict(count=len(ids),ids=ids,bounds=[pts.min(0).tolist(),pts.max(0).tolist()],
                           cloth_mask_mean=float(np.mean(samples)),cloth_mask_min=min(samples),cloth_mask_max=max(samples),
                           weights={n:w for n,w in weights.items() if w>.1}))
regions={}
for role,terms in dict(right_arm=['RightArm','RightForeArm'],left_arm=['LeftArm','LeftForeArm'],
                        legs=['UpLeg','Leg','Foot','Toe'],hands=['Hand']).items():
    group_ids={g.index for g in body.vertex_groups if any(term in g.name for term in terms)}
    ids={v.index for v in body.data.vertices if any(g.group in group_ids and g.weight>.1 for g in v.groups)}
    triangles=[t for t in f if set(t)<=ids]
    regions[role]=dict(vertices=len(ids),triangles=len(triangles),ids=sorted(ids))
contacts={}
for name in (bank['copies']['Hospitaller R11 | shoulder mantle'],bank['copies']['Hospitaller R11 | back cape']):
    garment=BVHTree.FromPolygons(*data(bpy.data.objects[name]),all_triangles=True)
    contacts[name]={role:len(garment.overlap(BVHTree.FromPolygons(p,[t for t in f if set(t)<=set(r['ids'])],all_triangles=True)))
                    for role,r in regions.items()}
shield=bpy.data.objects[bank['shields']['heater']]
q,g=data(shield)
parts=[]
for ids in gear.components(shield.data):
    pts=np.array([tuple(q[i]) for i in ids]);raw=np.array([tuple(shield.data.vertices[i].co) for i in ids])
    parts.append(dict(ids=ids,count=len(ids),world_bounds=[pts.min(0).tolist(),pts.max(0).tolist()],
                      local_bounds=[raw.min(0).tolist(),raw.max(0).tolist()]))
rig=bpy.data.objects['Templar']
bones={n:dict(world=[list(r) for r in rig.matrix_world@rig.pose.bones[n].matrix]) for n in
       ('mixamorig:RightHand','mixamorig:LeftHand','mixamorig:LeftForeArm','mixamorig:RightFoot','mixamorig:LeftFoot')}
result=dict(body_components=components,body_regions=regions,contacts=contacts,shield_parts=parts,
            shield_matrix=[list(r) for r in shield.matrix_world],bones=bones)
report.write_text(json.dumps(result,indent=2))
print(json.dumps(dict(components=[{k:v for k,v in c.items() if k!='ids'} for c in components],
                      contacts=contacts,shield_parts=parts,bones=bones,shield_matrix=result['shield_matrix'])),flush=True)
