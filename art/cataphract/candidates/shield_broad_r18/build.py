"""Broader white/gold shield paint clipped to the unchanged curved board."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_broad_r18'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
SOURCE=R/'art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend'
assert c.sha(SOURCE)=='6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
board=bpy.data.objects['Cataphract_Shield'];me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
ids={i for p in me.polygons if p.material_index==0 for i in p.vertices};xs=[me.vertices[i].co.x for i in ids];cx=(min(xs)+max(xs))/2
white=bpy.data.materials['Cataphract_Chevron_Painted_White_R14'].copy();white.name='Cataphract_Broad_Painted_White_R18';white['team_colour']=False
gold=white.copy();gold.name='Cataphract_Broad_Painted_Golden_Yellow_R18';gold.node_tree.nodes['tint'].inputs[7].default_value=(1.15,.78,.095,1);gold.diffuse_color=(.86,.57,.08,1);gold['team_colour']=False
white['pattern']='Broad white bands, original painted wear/normal map preserved'
gold['pattern']='Broad golden-yellow bands, original painted wear/normal map preserved'
white.use_fake_user=True;gold.use_fake_user=True
PATTERNS={
 'chevrons':{'old_period':.145,'period':.190,'width':.190*(.067/.145),'slope':.92,'phase':.029*(.190/.145)},
 'diagonal':{'old_period':.070,'period':.120,'width':.120*(.040/.070),'slope':.55,'phase':.018*(.120/.070)}}
def clip(poly,fun):
 result=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:result.append(a)
  if ina!=inb:result.append(a+(b-a)*(fa/(fa-fb)))
 return result
objects={};patterns={}
for pattern,q in PATTERNS.items():
 vs=[];fs=[];uvs=[];source_tris=0;bands=set()
 for tri in me.loop_triangles:
  if tri.material_index!=0 or tri.normal.y>-.2:continue
  source_tris+=1
  poly=[np.r_[np.array(me.vertices[v].co),np.array(uv.data[l].uv)] for v,l in zip(tri.vertices,tri.loops)]
  for side in ([-1,1] if pattern=='chevrons' else [1]):
   half=clip(poly,lambda p:side*(p[0]-cx)) if pattern=='chevrons' else poly
   if len(half)<3:continue
   level=lambda p:p[2]+side*q['slope']*(p[0]-cx)-q['phase']
   lo,hi=min(level(p) for p in half),max(level(p) for p in half)
   for k in range(math.floor(lo/q['period'])-1,math.ceil(hi/q['period'])+1):
    patch=clip(clip(half,lambda p:level(p)-k*q['period']),lambda p:k*q['period']+q['width']-level(p))
    if len(patch)<3:continue
    offset=len(vs)
    for p in patch:vs.append(list(Vector(p[:3])+Vector(tri.normal)*.0003));uvs.append(p[3:5].tolist())
    for j in range(1,len(patch)-1):
     if (Vector(vs[offset+j])-Vector(vs[offset])).cross(Vector(vs[offset+j+1])-Vector(vs[offset])).length>1e-10:
      fs.append((offset,offset+j,offset+j+1));bands.add(k)
 assert source_tris==257 and len(fs)>100
 name='Cataphract_Broad_'+pattern.title()+'_R18'
 mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(white)
 layer=mesh.uv_layers.new(name=uv.name)
 for p in mesh.polygons:
  p.use_smooth=True
  for l in p.loop_indices:layer.data[l].uv=uvs[mesh.loops[l].vertex_index]
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=board;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
 ob['team_colour']=False;ob['appearance_only']=True;ob['pattern_variant']=pattern
 ob.material_slots[0].link='OBJECT'
 objects[pattern]=ob
 patterns[pattern]={**q,'source_triangles':source_tris,'paint_triangles':len(fs),'nonempty_band_indices':sorted(bands),'fixed_color_and_team_band_width_increase_percent':100*(q['period']/q['old_period']-1),'repeat_density_reduction_percent':100*(1-q['old_period']/q['period']),'new_object':name,'mesh_sha256':c.mesh_hash(ob)}
old=bpy.data.objects['Cataphract_White_Chevrons_R14'];old.hide_render=True;old.hide_viewport=True
variants=[];OUT.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0
for pattern,ob in objects.items():
 for color,mat in [('white',white),('gold',gold)]:
  for n,o in objects.items():o.hide_render=n!=pattern;o.hide_viewport=n!=pattern
  ob.material_slots[0].material=mat
  dest=OUT/f'_work/cataphract_broad_{pattern}_{color}_r18.blend';dest.parent.mkdir(parents=True,exist_ok=True)
  bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
  variants.append({'pattern':pattern,'color':color,'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'paint_object':ob.name,'material':mat.name})
  print('## broad bands saved',pattern,color,c.sha(dest),flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'protected':protected,'patterns':patterns,'materials':{m.name:c.material_hash(m) for m in [white,gold]},'variants':variants,'hidden_original':old.name,'center_x':cx,'paint_offset_local_m':.0003,'author_review':'pending','installed':False},indent=2))
