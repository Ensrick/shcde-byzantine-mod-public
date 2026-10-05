"""Reopen baked keys and test actual intermediate geometry, not FK predictions."""
from pathlib import Path
import json, hashlib, math
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=')[0],str(p),'exec'))
record=json.loads((ROOT/'authoring_report.json').read_text())
candidate=ROOT/'Lord_R17_Coupled_Attack_UNAPPROVED.blend'
assert record['complete_authored_cycle'] and sha(candidate)==record['candidate_sha256']
def actions():
 return {a.name:hashlib.sha256(json.dumps([(c.data_path,c.array_index,[(list(k.co),k.interpolation) for k in c.keyframe_points]) for c in ac.channelbag(a).fcurves]).encode()).hexdigest() for a in bpy.data.actions}
originalActions=actions()
bpy.ops.wm.open_mainfile(filepath=str(candidate))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene
skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso'];weapon=bpy.data.objects['Lord_Drawn_Spathion']
guard.rig=rig # Retain the original pre-edit seal, rest skeleton and fists.
for o in [skin,torso]+[bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()] for s in 'lr']:o.hide_viewport=False
assert rig.animation_data.action.name==record['saved_action']
nowActions=actions();assert all(nowActions.get(n)==v for n,v in originalActions.items()),'Original actions changed or missing'
rows=[];failures=[];previous=None;start=None;end=None
for i in range(577):
 f=i/4;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 failure=[]
 try:pose=guard.structural(previous,.25 if previous is not None else None)
 except MotionRejected as e:failure.append(str(e));pose=guard.pose()
 try:
  observation=observe(weapon.matrix_world.copy());equipped_observation(observation)
 except MotionRejected as e:failure.append(str(e));observation=locals().get('observation',{})
 floor={s:float(gk.world_mesh(bpy.data.objects['Lord_Varangian_BootGreave_'+s.upper()])[0][:,2].min()) for s in 'lr'}
 if min(floor.values())<-.006:failure.append('Boot penetrates ground beyond 6 mm')
 if i==0:start={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
 if i==576:end={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
 row={'frame':f,'failure':failure,'boots_min_z':floor,'arms':observation};rows.append(row)
 if failure:failures.append({'frame':f,'failure':failure})
 previous=pose
 if i%32==0:print('## Reopened R17 actual geometry',f,'failures',len(failures),flush=True)
loopError=max(max(abs(a-b) for ra,rb in zip(start[n],end[n]) for a,b in zip(ra,rb)) for n in start)
out={'candidate_sha256':sha(candidate),'source_sha256':SOURCE,'sample_count':len(rows),'step_frames':.25,'passed_measured_subset':not failures,'failures':failures,'pose_loop_max_matrix_difference':loopError,'original_action_count':len(originalActions),'original_actions_preserved':True,'samples':rows,'author_approval':False,'scope':'Original native limits/rest/fists, cadence, paired palm/channel/roll/wrist/hinge, distal upper-arm/forearm/hand/bracer versus actual torso and closed conservative hull, mace versus torso, boot ground. Excludes proximal shoulder seams, other costume intersections and cloth simulation. Not a universal anatomy or visual acceptance test.'}
(ROOT/'verification.json').write_text(json.dumps(out,indent=2))
assert sha(sourcePath)==SOURCE
print('## Reopened subset result',not failures,'loop difference',loopError,flush=True)
