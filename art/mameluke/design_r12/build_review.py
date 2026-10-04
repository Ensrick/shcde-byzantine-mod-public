"""Uniform helmet enlargement, nasal clearance and darker source skin tint."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r11/manifest.json').read_text());source=Path(m['candidate']);assert sha(source)==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
probe=json.loads((H/'probe.json').read_text());F=Matrix(probe['head_frame']);Fi=F.inverted()
original=bpy.data.objects[probe['helmet']];selected=probe['selected_nasal_vertices'];assert len(selected)==612
chosen=set(selected);polys=[list(p.vertices) for p in original.data.polygons if set(p.vertices)<=chosen];assert len(polys)>0
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
poses=lambda:{o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
pose=poses()
def fp(o):
 return hashlib.sha256(json.dumps([[v.co[:] for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons],[[u.uv[:] for u in l.data] for l in o.data.uv_layers],[[[g.group,g.weight] for g in v.groups] for v in o.data.vertices]]).encode()).hexdigest()
geometry={o.name:fp(o) for o in bpy.context.scene.objects if o.type=='MESH'}
skin=bpy.data.objects['CC0_Head_Only'];oldskin=skin.material_slots[0].material
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH' and o!=skin}
head=gk.world_bvh(skin)
def nasal_contacts(obj):return len(head.overlap(BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],polys,all_triangles=False)))
before_pairs=nasal_contacts(original)
new=original.copy();new.data=original.data.copy();new.name='Mameluke_Helmet_Nasal_Clearance_R12';bpy.context.scene.collection.objects.link(new)
anchor=F@Vector((0,.01,.14));factor=1.06
new.matrix_world=Matrix.Translation(anchor)@Matrix.Diagonal((factor,factor,factor,1))@Matrix.Translation(-anchor)@original.matrix_world
# Ray-cast the actual face in the anatomical frame to find its forward envelope.
# Bend only the identified nasal strip/hardware; crown and mail stay rigid.
profile=[]
for z in np.linspace(.005,.19,45):
 front=[]
 for x in np.linspace(-.018,.018,9):
  hit,normal,index,dist=head.ray_cast(F@Vector((float(x),-.30,float(z))),F.to_3x3()@Vector((0,1,0)),.4)
  if hit is not None:front.append((Fi@hit).y)
 # The enlarged guard's back surface is approximately -0.116 m.
 needed=max(0.,-.114-min(front)+.005) if front else 0.
 root=max(0.,min(1.,(.185-z)/.04));root=root*root*(3-2*root)
 profile.append([float(z),float(needed*root)])
assert max(v[1] for v in profile)<.04
# Smooth the envelope conservatively: a local maximum followed by averaging
# avoids digging back into the nose between sparse profile samples.
a=np.array([row[1] for row in profile]);a=np.array([max(a[max(0,i-1):min(len(a),i+2)]) for i in range(len(a))]);a=np.convolve(np.pad(a,(1,1),mode='edge'),[.25,.5,.25],mode='valid')
inverse=new.matrix_world.inverted();original_coords=np.array([v.co[:] for v in new.data.vertices]);deltas=[]
for i in selected:
 v=new.data.vertices[i];local=Fi@(new.matrix_world@v.co)
 delta=float(np.interp(local.z,[row[0] for row in profile],a));local.y-=delta
 v.co=inverse@(F@local);deltas.append(delta)
new.data.update();new['anatomy_role']='Seljuk helmet with source-relative fitted nasal guard'
new['nasal_region_vertices']=len(selected);new['uniform_enlargement']=factor
new.hide_render=False;new.hide_set(False);original.hide_render=True;original.hide_set(True);bpy.context.view_layer.update()
after_pairs=nasal_contacts(new);assert after_pairs==0, f'Nasal/head intersections remain: {after_pairs}'
outside=[i for i in range(len(new.data.vertices)) if i not in chosen]
assert np.array_equal(original_coords[outside],np.array([new.data.vertices[i].co[:] for i in outside]))
assert [[u.uv[:] for u in l.data] for l in new.data.uv_layers]==[[u.uv[:] for u in l.data] for l in original.data.uv_layers]
mat=oldskin.copy();mat.name='Mameluke_Quaternius_Darker_Skin_R12'
nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF');texture=bs.inputs['Base Color'].links[0].from_socket
tint=nt.nodes.new('ShaderNodeMixRGB');tint.name='Source skin modest darkening R12';tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1;tint.inputs[2].default_value=(.72,.68,.65,1)
nt.links.new(texture,tint.inputs[1]);nt.links.new(tint.outputs[0],bs.inputs['Base Color']);skin.material_slots[0].link='OBJECT';skin.material_slots[0].material=mat
def verify():
 for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
 for name,value in geometry.items():assert fp(bpy.data.objects[name])==value,name
 for name,value in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[name].material_slots]==value,name
 assert poses()==pose
verify();relative=new.matrix_world.to_3x3()@original.matrix_world.to_3x3().inverted();sv=np.linalg.svd(np.array(relative),compute_uv=False);assert max(abs(sv-factor))<1e-6
(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Helmet_Clearance_Darker_Skin_R12.blend'
newname=new.name;newcoords=np.array([v.co[:] for v in new.data.vertices]);oldskin_name=oldskin.name;skin_name=mat.name
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();verify();new=bpy.data.objects[newname];original=bpy.data.objects[probe['helmet']];skin=bpy.data.objects['CC0_Head_Only']
assert np.array_equal(newcoords,np.array([v.co[:] for v in new.data.vertices]))
assert not new.hide_render and original.hide_render
manifest={'source':str(source),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'active_helmet':newname,'old_helmet':original.name,'uniform_scale_from_r11':factor,'uniform_scale_from_original':.88*factor,'singular_values':sv.tolist(),'scale_anchor_world':list(anchor),'nasal_selected_vertices':selected,'nasal_selected_faces':len(polys),'nasal_forward_delta_max_m':max(deltas),'nasal_forward_profile':[[row[0],float(y)] for row,y in zip(profile,a)],'nasal_head_triangle_pairs_before':before_pairs,'nasal_head_triangle_pairs_after':after_pairs,'skin_linear_tint':[.72,.68,.65],'original_geometry_uv_weights_preserved':len(geometry),'world_transforms_preserved':len(worlds),'rig_poses_preserved':True,'other_material_bindings_preserved':len(bindings),'sabre_and_beard_preserved':True,'coverage':'Static saved-scene helmet/face checks and multi-angle rendering; no motion, sprite or game validation','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## saved helmet/skin',json.dumps({k:v for k,v in manifest.items() if k!='nasal_selected_vertices'}),flush=True)
import runpy
runpy.run_path(str(H/'render_review.py'),run_name='__main__')
