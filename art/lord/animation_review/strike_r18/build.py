"""Bake a complete reviewed-path candidate only after actual per-pose guards.

The coarse path is an authoring intermediate, not accepted animation evidence.
Every quarter frame is reconstructed and checked before any action is keyed.
"""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
path=Path('D:/CodexArtBackups/lord-attack-r18/fronttargets/probe.json')
coarse=json.loads(path.read_text());assert len(coarse)==21
assert all(r['status']=='PASS' for r in coarse),[(r['phase'],r['status']) for r in coarse if r['status']!='PASS']
OUT=Path('D:/CodexArtBackups/lord-attack-r18/complete');OUT.mkdir(parents=True,exist_ok=True)
sourceHeadCenter=None
localVertices=np.array([v.co[:] for v in weapon.data.vertices])
headLocal=Vector(localVertices[localVertices[:,2]>np.quantile(localVertices[:,2],.9)].mean(axis=0))
keys={};weaponKeys={};capeKeys={};samples=[];previous=None
def store(table,path,values,f):
 for i,value in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(value)))
def phase_at(f):return s5(f/72) if f<=72 else 1-s5((f-72)/72)
def evaluate(f):
 u=phase_at(f);phase=100*u;index=min(int(phase/5),19);a,b=coarse[index:index+2];alpha=(phase-a['phase'])/5
 body_at(s5((u-.20)/.80));sockets['r'][2]=originalSockets['r'][2]-.11*s5(u/.4)
 for m in models.values():m.refresh()
 v=np.array(a['values'])*(1-alpha)+np.array(b['values'])*alpha
 for i,s in enumerate('lr'):models[s].apply(v[7*i:7*i+7])
 bpy.context.view_layer.update();_,Q,pos=current(v);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos)
 weapon.matrix_world=W
 chest=rig.pose.bones['spine_03'].matrix
 delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation)
 sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-anchor0)@capeW
 bpy.context.view_layer.update()
 return u,v,W
for k in range(577):
 f=k/4
 result={}
 def apply():
  u,v,W=evaluate(f);result.update(u=u,v=v,W=W)
 def actual():return observe(weapon.matrix_world.copy())
 try:
  previous=guard.attempt_pose(apply,actual,previous,.25 if previous else None)
  obs=actual()
 except MotionRejected as e:
  (OUT/'rejected_bake.json').write_text(json.dumps(dict(frame=f,failure=str(e),checked=len(samples),source_sha256=SOURCE),indent=2))
  raise
 u,v,W=result['u'],result['v'],result['W']
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 assert min(boots.values())>=-.006,('Boot ground penetration',f,boots)
 row=dict(frame=f,phase=u,weapon_world=[list(r) for r in W],head_world=list(W@headLocal),values=v.tolist(),right_socket=sockets['r'].tolist(),arms=obs,boots_min_z=boots)
 samples.append(row)
 for pb in rig.pose.bones:
  path=f'pose.bones["{pb.name}"]';store(keys,path+'.location',pb.location,f);store(keys,path+'.scale',pb.scale,f)
  prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler'
  store(keys,path+'.'+prop,getattr(pb,prop),f)
 for o,table in [(weapon,weaponKeys),(sourceCape,capeKeys)]:
  M=o.matrix_world;assert o.parent is None
  store(table,'location',M.translation,f);store(table,'rotation_quaternion',M.to_quaternion(),f);store(table,'scale',M.to_scale(),f)
 if k%32==0:print('## R18 bake checked',f,'mace head height',round(row['head_world'][2],3),'palm mm',round(obs['l']['palm_error_mm'],3),flush=True)
# Semantic action evidence uses actual head travel, not an arbitrary haft sign.
height=[r['head_world'][2] for r in samples if r['frame']<=72]
assert max(height)-height[-1]>.55,('No meaningful overhead head downstroke',max(height),height[-1])
for o in [rig,weapon,sourceCape]:
 if o.animation_data and o.animation_data.action:o.animation_data.action.use_fake_user=True;o.animation_data.action=None
for a in bpy.data.actions:a.use_fake_user=True
action=ac.write_keys('Lord_R18_Overhead_Mace_Attack_and_Recovery',rig,keys)
weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R18_Mace_Attack_and_Recovery',weapon,weaponKeys)
sourceCape.rotation_mode='QUATERNION';ac.write_keys('Lord_R18_Cape_Transport_NOT_Cloth_Sim',sourceCape,capeKeys)
for n,visibility in sourceObjects.items():bpy.data.objects[n].hide_viewport=visibility
scene.frame_start=0;scene.frame_end=144;scene.render.fps=30;scene.frame_set(0);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;out=OUT/'Lord_R18_Attack_REVIEW.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report=dict(source_sha256=SOURCE,coarse_path_sha256=sha(path),candidate_sha256=sha(out),saved_action=action.name,complete_authored_cycle=True,sample_count=len(samples),samples=samples,author_approval=False,scope='Original limits/fists/rest protected, quarter-frame pre-key equipped checks; complete overhead attack/backstep and recovery to overhead guard. Local body adaptation from human-authored KayKit chop, not exact retarget. Cape transported; cloth simulation pending. Independent reopening, preservation and visual review pending.')
(OUT/'authoring_report.json').write_text(json.dumps(report,indent=2))
assert sha(sourcePath)==SOURCE
print('## R18 complete candidate',out,flush=True)
