"""Fix measured intermediate grip gaps, then slow this review segment 2x.

The dense candidate's quarter audit clears skin/bracer contact but rejects six
intermediate grip poses and excessive joint speed. Preserve it. Correct only
the affected arm poses against the actual saved mace, without editing hands,
then retime copies of rig, mace and cape actions together. Recovery is pending.
"""
from pathlib import Path
import copy
F=Path(__file__).resolve();p=F.with_name('analytic_motion_probe.py')
code=p.read_text().split("\nfor row in data['frames']:")[0]
assert code.count("exec(compile(prefix,str(p),'exec'))")==1
code=code.replace("exec(compile(prefix,str(p),'exec'))","prefix=prefix.replace(\"assert sha(bpy.data.filepath)==data['body_sha256']\",\"assert sha(bpy.data.filepath)==json.loads((ROOT/'dense_motion_report.json').read_text())['candidate_sha256']\");exec(compile(prefix,str(p),'exec'))")
code=code.replace("ROOT/'targets_forward.json'","ROOT/'targets_early_shoulder.json'")
code=code.replace('Lord_R15_Analytic_Motion_Probe','Lord_R15_Smooth_Downstroke')
code=code.replace('if any(fc.data_path.startswith','if False and any(fc.data_path.startswith')
code=code.replace('x=np.zeros(3);lo=np.radians','x=np.array([lastFore,lastWrist[0],lastWrist[2]]);lo=np.radians')
__file__=str(p);exec(compile(code,str(p),'exec'));__file__=str(F)
meta=json.loads((ROOT/'dense_motion_report.json').read_text())
audit=json.loads((ROOT/'dense_motion_verification.json').read_text())
assert audit['scene_sha256']==meta['candidate_sha256']
affected={}
for failure in audit['failures']:
 if ': palm gap ' in failure:
  tokens=failure.split();affected.setdefault(float(tokens[0]),set()).add(tokens[1].rstrip(':'))
assert affected and len(affected)==6
def phase_at(f):
 i=int(f*2);a=meta['samples'][i]['phase'];b=meta['samples'][min(88,i+1)]['phase']
 return a+(b-a)*(f*2%1)
fixes=[]
for f,sides in sorted(affected.items()):
 scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 goal=weapon.matrix_world.copy();q=goal.to_quaternion()@sourceW.to_quaternion().inverted()
 bodyDelta=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()@sourceQ.inverted()
 phase=phase_at(f);socket['r']=originalRightSocket-Vector((0,0,.10*phase))
 left=(rig.pose.bones['upperarm_l'].head-rig.pose.bones['upperarm_r'].head).normalized()
 up=(rig.pose.bones['Head'].head-rig.pose.bones['pelvis'].head).normalized();forward=left.cross(up).normalized()
 row=copy.deepcopy(data['frames'][int(f)]);row['frame']=f
 torso.hide_viewport=False;tv,tt=gk.world_mesh(torso);tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True);torso.hide_viewport=True
 for s in sides:
  row['arms'][s]['body_frame']={'out':list(left if s=='l' else -left),'up':list(up),'forward':list(forward)}
  names=setups[s]['names'];a=meta['samples'][int(f*2)]['arms'][s];b=meta['samples'][min(88,int(f*2)+1)]['arms'][s]
  roll=a['grip_turn_deg']+(b['grip_turn_deg']-a['grip_turn_deg'])*(f*2%1)
  previous[s]={'elbow':rig.pose.bones['lowerarm_'+s].head.copy(),'hand_q':rig.pose.bones['hand_'+s].matrix.to_quaternion(),'grip':roll,'controls':{n:rig.pose.bones[n].matrix_basis.copy() for n in names.values()}}
  result=solve(s,phase,q,goal,bodyDelta,tree,row)
  assert result is not None,('Intermediate grip correction failed',f,s)
  for n in names.values():
   for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=f)
  fixes.append({'source_frame':f,'arm':s,'measurement':result})
 print('## Intermediate grip corrected',f,sorted(sides),flush=True)
for n,hidden in vis.items():bpy.data.objects[n].hide_viewport=hidden
cape=bpy.data.objects['Lord_R43_Settled_Cape'];cape.animation_data.action.use_fake_user=True;ac.play(cape,cape.animation_data.action.copy())
for owner in [rig,weapon,cape]:
 for fc in ac.channelbag(owner.animation_data.action).fcurves:
  for k in fc.keyframe_points:
   k.co.x*=2;k.handle_left.x*=2;k.handle_right.x*=2;k.interpolation='LINEAR'
scene.frame_start=0;scene.frame_end=88;scene.render.fps=30;scene.frame_set(0);bpy.context.view_layer.update()
protected=data['protected'];j=joints();fingers=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])]
assert len(fingers)==40 and all(j[n]==protected['joints'][n] for n in fingers)
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
out=ROOT/'Lord_R15_Smooth_Downstroke.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
sourceSha=meta['candidate_sha256'];samples=copy.deepcopy(meta['samples'])
for r in samples:r['frame']*=2
meta.update(candidate_sha256=sha(out),action=draft.name,samples=samples,preserved_source_scene_sha256=sourceSha,
 scope='slower isolated downstroke/backstep for review; recovery not authored',author_review='not_reviewed',
 time_scale=2.0,last_authored_valid_frame=88,intermediate_grip_fixes=fixes,
 coverage='preservation and six intermediate grip fixes; final quarter-frame audit and full motion review pending')
(ROOT/'smooth_motion_report.json').write_text(json.dumps(meta,indent=2))
print('## Slower downstroke saved',meta['candidate_sha256'],flush=True)
