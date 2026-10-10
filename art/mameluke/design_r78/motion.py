"""Local attentive posture on the entire protected mounted relaxed loop."""
from pathlib import Path
import json,sys,math,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output'])
sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
sha=old.sha;err=old.matrix_error
TORSO={'spine_01':-4,'spine_02':-3,'spine_03':3,'neck_01':-2}
ARMS={'MAM_R19_ARM_L_Hinge':18,'CAT_R1_ARM_R_Hinge':12}
EDIT=set(TORSO)|set(ARMS)
def signature(rig):
 return {b.name:{'parent':b.parent.name if b.parent else None,'rest':[list(r) for r in b.bone.matrix_local],'length':b.bone.length,'mode':b.rotation_mode,'constraints':[(c.name,c.type,c.mute,c.influence,{a:getattr(c,a) for a in ['min_x','min_y','min_z','max_x','max_y','max_z','owner_space','target_space','subtarget'] if hasattr(c,a)}) for c in b.constraints]} for b in rig.pose.bones}
def prepare():
 assert sha(I['source_scene'])==I['source_scene_sha256']
 assert sha(I['attentive_posture_reference'])==I['attentive_posture_reference_sha256']
 for p,h in I['dependency_hashes'].items():assert sha(p)==h,p
 bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
 native_guard=json.loads(rig['cataphract_arm_guard_setup']);anatomy=signature(rig)
 assert lance.hide_render and not saber.hide_render,'Wrong equipped loadout'
 prop_states={o.name:{'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]} for o in s.objects if o.type in ['MESH','CURVE']}
 for ac in bpy.data.actions:ac.use_fake_user=True
 for m in bpy.data.materials:m.use_fake_user=True
 original_actions={o.name:o.animation_data.action for o in [rig,lance,saber]}
 fingers=[b.name for b in rig.pose.bones if any(t in b.name.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
 source=[]
 for f in np.arange(0,144.5,.5):
  frame=float(f)+1;s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update()
  source.append({'phase':float(f),'bases':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'world':rig.matrix_world.copy(),'horse_world':horse.matrix_world.copy(),'horse_bases':{b.name:b.matrix_basis.copy() for b in horse.pose.bones},'pelvis':rig.matrix_world@rig.pose.bones['pelvis'].matrix,'lance':lance.matrix_world.copy(),'saber':saber.matrix_world.copy()})
 s.frame_set(1);bpy.context.view_layer.update();lance_rel=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@lance.matrix_world;saber_rel=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@saber.matrix_world
 for o in [rig,lance,saber]:o.animation_data.action=None
 return locals()
def pose(x,z):
 s=x['s'];rig=x['rig'];frame=z['phase']+1;s.frame_set(int(frame),subframe=frame%1)
 for o in [rig,x['lance'],x['saber']]:o.animation_data.action=None
 rig.matrix_world=z['world']
 for n,m in z['bases'].items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
 # Whole torso about native fixed-length joints, with no root/hip movement.
 for n,angle in TORSO.items():
  pb=rig.pose.bones[n];loc,q,scale=pb.matrix.decompose();axis=rig.matrix_world.to_quaternion().inverted()@Vector((1,0,0));pb.matrix=Matrix.LocRotScale(loc,Quaternion(axis,math.radians(angle))@q,scale);bpy.context.view_layer.update()
 # Native elbow hinge carries the complete forearm/fist/shield or saber.
 for n,angle in ARMS.items():rig.pose.bones[n].rotation_euler.x+=math.radians(angle)
 bpy.context.view_layer.update()
 x['lance'].matrix_world=z['lance'];x['saber'].matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@x['saber_rel'];bpy.context.view_layer.update()
 return {'phase':z['phase']}
def check(x,z,apply=True):
 row=pose(x,z) if apply else {'phase':z['phase']};rig=x['rig'];old.controls.validate(rig,x['native_guard']);row['guard']=old.guard.inspect(rig)
 row['protected_basis_error']=max(err(rig.pose.bones[n].matrix_basis,m) for n,m in z['bases'].items() if n not in EDIT)
 row['hip_error']=err(rig.matrix_world@rig.pose.bones['pelvis'].matrix,z['pelvis']);row['horse_basis_error']=max(err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items())
 row['palm_mount_error']=err((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@x['saber'].matrix_world,x['saber_rel'])
 # Native BOTH-arm requested angles must actually be inside the original limits,
 # rather than appearing valid because Blender clamps an unsafe request.
 for b in rig.pose.bones:
  if 'ARM_L_' not in b.name and 'ARM_R_' not in b.name:continue
  for c in b.constraints:
   if c.type!='LIMIT_ROTATION':continue
   for j,axis in enumerate('xyz'):
    if getattr(c,'use_limit_'+axis):assert getattr(c,'min_'+axis)-2e-6<=b.rotation_euler[j]<=getattr(c,'max_'+axis)+2e-6,(b.name,axis,'native limit exceeded')
 for n in EDIT:
  a=z['bases'][n].decompose();b=rig.pose.bones[n].matrix_basis.decompose();assert err(a[0],b[0])<2e-5 and err(a[2],b[2])<2e-5,(n,'translated or stretched')
 # Use existing actual equipped saber surface/floor/grip audit unchanged.
 base={n:rig.pose.bones[n].matrix_basis.copy() for n in rig.pose.bones.keys()};seat=(x['horse'].matrix_world@x['horse'].pose.bones['Torso2'].matrix)
 ctx={'scene':x['s'],'rig':rig,'horse':x['horse'],'saber':x['saber'],'lance':x['lance'],'loadout':'saber','native_guard':x['native_guard'],'selected':[],'base':base,'horse0':seat,'rig0':rig.matrix_world.copy(),'grip':Vector(json.loads((H.parent/'design_r2/manifest.json').read_text(encoding='utf-8'))['sabre_grip_local'])}
 row['equipped']=old.check(ctx,z['phase'],apply_pose=False)
 row['failed']=bool(row['guard']['failures'] or row['equipped']['failed'] or max(row['protected_basis_error'],row['hip_error'],row['horse_basis_error'],row['palm_mount_error'])>2e-5)
 return row
def main():
 x=prepare();rows=[]
 for z in x['source'][::36]:
  r=check(x,z);rows.append(r);print('## attentive native probe',z['phase'],r['failed'],flush=True)
 (H/'probe.json').write_text(json.dumps({'checks':rows,'failed':[r for r in rows if r['failed']]},indent=2),encoding='utf-8');assert not any(r['failed'] for r in rows)
 cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');x['s'].render.threads=2
 cam=old.gk.ensure_camera('Mameluke_R78_Alert_Saber')
 for z in [x['source'][0],x['source'][144]]:
  pose(x,z)
  for v,d in [('game',(.65,1,-.57735)),('side',(1,0,-.20)),('front',(0,1,-.18))]:
   old.gk.aim_camera(cam,(0,0,1.5),d,4.9);old.gk.render_png(cam,O/'probe'/f'{v}_{int(z["phase"]):03d}.png',(640,640))
 print('## attentive complete probe ready',flush=True)
if __name__=='__main__':main()
