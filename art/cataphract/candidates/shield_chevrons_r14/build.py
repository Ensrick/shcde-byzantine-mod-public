"""Clip white painted chevrons to the actual curved shield face in 3D."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_chevrons_r14'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import common as c,gear_kit as gk
SOURCE=R/'art/cataphract/review/tail_closure_r13/_work/cataphract_tail_closure_r13.blend'
assert c.sha(SOURCE)=='c2d1a91f4434cab17a59dfa7b37c84bfe45c278dd876e59842d86ca85d66cdf8'
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
board=bpy.data.objects['Cataphract_Shield'];me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
ids={v for p in me.polygons if p.material_index==0 for v in p.vertices};xs=[me.vertices[i].co.x for i in ids];cx=(min(xs)+max(xs))/2
# Reference shows repeated upward points; z + slope*abs(x-center) is constant
# along each inverted-V edge. Clip source triangles, keeping their original UVs.
PERIOD=.145;WIDTH=.067;SLOPE=.92;PHASE=.029;LIFT=.0003
def clip(poly,fun):
 result=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:result.append(a)
  if ina!=inb:result.append(a+(b-a)*(fa/(fa-fb)))
 return result
vs=[];fs=[];uvs=[];source_tris=0
for t in me.loop_triangles:
 if t.material_index!=0:continue
 # Only the outward paint surface, never rear leather/straps or metal rim.
 if t.normal.y>-.2:continue
 source_tris+=1
 poly=[np.r_[np.array(me.vertices[v].co),np.array(uv.data[l].uv)] for v,l in zip(t.vertices,t.loops)]
 for side in [-1,1]:
  half=clip(poly,lambda p:side*(p[0]-cx))
  if len(half)<3:continue
  level=lambda p:p[2]+side*SLOPE*(p[0]-cx)-PHASE
  lo,hi=min(level(p) for p in half),max(level(p) for p in half)
  for k in range(math.floor(lo/PERIOD)-1,math.ceil(hi/PERIOD)+1):
   patch=clip(clip(half,lambda p:level(p)-k*PERIOD),lambda p:k*PERIOD+WIDTH-level(p))
   if len(patch)<3:continue
   normal=Vector(t.normal);offset=len(vs)
   for p in patch:vs.append(list(Vector(p[:3])+normal*LIFT));uvs.append(p[3:5].tolist())
   for j in range(1,len(patch)-1):
    if (Vector(vs[offset+j])-Vector(vs[offset])).cross(Vector(vs[offset+j+1])-Vector(vs[offset])).length>1e-10:fs.append((offset,offset+j,offset+j+1))
assert source_tris>100 and len(fs)>100
white=bpy.data.materials['Cataphract_Shield_Team'].copy();white.name='Cataphract_Chevron_Painted_White_R14';white['team_colour']=False
white.node_tree.nodes['tint'].inputs[7].default_value=(1.22,1.22,1.15,1)
white['pattern']='White upward chevrons; normal texture and source UV/AO retained'
white.diffuse_color=(.72,.72,.67,1)
mesh=bpy.data.meshes.new('Cataphract_White_Chevrons_R14_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(white)
layer=mesh.uv_layers.new(name=uv.name)
for p in mesh.polygons:
 p.use_smooth=True
 for l in p.loop_indices:layer.data[l].uv=uvs[mesh.loops[l].vertex_index]
ob=bpy.data.objects.new('Cataphract_White_Chevrons_R14',mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=board;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
ob['team_colour']=False;ob['source_reference']='C:/Users/danjo/Downloads/arrow stripes.png';ob['appearance_only']=True
file=OUT/'_work/cataphract_shield_chevrons_r14.blend';file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
rec={'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'scene':str(file.relative_to(R)),'sha256':c.sha(file),'protected':protected,'new_object':ob.name,'reference':ob['source_reference'],'reference_sha256':c.sha(Path(ob['source_reference'])),'pattern':{'period_m':PERIOD,'white_width_m':WIDTH,'slope':SLOPE,'phase_m':PHASE,'paint_offset_local_m':LIFT,'center_x':cx,'source_triangles':source_tris,'paint_triangles':len(fs)},'author_review':'pending','motion':'Rigid board-child attachment only; full actions not tested','installed':False}
(OUT/'manifest.json').write_text(json.dumps(rec,indent=2));print('## shield saved',rec['sha256'],source_tris,len(fs),flush=True)
