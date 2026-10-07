"""Inventory the actual cached rear edge and saddle, with selection proof."""
import bpy,numpy as np,json
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r56')
z=np.load(O/'original_assembly.npz');meta=json.loads((O/'assembly.json').read_text());scene=bpy.context.scene
raw=bpy.data.objects[meta['rear_template']];p=z['rear_inner'][0]
counts={};owner={}
for pl in raw.data.polygons:
    for a,b in pl.edge_keys:
        k=tuple(sorted((a,b)));counts[k]=counts.get(k,0)+1;owner[k]=pl.index
chosen=[k for k,n in counts.items() if n==1 and p[list(k),1].mean()<.25 and p[list(k),2].mean()>1.22]
rows={}
for n,v in meta.items():
    if isinstance(v,dict) and any(s in n for s in ('Saddle','Cantle','Pommel','Hind_Quarter')):
        q=z[n][0];rows[n]={'bbox':[q.min(0).tolist(),q.max(0).tolist()],'vertices':len(q),'materials':v['materials']}
rows['selection']={'edge_count':len(chosen),'edges':[list(e) for e in chosen],'owners':[owner[e] for e in chosen]}
assert len(chosen)>0
(H/'inspection.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('## R56 saddle / leading-edge inventory',json.dumps(rows),flush=True)
# Diagnostic only: colored edge wires do not change the baseline mesh.
cu=bpy.data.curves.new('Rear_saddle_boundary_DIAGNOSTIC','CURVE');cu.dimensions='3D';cu.bevel_depth=.004;cu.bevel_resolution=2
for a,b in chosen:
    sp=cu.splines.new('POLY');sp.points.add(1)
    for v,i in zip(sp.points,(a,b)):v.co=(*p[i],1.)
ma=bpy.data.materials.new('Selection_magenta_DIAGNOSTIC');ma.diffuse_color=(1,0,.5,1);ma.use_nodes=True
bs=ma.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(1,0,.5,1);bs.inputs['Emission Color'].default_value=(1,0,.5,1);bs.inputs['Emission Strength'].default_value=.5
cu.materials.append(ma);ob=bpy.data.objects.new('Selected_rear_saddle_edge',cu);scene.collection.objects.link(ob)
cam=scene.camera or bpy.data.objects['Mameluke_R51_Barding']
def shot(label,target,d,scale):
    cam.location=Vector(target)-Vector(d).normalized()*8;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
    scene.camera=cam;scene.render.resolution_x=scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.render.filepath=str(O/'inspection'/f'{label}.png');bpy.ops.render.render(write_still=True)
shot('selected_left',(.12,.04,1.36),(-1,.25,-.4),.95)
shot('selected_top',(0,.02,1.36),(-.4,.1,-1),1.05)
