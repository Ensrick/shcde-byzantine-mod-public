"""Alternative painted face: uninterrupted diagonal stripes, not chevrons."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_stripes_r16'
sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c
SOURCE=R/'art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend'
REF=Path('C:/Users/danjo/Downloads/Screenshot 2026-10-03 154252.png')
assert c.sha(SOURCE)=='6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba'
assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
board=bpy.data.objects['Cataphract_Shield'];me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
ids={v for p in me.polygons if p.material_index==0 for v in p.vertices};xs=[me.vertices[i].co.x for i in ids];cx=(min(xs)+max(xs))/2
# Straight bands descend toward the viewer's right. A single affine function
# spans the face; there is deliberately no abs(x), center split or mirrored half.
PERIOD=.070;WIDTH=.040;SLOPE=.55;PHASE=.018;LIFT=.0003
def clip(poly,fun):
 result=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:result.append(a)
  if ina!=inb:result.append(a+(b-a)*(fa/(fa-fb)))
 return result
vs=[];fs=[];uvs=[];source_tris=0
level=lambda p:p[2]+SLOPE*(p[0]-cx)-PHASE
for t in me.loop_triangles:
 if t.material_index!=0 or t.normal.y>-.2:continue
 source_tris+=1
 poly=[np.r_[np.array(me.vertices[v].co),np.array(uv.data[l].uv)] for v,l in zip(t.vertices,t.loops)]
 lo,hi=min(level(p) for p in poly),max(level(p) for p in poly)
 for k in range(math.floor(lo/PERIOD)-1,math.ceil(hi/PERIOD)+1):
  patch=clip(clip(poly,lambda p:level(p)-k*PERIOD),lambda p:k*PERIOD+WIDTH-level(p))
  if len(patch)<3:continue
  offset=len(vs)
  for p in patch:vs.append(list(Vector(p[:3])+Vector(t.normal)*LIFT));uvs.append(p[3:5].tolist())
  for j in range(1,len(patch)-1):
   if (Vector(vs[offset+j])-Vector(vs[offset])).cross(Vector(vs[offset+j+1])-Vector(vs[offset])).length>1e-10:fs.append((offset,offset+j,offset+j+1))
assert source_tris>100 and len(fs)>100
white=bpy.data.materials['Cataphract_Chevron_Painted_White_R14'].copy();white.name='Cataphract_Stripe_Painted_White_R16';white['team_colour']=False
white['pattern']='Uninterrupted diagonal white stripes; source AO/normal texture preserved'
mesh=bpy.data.meshes.new('Cataphract_White_Diagonal_Stripes_R16_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(white)
layer=mesh.uv_layers.new(name=uv.name)
for p in mesh.polygons:
 p.use_smooth=True
 for l in p.loop_indices:layer.data[l].uv=uvs[mesh.loops[l].vertex_index]
ob=bpy.data.objects.new('Cataphract_White_Diagonal_Stripes_R16',mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=board;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
ob['team_colour']=False;ob['source_reference']=str(REF);ob['appearance_only']=True;ob['pattern_variant']='diagonal_stripes'
old=bpy.data.objects['Cataphract_White_Chevrons_R14'];old.hide_render=True;old.hide_viewport=True
file=OUT/'_work/cataphract_shield_stripes_r16.blend';file.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
rec={'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'scene':str(file.relative_to(R)),'sha256':c.sha(file),'protected':protected,'new_object':ob.name,'hidden_alternative':old.name,'reference':str(REF),'reference_sha256':c.sha(REF),'pattern':{'period_m':PERIOD,'white_width_m':WIDTH,'slope':SLOPE,'phase_m':PHASE,'paint_offset_local_m':LIFT,'center_x':cx,'source_triangles':source_tris,'paint_triangles':len(fs),'center_mirroring':False},'author_review':'pending','motion':'Rigid child attachment only; complete actions and runtime variants not integrated','installed':False}
(OUT/'manifest.json').write_text(json.dumps(rec,indent=2));print('## straight stripe variant',rec['sha256'],source_tris,len(fs),flush=True)
