"""Separate bounded joins, current-grip walking fit; original performances stay."""
import bpy,sys,json,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from motion_common import Motion,ac,b1,cc,ec
import preserve
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();source=Path(bpy.data.filepath)
assert sha(source)=='d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732'
print('CAPTURING PROTECTED SOURCE',flush=True)
before=preserve.manifest();(HERE/'protected_source.json').write_text(json.dumps(before,indent=2));print('PROTECTED SOURCE CAPTURED',flush=True);m=Motion();specs={
 'rest':('FS_Relaxed_Idle_Downward_R2',81,16),
 'ready':('FS_Alert_Idle_R1',81,20),
 'inspection':('FS_Weapon_Inspection_Idle_R1',121,20),
 'run':('FS_Reserve_Run_R6',33,40),
 'vertical':('FS_Melee_Vertical_Bash_R1',57,40),
 'diagonal':('FS_Melee_Bash_R1',49,40),
 'cheer':('FS_Victory_Cheer_R1',81,80/2.8),
 'aim':('FS_Hipfire_Aim_Middle_R24',1,40)}
nodes={};cores={}
for role,(name,end,fps) in specs.items():
 nodes[role]=m.sample(name,name+'_Prop',1);cores[role]={'body':name,'prop':name+'_Prop','range':[1,end],'fps':fps,'seconds':(end-1)/fps,'unchanged_source':True}
rest=nodes['rest'];b1.apply_pose(m.ctx,rest['pose']);chest0=(m.rig.matrix_world@m.rig.pose.bones['spine_03'].matrix).copy();poses=[];mounts=[];walkrows=[];oldrows=[];previous=None
for frame in range(1,34):
 ac.play(m.rig,bpy.data.actions['FS_Approved_Carry_Walk_R18']);m.scene.frame_set(frame);m.prop.animation_data_clear();m.prop.matrix_basis=rest['basis'];bpy.context.view_layer.update();body=b1.capture(m.rig)
 if frame in (1,9,17,25,33):oldrows.append({'frame':frame,'grips':cc.measurements(m.rig,m.prop)})
 delta=(m.rig.matrix_world@m.rig.pose.bones['spine_03'].matrix)@chest0.inverted();rot=delta.to_3x3().normalized();rr=m.rig.matrix_world.to_3x3().inverted()@rot@m.rig.matrix_world.to_3x3()
 palms={s:rot@rest['palms'][s] for s in 'lr'};poles={s:rot@rest['poles'][s] for s in 'lr'};refs={s:{n:rr@v for n,v in rest['refs'][s].items()} for s in 'lr'}
 fitted,row=m.arms(body,delta@rest['world'],palms,poles,refs,previous,limit=8.)
 assert fitted is not None,('current-grip walk fit',frame,row)
 assert not any(row['contacts'].values()) and max(v['grip_error_mm'] for v in row['grips'].values())<.02,(frame,row)
 for name in body:
  if name not in {f'{n}_{s}' for s in 'lr' for n in ('upperarm','lowerarm','hand')}:
   assert max(abs(x-y) for x,y in zip(body[name][0],fitted[name][0]))<1e-7 and (body[name][1]-fitted[name][1]).length<1e-8,('gait changed',name,list(body[name][0]),list(fitted[name][0]))
 poses.append(fitted);mounts.append(m.prop.matrix_basis.copy());walkrows.append({'frame':frame,**row})
 if frame%8==1:print('FITTED CURRENT WALK',frame,flush=True)
 previous={s:{n:m.rig.pose.bones[n+'_'+s].matrix.to_3x3().normalized().copy() for n in ('upperarm','lowerarm')} for s in 'lr'}
cores['walk']=m.write('FS_Current_Grip_Carry_Walk_Polish_R1',poses,mounts,32/1.2);cores['walk'].update(unchanged_source=False,donor='FS_Approved_Carry_Walk_R18',scope='Only both arm chains and paired prop fitted to existing current-model grips. All gait/non-arm channels preserved.')
nodes['walk']=m.sample(cores['walk']['body'],cores['walk']['prop'],1)
transitions={};trials=[];rows={};missing=[]
def connect(x,y,count=49):
 a,b=nodes[x],nodes[y];best=None;record=None
 for pivot in (True,False):
  for mode in ('prop','forearm','world'):
   for bias in ((0.,0.),(0.,8.),(0.,4.),(0.,12.),(4.,8.),(-4.,8.),(0.,-4.),(4.,0.),(-4.,0.)):
    result,r=m.bridge(a,b,count=9,palm_mode=mode,palm_bias=bias,pivot=pivot,validate=False)
    trial={'join':[x,y],'palm_mode':mode,'palm_bias':bias,'rear_grip_pivot':pivot,'screen_success':result is not None,'failure':r if result is None else None};trials.append(trial)
    print('SCREEN',x,y,mode,bias,pivot,result is not None,flush=True)
    if result is not None:
     result,r=m.bridge(a,b,count=count,palm_mode=mode,palm_bias=bias,pivot=pivot,validate=True)
     trial.update(success=result is not None,failure=r if result is None else None)
     if result is not None:best=result;record=trial;break
   if best is not None:break
  if best is not None:break
 (HERE/'transition_trials.json').write_text(json.dumps(trials,indent=2))
 if best is None:
  missing.append({'join':[x,y],'failure':trials[-1]});print('JOIN NEEDS ANOTHER PASS',x,y,flush=True);return
 label=x+'_to_'+y;transitions[label]=m.write('FS_Polish_'+label.title()+'_R1',*best);transitions[label]['recipe']=record;rows[label]=r
 # Reverse the complete safe movement, not independent raw bone interpolation.
 label=y+'_to_'+x;transitions[label]=m.write('FS_Polish_'+label.title()+'_R1',list(reversed(best[0])),list(reversed(best[1])));transitions[label]['reversed_from']=x+'_to_'+y
 print('BUILT JOINS',x,y,flush=True)
for x,y,count in [('rest','ready',49),('rest','aim',49),('ready','aim',25),('rest','walk',33),('walk','run',25),('rest','run',41),('ready','vertical',25),('ready','diagonal',25),('rest','cheer',49)]:connect(x,y,count)
preserved=preserve.check(before);ac.play(m.rig,bpy.data.actions[cores['rest']['body']]);ac.play(m.prop,bpy.data.actions[cores['rest']['prop']]);m.scene.frame_set(1);m.scene.render.fps=40;m.scene.render.fps_base=1.;bpy.context.preferences.filepaths.save_version=0
dest=HERE/'fire_siphoner_transition_polish_r1.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
r={'source':str(source),'source_sha256':sha(source),'candidate':str(dest),'candidate_sha256':sha(dest),'cores':cores,'transitions':transitions,'missing_joins':missing,'preserved':preserved,'walk_original_mount_checks':oldrows,'walk_fit_samples':walkrows,'transition_samples':rows,'status':'New art actions pending motion/cloth/fresh-reopen review. No installation.','timing_scope':'Cadences follow the accepted preview recipes; runtime carrier timing has not been changed. Bridges join canonical phase-one endpoints only.'}
(HERE/'motion_receipt.json').write_text(json.dumps(r,indent=2));print('TRANSITION POLISH SAVED',len(transitions),flush=True)
