"""Reopened source/candidate action preservation, arm planes and actual contacts."""
import bpy,json,sys,math,hashlib,gc,numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());src=json.loads((HERE.parent/'javelin_throw_revision_r110/manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frames=[1+i*.125 for i in range(801)]
changed=set(m['changed_rotations']);props=['Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C']
def setframe(f):bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def signature():return {o.name:h.geometry_signature(o) for o in bpy.data.objects if o.type=='MESH'}
def mats():
 return {a.name:{'nodes':[(n.name,n.type,[(s.identifier,list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value) for s in n.inputs if hasattr(s,'default_value')]) for n in a.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in a.node_tree.links]} for a in bpy.data.materials if a.use_nodes}
def textures():return {a.name:(list(a.size),sha_data(a.packed_file.data) if a.packed_file else a.filepath) for a in bpy.data.images}
sha_data=lambda a:hashlib.sha256(a).hexdigest()
def binds():return {a.name:[(b.name,b.parent.name if b.parent else None,np.array(b.matrix_local).tolist(),b.length) for b in a.bones] for a in bpy.data.armatures}
def assembly():return {o.name:(o.parent.name if o.parent else None,o.parent_type,o.parent_bone,np.array(o.matrix_parent_inverse).tolist(),[(c.name,c.type,getattr(c,'subtarget',None),c.target.name if hasattr(c,'target') and c.target else None) for c in o.constraints]) for o in bpy.data.objects}
def points(rig):
 p=rig.pose.bones;t=h.b2.torso_frame(SimpleNamespace(rig=rig));S=p['upperarm_r'].head;E=p['lowerarm_r'].head;W=p['hand_r'].head;axes=(-t['lat'],-t['dep'],t['axis'])
 return {'elbow':[float((E-S).dot(a)) for a in axes],'wrist':[float((W-S).dot(a)) for a in axes],'bend':math.degrees((E-S).angle(W-E)),'palm':list(bpy.data.objects['R84_Right_Palm_Javelin_Socket'].matrix_world.translation)}
bpy.ops.wm.open_mainfile(filepath=m['source_scene']);assert sha(bpy.data.filepath)==m['source_sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['source_action']]);geometry=signature();material=mats();tex=textures();bind=binds();mounts=assembly();base=[]
for f in frames:
 setframe(f);base.append({'basis':{b.name:np.array(b.matrix_basis) for b in rig.pose.bones},'channels':{b.name:np.array([list(b.location),list(b.scale)]) for b in rig.pose.bones},'props':{n:np.array(bpy.data.objects[n].matrix_world) for n in props},'points':points(rig)})
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();bpy.ops.wm.open_mainfile(filepath=m['scene']);assert sha(bpy.data.filepath)==m['sha256'];rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);ctx=SimpleNamespace(rig=rig)
assert signature()==geometry and mats()==material and textures()==tex and binds()==bind and assembly()==mounts
def tree(o,exclude_hands=False):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
 if exclude_hands:
  groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
 tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();assert tt;return BVHTree.FromPolygons(vv,tt,all_triangles=True)
targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed'];targets=[n for n in targets if not bpy.data.objects[n].hide_render]
maxprotected=maxchannels=maxprops=maxhinge=maxwrist=maxjump=0.;rows=[];contacts=[];previous=None;gripmax=0;shaftmax=0;floor=1e9
spare_src=json.loads((HERE.parent/'javelin_throw_grip_r109/manifest.json').read_text())
for i,f in enumerate(frames):
 setframe(f);p=rig.pose.bones;old=base[i]
 for b in p:
  if b.name not in changed:maxprotected=max(maxprotected,float(np.max(np.abs(np.array(b.matrix_basis)-old['basis'][b.name]))))
  maxchannels=max(maxchannels,float(np.max(np.abs(np.array([list(b.location),list(b.scale)])-old['channels'][b.name]))))
 for n in props:maxprops=max(maxprops,float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-old['props'][n]))))
 met=h.metrics(ctx);maxhinge=max(maxhinge,met['hinge_error_deg']);maxwrist=max(maxwrist,met['wrist_deg']);qs={n:p[n].rotation_quaternion.copy() for n in changed}
 if previous:
  for n,q in qs.items():maxjump=max(maxjump,math.degrees(q.rotation_difference(previous[n]).angle))
 previous=qs;po=points(rig);rows.append({'frame':f,'baseline':old['points'],'candidate':po,'hinge_error':met['hinge_error_deg'],'wrist_deviation':met['wrist_deg']})
 palm=bpy.data.objects['R84_Right_Palm_Javelin_Socket'].matrix_world;jav=bpy.data.objects['Vanguard_Javelin_Throw'];assert jav.hide_render==(f>=62);assert jav.constraints['R84_Held_Javelin_Palm'].influence==(1 if f<58 else 0)
 if f<58:gripmax=max(gripmax,float(np.max(np.abs(np.array(jav.matrix_world)-np.array(palm)))))
 hand=rig.matrix_world@p['hand_l'].matrix
 for n in props[1:]:
  o=bpy.data.objects[n];rel=hand.inverted()@o.matrix_world;axis=rel.to_3x3().col[2].normalized();err=rel@Vector(spare_src['changes'][n]['mesh_axis_point'])-Vector(spare_src['changes'][n]['target_in_original_hand']);shaftmax=max(shaftmax,(err-axis*err.dot(axis)).length);floor=min(floor,min((o.matrix_world@v.co).z for v in o.data.vertices))
 if i%8==0:
  body={n:tree(bpy.data.objects[n],n=='Male_Peasant_Arms') for n in targets};weapons={n:tree(bpy.data.objects[n]) for n in props[1:]+['Vanguard_Javelin_Throw'] if not bpy.data.objects[n].hide_render};shield=tree(bpy.data.objects[props[0]]);hits={}
  for n,t in weapons.items():
   for name,bt in body.items():
    pairs=t.overlap(bt)
    if pairs:hits[n+'/'+name]=len(pairs)
   pairs=t.overlap(shield)
   if pairs:hits[n+'/shield']=len(pairs)
  contacts.append({'frame':f,'hits':hits})
 if i%160==0:print('## R111 check',f,'hinge',maxhinge,'wrist',maxwrist,'step',maxjump,'contact phases',sum(bool(r['hits']) for r in contacts),flush=True)
windup=[r for r in rows if 30<=r['frame']<=47];post=[r for r in rows if 62<=r['frame']<=65]
def contract(which):return max(r[which]['elbow'][1] for r in windup)<.10 and min(r[which]['elbow'][0] for r in windup)>.19 and min(r[which]['wrist'][1] for r in post)>.32
summary={'sha256':m['sha256'],'pose_samples':len(frames),'contact_samples':len(contacts),'all_geometry_uv_weights_slots_material_nodes_images_binds_and_mounts_preserved':True,'maximum_protected_basis_error':maxprotected,'maximum_location_scale_error':maxchannels,'maximum_left_kit_world_matrix_error':maxprops,'maximum_hinge_error_deg':maxhinge,'maximum_wrist_deg':maxwrist,'maximum_adjacent_rotation_deg_per_eighth_frame':maxjump,'held_grip_matrix_error':gripmax,'spare_actual_shaft_error_m':shaftmax,'spare_floor_m':floor,'baseline_contract_passed':contract('baseline'),'candidate_contract_passed':contract('candidate'),'rows':rows,'contacts':contacts,'scope':'Every eighth frame pose, integer surface intersections excluding actual finger/hand grasp triangles; source-local anatomical orientation profile, not clinical ROM, dynamics, containment or author approval.'}
passed=maxprotected<1e-6 and maxchannels<1e-6 and maxprops<2e-5 and maxhinge<1 and maxwrist<25.3 and maxjump<6 and gripmax<2e-5 and shaftmax<.0002 and floor>.02 and not contract('baseline') and contract('candidate') and not any(r['hits'] for r in contacts)
summary['gates_passed']=passed;(HERE/'saved_checks.json').write_text(json.dumps(summary,indent=2)+'\n');assert passed,{k:v for k,v in summary.items() if k not in ('rows','contacts')};print('## R111 saved scoped gates pass',flush=True)
