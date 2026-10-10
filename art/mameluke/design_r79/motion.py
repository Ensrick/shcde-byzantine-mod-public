"""Complete compatible mounted cheer, on the immutable current Mameluke."""
from pathlib import Path
import json,sys,math,importlib.util
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output'])
spec=importlib.util.spec_from_file_location('mam_r78_baseline',H.parent/'design_r78/motion.py');baseline=importlib.util.module_from_spec(spec);spec.loader.exec_module(baseline)
old=baseline.old;sha=old.sha;err=old.matrix_error;signature=baseline.signature
TORSO=['spine_01','spine_02','spine_03','neck_01','Head']
ARM=['CAT_R1_ARM_R_'+n for n in ['Proximal','Hinge','Twist','End']]
EDIT=set(TORSO+ARM)
def setframe(s,f):
 s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def prepare():
 for p,h in I['dependency_hashes'].items():assert sha(p)==h,p
 assert sha(I['source_scene'])==I['source_scene_sha256'] and sha(I['adaptation_scene'])==I['adaptation_scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=I['adaptation_scene']);s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 donor_rest={n:r.data.bones[n].matrix_local.copy() for n in EDIT}
 donor=[]
 for phase in np.arange(0,180.5,.5):
  setframe(s,float(phase));donor.append({'basis':{n:r.pose.bones[n].matrix_basis.copy() for n in TORSO},'controls':{n:r.pose.bones[n].rotation_euler.copy() for n in ARM}})
 bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
 for n,m in donor_rest.items():assert err(rig.data.bones[n].matrix_local,m)<2e-6,('incompatible donor bind',n)
 anatomy=signature(rig);native_guard=json.loads(rig['cataphract_arm_guard_setup']);assert lance.hide_render and not saber.hide_render
 prop_states={o.name:{'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'hide_render':o.hide_render,'modifiers':[(m.name,m.type,m.show_viewport,m.show_render) for m in o.modifiers]} for o in s.objects if o.type in ['MESH','CURVE']}
 original_actions={o.name:o.animation_data.action for o in s.objects if o.animation_data and o.animation_data.action}
 key_actions={o.name:o.data.shape_keys.animation_data.action for o in s.objects if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data and o.data.shape_keys.animation_data.action}
 for a in bpy.data.actions:a.use_fake_user=True
 for m in bpy.data.materials:m.use_fake_user=True
 fingers=[n for n in rig.pose.bones.keys() if any(t in n.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
 source=[]
 for phase in np.arange(0,180.5,.5):
  frame=float(phase)*.8+1;setframe(s,frame)
  source.append({'phase':float(phase),'frame':frame,'bases':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'controls':{n:rig.pose.bones[n].rotation_euler.copy() for n in ARM},'world':rig.matrix_world.copy(),'horse_world':horse.matrix_world.copy(),'horse_bases':{b.name:b.matrix_basis.copy() for b in horse.pose.bones},'pelvis':rig.matrix_world@rig.pose.bones['pelvis'].matrix,'lance':lance.matrix_world.copy(),'saber':saber.matrix_world.copy()})
 setframe(s,1);saber_rel=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@saber.matrix_world
 for ob in [rig,lance,saber]:ob.animation_data.action=None
 return locals()
def envelope(f):
 a=min(1,f/26);b=min(1,(180-f)/26);return a*a*(3-2*a)*b*b*(3-2*b)
def pose(x,z):
 setframe(x['s'],z['frame']);r=x['rig']
 for ob in [r,x['lance'],x['saber']]:ob.animation_data.action=None
 r.matrix_world=z['world']
 for n,m in z['bases'].items():r.pose.bones[n].matrix_basis=m
 d=x['donor'][round(z['phase']*2)];d0=x['donor'][0];w=envelope(z['phase'])
 for n in TORSO:
  # Rotation-only complete trunk/head deltas. No donor translation or scale.
  q=d['basis'][n].to_quaternion()@d0['basis'][n].to_quaternion().inverted();loc,orig,scale=z['bases'][n].decompose()
  r.pose.bones[n].matrix_basis=Matrix.LocRotScale(loc,q@orig,scale)
 for n in ARM:
  assert r.pose.bones[n].rotation_mode=='XYZ'
  r.pose.bones[n].rotation_euler=Vector(z['controls'][n]).lerp(Vector(d['controls'][n]),w)
 bpy.context.view_layer.update();x['lance'].matrix_world=z['lance'];x['saber'].matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@x['saber_rel'];bpy.context.view_layer.update()
def check(x,z,apply=True):
 if apply:pose(x,z)
 r=x['rig'];old.controls.validate(r,x['native_guard']);g=old.guard.inspect(r)
 failures=[f for f in g['failures'] if f!='rest elbow too high']
 errors={'protected_basis':max(err(r.pose.bones[n].matrix_basis,m) for n,m in z['bases'].items() if n not in EDIT),'pelvis':err(r.matrix_world@r.pose.bones['pelvis'].matrix,z['pelvis']),'horse_basis':max(err(x['horse'].pose.bones[n].matrix_basis,m) for n,m in z['horse_bases'].items()),'palm_mount':err((r.matrix_world@r.pose.bones['hand_r'].matrix).inverted()@x['saber'].matrix_world,x['saber_rel'])}
 for b in r.pose.bones:
  if 'ARM_L_' not in b.name and 'ARM_R_' not in b.name:continue
  for c in b.constraints:
   if c.type!='LIMIT_ROTATION':continue
   for j,axis in enumerate('xyz'):
    if getattr(c,'use_limit_'+axis):assert getattr(c,'min_'+axis)-2e-6<=b.rotation_euler[j]<=getattr(c,'max_'+axis)+2e-6,(b.name,axis,'native bound exceeded')
 for n in EDIT:
  a=z['bases'][n].decompose();b=r.pose.bones[n].matrix_basis.decompose();assert err(a[0],b[0])<2e-5 and err(a[2],b[2])<2e-5,(n,'translated/stretched')
 base={n:r.pose.bones[n].matrix_basis.copy() for n in r.pose.bones.keys()};seat=x['horse'].matrix_world@x['horse'].pose.bones['Torso2'].matrix
 ctx={'scene':x['s'],'rig':r,'horse':x['horse'],'saber':x['saber'],'lance':x['lance'],'loadout':'saber','native_guard':x['native_guard'],'selected':[],'base':base,'horse0':seat,'rig0':r.matrix_world.copy(),'grip':Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])}
 equipped=old.check(ctx,z['phase'],apply_pose=False)
 # The legacy check also folds the rest-only elbow-height condition into its
 # failed flag. Retain its raw result and derive the explicit cheer profile
 # from the same actual contacts, floor, preservation and non-style guard.
 contact_failed=bool(equipped['weapon_surface_crossings'] or equipped['weapon_floor_m']<-.002)
 return {'phase':z['phase'],'guard':g,'cheer_guard_failures':failures,'excluded_style_failures':[f for f in g['failures'] if f=='rest elbow too high'],'errors':errors,'equipped_raw':equipped,'failed':bool(failures or contact_failed or max(errors.values())>2e-5)}
def main():
 x=prepare();rows=[]
 for z in x['source'][::40]:
  row=check(x,z);rows.append(row);print('## cheer probe',z['phase'],row['failed'],row['cheer_guard_failures'],row['equipped_raw']['weapon_surface_crossings'],flush=True)
 (H/'probe.json').write_text(json.dumps({'checks':rows,'failed':[r for r in rows if r['failed']]},indent=2),encoding='utf-8');assert not any(r['failed'] for r in rows)
 cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');x['s'].render.threads=2;cam=old.gk.ensure_camera('Mameluke_R79_Cheer')
 for phase in [0,40,80,130,180]:
  pose(x,x['source'][phase*2])
  for v,d in [('game',(.65,1,-.57735)),('right',(1,0,-.25)),('front',(0,1,-.18))]:
   old.gk.aim_camera(cam,(0,0,1.5),d,4.9);old.gk.render_png(cam,O/'probe'/f'{v}_{phase:03d}.png',(640,640))
 print('## complete cheer probe ready',flush=True)
if __name__=='__main__':main()
