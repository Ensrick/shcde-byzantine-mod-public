"""Identify all front nasal surfaces, including the rim omitted by R12."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
m=json.loads((H.parent/'design_r12/manifest.json').read_text());p=Path(m['candidate']);assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
F=Matrix(json.loads((H.parent/'design_r12/probe.json').read_text())['head_frame']);iv=np.array(F.inverted());o=bpy.data.objects[m['active_helmet']]
co=np.array([o.matrix_world@v.co for v in o.data.vertices]);q=co@iv[:3,:3].T+iv[:3,3]
mask=(abs(q[:,0])<.036)&(q[:,1]<-.075)&(q[:,2]>.013)&(q[:,2]<.155)
parent=list(range(len(co)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for e in o.data.edges:
 a,b=(find(i) for i in e.vertices)
 if a!=b:parent[b]=a
groups={}
for i in range(len(co)):groups.setdefault(find(i),[]).append(i)
rows=[];selected=list(m['nasal_selected_vertices']);base=set(selected)
for inds in groups.values():
 hits=[i for i in inds if mask[i]]
 if not hits:continue
 c=q[inds];lo=c.min(0);hi=c.max(0)
 rows.append({'id':min(inds),'vertices':len(inds),'nose_band_vertices':len(hits),'lo':lo.tolist(),'hi':hi.tolist()})
 # Nasal rims are independent long thin components entirely at the front.
 # Include the complete component only if narrow and forward below the brow.
 if hi[0]-lo[0]<.075 and hi[1]<-.07 and len(inds)<3000:selected+=inds
 # The lower fork/rim is continuous with the 6,177-vertex crown shell.
 # Its central lower-front region must move too; do not include the whole crown.
 if min(inds)==0 and len(inds)==6177:selected+=hits
selected=sorted(set(selected));assert len(selected)>len(base)
out={'source_sha256':m['candidate_sha256'],'helmet':o.name,'head_frame':list(map(list,F)),'nose_band_components':rows,'selected_vertices':selected,'selected_count':len(selected),'extra_vertices_not_in_r12':len(set(selected)-base)}
(H/'probe.json').write_text(json.dumps(out,indent=2));print('## full nasal region',json.dumps({k:v for k,v in out.items() if k!='selected_vertices'}),flush=True)
o.data=o.data.copy();mat=bpy.data.materials.new('R13 complete nasal proof only');mat.use_nodes=True;mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.8,.02,.005,1);o.data.materials.append(mat);chosen=set(selected)
for poly in o.data.polygons:
 if set(poly.vertices)<=chosen:poly.material_index=len(o.data.materials)-1
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,'hoplite-b');cam=gk.ensure_camera('R13_Nasal_Region')
for view,d in [('front',(0,1,-.06)),('side',(1,0,-.06))]:
 gk.aim_camera(cam,Vector((.01,-.33,2.25)),Vector(d).normalized(),.69);gk.render_png(cam,H/'review'/f'selection_{view}.png',(650,700));print('## region proof',view,flush=True)
