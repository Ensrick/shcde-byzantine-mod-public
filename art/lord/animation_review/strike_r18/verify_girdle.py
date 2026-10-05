"""Reopen and measure actual keyed motion at eighth-frame intervals."""
from pathlib import Path
setup=Path(__file__).with_name('author.py')
exec(compile(setup.read_text().split('rows=[]\nfor phase')[0],str(setup),'exec'))
OUT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal');meta=json.loads((OUT/'authoring_report.json').read_text());candidate=Path(meta['candidate']);assert sha(candidate)==meta['candidate_sha256']

def actions():
 return {a.name:hashlib.sha256(json.dumps([(c.data_path,c.array_index,[(list(k.co),k.interpolation) for k in c.keyframe_points]) for c in ac.channelbag(a).fcurves]).encode()).hexdigest() for a in bpy.data.actions}
original=actions();bpy.ops.wm.open_mainfile(filepath=str(candidate))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;guard.rig=rig
skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];weapon=bpy.data.objects['Lord_Drawn_Spathion']
for o in [skin,torso]+[bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()] for s in 'lr']:o.hide_viewport=False
assert rig.animation_data.action.name==meta['saved_action'];now=actions();assert all(now.get(n)==h for n,h in original.items()),'Original actions changed'
rows=[];failures=[];previous=None;start=None;end=None;girdleLast=None
helmet=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Lord_Helmet_') and not o.hide_render];assert len(helmet)==8
skirt=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];trousers=bpy.data.objects['Male_Peasant_Legs']
headLocal=Vector(weaponLocal[weaponLocal[:,2]>np.quantile(weaponLocal[:,2],.9)].mean(axis=0))
for k in range(865):
 f=k/8;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();u=0.
 clock=f
 if clock<=24:u=.5*s5(clock/24)
 elif clock<=44:u=.5+.5*s5((clock-24)/20)
 elif clock<=52:u=1.
 else:u=1-s5((clock-52)/56)
 sockets['r'][2]=originalSockets['r'][2]-.04*s5(u/.4)
 # Selected action moves the lower socket nearer the butt, without finger edits.
 sockets['l'][2]=weaponLocal[:,2].min()+.045
 sockets['r'][2]-=originalSockets['l'][2]-(weaponLocal[:,2].min()+.045)
 problem=[];obs={}
 try:pose=guard.structural(previous,.125 if previous is not None else None);obs=observe(weapon.matrix_world.copy());equipped_observation(obs)
 except MotionRejected as e:problem.append(str(e));pose=guard.pose()
 boots={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 if min(boots.values())<-.006:problem.append('Boot ground penetration >6 mm')
 extra={}
 if k%8==0:
  maceTree=gk.world_bvh(weapon);extra['mace_helmet_pairs']={o.name:len(maceTree.overlap(gk.world_bvh(o))) for o in helmet}
  if any(extra['mace_helmet_pairs'].values()):problem.append('Mace intersects helmet')
  extra['skirt_trouser_pairs']=len(gk.world_bvh(skirt).overlap(gk.world_bvh(trousers)))
  if extra['skirt_trouser_pairs']:problem.append('Skirt intersects trousers')
 girdle={s:rig.pose.bones['clavicle_'+s].matrix_basis.to_quaternion().copy() for s in 'lr'}
 if girdleLast is not None:
  for s in 'lr':
   change=math.degrees(girdleLast[s].rotation_difference(girdle[s]).angle);change=min(change,360-change)
   if change>2.501:problem.append('Clavicle abrupt rotation '+s+': '+str(change))
 girdleLast=girdle;previous=pose
 if k==0:start={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
 if k==864:end={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
 rows.append(dict(frame=f,failures=problem,arms=obs,boots_min_z=boots,extra_integer_checks=extra,head_world=list(weapon.matrix_world@headLocal),feet_world={s:list(bindings.forward_height(rig.matrix_world@rig.pose.bones['foot_'+s].head)) for s in 'lr'}))
 if problem:failures.append(dict(frame=f,failures=problem))
 if k%64==0:print('## reopened eighth-frame',f,'failures',len(failures),flush=True)
loop=max(max(abs(a-b) for ra,rb in zip(start[n],end[n]) for a,b in zip(ra,rb)) for n in start)
result=dict(candidate_sha256=sha(candidate),source_sha256=SOURCE,sample_count=len(rows),step_frames=.125,passed_measured_subset=not failures,failures=failures,pose_loop_max_matrix_difference=loop,original_actions_preserved=True,original_action_count=len(original),samples=rows,author_approval=False,scope='865 eighth-frame evaluations: original native constraints/rest/fists/cadence, both actual hinges/wrists/palm channels/roll and equipped surfaces versus torso, mace versus torso, boots versus ground, added clavicle cadence. 109 integer poses additionally check mace against eight helmet objects and skirt against trousers. Excludes proximal shoulder seams, cloth simulation and other costume intersections; sampled checks are not continuous collision certification. Full visual review still required.')
(OUT/'verification.json').write_text(json.dumps(result,indent=2));assert sha(sourcePath)==SOURCE;assert not failures,failures[:5];print('## reopened action verified',len(rows),'loop error',loop,flush=True)

