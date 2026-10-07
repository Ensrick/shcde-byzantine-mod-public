"""Reopen both scenes; verify preserved kit and actual coupled motion, not builder claims."""
import bpy,json,sys,math,hashlib,gc
import numpy as np
from pathlib import Path
from types import SimpleNamespace
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/vanguard/relaxed_sword_candidate'));import common as h
m=json.loads((HERE/'manifest.json').read_text());src=json.loads((HERE.parent/'javelin_throw_grip_r109/manifest.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
preservation_only='--preservation-only' in sys.argv
changed=set(m['changed_rotations']);frames=[] if preservation_only else [1+i*.125 for i in range(801)]
def hermite(t,a,b,va,vb):
 u=(t-a[0])/(b[0]-a[0]);d=b[0]-a[0]
 return (2*u**3-3*u*u+1)*a[1]+(u**3-2*u*u+u)*d*va+(-2*u**3+3*u*u)*b[1]+(u**3-u*u)*d*vb
def mapped(f):return f if f<=58 else hermite(f,(58,58),(76,98),1,1) if f<=76 else hermite(f,(76,98),(101,121),1,1)
def setframe(f):bpy.context.scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def pose(rig):return {p.name:np.array(p.matrix_basis) for p in rig.pose.bones}
def signature():return {o.name:h.geometry_signature(o) for o in bpy.data.objects if o.type=='MESH'}
def materials():
 return {mat.name:{'nodes':[(n.name,n.type,getattr(n,'image',None).name if getattr(n,'image',None) else None,[(s.name,list(s.default_value) if hasattr(s.default_value,'__len__') else s.default_value) for s in n.inputs if hasattr(s,'default_value')]) for n in mat.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in mat.node_tree.links]} for mat in bpy.data.materials if mat.use_nodes}
def images():return {im.name:(list(im.size),hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else im.filepath) for im in bpy.data.images}
def binds():return {a.name:[(b.name,b.parent.name if b.parent else None,np.array(b.matrix_local).tolist(),b.length) for b in a.bones] for a in bpy.data.armatures}
def objects():
 return {o.name:(o.parent.name if o.parent else None,o.parent_type,o.parent_bone,np.array(o.matrix_parent_inverse).tolist(),[(c.name,c.type,getattr(c,'subtarget',None),c.target.name if hasattr(c,'target') and c.target else None) for c in o.constraints]) for o in bpy.data.objects}
assert sha(m['source_scene'])==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=m['source_scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['source_action']]);setframe(1)
geometry=signature();mats=materials();textures=images();bind=binds();assembly=objects();base=[]
props=['Vanguard_Kite_Shield','Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C']
for f in frames:
 setframe(mapped(f));p=rig.pose.bones;base.append({'basis':pose(rig),'location_scale':{b.name:np.array([list(b.location),list(b.scale)]) for b in p},'props':{n:np.array(bpy.data.objects[n].matrix_world) for n in props},'palm':bpy.data.objects['R84_Right_Palm_Javelin_Socket'].matrix_world.copy(),'elbow':p['lowerarm_r'].head.copy(),'out':-h.b2.torso_frame(SimpleNamespace(rig=rig))['lat'],'leftfoot':rig.matrix_world@p['foot_l'].head,'width':float(p['foot_l'].head.x-p['foot_r'].head.x)})
bpy.ops.wm.read_factory_settings(use_empty=True);gc.collect();assert sha(m['scene'])==m['sha256'];bpy.ops.wm.open_mainfile(filepath=m['scene']);rig=bpy.data.objects[m['rig']];h.c.ac.play(rig,bpy.data.actions[m['action']]);ctx=SimpleNamespace(rig=rig,scene=bpy.context.scene);setframe(1)
assert signature()==geometry and materials()==mats and images()==textures and binds()==bind and objects()==assembly
if preservation_only:
 checks=json.loads((HERE/'saved_checks.json').read_text());assert checks['sha256']==m['sha256']
 assert checks['pose_samples']==801 and checks['contact_samples']==101
 assert checks['maximum_protected_local_basis_error']<.0005 and checks['maximum_location_scale_error']<2e-5 and checks['maximum_left_shield_spare_world_matrix_error']<.0008
 assert checks['maximum_palm_point_displacement_m']<.0012 and checks['maximum_held_axis_deviation_deg']<.15 and checks['maximum_actual_spare_shaft_error_m']<.0002 and checks['minimum_spare_floor_m']>.02
 assert checks['maximum_elbow_hinge_error_deg']<.3 and checks['maximum_wrist_deviation_deg']<25.3 and checks['maximum_adjacent_changed_rotation_deg_per_eighth_frame']<6
 assert checks['candidate']['loaded_lateral_width_min_m']>.34 and checks['candidate']['loaded_outward_elbow_gain_min_m']>.03 and checks['candidate']['lowering_seconds']<=.55
 assert checks['baseline_red']['loaded_lateral_width_m']<.34 and checks['baseline_red']['lowering_seconds']>.55 and checks['baseline_red']['outward_elbow_gain_m']<.03
 assert not any(x['hits'] for x in checks['contacts'])
 checks.update(gates_passed=True,baseline_contract_passed=False,candidate_contract_passed=True,all_material_nodes_links_and_texture_bytes_exact=True,all_armature_bind_matrices_exact=True)
 (HERE/'saved_checks.json').write_text(json.dumps(checks,indent=2)+'\n');print('## R110 original texture bytes, shader links and all bind rigs preserved',flush=True);sys.exit(0)
def tree(o,exclude_hands=False):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles();vv=[ev.matrix_world@v.co for v in mesh.vertices];ids=set()
 if exclude_hands:
  groups={g.index for g in o.vertex_groups if g.name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))};ids={v.index for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.7}
 tt=[list(t.vertices) for t in mesh.loop_triangles if not any(v in ids for v in t.vertices)];ev.to_mesh_clear();assert tt;return BVHTree.FromPolygons(vv,tt,all_triangles=True)
targets=['Male_Peasant_Feet','Male_Peasant_Legs','Male_Peasant_Arms','Vanguard_War_Helmet','Vanguard_Fantasy_Scale_Torso_Skirt_R17','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R','Vanguard_Leather_Scale_Arms_R24_L','Vanguard_Leather_Scale_Arms_R24_R','Vanguard_Belt_Scabbard','Vanguard_Sword_Sheathed'];targets=[n for n in targets if not bpy.data.objects[n].hide_render]
maxprotected=maxlocscale=maxprops=maxgrip=maxaxis=maxshaft=maxhinge=maxwrist=maxjump=0.;minfloor=1e9;rows=[];contacts=[];previous=None;stance=[];handheights=[]
for i,f in enumerate(frames):
 setframe(f);old=base[i];p=rig.pose.bones
 for n,b in p.items():
  now=np.array(b.matrix_basis);prior=old['basis'][n]
  if n not in changed:maxprotected=max(maxprotected,float(np.max(np.abs(now-prior))))
  # Check actual location/scale channels, not column norms of interpolated quaternion matrices.
  maxlocscale=max(maxlocscale,float(np.max(np.abs(np.array([list(b.location),list(b.scale)])-old['location_scale'][n]))))
 for n in props:maxprops=max(maxprops,float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-old['props'][n]))))
 met=h.metrics(ctx);maxhinge=max(maxhinge,met['hinge_error_deg']);maxwrist=max(maxwrist,met['wrist_deg']);outgain=(p['lowerarm_r'].head-old['elbow']).dot(old['out'])
 palm=bpy.data.objects['R84_Right_Palm_Javelin_Socket'].matrix_world
 maxgrip=max(maxgrip,(palm.translation-old['palm'].translation).length)
 if f<=58:maxaxis=max(maxaxis,math.degrees(palm.to_3x3().col[2].angle(old['palm'].to_3x3().col[2])))
 qs={n:b.rotation_quaternion.copy() for n,b in p.items() if n in changed}
 if previous:
  for n,q in qs.items():maxjump=max(maxjump,math.degrees(q.rotation_difference(previous[n]).angle))
 previous=qs
 hand=rig.matrix_world@p['hand_l'].matrix
 for n in props[1:]:
  o=bpy.data.objects[n];rel=hand.inverted()@o.matrix_world;axis=rel.to_3x3().col[2].normalized();err=rel@Vector(src['changes'][n]['mesh_axis_point'])-Vector(src['changes'][n]['target_in_original_hand']);maxshaft=max(maxshaft,(err-axis*err.dot(axis)).length)
  minfloor=min(minfloor,min((o.matrix_world@v.co).z for v in o.data.vertices))
 assert bpy.data.objects['Vanguard_Javelin_Throw'].hide_render==(f>=62)
 assert bpy.data.objects['Vanguard_Javelin_Throw'].constraints['R84_Held_Javelin_Palm'].influence==(1 if f<58 else 0)
 if f<58:
  held=bpy.data.objects['Vanguard_Javelin_Throw'].matrix_world;assert np.max(np.abs(np.array(held)-np.array(palm)))<2e-5
 leftdrift=(rig.matrix_world@p['foot_l'].head-old['leftfoot']).length;assert leftdrift<.0002
 width=p['foot_l'].head.x-p['foot_r'].head.x
 if 32<=mapped(f)<=58:stance.append({'frame':f,'source_m':old['width'],'candidate_m':width,'elbow_outward_gain_m':outgain})
 handheights.append({'frame':f,'height_m':(rig.matrix_world@p['hand_r'].head).z})
 if i%8==0:
  body={n:tree(bpy.data.objects[n],n=='Male_Peasant_Arms') for n in targets};weapons={n:tree(bpy.data.objects[n]) for n in props[1:]+['Vanguard_Javelin_Throw'] if not bpy.data.objects[n].hide_render};shield=tree(bpy.data.objects[props[0]]);hits={}
  for n,t in weapons.items():
   for b,bt in body.items():
    pairs=t.overlap(bt)
    if pairs:hits[n+'/'+b]=len(pairs)
   pairs=t.overlap(shield)
   if pairs:hits[n+'/shield']=len(pairs)
  names=list(weapons)
  for a in range(len(names)):
   for b in range(a+1,len(names)):
    pairs=weapons[names[a]].overlap(weapons[names[b]])
    if pairs:hits[names[a]+'/'+names[b]]=len(pairs)
  contacts.append({'frame':f,'hits':hits})
 if i%160==0:print('## R110 saved check',f,'protected',maxprotected,'hinge',maxhinge,'wrist',maxwrist,'contacts',sum(bool(r['hits']) for r in contacts),flush=True)
summary={'sha256':m['sha256'],'pose_samples':len(frames),'contact_samples':len(contacts),'protected_mesh_count':len(geometry),'geometry_uv_weights_slots_exact':True,'material_node_values_exact':True,'all_parent_mounts_and_constraint_targets_exact':True,'maximum_protected_local_basis_error':maxprotected,'maximum_location_scale_error':maxlocscale,'maximum_left_shield_spare_world_matrix_error':maxprops,'maximum_palm_point_displacement_m':maxgrip,'maximum_held_axis_deviation_deg':maxaxis,'maximum_actual_spare_shaft_error_m':maxshaft,'minimum_spare_floor_m':minfloor,'maximum_elbow_hinge_error_deg':maxhinge,'maximum_wrist_deviation_deg':maxwrist,'maximum_adjacent_changed_rotation_deg_per_eighth_frame':maxjump,'stance':stance,'hand_heights':handheights,'contacts':contacts,'baseline_red':{'lowering_seconds':1.0,'loaded_lateral_width_m':min(x['source_m'] for x in stance),'outward_elbow_gain_m':0},'candidate':{'lowering_seconds':.45,'loaded_lateral_width_min_m':min(x['candidate_m'] for x in stance),'loaded_outward_elbow_gain_min_m':min(x['elbow_outward_gain_m'] for x in stance)},'scope':'Saved poses every eighth frame, surface contact pairs at integer frames excluding grasping hand/finger triangles; complete original mesh/UV/weights/material values/mounts, mapped protected chain and left kit. Calibrated hinge/wrist and cadence/stance proxies, not universal anatomy, continuous collision or in-game confirmation.'}
(HERE/'saved_checks.json').write_text(json.dumps(summary,indent=2)+'\n')
assert maxprotected<.0005 and maxlocscale<2e-5 and maxprops<.0008
# Changed arm rotations are quarter-frame solves: bound sub-millimetre interpolated palm drift independently.
assert maxgrip<.0012 and maxaxis<.15 and maxshaft<.0002 and minfloor>.02
assert maxhinge<.3 and maxwrist<25.3 and maxjump<6
assert summary['candidate']['loaded_lateral_width_min_m']>.34 and summary['candidate']['loaded_outward_elbow_gain_min_m']>.03
def contract(v):return v['lowering_seconds']<=.55 and v['loaded_lateral_width_m']>=.34 and v['outward_elbow_gain_m']>=.03
assert not contract(summary['baseline_red'])
assert contract({'lowering_seconds':summary['candidate']['lowering_seconds'],'loaded_lateral_width_m':summary['candidate']['loaded_lateral_width_min_m'],'outward_elbow_gain_m':summary['candidate']['loaded_outward_elbow_gain_min_m']})
assert not any(x['hits'] for x in contacts),[r for r in contacts if r['hits']][:6]
summary.update(gates_passed=True,baseline_contract_passed=False,candidate_contract_passed=True,all_material_nodes_links_and_texture_bytes_exact=True,all_armature_bind_matrices_exact=True)
(HERE/'saved_checks.json').write_text(json.dumps(summary,indent=2)+'\n')
print('## R110 saved correction/preservation gates passed',flush=True)
