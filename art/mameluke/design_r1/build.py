"""Independent static Mameluke design: donor body retained; no animation edits."""
import bpy,json,sys,math,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;R=HERE.parents[2]
receipt=json.loads((HERE/'source_receipt.json').read_text())
for item in receipt['helmet_files']:
 assert hashlib.sha256((HERE/'_source'/item['path']).read_bytes()).hexdigest()==item['sha256'],item['path']
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=HERE/'_source/cataphract_frozen.blend';source_sha=sha(source)
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pose={b.name:list(map(list,b.matrix_basis)) for b in rig.pose.bones}
protected={o.name:hashlib.sha256(np.array([v.co[:] for v in o.data.vertices],dtype=np.float64).tobytes()).hexdigest() for o in bpy.context.scene.objects if o.type=='MESH'}
donor=bpy.data.objects['Cataphract_Varangian_Torso_R1'];armor=donor.copy();armor.data=donor.data.copy();bpy.context.scene.collection.objects.link(armor);armor.name='Mameluke_Scale_Armor_Backing';donor.hide_render=True;donor.hide_set(True)
regions=json.loads((HERE/'_work/regions.json').read_text());me=armor.data;uv=me.uv_layers.active
mat=me.materials[0].copy();mat.name='Mameluke_Original_Leather_Dark_Plate_Backing';me.materials[0]=mat
nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');metal=next(n.image for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'metallic' in n.image.name)
pixels=np.array(metal.pixels[:]).reshape(metal.size[1],metal.size[0],4);imw,imh=metal.size[:]
# Preserve leather and fixed gold on copied donor; conceal old rectangular steel
# with neutral backing only underneath the separately modeled overlapping scales.
oldcolor=bs.inputs['Base Color'].links[0].from_socket;metalnode=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image==metal)
mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[2].default_value=(.045,.055,.065,1);nt.links.new(metalnode.outputs['Color'],mix.inputs[0]);nt.links.new(oldcolor,mix.inputs[1]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
# A neutral backing must not retain relief from the old rectangular plates.
for link in list(bs.inputs['Normal'].links):nt.links.remove(link)
steel=bpy.data.materials.new('Mameluke_Overlapping_Steel_Scales');steel.use_nodes=True;b=steel.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.16,.18,.20,1);b.inputs['Metallic'].default_value=.8;b.inputs['Roughness'].default_value=.43
noise=steel.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=160;noise.inputs['Detail'].default_value=2
bump=steel.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.0003;steel.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);steel.node_tree.links.new(bump.outputs['Normal'],b.inputs['Normal'])
vertices=[];faces=[];weights=[];scale_counts={}
def metal_at(p):
 # Bridge the original lace holes and seams within the plate field only.
 x=int(np.clip(p.x,0,.999)*imw);y=int(np.clip(p.y,0,.999)*imh)
 return float(pixels[max(0,y-6):min(imh,y+7),max(0,x-6):min(imw,x+7),0].max())
me.calc_loop_triangles()
for part_id in [0,1,3,4]:
 part=regions[part_id];ids=set(part['vertices']);tri=[]
 for t in me.loop_triangles:
  if t.vertices[0] not in ids:continue
  uvv=[Vector(uv.data[l].uv) for l in t.loops];a,bv,c=uvv
  A=np.array([[bv.x-a.x,c.x-a.x],[bv.y-a.y,c.y-a.y]])
  if abs(np.linalg.det(A))<1e-12:continue
  tri.append((t,uvv,np.linalg.inv(A)))
 def surface(p):
  for t,uvv,inv in tri:
   q=inv@np.array(p-uvv[0]);w=(1-float(q.sum()),float(q[0]),float(q[1]))
   if min(w)<-1e-5:continue
   vs=[me.vertices[i] for i in t.vertices];co=sum((v.co*wi for v,wi in zip(vs,w)),Vector());normal=sum((v.normal*wi for v,wi in zip(vs,w)),Vector()).normalized();ww={}
   for v,wi in zip(vs,w):
    for g in v.groups:ww[g.group]=ww.get(g.group,0)+g.weight*wi
   return co,normal,ww
  return None
 # UV spacing follows the donor's actual chest/shoulder islands. Stagger rows.
 du,dv=(.018,.021) if part_id in (0,1) else (.021,.024)
 lo,hi=part['uv_bounds'];count=0
 for row,y in enumerate(np.arange(lo[1]+dv*.6,hi[1]-dv*.3,dv)):
  for x in np.arange(lo[0]+du*.55+(row%2)*du*.5,hi[0]-du*.2,du):
   center=Vector((float(x),float(y)));hit=surface(center)
   if hit is None or metal_at(center)<.7:continue
   co,n,ww=hit;hu=surface(center+Vector((du*.25,0)));hv=surface(center+Vector((0,dv*.25)))
   if hu is None or hv is None:continue
   tx=(hu[0]-co).normalized();ty=(hv[0]-co).normalized()
   width=min((hu[0]-co).length*4*1.05,.045);height=min((hv[0]-co).length*4*1.62,.065)
   # Rectangular upper edge, rounded hanging edge. Small crown bends the plate.
   profile=[(-.5,.5),(.5,.5),(.5,-.12),(.43,-.35),(.25,-.52),(0,-.58),(-.25,-.52),(-.43,-.35),(-.5,-.12)]
   start=len(vertices)
   for u,v in profile:
    vertices.append(tuple(co+tx*(u*width)+ty*(v*height)+n*(.004+.0008*(1-4*u*u))));weights.append(ww)
   vertices.append(tuple(co+n*.0052));weights.append(ww)
   for i in range(len(profile)):faces.append((start+i,start+(i+1)%len(profile),start+len(profile)))
   count+=1
 scale_counts[str(part_id)]=count
assert sum(scale_counts.values())>100,scale_counts
mesh=bpy.data.meshes.new('Mameluke_Scale_Plates_Mesh');mesh.from_pydata(vertices,[],faces);mesh.update();plates=bpy.data.objects.new('Mameluke_Overlapping_Scale_Plates',mesh);bpy.context.scene.collection.objects.link(plates);plates.data.materials.append(steel);plates.parent=rig;plates.matrix_world=armor.matrix_world.copy()
for p in mesh.polygons:p.use_smooth=True
for g in armor.vertex_groups:plates.vertex_groups.new(name=g.name)
for i,ww in enumerate(weights):
 total=sum(ww.values())
 for gi,w in ww.items():
  if w>1e-5:plates.vertex_groups[gi].add([i],w/total,'REPLACE')
mod=plates.modifiers.new('Same_shared_rider_skinning','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=armor.modifiers[0].use_deform_preserve_volume
# The rigid plate experiment made irregular seams on this UV donor. Keep it
# hidden for diagnostics; author review uses continuous original surfaces.
plates.hide_render=True;plates.hide_set(True)
sys.path.insert(0,str(HERE));import scale_surface;scale_surface.apply(armor)
# Mask only the old waist belt/hanging waist fittings; retain shoulder belts.
waist_parts=[20,21,22,23,24,25,28,29,31];hide={i for k in waist_parts for i in regions[k]['vertices']};group=armor.vertex_groups.new(name='Mameluke_Preserve_Armor_Without_Waist_Belt');group.add([v.index for v in me.vertices if v.index not in hide],1,'REPLACE');mask=armor.modifiers.new('Replace_waist_belt_with_cloth_wrap','MASK');mask.vertex_group=group.name
waist=[me.vertices[i].co for i in regions[24]['vertices']];lo=Vector(tuple(min(p[k] for p in waist) for k in range(3)));hi=Vector(tuple(max(p[k] for p in waist) for k in range(3)));center=(lo+hi)/2;rx=(hi.x-lo.x)/2+.006;ry=(hi.y-lo.y)/2+.008;z=(lo.z+hi.z)/2
cloth=bpy.data.materials.new('Mameluke_Sash_Team_Cloth');cloth.use_nodes=True;cb=cloth.node_tree.nodes['Principled BSDF'];rgb=cloth.node_tree.nodes.new('ShaderNodeRGB');rgb.name='SHCDE_Team_Color';rgb.outputs[0].default_value=(.32,.045,.065,1);cloth['team_colour']=True;cb.inputs['Roughness'].default_value=.83
noise=cloth.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=250;bum=cloth.node_tree.nodes.new('ShaderNodeBump');bum.inputs['Strength'].default_value=.25;bum.inputs['Distance'].default_value=.0008;cloth.node_tree.links.new(rgb.outputs[0],cb.inputs['Base Color']);cloth.node_tree.links.new(noise.outputs['Fac'],bum.inputs['Height']);cloth.node_tree.links.new(bum.outputs['Normal'],cb.inputs['Normal'])
vs=[];fs=[];N=96;rows=9
for j in range(rows):
 h=(j/(rows-1)-.5)*.097
 for i in range(N):
  a=i/N*2*math.pi;ripple=.0025*math.cos(j*math.pi)+.0015*math.sin(5*a+j*.5);vs.append((center.x+(rx+ripple)*math.cos(a),center.y+(ry+ripple)*math.sin(a),z+h+.006*math.sin(a+.4)))
for j in range(rows-1):
 for i in range(N):k=j*N+i;fs.append((k,j*N+(i+1)%N,(j+1)*N+(i+1)%N,k+N))
smesh=bpy.data.meshes.new('Folded_Sash_Mesh');smesh.from_pydata(vs,[],fs);sash=bpy.data.objects.new('Mameluke_Cloth_Waist_Wrap',smesh);bpy.context.scene.collection.objects.link(sash);sash.data.materials.append(cloth);sash.parent=rig;sash.matrix_world=armor.matrix_world.copy()
vg=sash.vertex_groups.new(name='pelvis');vg.add(list(range(len(vs))),1,'REPLACE');mo=sash.modifiers.new('Pelvis_Attachment','ARMATURE');mo.object=rig;so=sash.modifiers.new('Cloth_Thickness','SOLIDIFY');so.thickness=.0018
for p in sash.data.polygons:p.use_smooth=True
# Helmet retains original maps/mesh. Fit its own forward face (-Y) to the head.
before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(HERE/'_source/seljuk/helmet.fbx'));helm=[o for o in bpy.data.objects if o not in before and o.type=='MESH'];assert len(helm)==1;helmet=helm[0];helmet.name='Mameluke_Seljuk_Eagle_Helmet'
pts=[helmet.matrix_world@v.co for v in helmet.data.vertices];hlo=Vector(tuple(min(p[k] for p in pts) for k in range(3)));hhi=Vector(tuple(max(p[k] for p in pts) for k in range(3)));hc=(hlo+hhi)/2
# Keep proportions: 0.26 m wide shell/mail around existing head; brow is separate
# measured review target rather than a repeated arbitrary shrink.
size=.285/(hhi.x-hlo.x);fit=Matrix.Translation((0,-.331,2.205))@Matrix.Diagonal((size,size,size,1))@Matrix.Translation(-hc);helmet.matrix_world=fit@helmet.matrix_world
for mat in helmet.data.materials:
 mat.use_nodes=True;nt=mat.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 for fn,target in [('helmet Base Color.png','Base Color'),('helmet Roughness.png','Roughness'),('helmet Normal.png','Normal')]:
  n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(str(HERE/'_source/seljuk/textures'/fn),check_existing=True)
  for l in list(b.inputs[target].links):nt.links.remove(l)
  if target!='Base Color':n.image.colorspace_settings.name='Non-Color'
  if target=='Normal':nm=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(n.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],b.inputs[target])
  else:nt.links.new(n.outputs['Color'],b.inputs[target])
 b.inputs['Metallic'].default_value=.9;b.inputs['Alpha'].default_value=1
world=helmet.matrix_world.copy();helmet.parent=rig;helmet.parent_type='BONE';helmet.parent_bone='Head';bpy.context.view_layer.update();helmet.matrix_world=world
for name in ['Cataphract_Helmet','Cataphract_Plume','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Cloak_Brooch']:
 o=bpy.data.objects.get(name)
 if o:o.hide_render=True;o.hide_set(True)
# Plain round shield keeps current forearm mount; motif is not a Mameluke choice.
board=bpy.data.objects['Cataphract_Sentinel_Round_crescent_star_board_R26'];pattern=board.data.materials[-1].copy();pattern.name='Mameluke_Plain_Team_Shield';nt=pattern.node_tree;pb=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');field=nt.nodes.get('SHCDE_Team_Color')
if field:
 for l in list(pb.inputs['Base Color'].links):nt.links.remove(l)
 nt.links.new(field.outputs[0],pb.inputs['Base Color']);field.outputs[0].default_value=(.25,.038,.055,1)
board.data=board.data.copy();board.data.materials[-1]=pattern
bpy.context.view_layer.update()
assert pose=={b.name:list(map(list,b.matrix_basis)) for b in rig.pose.bones}
for name,h in protected.items():
 assert hashlib.sha256(np.array([v.co[:] for v in bpy.data.objects[name].data.vertices],dtype=np.float64).tobytes()).hexdigest()==h,name
assert sha(source)==source_sha
bpy.ops.file.pack_all();dest=HERE/'_work/Mameluke_Design_R1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
(HERE/'manifest.json').write_text(json.dumps({'branch':'art/mameluke-design','source_scene':str(source),'source_sha256':source_sha,'candidate':str(dest),'candidate_sha256':sha(dest),'scale_render_method':'Procedural material relief on original donor; separate geometry experiment hidden after visual rejection','scale_counts_by_donor_component':scale_counts,'new_scale_vertices':len(vertices),'new_scale_faces':len(faces),'old_belt_vertices_masked':len(hide),'original_mesh_coordinates_unchanged':len(protected),'rider_pose_unchanged':True,'scope':'Static design only; inherited mace and horse equipment provisional. New armor attachment and complete-action clearance not certified.','author_review':'pending'},indent=2))
print('## built Mameluke static design',scale_counts,flush=True)
