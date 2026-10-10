"""Scoped additive trunk/head stabilization on the complete original R75 gallop."""
from pathlib import Path
import json,sys,math,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text(encoding='utf-8'));O=Path(I['output'])
sys.path.insert(0,str(H.parent/'design_r75'));import gallop as old
CHAIN={'spine_01':.38,'spine_02':.24,'spine_03':.13,'neck_01':.12}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
err=old.matrix_error
def pitch(m):
 up=m.to_3x3().col[2].normalized();return math.atan2(-up.y,up.z)
def rotation_signature(rig):
 return {b.name:{'parent':b.parent.name if b.parent else None,'rest':[list(r) for r in b.bone.matrix_local],'length':b.bone.length,'rotation_mode':b.rotation_mode,'constraints':[(c.name,c.type,c.mute,c.influence) for c in b.constraints]} for b in rig.pose.bones}
def prepare():
 assert sha(I['source_scene'])==I['source_scene_sha256'];bpy.ops.wm.open_mainfile(filepath=I['source_scene']);s=bpy.context.scene
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42'];saber=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
 original_actions={o.name:o.animation_data.action for o in [rig,lance,saber]}
 for a in bpy.data.actions:a.use_fake_user=True
 for m in bpy.data.materials:m.use_fake_user=True
 raw_meshes={o.name:old.c.mesh_hash(o) for o in s.objects if o.type=='MESH'};materials={m.name:old.c.material_hash(m) for m in bpy.data.materials}
 native_guard=json.loads(rig['cataphract_arm_guard_setup']);anatomy=rotation_signature(rig)
 assert all(not rig.pose.bones[n].constraints for n in CHAIN)
 fingers=[b.name for b in rig.pose.bones if any(t in b.name.lower() for t in ['thumb','index','middle','ring','pinky','finger'])];assert len(fingers)==40
 source_samples=[]
 for phase in np.arange(0,32.5,.5):
  s.frame_set(int(phase)+1,subframe=float(phase%1));bpy.context.view_layer.update()
  source_samples.append({'phase':float(phase),'bases':{b.name:b.matrix_basis.copy() for b in rig.pose.bones},'world':rig.matrix_world.copy(),'head':rig.matrix_world@rig.pose.bones['Head'].matrix,'pelvis':rig.matrix_world@rig.pose.bones['pelvis'].matrix,'horse':horse.matrix_world.copy(),'horse_bases':{b.name:b.matrix_basis.copy() for b in horse.pose.bones},'lance':lance.matrix_world.copy(),'saber':saber.matrix_world.copy()})
 mean_pitch=sum(pitch(z['world']) for z in source_samples[:-1])/64
 first=source_samples[0];s.frame_set(1);bpy.context.view_layer.update()
 lance_rel=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@lance.matrix_world
 saber_rel=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).inverted()@saber.matrix_world
 # Complete source chain/actions remain separate and untouched.
 for o in [rig,lance,saber]:o.animation_data.action=None
 x=locals();return x
def pose(x,z,gain=1):
 s=x['s'];rig=x['rig'];lance=x['lance'];saber=x['saber'];phase=z['phase'];s.frame_set(int(phase)+1,subframe=phase%1)
 for o in [rig,lance,saber]:o.animation_data.action=None
 rig.matrix_world=z['world']
 for n,m in z['bases'].items():rig.pose.bones[n].matrix_basis=m
 bpy.context.view_layer.update()
 angle=-(pitch(z['world'])-x['mean_pitch'])*gain
 assert abs(math.degrees(angle))<10
 for n,weight in CHAIN.items():
  pb=rig.pose.bones[n];axis=rig.matrix_world.to_quaternion().inverted()@Vector((1,0,0));q=Quaternion(axis,angle*weight)
  # Rotate the intact segment about its anatomical joint; no joint translation,
  # stretch, direct wrist/finger edit, or detached upper-body transform.
  loc,rot,scale=pb.matrix.decompose();pb.matrix=Matrix.LocRotScale(loc,q@rot,scale);bpy.context.view_layer.update()
 hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix;hip=rig.matrix_world@rig.pose.bones['pelvis'].matrix
 lance.matrix_world=hand@x['lance_rel'];saber.matrix_world=hip@x['saber_rel'];bpy.context.view_layer.update()
 old.controls.validate(rig,x['native_guard'])
 assert err(rig.matrix_world,z['world'])<2e-6
 assert err(hip,z['pelvis'])<2e-6,'Hip detached from source saddle'
 assert max(err(rig.pose.bones[n].matrix_basis,m) for n,m in z['bases'].items() if n not in CHAIN)<2e-6,'Unowned bone changed'
 for n in CHAIN:
  before=z['bases'][n].decompose();after=rig.pose.bones[n].matrix_basis.decompose()
  assert err(before[0],after[0])<2e-6 and err(before[2],after[2])<2e-6,(n,'stretch or translation')
 return {'phase':phase,'counter_pitch_deg':math.degrees(angle),'head_position':list((rig.matrix_world@rig.pose.bones['Head'].matrix).translation),'head_pitch_deg':math.degrees(pitch(rig.matrix_world@rig.pose.bones['Head'].matrix)),'source_head_position':list(z['head'].translation),'source_head_pitch_deg':math.degrees(pitch(z['head']))}
def check(x,z,apply=True):
 row=pose(x,z) if apply else {'phase':z['phase']}
 rig=x['rig'];row['hip_error']=err(rig.matrix_world@rig.pose.bones['pelvis'].matrix,z['pelvis'])
 row['protected_bone_error']=max(err(rig.pose.bones[n].matrix_basis,m) for n,m in z['bases'].items() if n not in CHAIN)
 row['grip_mount_error']=err((rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@x['lance'].matrix_world,x['lance_rel'])
 # Actual production equipped contact checker, unchanged thresholds.
 ctx={'scene':x['s'],'rig':rig,'lance':x['lance'],'base':z['bases'],'fingers':x['fingers'],'native_guard':x['native_guard']}
 row['equipped']=old.check(ctx,z['phase'],apply_pose=False)
 row['failed']=bool(row['equipped']['failed'] or max(row['hip_error'],row['protected_bone_error'],row['grip_mount_error'])>2e-5)
 return row
def metrics(rows):
 a=np.array([r['head_position'] for r in rows]);b=np.array([r['source_head_position'] for r in rows]);
 return {'candidate_head_AP_range_m':float(np.ptp(a[:,1])),'source_head_AP_range_m':float(np.ptp(b[:,1])),'candidate_head_pitch_range_deg':float(np.ptp([r['head_pitch_deg'] for r in rows])),'source_head_pitch_range_deg':float(np.ptp([r['source_head_pitch_deg'] for r in rows]))}
def main():
 x=prepare();rows=[]
 for z in x['source_samples'][::8]:
  r=check(x,z);rows.append(r);print('## stabilized probe',z['phase'],'failed',r['failed'],flush=True)
 (H/'probe.json').write_text(json.dumps({'checks':rows,'failed':[r for r in rows if r['failed']],'metrics':metrics(rows)},indent=2),encoding='utf-8');assert not any(r['failed'] for r in rows)
 cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));old.rs.setup_render(cfg,6);old.rs.setup_lights(cfg,'hoplite-b');x['s'].render.threads=2
 cam=old.gk.ensure_camera('Mameluke_R76_Absorbed_Gallop')
 for z in x['source_samples'][::16]:
  pose(x,z);old.gk.aim_camera(cam,(-.1,-.35,1.4),(1,0,-.20),5.5);old.gk.render_png(cam,O/'probe'/f"side_{int(z['phase']):02d}.png",(640,640))
 print('## complete probe metrics',metrics(rows),flush=True)
if __name__=='__main__':main()
