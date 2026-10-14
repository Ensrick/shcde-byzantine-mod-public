"""Scoped correction of complete R106: four native controls + rigid saber only."""
from pathlib import Path
import sys,json,math,bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm,fit_clearance as fc
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r107');O.mkdir(parents=True,exist_ok=True);out=O/'Mameluke_R107_Forward_Wrist_Rest.blend';assert not out.exists()
x=arm.open_source();neutral=x['neutral'];source=json.loads((H.parent/'design_r106/scene_receipt.json').read_text());assert arm.p.a.g.sha(source['scene'])==source['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=source['scene']);a=arm.p.a;N=arm.p.NAMES;rigs=N[:2];r=x['r']=bpy.data.objects[a.ACTOR];x['w']=bpy.data.objects[a.SWORD];x['sh']=bpy.data.objects[a.SHIELD];before=a.snapshot();phases=np.arange(1,289.1,.5);a.frame(1)
old={'forearm_roll_deg':math.degrees(r.pose.bones['CAT_R1_ARM_R_Twist'].rotation_euler.y),'wrist_roll_deg':math.degrees(r.pose.bones['CAT_R1_ARM_R_End'].rotation_euler.x),'shoulder_axial_deg':math.degrees(r.pose.bones['CAT_R1_ARM_R_Proximal'].rotation_euler.y)}
assert abs(old['forearm_roll_deg']-neutral['twist'])>50 and abs(old['wrist_roll_deg'])>10,'Failed old native mechanism must reproduce RED'
(H/'baseline_red.json').write_text(json.dumps({'source_sha256':source['scene_sha256'],'actual_failed_native':old,'required_original_forearm_roll_deg':neutral['twist'],'required_wrist_roll_deg':0,'required_original_shoulder_axial_deg':neutral['proximal'][1],'pass':False,'finding':'Original R106 native fails current explicit no axial twist/no wrist roll correction; former generic native-limit check could not detect wrong movement.'},indent=2),encoding='utf-8')
names={n:list(bpy.data.objects[n].pose.bones.keys()) for n in rigs};raw=[]
for phase in phases:
 a.frame(float(phase));raw.append({'basis':{n:np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones],np.float32) for n in rigs},'world':{n:np.array(bpy.data.objects[n].matrix_world,np.float32) for n in N}})
actor_action=r.animation_data.action.copy();actor_action.name='Mameluke_R107_Forward_Wrist_Rest_Actor';actor_action.use_fake_user=True
controls=[x['profile']['controls'][k] for k in ['Proximal','Hinge','Twist','End']];paths={'pose.bones['+json.dumps(n)+'].rotation_euler' for n in controls}
for curve in list(actor_action.fcurves):
 if curve.data_path in paths:actor_action.fcurves.remove(curve)
saber_action=bpy.data.actions.new('Mameluke_R107_Forward_Wrist_Rest_Saber');saber_action.use_fake_user=True;candidate={a.ACTOR:actor_action,a.SWORD:saber_action};scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=289;scene.render.fps=40;scene.render.fps_base=1
def smooth(q):q=max(0,min(1,q));return q*q*q*(q*(q*6-15)+10)
def requested(seconds):
 weight=smooth(seconds/.9)*(1-smooth((seconds-6.3)/.9));g=arm.p.glance(seconds*8/7.2)
 baseline=np.array([neutral['proximal'][0],neutral['proximal'][2],x['profile']['rest_flex_deg']+23.062000543859238,0]);rest=np.array([max(0,-g)*5,-26,10,15]);return baseline*(1-weight)+rest*weight,weight
scope=fc.c.install_cuff_scope();rows=[];expected=[];previous={}
for i,(phase,original) in enumerate(zip(phases,raw)):
 for n in candidate:bpy.data.objects[n].animation_data.action=None
 a.frame(float(phase))
 for name,m in zip(names[a.ACTOR],original['basis'][a.ACTOR]):r.pose.bones[name].matrix_basis=Matrix(m)
 r.matrix_world=Matrix(original['world'][a.ACTOR]);bpy.context.view_layer.update();seconds=(float(phase)-1)/40;values,weight=requested(seconds);data=arm.set_arm(x,values);a.controls.validate(r,x['profile'])
 assert abs(data['twist_deg']-neutral['twist'])<1e-4 and abs(data['wrist_deg'][0])<1e-4 and abs(data['wrist_deg'][1])<1e-4
 assert abs(math.degrees(r.pose.bones['CAT_R1_ARM_R_Proximal'].rotation_euler.y)-neutral['proximal'][1])<1e-4
 unchanged=max(a.err(b.matrix_basis,original['basis'][a.ACTOR][j]) for j,b in enumerate(r.pose.bones) if b.name not in controls);assert unchanged<2e-5
 assert max(a.err(b.location,Matrix(original['basis'][a.ACTOR][j]).translation) for j,b in enumerate(r.pose.bones))<2e-5
 assert max(a.err(b.scale,Matrix(original['basis'][a.ACTOR][j]).decompose()[2]) for j,b in enumerate(r.pose.bones))<2e-5
 assert max(a.err(bpy.data.objects[n].matrix_world,original['world'][n]) for n in [a.ACTOR,a.HORSE,a.SHIELD])<2e-5
 row={'frame':float(phase),'rest_weight':float(weight),'controls':values.tolist(),'unchanged_body_finger_basis_error':unchanged,'actual_forearm_roll_deg':data['twist_deg'],'wrist_forward_hinge_deg':data['wrist_deg'][2],'wrist_roll_deg':data['wrist_deg'][0],'saber_floor_m':float(a.surface(x['w'])[:,2].min())};assert row['saber_floor_m']>.02
 if i%16==0:
  row['cuff_contacts']=fc.c.cuff_contacts(scope);assert row['cuff_contacts'][fc.c.f.CUFF]['crossings']==0,('New metal cuff/hand collision',row)
 if i%32==0:
  row['saber_contacts']=fc.c.saber_contacts(x);row['hand_gear_contacts']=fc.hand_gear();assert not row['hand_gear_contacts'] and all(z['intentional_original_hand_grip'] for z in row['saber_contacts']),('New saber/hand gear collision',row)
 expected.append({'basis':{n:np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones],np.float32) for n in rigs},'posed':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones],np.float32) for n in rigs},'world':{n:np.array(bpy.data.objects[n].matrix_world,np.float32) for n in N}});rows.append(row)
 r.animation_data.action=actor_action
 for n in controls:r.pose.bones[n].keyframe_insert('rotation_euler',frame=float(phase))
 x['w'].animation_data.action=saber_action;a.key(x['w'],float(phase),previous)
 if i%96==0:print('## corrected complete source action',phase,weight,flush=True)
fc.c.remove_cuff_scope(scope)
for action in [actor_action,saber_action]:
 for curve in action.fcurves:
  if action==saber_action or curve.data_path in paths:
   for key in curve.keyframe_points:key.interpolation='LINEAR'
seam=max(a.err(expected[0][field][n],expected[-1][field][n]) for field in ['basis','posed','world'] for n in expected[0][field]);assert seam<2e-5
protected=a.verify_protected(before);a.frame(1);scene['Mameluke_R107_scope']='Correction: original forearm/shoulder axial fixed; arm by side, one measured forward wrist hinge during paused looks. Source horse/head/body/left shield retained.';scene['Mameluke_R107_author_review']='pending';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True);digest=a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));x['r']=r=bpy.data.objects[a.ACTOR];x['w']=bpy.data.objects[a.SWORD];x['sh']=bpy.data.objects[a.SHIELD];scope=fc.c.install_cuff_scope();replay=[]
for i,(phase,want) in enumerate(zip(phases,expected)):
 a.frame(float(phase));entry={'frame':float(phase),'basis_error':max(a.err(np.array([b.matrix_basis for b in bpy.data.objects[n].pose.bones]),want['basis'][n]) for n in rigs),'posed_error':max(a.err(np.array([b.matrix for b in bpy.data.objects[n].pose.bones]),want['posed'][n]) for n in rigs),'world_error':max(a.err(bpy.data.objects[n].matrix_world,want['world'][n]) for n in N),'original_grip_socket_error':a.err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@x['w'].matrix_world,x['mount'])};assert max(v for k,v in entry.items() if k!='frame')<2e-5
 a.controls.validate(r,x['profile']);assert abs(math.degrees(r.pose.bones['CAT_R1_ARM_R_Twist'].rotation_euler.y)-neutral['twist'])<1e-4;assert abs(r.pose.bones['CAT_R1_ARM_R_End'].rotation_euler.x)<2e-6 and abs(r.pose.bones['CAT_R1_ARM_R_End'].rotation_euler.y)<2e-6
 if i%16==0:
  entry['cuff_contacts']=fc.c.cuff_contacts(scope);assert entry['cuff_contacts'][fc.c.f.CUFF]['crossings']==0
 if i%32==0:
  entry['saber_contacts']=fc.c.saber_contacts(x);entry['hand_gear_contacts']=fc.hand_gear();assert not entry['hand_gear_contacts'] and all(z['intentional_original_hand_grip'] for z in entry['saber_contacts'])
 replay.append(entry)
 if i%96==0:print('## reopened corrected action',phase,flush=True)
fc.c.remove_cuff_scope(scope);a.verify_protected(before);assert a.g.sha(source['scene'])==source['scene_sha256']
(H/'scene_receipt.json').write_text(json.dumps({'scene':str(out),'scene_sha256':digest,'appearance_source':{'scene':source['scene'],'sha256':source['scene_sha256']},'approved_appearance_authority':'../design_r103/AUTHOR_APPROVAL_2026-10-13.json','motion_source':{'scene':source['scene'],'sha256':source['scene_sha256'],'scope':'Complete R106 paused looking-around body/head/horse and left shield preserved; rejected right arm replaced only.'},'frames':[1,289],'fps':40,'duration_seconds':7.2,'protected':protected,'source_original_forearm_roll_deg':neutral['twist'],'source_original_shoulder_axial_deg':neutral['proximal'][1],'actual_wrist_axis':'Single EndZ forward blade-pitch hinge measured by native probes; EndX/Y fixed0, forearm axial unchanged. Coordinate names do not substitute for actual geometry.','sequence':'Ease arm down0–.9s; hold beside hip through both source side looks with brief neutral pause; ease back6.3–7.2s. Up to5deg shoulder fore/aft countertravel during left look avoids quiver; no added axial roll.','loop_basis_posed_world_error':seam,'candidate_checks':rows,'saved_reopened_checks':replay,'author_review':'pending','installed':False,'limits':'577 half-frame candidate/reopened pose checks;37 fixed-cuff face and19 full saber/hand-vs-quiver/arrow samples per pass. Inherited lining and underarm remain open; not continuous/all-body contact or game acceptance. Original R104/R105 and rejected R106 are retained.'},indent=2),encoding='utf-8');print('## complete corrected native verified',digest,flush=True)
