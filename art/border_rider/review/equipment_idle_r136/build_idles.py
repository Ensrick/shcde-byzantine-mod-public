"""Whole seated idle clip + approved lance grip; native, preview-only copies."""
import bpy,sys,json,hashlib
import numpy as np
from pathlib import Path
from mathutils import Matrix
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path.insert(0,str(R/'art/border_rider/candidates/shared_mount'))
import idle_relaxed_r111 as idle
import verify_rear_draw_r124 as protection
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
N=320;FPS=30

def main():
 s=idle.setup();sequence=[]
 for i in range(N+1):
  f=idle.lower(s,(i%N)*10.65/N)
  sequence.append(dict(basis=f['pose'].basis(),horse=f['horse_basis'],seat=f['pose'].head('pelvis').copy()))
 row=json.loads((O/'riding_native_receipt.json').read_text());source=R/row['candidate'];assert sha(source)==row['candidate_sha256']
 for name in ('relaxed','attentive'):
  bpy.ops.wm.open_mainfile(filepath=str(source));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
  rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];spear=bpy.data.objects['BR_Spear']
  before=protection.inventory();reference={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
  fingers={n:m for n,m in reference.items() if n.startswith(('index_','middle_','ring_','pinky_','thumb_'))};assert fingers
  right={n for n in reference if n in ('clavicle_r','upperarm_r','lowerarm_r','hand_r') or n.endswith('_r') and 'twist' in n}
  assert {'upperarm_r','lowerarm_r','hand_r'}<=right
  lower={'root','pelvis'}|{n for n in reference if n.startswith(('thigh_','calf_','foot_','ball_'))}
  socket=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@spear.matrix_world
  lengths={(a,b):(rig.pose.bones[a].head-rig.pose.bones[b].head).length for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]}
  constraints={b.name:[(c.name,c.type,c.influence) for c in b.constraints] for b in rig.pose.bones}
  for a in bpy.data.actions:a.use_fake_user=True
  for ob in (rig,horse):
   ob.animation_data_create();ob.animation_data.action=bpy.data.actions.new('R136_Spear_'+name+'_'+ob.name)
  samples=[]
  for i,f in enumerate(sequence):
   frame=i+1;sc.frame_set(frame)
   for b in rig.pose.bones:
    if b.name not in f['basis']:assert b.name.startswith('ANAT_'),('Missing animated bone',b.name)
    basis=f['basis'].get(b.name,reference[b.name])
    if name=='attentive' and b.name not in lower or b.name in right or b.name in fingers:basis=reference[b.name]
    b.matrix_basis=basis
   for b in horse.pose.bones:b.matrix_basis=f['horse'][b.name]
   bpy.context.view_layer.update()
   for b in [*rig.pose.bones,*horse.pose.bones]:
    for field in ('location','rotation_quaternion' if b.rotation_mode=='QUATERNION' else 'rotation_euler','scale'):b.keyframe_insert(field,frame=frame)
   grip=float(np.abs(np.array(spear.matrix_world)-np.array((rig.matrix_world@rig.pose.bones['hand_r'].matrix)@socket)).max())
   finger=max(float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-np.array(m)).max()) for n,m in fingers.items())
   limb=max(abs((rig.pose.bones[a].head-rig.pose.bones[b].head).length-length) for (a,b),length in lengths.items())
   seat=(rig.pose.bones['pelvis'].head-f['seat']).length
   assert grip<5e-6 and finger<5e-6 and limb<5e-6 and seat<5e-6,(name,i,grip,finger,limb,seat)
   samples.append(dict(frame=frame,grip=grip,fingers=finger,limb_m=limb,seat_m=seat))
  for ob in (rig,horse):
   for fc in ob.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
  assert constraints=={b.name:[(c.name,c.type,c.influence) for c in b.constraints] for b in rig.pose.bones}
  assert before==protection.inventory(),'Original meshes, weights, UVs and shaders changed'
  sc.frame_start=1;sc.frame_end=N+1;sc.render.fps=FPS;sc.render.fps_base=1;sc.frame_set(1)
  dest=O/'_work'/('Border_Rider_Spear_'+name+'_R136_Native.blend');assert not dest.exists()
  bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
  rec=dict(id='spear_'+name,candidate=dest.relative_to(R).as_posix(),candidate_sha256=sha(dest),source=row['candidate'],source_sha256=sha(source),frame_range=[1,N+1],fps=FPS,cycle_seconds=N/FPS,clip_source='Existing R111/R28 complete seated rider and horse idle, 71-phase native idle table',right_arm_source='R133/R134 approved complete lance-ready arm chain',changes='New complete-pose actions only; original fists, mesh, shader and native constraints preserved',all_key_samples=samples,cloth='Fresh simulation pending',author_review='pending',installed=False)
  (O/('spear_'+name+'_native_receipt.json')).write_text(json.dumps(rec,indent=2)+'\n')
  print('## R136 native idle ready',name,flush=True)
if __name__=='__main__':main()
