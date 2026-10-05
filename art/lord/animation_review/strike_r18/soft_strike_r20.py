"""R20 complete coupled correction, preserving R19 stable costume and R13 guard."""
from pathlib import Path
P=Path(__file__).parent
prefix=(P/'build_diagonal.py').read_text().split('keys={};weaponKeys={}')[0]
# Explicitly scoped substitutions; no old output writes or old pose loop.
prefix=prefix.replace("OUT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal')", "OUT=Path('D:/CodexArtBackups/lord-attack-r20')")
prefix=prefix.replace('-.04*step','-(.04*step+.045*s5((u-.35)/.65))')
needle=' lift=.045*math.sin(math.pi*step);angles={}'
assert prefix.count(needle)==1
prefix=prefix.replace(needle,""" # Bend through the full trunk, without changing bone lengths or fingers.
 drive=s5((u-.35)/.65)
 for name,angle in [('pelvis',2),('spine_01',2),('spine_02',2),('spine_03',2)]:
  pb=rig.pose.bones[name];M=pb.matrix.copy();Q=Quaternion(Vector((1,0,0)),math.radians(angle)*drive)
  pb.matrix=Matrix.LocRotScale(M.translation,Q@M.to_quaternion(),M.to_scale());bpy.context.view_layer.update()
 lift=.045*math.sin(math.pi*step);angles={} """)
exec(compile(prefix,str(P/'build_diagonal.py'),'exec'))
R19=Path('D:/CodexArtBackups/lord-attack-r18/flicker_r19/Lord_R19_Stable_Jacket_Attack_REVIEW.blend')
R19SHA='909a74bdb17b349d84ff1b3d64274a91532bf66b198d64b1323b4bdb82a4bb52'
assert sha(R19)==R19SHA
bpy.ops.wm.open_mainfile(filepath=str(R19))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;guard.rig=rig
skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];weapon=bpy.data.objects['Lord_Drawn_Spathion'];sourceCape=bpy.data.objects['Lord_R43_Settled_Cape']
scene.frame_set(0);bpy.context.view_layer.update()
for obj in [rig,weapon,sourceCape]:
 if obj.animation_data and obj.animation_data.action:obj.animation_data.action.use_fake_user=True;obj.animation_data.action=None
models={s:coupled.Arm(rig,cal[s]['setup']) for s in 'lr'}
# Stronger local style bound: elbows remain visibly bent. Native seal unchanged.
for i,s in enumerate('lr'):lo[i*7+3]=max(lo[i*7+3],math.radians(25-cal[s]['setup']['neutral_flex_deg']))
oldPhase=phase_at
# Slow the complete action uniformly: preparation, strike and recovery share a clock.
def phase_at(f):return oldPhase(f/1.25)
oldTarget=target_at
def target_at(u):
 W,anchor=oldTarget(u)
 # Bring the hands a little closer during the drive, giving elbows room to bend.
 W.translation+=Vector((0,.050*s5((u-.35)/.65),.025*s5((u-.35)/.65)))
 return W,anchor
keys={};weaponKeys={};capeKeys={};samples=[];previous=None;last=None;priorPhase=None
trial=json.loads((OUT/'rejected_trial_2.json').read_text())
# Reuse only previously guarded complete forward poses, not rejected trials.
forward=[r for r in trial['samples'] if r['frame']<=55]
assert len(forward)==56 and forward[-1]['phase']==1
def store(table,path,values,f):
 for i,value in enumerate(values):table.setdefault((path,i),[]).extend((float(f),float(value)))
for f in range(136):
 u=phase_at(f);PHASE=u
 if u!=priorPhase:knees=whole_body(u)
 desired,anchor=target_at(u);sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4);CADENCE=last
 seed=anchor if last is None else .80*last+.20*anchor;result={}
 if f<=55:cached=np.array(forward[f]['values'])
 elif u==priorPhase:cached=last.copy()
 else:
  # Recovery follows the same coupled grasp/body path continuously, rather than
  # repeatedly searching a new redundant arm branch for an identical target.
  phases=np.array([r['phase'] for r in forward]);v=np.array([r['values'] for r in forward]);cached=np.array([np.interp(u,phases,v[:,i]) for i in range(17)])
 def apply():
  if cached is not None:
   x=cached.copy()
   for i,s in enumerate('lr'):models[s].refresh();models[s].apply(x[7*i:7*i+7])
   bpy.context.view_layer.update();_,Q,pos=current(x);W=Matrix(Q.tolist()).to_4x4();W.translation=Vector(pos);c=0.
  else:x,W,c=armSolve(np.array(desired@Vector(sockets['r'])),np.array(desired.col[2].to_3d()),seed)
  weapon.matrix_world=W
  chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation)
  sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-anchor0)@capeW;bpy.context.view_layer.update();result.update(x=x,W=W,cost=c)
 def actual():result['observation']=observe(weapon.matrix_world.copy());return result['observation']
 armSolve=fastArmSolve;MAX_NFEV=16
 try:accepted=guard.attempt_pose(apply,actual,previous,1. if previous else None)
 except MotionRejected as first:
  print('## R20 equipped correction',f,str(first),flush=True);cached=None;armSolve=fullSolve;MAX_NFEV=65;seed=result['x'].copy()
  try:accepted=guard.attempt_pose(apply,actual,previous,1. if previous else None)
  except Exception as e:
   MAX_NFEV=180;seed=result['x'].copy()
   try:accepted=guard.attempt_pose(apply,actual,previous,1. if previous else None)
   except Exception as final:
    (OUT/'rejected.json').write_text(json.dumps(dict(frame=f,phase=u,reason=str(final),last_observation=result.get('observation'),samples=samples),indent=2));raise
 previous=accepted;last=result['x'].copy();priorPhase=u
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'};assert min(boots.values())>=-.006,boots
 samples.append(dict(frame=f,phase=u,values=last.tolist(),arms=result['observation'],knees_deg=knees,boots_min_z=boots))
 for pb in rig.pose.bones:
  root=f'pose.bones["{pb.name}"]';store(keys,root+'.location',pb.location,f);store(keys,root+'.scale',pb.scale,f);prop='rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler';store(keys,root+'.'+prop,getattr(pb,prop),f)
 for o,table in [(weapon,weaponKeys),(sourceCape,capeKeys)]:M=o.matrix_world;store(table,'location',M.translation,f);store(table,'rotation_quaternion',M.to_quaternion(),f);store(table,'scale',M.to_scale(),f)
 if f%6==0:print('## R20 complete action',f,round(u,3),flush=True)
# Preserve all old actions and costume geometry. Explicit purple restoration on pants only.
colors=[]
for name in ['Lord_Imperial_Purple','Lord_Deep_Purple']:
 mat=bpy.data.materials.get(name)
 if not mat:continue
 bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');inp=bs.inputs['Base Color'];before=list(inp.default_value)
 colors.append(dict(name=name,old_rgba=before,linked=inp.is_linked,team_colour=bool(mat.get('lord_team_colour'))))
 assert not inp.is_linked,'Inspect linked pants shader before changing'
 # Deep purple woven cloth, not a team-tint target.
 inp.default_value=(.115,.025,.205,1);mat.diffuse_color=(.115,.025,.205,1)
 if mat.get('lord_team_colour'):mat['lord_team_colour']=False
 colors[-1]['new_rgba']=list(inp.default_value)
for a in bpy.data.actions:a.use_fake_user=True
action=ac.write_keys('Lord_R20_Soft_Crouched_Overhead_Attack_and_Recovery',rig,keys)
weapon.rotation_mode='QUATERNION';ac.write_keys('Lord_R20_Coupled_Mace',weapon,weaponKeys)
sourceCape.rotation_mode='QUATERNION';ac.write_keys('Lord_R20_Rigid_Cape_Transport_NOT_Cloth_Sim',sourceCape,capeKeys)
scene.frame_start=0;scene.frame_end=135;scene.render.fps=30;scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
candidate=OUT/'Lord_R20_Soft_Crouched_Attack_REVIEW.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(OUT/'authoring_report.json').write_text(json.dumps(dict(candidate=str(candidate),candidate_sha256=sha(candidate),source=str(R19),source_sha256=R19SHA,native_guard_source_sha256=SOURCE,saved_action=action.name,sample_count=len(samples),samples=samples,pants_material_changes=colors,duration_frames=135,fps=30,author_approval=False,limitations=['Rigid cape transport, not a new cloth simulation','Inherited coat/armor and rear skirt/seat overlaps remain subject to visual cleanup']),indent=2))
assert sha(R19)==R19SHA;print('## R20 saved',candidate,flush=True)
