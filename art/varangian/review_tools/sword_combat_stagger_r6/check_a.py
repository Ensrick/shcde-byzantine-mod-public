"""Saved E-to-A preservation, native legs, grasp, full sampled named surfaces."""
import bpy,json,sys,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_combat_stagger_r6';H=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'art/varangian/review/danish_straight_legs_r5'));import controls
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
def md(a,b):return max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];w=[{g.group:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,w
def signature(o):
 m=o.data;h=hashlib.sha256()
 for a,d in [([tuple(v.co) for v in m.vertices],np.float32),([tuple(e.vertices) for e in m.edges],np.int32)]:h.update(np.array(a,d).tobytes())
 h.update(str([tuple(p.vertices) for p in m.polygons]).encode())
 for uv in m.uv_layers:h.update(uv.name.encode());h.update(np.array([tuple(x.uv) for x in uv.data],np.float32).tobytes())
 h.update(str([x.name if x else None for x in m.materials]).encode());h.update(str([(g.name,g.index) for g in o.vertex_groups]).encode());h.update(str([[(g.group,round(g.weight,7)) for g in v.groups] for v in m.vertices]).encode())
 if m.shape_keys:
  for k in m.shape_keys.key_blocks:
   if o.name=='Varangian_Armour_Torso' and (k.name==build.get('fitting_key') or (k.name=='Basis' and not source_shape_names.get(o.name))):continue
   h.update(str((k.name,k.value)).encode());h.update(np.array([tuple(v.co) for v in k.data],np.float32).tobytes())
 h.update(str([(x.name,x.type,x.show_viewport,x.show_render,getattr(x,'vertex_group',None),getattr(x,'invert_vertex_group',None)) for x in o.modifiers]).encode());h.update(str((o.hide_render,o.hide_viewport)).encode());return h.hexdigest()
def image_signature(im):
 return {'size':list(im.size),'packed_payload':[hashlib.sha256(bytes(p.packed_file.data)).hexdigest() for p in im.packed_files],'path':im.filepath}
def material_signature(m):
 if not m.use_nodes:return str((m.name,tuple(m.diffuse_color)))
 return str((m.name,[(n.name,n.bl_idname,[(s.name,tuple(s.default_value) if hasattr(s.default_value,'__len__') and not isinstance(s.default_value,str) else s.default_value) for s in n.inputs if hasattr(s,'default_value')],getattr(getattr(n,'image',None),'name',None)) for n in m.node_tree.nodes],[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]))
sys.path.insert(0,str(H));import arm_controls as arm;import geometry;import guard_style
build=read(O/'build_receipt_a.json');profile=build['profile'];S=R/build['source'];C=O/build['candidate'];assert sha(S)==build['source_sha256'] and sha(C)==build['candidate_sha256']
fit=read(R/'art/varangian/review/sword_relaxed_idle_r1/fitted.json');soles=read(R/'art/varangian/review/danish_straight_legs_r5/sole_regions.json');hardware=read(R/'art/varangian/review/left_arm_connection_r1/manifest_e.json')['new_hardware']
def scene(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();return sc,bpy.data.objects['Shared_Humanoid_CC0_Rig']
sc,rig=scene(S);source_shape_names={o.name:[k.name for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [] for o in bpy.data.objects if o.type=='MESH'};assets={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'};rest={b.name:[list(x) for x in b.matrix_local] for b in rig.data.bones};modes={b.name:b.rotation_mode for b in rig.pose.bones};basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones};parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones};images={im.name:image_signature(im) for im in bpy.data.images};materials={m.name:material_signature(m) for m in bpy.data.materials}
allowed=set(build['allowed_pose_changes']);protected=[n for n in basis if n not in allowed and ( n in ['hand_l','hand_r','root','pelvis'] or n.startswith(('thigh','calf','foot','ball','VG_ANAT')) or n.startswith(('index','middle','ring','pinky','thumb')))];arms=bpy.data.objects['Male_Peasant_Arms'];av,at,aw=surface(arms);groupnames={g.index:g.name for g in arms.vertex_groups};indices={};skin={}
for side in 'lr':
 indices[side]=[i for i,w in enumerate(aw) if sum(v for g,v in w.items() if groupnames[g]=='hand_'+side or (groupnames[g].endswith('_'+side) and groupnames[g].startswith(('index','middle','ring','pinky','thumb'))))>=.99999];assert len(indices[side])>100
 inv=(rig.matrix_world@rig.pose.bones['hand_'+side].matrix).inverted();skin[side]=np.array([inv@av[i] for i in indices[side]])
board=bpy.data.objects['Varangian_Core_sword_shield_Shield'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];sm=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@board.matrix_world;wm=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;hm={n:board.matrix_world.inverted()@bpy.data.objects[n].matrix_world for n in hardware};cm={n:(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@bpy.data.objects[n].matrix_world for n in build['kinematic_chest_objects']};feet0={s:Matrix(build['foot_targets'][s]) for s in 'lr'}
hinges={}
for side in 'lr':
 s0,e0,w0=[rig.matrix_world@rig.pose.bones[n+'_'+side].head for n in ['upperarm','lowerarm','hand']];u0=(rig.matrix_world@rig.pose.bones['upperarm_'+side].matrix).to_3x3();hinges[side]=u0.inverted()@((e0-s0).cross(w0-e0).normalized())

targets=['Varangian_Armour_BG','Varangian_Armour_Torso','CC0_Head_Only','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']
def contacts():
 decor=[o.name for o in board.children_recursive if o.type=='MESH' and not o.hide_render and o.name not in hardware];surf={n:surface(bpy.data.objects[n]) for n in targets+['Male_Peasant_Arms',board.name,weapon.name]+hardware+decor};trees={n:BVHTree.FromPolygons(v,t,all_triangles=True) for n,(v,t,w) in surf.items()};v,t,w=surf['Male_Peasant_Arms'];left=set(indices['l']);leftt=[tri for tri in t if all(i in left for i in tri)];assert len(leftt)>100;hand=BVHTree.FromPolygons(v,leftt,all_triangles=True);right=set(indices['r']);rightt=[tri for tri in t if all(i in right for i in tri)];assert len(rightt)>100;right_hand=BVHTree.FromPolygons(v,rightt,all_triangles=True)
 record={'hardware':{n:{t:len(trees[n].overlap(trees[t])) for t in targets} for n in hardware},'hardware_hand':{n:len(trees[n].overlap(hand)) for n in hardware},'shield':{n:len(trees[board.name].overlap(trees[n])) for n in targets+['Male_Peasant_Arms']},'weapon':{n:len(trees[weapon.name].overlap(trees[n])) for n in targets+['Male_Peasant_Arms']},'cloak':{n:{t:len(trees[n].overlap(trees[t])) for t in ['Varangian_Armour_BG','Varangian_Armour_Torso','CC0_Head_Only','Male_Peasant_Arms']} for n in targets if 'cloak' in n},'pure_left_hand':{n:len(hand.overlap(trees[n])) for n in targets},'pure_right_hand':{n:len(right_hand.overlap(trees[n])) for n in targets+[board.name]}}
 record['weapon_shield']={n:len(trees[weapon.name].overlap(trees[n])) for n in [board.name]+decor}
 record['shield_decoration']={n:{t:len(trees[n].overlap(trees[t])) for t in targets+['Male_Peasant_Arms']} for n in decor}
 record['forearm_body']={}
 for side in 'lr':
  fv=[];ft=[]
  for objname in ['Male_Peasant_Arms','Varangian_Armour_BG']:
   obj=bpy.data.objects[objname];ov,ot,ow=surf[objname];lowergroups={g.index for g in obj.vertex_groups if g.name=='lowerarm_'+side};ids={i for i,weights in enumerate(ow) if sum(weights.get(g,0) for g in lowergroups)>.75};tris=[tri for tri in ot if all(i in ids for i in tri)];offset=len(fv);fv+=ov;ft += [tuple(i+offset for i in tri) for tri in tris]
  assert len(ft)>100,(side,len(ft));tree=BVHTree.FromPolygons(fv,ft,all_triangles=True);record['forearm_body'][side]={n:len(tree.overlap(trees[n])) for n in ['Varangian_Armour_Torso','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle']}
  torso_v,torso_t,torso_w=surf['Varangian_Armour_Torso'];obj=bpy.data.objects['Varangian_Armour_Torso'];gmap={g.index:g.name for g in obj.vertex_groups};armgroups={g for g,n in gmap.items() if n.endswith('_'+side) and n.startswith(('upperarm','lowerarm','hand','clavicle'))};sleeve_ids=[j for j,tri in enumerate(torso_t) if min(sum(torso_w[i].get(g,0) for g in armgroups) for i in tri)>.85];body_tris=[tri for j,tri in enumerate(torso_t) if j not in set(sleeve_ids)];assert body_tris and sleeve_ids
  record.setdefault('forearm_true_body',{})[side]=len(tree.overlap(BVHTree.FromPolygons(torso_v,body_tris,all_triangles=True)))
  record.setdefault('forearm_sleeve_layer',{})[side]=len(tree.overlap(BVHTree.FromPolygons(torso_v,[torso_t[j] for j in sleeve_ids],all_triangles=True)))
 return record,surf
def legs_crossing():
 obj=bpy.data.objects['Varangian_Armour_BG'];v,t,w=surface(obj);g={q.index:q.name for q in obj.vertex_groups};trees={};counts={}
 for side in 'lr':
  ids={i for i,weights in enumerate(w) if sum(value for group,value in weights.items() if g[group].endswith('_'+side) and g[group].startswith(('thigh','calf','foot','ball')))>.85};tri=[q for q in t if all(i in ids for i in q)];assert len(tri)>100,(side,len(tri));trees[side]=BVHTree.FromPolygons(v,tri,all_triangles=True);counts[side]=len(tri)
 return {'left_right_pairs':len(trees['l'].overlap(trees['r'])),'selected_triangles':counts}
source_leg_crossing=legs_crossing();baseline,_=contacts();boardname=board.name;weaponname=weapon.name;source_timeline={};source_upper={};source_props={};upper_names=['pelvis','spine_01','spine_02','spine_03','Head','clavicle_l','clavicle_r','upperarm_l','upperarm_r','lowerarm_l','lowerarm_r','hand_l','hand_r'];prop_names=[weapon.name,board.name]+list(cm)+hardware
for j in range(181):
 sf=j/2;sc.frame_set(int(sf),subframe=sf%1);bpy.context.view_layer.update();source_timeline[sf]={b.name:b.matrix_basis.copy() for b in rig.pose.bones};source_upper[sf]={n:(rig.matrix_world@rig.pose.bones[n].matrix).copy() for n in upper_names};source_props[sf]={n:bpy.data.objects[n].matrix_world.copy() for n in prop_names}
sc.frame_set(0);bpy.context.view_layer.update();(O/'source_preservation_a.json').write_text(json.dumps({'source_sha256':sha(S),'mesh_signatures':assets,'images':images,'materials':materials,'pure_hand_counts':{s:len(i) for s,i in indices.items()},'baseline_contacts_frame0':baseline},indent=2)+'\n');sc,rig=scene(C);board=bpy.data.objects[boardname];weapon=bpy.data.objects[weaponname];arms=bpy.data.objects['Male_Peasant_Arms'];fail=[]
def demand(ok,message):
 if not ok and message not in fail:fail.append(message)
demand(assets=={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH' and o.name not in build['new_control_shapes']},'Mesh/UV/weights/masks/material slots/shape payload/visibility changed');demand(images=={im.name:image_signature(im) for im in bpy.data.images},'Image dimensions/packed payload changed');demand(materials=={m.name:material_signature(m) for m in bpy.data.materials},'Material nodes/defaults/links changed');demand(modes=={n:rig.pose.bones[n].rotation_mode for n in modes},'Rig modes changed');demand(parents=={n:rig.data.bones[n].parent.name if rig.data.bones[n].parent else None for n in parents},'Native hierarchy changed');demand(max(md(rest[n],rig.data.bones[n].matrix_local) for n in rest)<1e-6,'Rest changed')
patch=read(O/build['fitting_report']);ob=bpy.data.objects[patch['mesh']];key=ob.data.shape_keys.key_blocks[patch['new_shape_key']];basis_key=ob.data.shape_keys.key_blocks[0];demand(key.value==1,'Sleeve fitting disabled');demand(max((p.co-v.co).length for p,v in zip(basis_key.data,ob.data.vertices))<1e-6,'New fitting basis changed original vertices')
for i,p in enumerate(key.data):
 expected=Vector(patch['local_delta'].get(str(i),(0,0,0)));demand((p.co-basis_key.data[i].co-expected).length<2e-6,'Sleeve fitting escaped recorded support')
demand(patch['support_vertices']<900 and patch['maximum_world_displacement_m']<=.052001,'Sleeve fit exceeds predeclared bounds')
rows=[];lastq=None;seam0=None;maxima={}
def flattened(x,path=''):
 for k,v in x.items():
  if isinstance(v,dict):yield from flattened(v,path+'/'+k)
  else:yield path+'/'+k,v
baseflat=dict(flattened(baseline));sourcehead=(rig.matrix_world@rig.pose.bones['Head'].matrix).translation.copy()
for i in range(181):
 f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 protected_timeline_error=max(md(source_timeline[f][b.name],b.matrix_basis) for b in rig.pose.bones if b.name in source_timeline[f] and b.name not in allowed);demand(protected_timeline_error<3e-6,'Undeclared source motion channels changed');axis=(weapon.matrix_world.to_3x3()@Vector(build['weapon_local_axis'])).normalized();elevation=math.degrees(math.asin(max(-1,min(1,axis.z))));demand(60<=elevation<=78,'Sword does not point up');tip=weapon.matrix_world@Vector(build['local_tip']);hilt=weapon.matrix_world@Vector(build['local_hilt_end']);demand(tip.z-hilt.z>.7,'Actual sword tip not clearly above hilt')
 for setup in fit['native'].values():controls.validate(rig,setup['setup'])
 pe=max(md(source_timeline[f][n],rig.pose.bones[n].matrix_basis) for n in protected);demand(pe<3e-6,'Protected wrists/digits/root/undeclared leg channels changed');transform=max(max((b.location-basis[b.name].translation).length,(b.scale-basis[b.name].to_scale()).length) for b in rig.pose.bones if b.name in basis and b.name not in build['allowed_translation_changes']);demand(transform<3e-6,'Joint translation or scale changed')
 se=md((rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix).inverted()@board.matrix_world,sm);we=md((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world,wm);he=max(md(board.matrix_world.inverted()@bpy.data.objects[n].matrix_world,hm[n]) for n in hardware);ce=max(md((rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@bpy.data.objects[n].matrix_world,cm[n]) for n in cm);demand(max(se,we,he,ce)<2e-5,'Prop/grip/cloth fitted attachment drift')
 elbow_geometry=geometry.elbow_report(rig);guard_observation=arm.validate(rig,profile,elbow_geometry);style=guard_style.validate(rig,weapon,build)
 upper_error=max(md(source_upper[f][n],rig.matrix_world@rig.pose.bones[n].matrix) for n in upper_names);props_error=max(md(source_props[f][n],bpy.data.objects[n].matrix_world) for n in prop_names);demand(upper_error<3e-6,'Protected upper body world pose changed');demand(props_error<3e-6,'Accepted sword/shield/cloth world transforms changed');demand((rig.matrix_world@rig.pose.bones['foot_r'].matrix).translation.y<(rig.matrix_world@rig.pose.bones['foot_l'].matrix).translation.y-.15,'Right foot is not forward of left');leg_crossing=legs_crossing();demand(leg_crossing['left_right_pairs']<=source_leg_crossing['left_right_pairs'],'New left/right leg surface crossings');actual,surfs=contacts();v,t,w=surfs['Male_Peasant_Arms'];skinerr={s:float(np.max(np.linalg.norm(np.array([(rig.matrix_world@rig.pose.bones['hand_'+s].matrix).inverted()@v[j] for j in indices[s]])-skin[s],axis=1))) for s in 'lr'};demand(max(skinerr.values())<5e-6,'Pure native fist skin distorted');drift=max(md(rig.matrix_world@rig.pose.bones['foot_'+s].matrix,feet0[s]) for s in 'lr');demand(drift<.0005,'Planted foot moved');bv,bt,bw=surfs['Varangian_Armour_BG'];minimum={s:min(bv[j].z for j in reg['all_ids']) for s,reg in soles.items()};demand(min(minimum.values())>-.004 and max(minimum.values())<.004,'Sole/floor contact changed')
 flat=dict(flattened(actual));increases={p:n for p,n in flat.items() if n>baseflat[p]}
 # Every newly fitted hardware surface and protected hand/board must stay clear.
 for p,n in flat.items():
  maxima[p]=max(maxima.get(p,0),n)
  if p.startswith('/forearm_body/') and p.endswith('/Varangian_Armour_Torso'):continue
  if p.startswith('/forearm_sleeve_layer/'):continue
  if n>baseflat[p]:demand(False,'Contact increase '+p)
 qs={b.name:b.matrix.to_quaternion() for b in rig.pose.bones};step=max(math.degrees(2*math.acos(min(1.,max(0.,abs(lastq[n].normalized().dot(q.normalized())))))) for n,q in qs.items()) if lastq else 0;lastq={n:q.copy() for n,q in qs.items()};demand(step<6,'Half-frame discontinuity above6deg')
 arm_metrics={}
 for side in 'lr':
  elbow=rig.matrix_world@rig.pose.bones['lowerarm_'+side].head;wrist=rig.matrix_world@rig.pose.bones['hand_'+side].head;shoulder=rig.matrix_world@rig.pose.bones['upperarm_'+side].head;flex=math.degrees((elbow-shoulder).angle(wrist-elbow));u=(rig.matrix_world@rig.pose.bones['upperarm_'+side].matrix).to_3x3();hn=(elbow-shoulder).cross(wrist-elbow).normalized();hinge=math.degrees(hn.angle((u@hinges[side]).normalized()));demand(hinge<1,'Source calibrated elbow plane changed '+side);arm_metrics[side]={'hinge_error_deg':hinge,'flex_deg':flex,'elbow_above_shoulder_m':elbow.z-shoulder.z,'wrist_z':wrist.z};demand(5<flex<130,'Elbow geometric flex outside5..130deg '+side);demand(elbow.z<shoulder.z,'Elbow above shoulder '+side)
 elbow=rig.matrix_world@rig.pose.bones['lowerarm_r'].head;wrist=rig.matrix_world@rig.pose.bones['hand_r'].head;flex=arm_metrics['r']['flex_deg']
 demand(arm_metrics['r']['wrist_z']>1.05,'Sword wrist below readied guard');demand(arm_metrics['l']['wrist_z']>.95,'Shield wrist below readied guard')
 if seam0 is None:seam0={b.name:b.matrix.copy() for b in rig.pose.bones}
 rows.append({'frame':f,'leg_surface_crossings':leg_crossing,'protected_upper_world_error':upper_error,'protected_prop_world_error':props_error,'protected_timeline_error':protected_timeline_error,'sword_elevation_deg':elevation,'actual_tip':list(tip),'actual_hilt_end':list(hilt),'protected_basis_error':pe,'joint_translation_scale_error':transform,'pure_hand_skin_error_m':skinerr,'weapon_mount_error':we,'shield_mount_error':se,'hardware_mount_error':he,'cloak_chest_mount_error':ce,'foot_matrix_drift':drift,'minimum_sole_z':minimum,'elbow_geometric_flex_deg':flex,'both_arms':arm_metrics,'max_adjacent_world_bone_step_deg':step,'wrist_world':list(wrist),'shield_world':list(board.matrix_world.translation),'controls':guard_observation,'guard_style':style,'mixed_elbow_geometry':elbow_geometry,'contacts':actual,'contact_increases':increases})
 if i%24==0:print('WEIGHTED_SAVED_CHECK',f,len(fail),flush=True)
seam=max(md(seam0[b.name],b.matrix) for b in rig.pose.bones);demand(seam<3e-6,'Complete evaluated loop seam changed');r={'state':'CHECK_FAILED' if fail else 'COMPLETE_NATIVE_CHECKS_AUTHOR_MOTION_PENDING','candidate':C.name,'candidate_sha256':sha(C),'source':S.relative_to(R).as_posix(),'source_sha256':sha(S),'frames':[0,90],'fps':30,'native_unique_frames':90,'sampled_poses':181,'failures':fail,'source_contacts':baseline,'maximum_contacts':maxima,'mesh_count':len(assets),'material_count':len(materials),'image_count':len(images),'pure_hand_vertex_counts':{s:len(j) for s,j in indices.items()},'loop_seam_error':seam,'wrist_z_excursion_m':max(x['wrist_world'][2] for x in rows)-min(x['wrist_world'][2] for x in rows),'rows':rows,'limits':['Actual saved geometry at181 half-frame samples, named triangle surface crossings only; containment and continuous collisions untested.','Native shoulder swing-cone drivers, elbow hinge, measured forearm roll and fixed transform guards checked at181 saved poses. Original hand/wrist/fist and undeclared channels retained; Only six leg posture controls changed; upper body and sword/shield/cloth world transforms source-exact within3e-6 at181 samples. Local alert limits are not clinical universal ROM.','Inherited source C cuff-sleeve pairs are intentional arm garment layering. All raw pairs still disclosed; fixed >.85 same-side arm skin separates sleeve from true torso. True-body and all other nonlayered contacts keep source-relative rejection. No general penetration-depth/containment claim.','Inherited R4 C armpit corrective unchanged; no new garment key, original geometry/weights/keys retained. Inherited kinematic fitted cloak entirely retained from G; original collar/back seam/source payload retained. No new Cloth solve.','Shader node topology/defaults/links and packed image payload protected; no independent all shader-property serializer.','Preview only; motion author review and all game work pending.']};(O/'manifest_a.json').write_text(json.dumps(r,indent=2)+'\n');assert sha(S)==build['source_sha256'];print('WEIGHTED_CHECK_RESULT',json.dumps({'failures':fail,'wrist_z_excursion_m':r['wrist_z_excursion_m'],'seam_error':seam,'hand_counts':r['pure_hand_vertex_counts']}),flush=True)
if fail:raise RuntimeError('Saved action failed; preserve manifest and candidate before repair')
