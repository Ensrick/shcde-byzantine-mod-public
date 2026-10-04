import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path.insert(0,str(R/'art/tools'))
import gear_kit as gk
m=json.loads((H.parent/'design_r11/manifest.json').read_text());p=Path(m['candidate']);assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
F=Matrix(json.loads((H.parent/'design_r6/measurements.json').read_text())['anatomical_head_frame']);inv=np.array(F.inverted())
helm=bpy.data.objects['Mameluke_Centered_Uniform_Helmet_R8']
co=np.array([helm.matrix_world@v.co for v in helm.data.vertices]);local=co@inv[:3,:3].T+inv[:3,3]
parent=list(range(len(co)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in helm.data.edges:
 a,b=e.vertices;a=find(a);b=find(b)
 if a!=b:parent[b]=a
groups={}
for i in range(len(co)):groups.setdefault(find(i),[]).append(i)
rows=[]
for indices in groups.values():
 c=local[indices];lo=c.min(0);hi=c.max(0)
 if hi[1]<-.065 and lo[2]<.12 and hi[2]>.02:
  rows.append({'id':min(indices),'vertices':len(indices),'lo':lo.tolist(),'hi':hi.tolist(),'center':c.mean(0).tolist()})
head,_=gk.world_mesh(bpy.data.objects['CC0_Head_Only']);hc=head@inv[:3,:3].T+inv[:3,3]
nose=hc[(abs(hc[:,0])<.026)&(hc[:,2]>.015)&(hc[:,2]<.14)&(hc[:,1]<-.065)]
out={'helmet':helm.name,'vertices':len(co),'components_total':len(groups),'front_components':sorted(rows,key=lambda x:-x['vertices']),'nose_surface':{'count':len(nose),'lo':nose.min(0).tolist(),'hi':nose.max(0).tolist()},'head_frame':list(map(list,F))}
selected=[]
for row in rows:
 assert row['vertices'] in (474,138), 'Unexpected nasal region'
 selected+=next(g for g in groups.values() if min(g)==row['id'])
assert len(selected)==612
out['selected_nasal_vertices']=sorted(selected)
(H/'probe.json').write_text(json.dumps(out,indent=2));print('## nasal probe',json.dumps({k:v for k,v in out.items() if k!='selected_nasal_vertices'}),flush=True)
# Identification proof only. No saved scene or source material is changed.
sys.path.insert(0,str(R/'art/hoplite/sprites'));import render_sprites as rs
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b')
helm.data=helm.data.copy();proof=bpy.data.materials.new('R12 nasal identification only');proof.use_nodes=True
shader=proof.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=(.8,.02,.005,1);shader.inputs['Roughness'].default_value=.5
helm.data.materials.append(proof);chosen=set(selected)
for polygon in helm.data.polygons:
 if set(polygon.vertices)<=chosen:polygon.material_index=len(helm.data.materials)-1
cam=gk.ensure_camera('R12_Region_Proof')
for view,d in [('front',(0,1,-.06)),('side',(1,0,-.06))]:
 gk.aim_camera(cam,Vector((.01,-.33,2.25)),Vector(d).normalized(),.65)
 gk.render_png(cam,H/'review'/f'selection_{view}.png',(650,700));print('## selected proof',view,flush=True)
