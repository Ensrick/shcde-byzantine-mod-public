"""Fit the credited mypPi rounded kite and reproject the six Cataphract designs."""
import bpy,sys,json,math,numpy as np,xml.etree.ElementTree as ET
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_almond_r21'
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'))
import common as c
SOURCE=R/'art/cataphract/review/front_split_r15/_work/cataphract_front_split_r15.blend'
KITE=R/'art/vanguard/gear/_source/prepared/kite_shield.blend'
META=R/'art/vanguard/gear/_source/prepared/kite_shield.json'
ICON=Path('C:/Users/danjo/Downloads/Red_Chi_Rho_sign.png')
SVG=R/'art/hoplite/shield_icon_candidate/patterns_round3/tetragrammatic_cross.svg'
assert c.sha(SOURCE)=='6be9c95d907cfb345426e8d5dbcfa906fafb5b927818bbb3b3864b98b08addba'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));bpy.context.preferences.filepaths.save_version=0
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'states':{o.name:c.state(o) for o in bpy.context.scene.objects},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
original=bpy.data.objects['Cataphract_Shield'];oldpaint=bpy.data.objects['Cataphract_White_Chevrons_R14']
with bpy.data.libraries.load(str(KITE),link=False) as (src,dst):
 dst.meshes=['Kite_Shield_Model'];dst.images=[n for n in src.images if n.endswith('_neutral')]
native=dst.meshes[0];me=native.copy();me.name='Cataphract_Almond_Board_R21'
# Keep the armpad's back plane at the original verified socket. Same point-to-top
# height as the existing board; donor +Y face becomes original -Y face.
scale=1.0046/1.17;mount=Vector((.4332,-.0063,.2927))
fit=Matrix.Translation(mount)@Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(scale,4)@Matrix.Translation((0,.010,0))
me.transform(fit);me.update()
board=bpy.data.objects.new('Cataphract_Almond_Shield_R21',me);bpy.context.scene.collection.objects.link(board)
board.parent=original;board.matrix_parent_inverse=Matrix.Identity(4);board.matrix_basis=Matrix.Identity(4);board['team_colour']=1.0
board['asset_source']='mypPi / Kite Shield / CC BY 4.0';board['source_registry']='tools/release/third_party_models.json:kite_shield'
# Keep source leather grain. Use the packed neutral texture with the same
# multiply tint convention as existing Cataphract materials.
for i,srcmat in enumerate(list(me.materials)):
 mat=srcmat.copy();mat.name='Cataphract_Almond_'+srcmat.name+'_R21';me.materials[i]=mat
 if srcmat.get('team_colour'):
  mat['team_colour']=1.0;nt=mat.node_tree;tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
  tex.image=bpy.data.images[srcmat['team_images']['neutral']]
  bsdf=nt.nodes['Principled BSDF'];tint=nt.nodes.new('ShaderNodeMix');tint.name='tint';tint.data_type='RGBA';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1
  tint.inputs[7].default_value=(*tuple(((1-.76)+.76*t)**2.2 for t in (.80,.109,.219)),1)
  nt.links.new(tex.outputs['Color'],tint.inputs[6]);nt.links.new(tint.outputs[2],bsdf.inputs['Base Color'])
 else:mat['team_colour']=False
 mat.use_fake_user=True
white=me.materials[1].copy();white.name='Cataphract_Almond_White_Paint_R21';white['team_colour']=False;white.node_tree.nodes['tint'].inputs[7].default_value=(1.22,1.22,1.15,1);white.use_fake_user=True
gold=white.copy();gold.name='Cataphract_Almond_Gold_Paint_R21';gold.node_tree.nodes['tint'].inputs[7].default_value=(1.15,.78,.095,1);gold.use_fake_user=True
chi=white.copy();chi.name='Cataphract_Almond_Chi_Rho_Paint_R21';chi.use_fake_user=True
nt=chi.node_tree;image=bpy.data.images.load(str(ICON));image.pack()
assert c.sha(ICON)=='63f4ea3c9e1feddef0315feb1872fc732e7ce511e23697b4cd3e25061771ffa1'
tex=nt.nodes.new('ShaderNodeTexImage');tex.name='Original_Hoplite_Chi_Rho';tex.image=image;tex.extension='CLIP'
uvnode=nt.nodes.new('ShaderNodeUVMap');uvnode.uv_map='ArtworkUV';nt.links.new(uvnode.outputs['UV'],tex.inputs['Vector'])
split=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(tex.outputs['Color'],split.inputs[0])
key=nt.nodes.new('ShaderNodeMapRange');key.clamp=True;key.inputs['From Min'].default_value=.025;key.inputs['From Max'].default_value=.055;nt.links.new(split.outputs['Green'],key.inputs['Value'])
bsdf=nt.nodes['Principled BSDF'];wear=bsdf.inputs['Base Color'].links[0].from_socket
col=nt.nodes.new('ShaderNodeMixRGB');col.blend_type='MULTIPLY';col.inputs[0].default_value=1;nt.links.new(wear,col.inputs[1]);nt.links.new(tex.outputs['Color'],col.inputs[2]);nt.links.new(col.outputs[0],bsdf.inputs['Base Color'])
trans=nt.nodes.new('ShaderNodeBsdfTransparent');mix=nt.nodes.new('ShaderNodeMixShader');nt.links.new(key.outputs['Result'],mix.inputs[0]);nt.links.new(trans.outputs[0],mix.inputs[1]);nt.links.new(bsdf.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
me.calc_loop_triangles();uv=me.uv_layers.active
def repair_boss_mark(srcmat):
 # This donor has a brighter baked circle beneath its steel boss. Sample
 # adjoining native leather through its existing UVs only inside that footprint.
 center=fit@Vector((0,0,.04898288756932901))
 front=[t for t in me.loop_triangles if t.material_index==1 and t.normal.y<-.2]
 def surface_uv(x,z):
  for t in front:
   positions=np.array([[me.vertices[i].co.x,me.vertices[i].co.z,1] for i in t.vertices])
   if abs(np.linalg.det(positions))<1e-12:continue
   weights=np.linalg.solve(positions.T,np.array([x,z,1]))
   if min(weights)>=-1e-7:return weights@np.array([uv.data[l].uv[:] for l in t.loops])
  raise ValueError('Repair reference point outside kite face')
 uvshift=surface_uv(center.x+.145,center.z)-surface_uv(center.x,center.z)
 mat=srcmat.copy();mat.name=srcmat.name+'_Clean_Boss_Mark';nt=mat.node_tree
 coords=nt.nodes.new('ShaderNodeTexCoord');coords.name='R21_Board_Local_Coordinates';coords.object=original
 delta=nt.nodes.new('ShaderNodeVectorMath');delta.operation='SUBTRACT';delta.inputs[1].default_value=(center.x,0,center.z);nt.links.new(coords.outputs['Object'],delta.inputs[0])
 plane=nt.nodes.new('ShaderNodeVectorMath');plane.operation='MULTIPLY';plane.inputs[1].default_value=(1,0,1);nt.links.new(delta.outputs['Vector'],plane.inputs[0])
 radius=nt.nodes.new('ShaderNodeVectorMath');radius.operation='LENGTH';nt.links.new(plane.outputs['Vector'],radius.inputs[0])
 masknode=nt.nodes.new('ShaderNodeMapRange');masknode.name='R21_Baked_Boss_Mark_Only';masknode.interpolation_type='SMOOTHERSTEP';masknode.clamp=True
 masknode.inputs['From Min'].default_value=.072;masknode.inputs['From Max'].default_value=.085;masknode.inputs['To Min'].default_value=1;masknode.inputs['To Max'].default_value=0;nt.links.new(radius.outputs['Value'],masknode.inputs['Value'])
 uvnode=nt.nodes.new('ShaderNodeUVMap');uvnode.uv_map=uv.name
 shift=nt.nodes.new('ShaderNodeVectorMath');shift.operation='ADD';shift.inputs[1].default_value=(*uvshift,0);nt.links.new(uvnode.outputs['UV'],shift.inputs[0])
 source=nt.nodes['Image Texture'];destinations=[l.to_socket for l in nt.links if l.from_socket==source.outputs['Color']]
 sample=nt.nodes.new('ShaderNodeTexImage');sample.name='R21_Clear_Adjacent_Leather';sample.image=source.image;sample.extension=source.extension;nt.links.new(shift.outputs['Vector'],sample.inputs['Vector'])
 mixer=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(masknode.outputs['Result'],mixer.inputs[0]);nt.links.new(source.outputs['Color'],mixer.inputs[1]);nt.links.new(sample.outputs['Color'],mixer.inputs[2])
 for socket in destinations:nt.links.new(mixer.outputs['Color'],socket)
 mat.use_fake_user=True
 return mat
face_original=me.materials[1];face_clean=repair_boss_mark(face_original);gold_clean=repair_boss_mark(gold);chi_clean=repair_boss_mark(chi)
faceids={i for t in me.loop_triangles if t.material_index==1 and t.normal.y<-.2 for i in t.vertices}
assert len(faceids)>100
cx=(min(me.vertices[i].co.x for i in faceids)+max(me.vertices[i].co.x for i in faceids))/2
low=min(me.vertices[i].co.z for i in faceids);high=max(me.vertices[i].co.z for i in faceids);mid=(low+high)/2

def clip(poly,fun):
 result=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  fa,fb=fun(a),fun(b);ina,inb=fa>=-1e-10,fb>=-1e-10
  if ina:result.append(a)
  if ina!=inb:result.append(a+(b-a)*(fa/(fa-fb)))
 return result

glyphs=[];elements=list(ET.parse(SVG).getroot().iter('{http://www.w3.org/2000/svg}polygon'))
for element in elements[2:]:
 coords=np.array([[float(n) for n in p.split(',')] for p in element.attrib['points'].split()]);source=np.column_stack((coords[:,0]/1024*1.23-.3075,(.5-coords[:,1]/1024)*1.107))
 center=source.mean(axis=0);sx=1 if center[0]>0 else -1;sz=1 if center[1]>0 else -1
 glyphs.append((source-np.array([sx*.13403507708452603,sz*.2302533347575142]))*.90+np.array([cx+sx*(.128 if sz>0 else .080),mid+sz*.235]))
w=.050
polygons=[np.array([[cx-.50,mid-w/2],[cx+.50,mid-w/2],[cx+.50,mid+w/2],[cx-.50,mid+w/2]]),np.array([[cx-w/2,mid+w/2],[cx+w/2,mid+w/2],[cx+w/2,high+.1],[cx-w/2,high+.1]]),np.array([[cx-w/2,low-.1],[cx+w/2,low-.1],[cx+w/2,mid-w/2],[cx-w/2,mid-w/2]]),*glyphs]
patterns={'chevrons':{'period':.190,'width':.190*(.067/.145),'slope':.92,'phase':.029*(.190/.145)},'diagonal':{'period':.120,'width':.120*(.040/.070),'slope':.55,'phase':.018*(.120/.070)}}
objects={};metrics={}
for pattern in ['chevrons','diagonal','chi_rho','cross_bs']:
 vs=[];fs=[];uvs=[];arts=[];normals=[];count=0
 for tri in me.loop_triangles:
  if tri.material_index!=1 or tri.normal.y>-.2:continue
  count+=1;src=[np.r_[np.array(me.vertices[v].co),np.array(uv.data[l].uv),np.array(me.corner_normals[l].vector)] for v,l in zip(tri.vertices,tri.loops)]
  candidates=[]
  if pattern=='chi_rho':candidates=[src]
  elif pattern in patterns:
   q=patterns[pattern]
   for side in ([-1,1] if pattern=='chevrons' else [1]):
    half=clip(src,lambda p:side*(p[0]-cx)) if pattern=='chevrons' else src
    if len(half)<3:continue
    level=lambda p:p[2]-mid+side*q['slope']*(p[0]-cx)-q['phase']
    lo,hi=min(level(p) for p in half),max(level(p) for p in half)
    for k in range(math.floor(lo/q['period'])-1,math.ceil(hi/q['period'])+1):
     patch=clip(clip(half,lambda p:level(p)-k*q['period']),lambda p:k*q['period']+q['width']-level(p))
     if len(patch)>=3:candidates.append(patch)
  else:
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
    normal=Vector(p[5:8]).normalized();vs.append(list(Vector(p[:3])+normal*.0003));normals.append(list(normal));uvs.append(p[3:5].tolist());arts.append([.5+(p[0]-cx)/.68,.5+(p[2]-(mid+.15))/.68])
   for j in range(1,len(patch)-1):
    if (Vector(vs[offset+j])-Vector(vs[offset])).cross(Vector(vs[offset+j+1])-Vector(vs[offset])).length>1e-10:fs.append((offset,offset+j,offset+j+1))
 assert count>100 and len(fs)>100
 name='Cataphract_Almond_'+pattern+'_Paint_R21';mesh=bpy.data.meshes.new(name+'_Mesh');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(chi if pattern=='chi_rho' else gold if pattern=='cross_bs' else white)
 layer=mesh.uv_layers.new(name=uv.name);art=mesh.uv_layers.new(name='ArtworkUV');mesh.uv_layers.active_index=0
 for p in mesh.polygons:
  p.use_smooth=True
  for l in p.loop_indices:
   i=mesh.loops[l].vertex_index;layer.data[l].uv=uvs[i];art.data[l].uv=arts[i]
 mesh.normals_split_custom_set_from_vertices(normals)
 normalerror=max((mesh.corner_normals[i].vector-Vector(normals[loop.vertex_index])).length for i,loop in enumerate(mesh.loops));assert normalerror<.001,normalerror
 ob=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(ob);ob.parent=board;ob.matrix_parent_inverse=Matrix.Identity(4);ob.matrix_basis=Matrix.Identity(4);ob['team_colour']=False;ob['appearance_only']=True;ob.material_slots[0].link='OBJECT'
 objects[pattern]=ob;metrics[pattern]={'source_face_triangles':count,'paint_triangles':len(fs),'mesh_sha256':c.mesh_hash(ob),'source_corner_normals_interpolated':True,'custom_normal_max_vector_error':normalerror}
# Separate all steel islands. Only the central boss/rivet cluster is masked on
# emblem versions; the donor rim is material 3 and always retained.
nativeco=np.array([v.co[:] for v in native.vertices]);metalids={i for p in native.polygons if p.material_index==0 for i in p.vertices}
keys=[tuple(round(x,6) for x in v.co) for v in native.vertices];edges={k:set() for k in keys}
for e in native.edges:
 a,b=[keys[i] for i in e.vertices];edges[a].add(b);edges[b].add(a)
seen=set();boss=set()
for key in edges:
 if key in seen:continue
 stack=[key];part=set()
 while stack:
  k=stack.pop()
  if k in part:continue
  part.add(k);stack.extend(edges[k]-part)
 seen.update(part);ids={i for i,k in enumerate(keys) if k in part}
 if ids<=metalids and ids:
  co=nativeco[list(ids)]
  if np.linalg.norm(co[:,[0,2]],axis=1).max()<.14 and co[:,1].min()>.005:boss.update(ids)
assert len(boss)==1784,len(boss)
vg=board.vertex_groups.new(name='R21_Central_Boss');vg.add(sorted(boss),1,'REPLACE')
mask=board.modifiers.new('R21_Emblem_Boss_Removal','MASK');mask.vertex_group=vg.name;mask.invert_vertex_group=True
original.hide_render=True;original.hide_viewport=True;oldpaint.hide_render=True;oldpaint.hide_viewport=True
OUT.mkdir(parents=True,exist_ok=True);variants=[]
for pattern,ob in objects.items():
 for color in (['white','gold'] if pattern in patterns else ['gold']):
  for n,o in objects.items():o.hide_render=n!=pattern;o.hide_viewport=n!=pattern
  ob.material_slots[0].material=chi_clean if pattern=='chi_rho' else gold_clean if pattern=='cross_bs' else gold if color=='gold' else white
  me.materials[1]=face_clean if pattern in ['chi_rho','cross_bs'] else face_original
  mask.show_render=mask.show_viewport=pattern in ['chi_rho','cross_bs']
  path=OUT/f'_work/cataphract_almond_{pattern}_{color}_r21.blend';path.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
  variants.append({'pattern':pattern,'color':color,'scene':str(path.relative_to(R)),'scene_sha256':c.sha(path),'board_object':board.name,'paint_object':ob.name,'board_state':c.state(board),'paint_state':c.state(ob),'boss_removed':mask.show_render})
  print('## almond shield saved',pattern,color,flush=True)
(OUT/'manifest.json').write_text(json.dumps({'source':str(SOURCE.relative_to(R)),'source_sha256':c.sha(SOURCE),'donor':str(KITE.relative_to(R)),'donor_sha256':c.sha(KITE),'donor_metadata':json.loads(META.read_text()),'protected':protected,'fit_matrix':c.matrix(fit),'uniform_scale':scale,'original_pad_anchor':list(mount),'point_to_top_height_m':1.0046,'width_m':float(np.ptp(nativeco[:,0]))*scale,'center_x':cx,'center_z':mid,'patterns':metrics,'new_board_mesh_sha256':c.mesh_hash(board),'new_materials':{m.name:c.material_hash(m) for m in [*me.materials,face_original,face_clean,white,gold,chi,gold_clean,chi_clean]},'boss_mask_vertices':len(boss),'boss_albedo_mark_repair':'Emblems only: shader borrows unchanged adjacent leather inside 72-85mm radius, 145mm surface offset; native texture bytes unchanged.','variants':variants,'author_review':'pending','installed':False,'scope':'New rounded-kite shape and same six paint choices; original assembly and hand/rig pose unchanged. No animation or cloth changes.'},indent=2))
