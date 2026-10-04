"""Independent reopened R18/R19 preservation, fist and native hinge audit."""
import bpy,bmesh,sys,json,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/tools'),str(H.parent/'design_r15')]
import controls,gear_kit as gk,preservation as pv
controls.PREFIX='MAM_R19_';controls.ROT='Mameluke calibrated joint bounds';controls.LOC='Mameluke no joint translation';controls.SCALE='Mameluke no limb stretch'
m=json.loads((H/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def serial(v):
 if isinstance(v,(bool,str,int,float)) or v is None:return v
 if hasattr(v,'name'):return v.name
 try:return list(v)
 except:return str(v)
def material_state():
 out={}
 for mat in bpy.data.materials:
  if not mat.use_nodes:continue
  out[mat.name]={'nodes':[(n.name,n.bl_idname,[(i.name,serial(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]}
 return out
def rigid_fist(rig):
 o=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];idx=o.vertex_groups['hand_l'].index
 ids=[v.index for v in o.data.vertices if next((g.weight for g in v.groups if g.group==idx),0)>.9999]
 assert len(ids)>800, len(ids)
 # The existing visibility MASK renumbers evaluated vertices. Disable it only
 # for source-indexed rigid-shape comparison, then restore before clearance.
 masks=[(d,d.show_viewport) for d in o.modifiers if d.type=='MASK']
 for d,_ in masks:d.show_viewport=False
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh();to_hand=(rig.matrix_world@rig.pose.bones['hand_l'].matrix).inverted()@ev.matrix_world
 assert len(mesh.vertices)==len(o.data.vertices)
 co={i:list(to_hand@mesh.vertices[i].co) for i in ids};ev.to_mesh_clear()
 for d,v in masks:d.show_viewport=v
 bpy.context.view_layer.update();return co
source=Path(m['source']);assert sha(source)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];geo=pv.geometry_snapshot();poses=pv.poses();fist=rigid_fist(rig)
raw={o.name:([list(v.co) for v in o.data.vertices],[list(n.vector) for n in o.data.corner_normals],[[list(x.uv) for x in l.data] for l in o.data.uv_layers],[[o.vertex_groups[g.group].name,g.weight] for v in o.data.vertices for g in v.groups]) for o in bpy.context.scene.objects if o.type=='MESH'}
weights={o.name:[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in o.data.vertices] for o in bpy.context.scene.objects if o.type=='MESH'}
topology={o.name:([tuple(p.vertices) for p in o.data.polygons],[p.material_index for p in o.data.polygons],[(a.name,a.data_type,a.domain) for a in o.data.attributes]) for o in bpy.context.scene.objects if o.type=='MESH'}
bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects};world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};mats=material_state()
candidate=Path(m['candidate']);assert sha(candidate)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];controls.validate(rig,m['setup'])
assert material_state()==mats,'material change';assert flags=={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
newgeo=pv.geometry_snapshot();skin={d['mesh'] for d in m['setup']['skin']};twist=m['setup']['controls']['Twist']
changed_weight_vertices=0
for name,val in geo.items():
 ob=bpy.data.objects[name];assert [s.material.name if s.material else None for s in ob.material_slots]==bindings[name],name
 oldco,oldnormal,olduv,_=raw[name]
 assert topology[name]==([tuple(p.vertices) for p in ob.data.polygons],[p.material_index for p in ob.data.polygons],[(a.name,a.data_type,a.domain) for a in ob.data.attributes]),name
 assert oldco==[list(v.co) for v in ob.data.vertices],name
 assert oldnormal==[list(n.vector) for n in ob.data.corner_normals],name
 assert olduv==[[list(x.uv) for x in l.data] for l in ob.data.uv_layers],name
 if name not in skin:assert newgeo[name]==val,name
 for v,old in zip(ob.data.vertices,weights[name]):
  now={ob.vertex_groups[g.group].name:g.weight for g in v.groups}
  for group in set(now)|set(old):
   if name in skin and group in ('lowerarm_l',twist):continue
   assert abs(now.get(group,0)-old.get(group,0))<1e-7,(name,v.index,group)
  assert abs(now.get('lowerarm_l',0)+now.get(twist,0)-old.get('lowerarm_l',0))<2e-7,(name,v.index)
  if abs(now.get(twist,0))>1e-8:changed_weight_vertices+=1
for obj,bones in poses.items():
 for name,val in bones.items():
  if obj==rig.name and name in m['setup']['originals']:continue
  assert gk.matrix_error(bpy.data.objects[obj].pose.bones[name].matrix_basis,Matrix(val))<2e-6,(obj,name)
for n,val in m['original_rest'].items():assert gk.matrix_error(rig.data.bones[n].matrix_local,Matrix(val))<2e-6,n
# Bone-parented rejected shield parts/retired dependency follow the left hand;
# all other object transforms must be unchanged.
dependencies=[]
for name,val in world.items():
 ob=bpy.data.objects[name];p=ob;follows=False
 while p:
  if p.parent==rig and p.parent_type=='BONE' and p.parent_bone in m['setup']['originals']:follows=True;break
  p=p.parent
 if follows:dependencies.append(name)
 else:assert gk.matrix_error(ob.matrix_world,val)<3e-6,name
newfist=rigid_fist(rig);assert fist.keys()==newfist.keys()
fist_error=max((Vector(fist[i])-Vector(newfist[i])).length for i in fist);assert fist_error<5e-6,fist_error
u=rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head;v=rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head
flex=math.degrees(u.angle(v));assert abs(flex-m['pose_controls']['flex_deg'])<.001,flex
# Actual posed hinge axis must agree with the single bend plane.
axis=rig.pose.bones[m['setup']['controls']['Hinge']].matrix.to_3x3().col[0].normalized();alignment=abs(axis.dot(u.cross(v).normalized()));assert alignment>.9999,alignment
bone_lengths={n:rig.pose.bones[n].length for n in ('upperarm_l','lowerarm_l')}
hinge=rig.pose.bones[m['setup']['controls']['Hinge']];baseline=hinge.rotation_euler.copy();probe_results={}
def inspect_probe(label,angles):
 hinge.rotation_euler=angles;bpy.context.view_layer.update()
 a=rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head;b=rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head
 angle=math.degrees(a.angle(b));ax=rig.pose.bones[m['setup']['controls']['Hinge']].matrix.to_3x3().col[0].normalized()
 probe_results[label]={'flex_deg':angle,'bend_axis_dot':abs(ax.dot(a.cross(b).normalized()))}
 assert probe_results[label]['bend_axis_dot']>.9999,label
 return angle
assert abs(inspect_probe('sideways_request_blocked',(baseline.x,math.radians(80),math.radians(70)))-flex)<.001
assert abs(inspect_probe('backwards_request_clamped',(math.radians(-170),0,0))-5)<.001
assert abs(inspect_probe('overfold_request_clamped',(math.radians(170),0,0))-130)<.001
hinge.rotation_euler=baseline;hinge.location=(.3,.2,.1);hinge.scale=(2,2,2);bpy.context.view_layer.update()
for n,l in bone_lengths.items():assert abs(rig.pose.bones[n].length-l)<1e-6,n
assert (rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].tail).length<2e-6
hinge.location=(0,0,0);hinge.scale=(1,1,1);bpy.context.view_layer.update()
def evaluated_weights(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();names={g.index:g.name for g in ob.vertex_groups}
 try:return [(ev.matrix_world@v.co,{names[g.group]:g.weight for g in v.groups}) for v in me.vertices]
 finally:ev.to_mesh_clear()
# Conservative chest enclosure derived from actual visible torso, including
# containment checks. This is separate from elbow limits, not clinical anatomy.
s=rig.matrix_world@rig.pose.bones['upperarm_l'].head;hip=rig.matrix_world@rig.pose.bones['pelvis'].head
armor=bpy.data.objects['Mameluke_Dark_Metal_Lamellar_R8']
core=[co for co,w in evaluated_weights(armor) if sum(w.get(n,0) for n in ('pelvis','spine_01','spine_02','spine_03'))>.9 and hip.z+.08<co.z<s.z-.015]
assert len(core)>100,len(core)
bm=bmesh.new()
for co in core:bm.verts.new(co)
bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
center=sum((v.co for v in {v for f in bm.faces for v in f.verts}),Vector())/len({v for f in bm.faces for v in f.verts})
planes=[]
for f in bm.faces:
 n=f.normal.copy();c=f.calc_center_median()
 if n.dot(c-center)<0:n=-n
 planes.append((n,n.dot(c)))
tree=BVHTree.FromBMesh(bm);bm.free();clearance={}
for name in ('Mameluke_Dark_Metal_Lamellar_R8','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2'):
 ob=bpy.data.objects[name];assert not ob.hide_viewport and not ob.hide_render,name
 points=[co for co,w in evaluated_weights(ob) if sum(w.get(n,0) for n in ('lowerarm_l',twist,'hand_l'))>.95]
 assert len(points)>20,(name,len(points))
 ds=[(-1 if all(n.dot(co)<=offset+1e-7 for n,offset in planes) else 1)*tree.find_nearest(co)[3] for co in points]
 clearance[name]={'vertices':len(points),'inside_chest_proxy':sum(d<0 for d in ds),'minimum_distance_m':min(ds)}
print('## actual equipped chest clearance',json.dumps(clearance),flush=True)
assert all(v['inside_chest_proxy']==0 and v['minimum_distance_m']>.002 for v in clearance.values()),clearance
result={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'original_mesh_coords_normals_uvs_materials_preserved':len(geo),'node_materials_unchanged':len(mats),'skin_changes':'Only lowerarm_l weights split to the distal twist control; summed weights unchanged','changed_weight_vertices':changed_weight_vertices,'original_rest_and_finger_pose_unchanged':True,'right_arm_and_sabre_unchanged':True,'fist_vertices_checked':len(fist),'fist_shape_max_error_m':fist_error,'actual_elbow_flex_deg':flex,'hinge_axis_dot':alignment,'native_constraint_negative_fixtures':probe_results,'chest_proxy_core_vertices':len(core),'visible_forearm_bracer_hand_chest_clearance':clearance,'shield_parent_dependents_allowed':dependencies,'coverage':'Static rig/skin preservation, guarded elbow probes and conservative actual equipped chest enclosure audit; actual multi-angle visual review separate. No complete animation or final shield fitting certified.'}
(H/'verified.json').write_text(json.dumps(result,indent=2));print('## reopened verification',json.dumps(result),flush=True)
