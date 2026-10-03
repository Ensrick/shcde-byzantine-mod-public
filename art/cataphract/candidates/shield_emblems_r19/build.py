"""Reuse existing Hoplite motifs on Cataphract shield, in 3D only."""
import bpy,sys,json,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_emblems_r19'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
SOURCE=R/'art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend'
ICON=Path('C:/Users/danjo/Downloads/Red_Chi_Rho_sign.png')
SVG=R/'art/hoplite/shield_icon_candidate/patterns_round3/tetragrammatic_cross.svg'
assert c.sha(SOURCE)=='6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba'
assert c.sha(ICON)=='63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
board=bpy.data.objects['Cataphract_Shield'];me=board.data;me.calc_loop_triangles();uv=me.uv_layers.active
ids={i for p in me.polygons if p.material_index==0 for i in p.vertices};xs=[me.vertices[i].co.x for i in ids];cx=(min(xs)+max(xs))/2
base=bpy.data.materials['Cataphract_Chevron_Painted_White_R14']
gold=base.copy();gold.name='Cataphract_Hoplite_Cross_Gold_Paint_R19';gold.node_tree.nodes['tint'].inputs[7].default_value=(1.15,.78,.095,1);gold.diffuse_color=(.86,.57,.08,1);gold['team_colour']=False;gold.use_fake_user=True
chi=base.copy();chi.name='Cataphract_Hoplite_Chi_Rho_Paint_R19';chi['team_colour']=False;chi.use_fake_user=True
nt=chi.node_tree;bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');surface=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
# Exact unmodified Hoplite source image; identical green-channel red key.
image=bpy.data.images.load(str(ICON));image.pack();assert c.sha(ICON)==__import__('hashlib').sha256(image.packed_file.data).hexdigest()
tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Original_Hoplite_Chi_Rho';tex.image=image;tex.extension='CLIP'
uvnode=nt.nodes.new('ShaderNodeUVMap');uvnode.uv_map='ArtworkUV';nt.links.new(uvnode.outputs['UV'],tex.inputs['Vector'])
split=nt.nodes.new('ShaderNodeSeparateColor');split.mode='RGB';nt.links.new(tex.outputs['Color'],split.inputs[0])
key=nt.nodes.new('ShaderNodeMapRange');key.clamp=True;key.inputs['From Min'].default_value=.025;key.inputs['From Max'].default_value=.055;nt.links.new(split.outputs['Green'],key.inputs['Value'])
wear=bsdf.inputs['Base Color'].links[0].from_socket
mixcolor=nt.nodes.new('ShaderNodeMixRGB');mixcolor.blend_type='MULTIPLY';mixcolor.inputs[0].default_value=1
nt.links.new(wear,mixcolor.inputs[1]);nt.links.new(tex.outputs['Color'],mixcolor.inputs[2]);nt.links.new(mixcolor.outputs[0],bsdf.inputs['Base Color'])
transparent=nt.nodes.new('ShaderNodeBsdfTransparent');mixshader=nt.nodes.new('ShaderNodeMixShader')
nt.links.new(key.outputs['Result'],mixshader.inputs[0]);nt.links.new(transparent.outputs[0],mixshader.inputs[1]);nt.links.new(bsdf.outputs[0],mixshader.inputs[2]);nt.links.new(mixshader.outputs[0],surface.inputs['Surface'])
def clip(poly,fun):
 result=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:result.append(a)
  if ina!=inb:result.append(a+(b-a)*(fa/(fa-fb)))
 return result
# Reuse all four original glyph outlines without mirroring/stretching. Place
# lower glyphs nearer center to fit the tapered Cataphract board.
glyphs=[]
elements=list(ET.parse(SVG).getroot().iter('{http://www.w3.org/2000/svg}polygon'))
for element in elements[2:]:
 coords=np.array([[float(n) for n in p.split(',')] for p in element.attrib['points'].split()])
 source=np.column_stack((coords[:,0]/1024*1.23-.3075,(.5-coords[:,1]/1024)*1.107))
 center=source.mean(axis=0);sx=1 if center[0]>0 else -1;sz=1 if center[1]>0 else -1
 oldcenter=np.array([sx*.13403507708452603,sz*.2302533347575142])
 newcenter=np.array([cx+sx*(.128 if sz>0 else .080),sz*.235])
 glyphs.append((source-oldcenter)*.90+newcenter)
crosswidth=.050
# Partition the cross into disjoint bars; overlapping coplanar paint at its
# crossing would flicker/produce a dark speckled square in Cycles.
polygons=[np.array([[cx-.50,-crosswidth/2],[cx+.50,-crosswidth/2],[cx+.50,crosswidth/2],[cx-.50,crosswidth/2]]),
 np.array([[cx-crosswidth/2,crosswidth/2],[cx+crosswidth/2,crosswidth/2],[cx+crosswidth/2,.60],[cx-crosswidth/2,.60]]),
 np.array([[cx-crosswidth/2,-.60],[cx+crosswidth/2,-.60],[cx+crosswidth/2,-crosswidth/2],[cx-crosswidth/2,-crosswidth/2]]),*glyphs]
objects={};metrics={}
for pattern,mat in [('chi_rho',chi),('cross_bs',gold)]:
 vs=[];fs=[];uvs=[];arts=[];count=0
 for tri in me.loop_triangles:
  if tri.material_index!=0 or tri.normal.y>-.2:continue
  count+=1
  src=[np.r_[np.array(me.vertices[v].co),np.array(uv.data[l].uv)] for v,l in zip(tri.vertices,tri.loops)]
  candidates=[src] if pattern=='chi_rho' else []
  if pattern=='cross_bs':
   for shape in polygons:
    if max(p[0] for p in src)<shape[:,0].min() or min(p[0] for p in src)>shape[:,0].max() or max(p[2] for p in src)<shape[:,1].min() or min(p[2] for p in src)>shape[:,1].max():continue
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(shape,np.roll(shape,-1,axis=0)));sign=1 if area>0 else -1;patch=src
    for a,b in zip(shape,np.roll(shape,-1,axis=0)):
     patch=clip(patch,lambda p:sign*((b[0]-a[0])*(p[2]-a[1])-(b[1]-a[1])*(p[0]-a[0])))
     if len(patch)<3:break
    if len(patch)>=3:candidates.append(patch)
  for patch in candidates:
   offset=len(vs)
   for p in patch:
    vs.append(list(Vector(p[:3])+Vector(tri.normal)*.0003));uvs.append(p[3:5].tolist());arts.append([.5+(p[0]-cx)/.68,.5+(p[2]-.15)/.68])
   for j in range(1,len(patch)-1):
    if (Vector(vs[offset+j])-Vector(vs[offset])).cross(Vector(vs[offset+j+1])-Vector(vs[offset])).length>1e-10:fs.append((offset,offset+j,offset+j+1))
 assert count==257 and len(fs)>100
 name='Cataphract_Hoplite_'+pattern+'_R19';mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(mat)
 layer=mesh.uv_layers.new(name=uv.name);art=mesh.uv_layers.new(name='ArtworkUV');mesh.uv_layers.active_index=0
 for p in mesh.polygons:
  p.use_smooth=True
  for l in p.loop_indices:
   i=mesh.loops[l].vertex_index;layer.data[l].uv=uvs[i];art.data[l].uv=arts[i]
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=board;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4)
 ob['team_colour']=False;ob['appearance_only']=True;ob['pattern_variant']=pattern;objects[pattern]=ob
 metrics[pattern]={'new_object':name,'mesh_sha256':c.mesh_hash(ob),'source_triangles':count,'paint_triangles':len(fs),'material':mat.name}
old=bpy.data.objects['Cataphract_White_Chevrons_R14'];old.hide_render=True;old.hide_viewport=True
OUT.mkdir(parents=True,exist_ok=True);variants=[];bpy.context.preferences.filepaths.save_version=0
for pattern,ob in objects.items():
 for n,o in objects.items():o.hide_render=n!=pattern;o.hide_viewport=n!=pattern
 dest=OUT/f'_work/cataphract_{pattern}_r19.blend';dest.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 variants.append({'pattern':pattern,'scene':str(dest.relative_to(R)),'scene_sha256':c.sha(dest),'paint_object':ob.name,'material':ob.data.materials[0].name})
 print('## Hoplite emblem saved',pattern,c.sha(dest),flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'protected':protected,'patterns':metrics,'materials':{m.name:c.material_hash(m) for m in [gold,chi]},'variants':variants,'hidden_original':old.name,'center_x':cx,'source_art':{'chi_rho':{'path':str(ICON),'sha256':c.sha(ICON),'canvas_m':.68,'center_z_m':.15,'original_image_packed_exact':True},'cross_bs':{'path':str(SVG.relative_to(R)),'sha256':c.sha(SVG),'original_glyph_uniform_scale':.90,'cross_width_m':crosswidth,'lower_glyphs_moved_inward':True}},'author_review':'pending','installed':False},indent=2))
