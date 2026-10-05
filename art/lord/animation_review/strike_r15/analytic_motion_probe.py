"""Private complete downstroke reach test, driven by trunk + rigid mace targets.

Endpoint audition is not motion evidence. Reuse the inspected whole-body prior,
positive hinge and fixed segments; solve elbow-pole and hand roll around the haft
at each frame, rejecting actual forearm/chest crossings. Preserve source fists.
No game export or recovery approval is implied by this isolated experiment.
"""
from pathlib import Path
from mathutils import Euler
F=Path(__file__).resolve();p=F.with_name('analytic_chain_probe.py')
prefix=p.read_text().split("scene.frame_set(44);bpy.context.view_layer.update();target=")[0]
prefix=prefix.replace("draft.name='Lord_R15_Analytic_Chain_Endpoint_ONLY'","draft.name='Lord_R15_Analytic_Motion_Probe'")
prefix=prefix.replace("ROOT/'targets_shoulder.json'","ROOT/'targets_forward.json'")
exec(compile(prefix,str(p),'exec'))
__file__=str(F)
import surface_axes
for s in 'LR':bpy.data.objects['Lord_Varangian_Bracer_'+s].hide_viewport=False
modules={'l':lc,'r':rc};setups={s:data['frames'][0]['arms'][s]['setup'] for s in 'lr'}
armnames=set(entry)
for fc in list(ac.channelbag(draft).fcurves):
 if any(fc.data_path.startswith(f'pose.bones["{n}"]') for n in armnames):ac.channelbag(draft).fcurves.remove(fc)
for s,module in modules.items():
 controls.configure(module,rig,setups[s],apply=True,attack_wrist='asymmetric_probe')
 guard=rig.pose.bones[setups[s]['names']['Shoulder']].constraints[module.ROT]
 for axis in 'xyz':setattr(guard,'min_'+axis,-math.pi);setattr(guard,'max_'+axis,math.pi)
skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
av,at=gk.world_mesh(skin);regions={}
for s in 'lr':
 groups={g.index for g in skin.vertex_groups if g.name in ['lowerarm_'+s,'hand_'+s,'LORD_R7_TwistSkin' if s=='l' else 'LORD_R8_R_TwistSkin']}
 selected=np.array([sum(w.weight for w in v.groups if w.group in groups)>.6 for v in skin.data.vertices]);regions[s]=at[np.all(selected[at],axis=1)]
 assert len(regions[s])>20
lengths={s:((rig.pose.bones['lowerarm_'+s].head-rig.pose.bones['upperarm_'+s].head).length,(rig.pose.bones['hand_'+s].head-rig.pose.bones['lowerarm_'+s].head).length) for s in 'lr'}
socket={s:sourceW.inverted()@v for s,v in sourcePalms.items()}
originalRightSocket=socket['r'].copy()
sourceRelative=sourcePalms['l']-sourceA;endRelative=Vector((.02,-.26,.30))
sourceAxis=Vector(data['frames'][0]['arms']['l']['body_frame']['out']).normalized()
sourceChannels={s:surface_axes.channel(bindings,rig.matrix_world@sourceHands[s],data['frames'][0]['arms'][s]['palm_hand_local_m'],data['frames'][0]['arms'][s]['palm_axes']['width_hand_local']) for s in 'lr'}
sourceAngles={s:math.degrees(sourceChannels[s].angle(sourceW.col[2].to_3d().normalized())) for s in 'lr'}
sourceAngles={s:min(v,180-v) for s,v in sourceAngles.items()}
weapon=bpy.data.objects['Lord_Drawn_Spathion'];weapon.rotation_mode='QUATERNION'
if weapon.animation_data and weapon.animation_data.action:
 weapon.animation_data.action.use_fake_user=True;ac.play(weapon,weapon.animation_data.action.copy())
history=[];lastOffset=Vector((0,0,0));previous={s:{'elbow':rig.pose.bones['lowerarm_'+s].head.copy(),'hand_q':rig.pose.bones['hand_'+s].matrix.to_quaternion(),'grip':0.0,'controls':{n:rig.pose.bones[n].matrix_basis.copy() for n in setups[s]['names'].values()}} for s in 'lr'}
knownRows={}
if MODE=='replay_dense':
 replayReport=json.loads((ROOT/'dense_first_run_partial_report.json').read_text())
 knownRows={float(r['frame']):r for r in replayReport['samples'] if all(r['arms'].get(s) is not None for s in 'lr')}

def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)

def action_phase(f):
 # Match the inspected body prior's swing landmarks: vertical clearance near
 # frame19, descending finish by34. The old slow8..44 mace guide made the trunk
 # dip while the weapon was still rising, forcing both arms toward the chest.
 times=[0,8,19,34,44];values=[0,0,.5,1,1];slopes=[0,0,2/(11/.5+15/.5),0,0]
 if f<=8:return 0.0
 if f>=34:return 1.0
 i=1 if f<19 else 2;a,b=times[i:i+2];h=b-a;t=(f-a)/h
 return (2*t**3-3*t**2+1)*values[i]+(t**3-2*t**2+t)*h*slopes[i]+(-2*t**3+3*t**2)*values[i+1]+(t**3-t**2)*h*slopes[i+1]

def solve(s,phase,q,goal,bodyDelta,tree,row):
 module=modules[s];c=row['arms'][s];setup=setups[s];names=setup['names'];shoulder=rig.pose.bones[names['Shoulder']]
 S=rig.pose.bones['upperarm_'+s].head.copy();a,b=lengths[s];palmtarget=goal@socket[s]
 guide=(-165 if s=='l' else 75)*phase;last=previous[s];candidates=[];nearMisses=[];seenCandidates=set()
 known=knownRows.get(float(row['frame']),{}).get('arms',{}).get(s)
 # Nearby roll/pole branches retain temporal continuity. Wider branches are
 # searched only if the local continuation yields no measured valid candidate.
 for extent in ([0] if known else [0,15,30,90,180]):
  rolls=sorted(set([guide,last['grip']]+[guide+d for d in range(-extent,extent+1,5)]),key=lambda v:abs(v-guide))
  if known:rolls=[known['grip_turn_deg']]
  for gripturn in rolls:
   visualQ=Quaternion(goal.col[2].to_3d().normalized(),math.radians(gripturn))@q@sourceHands[s].to_quaternion()
   cols=[bindings.height_direction(palmtarget,visualQ.to_matrix().col[i],True) for i in range(3)]
   handQ=Matrix(cols).transposed().to_quaternion();scale=sourceHands[s].to_scale();channel=Vector(tuple(v*k for v,k in zip(c['palm_axes']['width_hand_local'],scale))).normalized()
   desiredChannel=Quaternion(goal.col[2].to_3d().normalized(),math.radians(gripturn))@q@sourceChannels[s]
   handQ=(handQ@channel).rotation_difference(bindings.height_direction(palmtarget,desiredChannel,True))@handQ
   wrist=rig.matrix_world.inverted()@bindings.inverse_height(palmtarget)-handQ.to_matrix()@Vector(tuple(v*k for v,k in zip(c['palm_hand_local_m'],scale)))
   direction=wrist-S;distance=direction.length
   if not abs(a-b)<distance<a+b:continue
   axis=direction.normalized();along=(a*a-b*b+distance*distance)/(2*distance);radius=math.sqrt(max(0,a*a-along*along));center=S+axis*along
   up=Vector(c['body_frame']['up']);u=up-axis*axis.dot(up)
   if u.length<.1:u=Vector((1,0,0))-axis*axis.x
   u.normalize();vp=axis.cross(u).normalized();pole=last['elbow']-center;swivel=math.degrees(math.atan2(pole.dot(vp),pole.dot(u)))
   offsets=[0,5,-5,10,-10,15,-15] if extent==0 else ([0,15,-15,30,-30,45,-45,60,-60,90,-90] if extent<90 else list(range(-180,180,15)))
   if known:offsets=[known['swivel_deg']-swivel]
   for offset in offsets:
    degrees=swivel+offset;cacheKey=(round(gripturn,7),round(degrees%360,7))
    if cacheKey in seenCandidates:continue
    seenCandidates.add(cacheKey)
    E=center+radius*(u*math.cos(math.radians(degrees))+vp*math.sin(math.radians(degrees)))
    U=(E-S).normalized();L=(wrist-E).normalized();flex=math.degrees(U.angle(L))
    if not 10<=flex<=140:continue
    desired=Matrix.Translation(S)@module.frame(U.cross(L).normalized(),U).to_4x4();parent=shoulder.parent
    basis=shoulder.bone.convert_local_to_pose(desired,shoulder.bone.matrix_local,parent_matrix=parent.matrix,parent_matrix_local=parent.bone.matrix_local,invert=True)
    shoulder.rotation_euler=basis.to_quaternion().to_euler('XYZ',shoulder.rotation_euler)
    rig.pose.bones[names['Elbow']].rotation_euler=(math.radians(flex-setup['neutral_flex_deg']),0,0);bpy.context.view_layer.update()
    assert max((rig.pose.bones['lowerarm_'+s].head-E).length,(rig.pose.bones['hand_'+s].head-wrist).length)<.001,'analytic calibration'
    # Three rotation controls form a rigid chain once S/E/W are fixed. Evaluate
    # that exact quaternion composition without rebuilding the entire equipped
    # scene for every numerical derivative. Check it against Blender after fit.
    rig.pose.bones[names['Forearm']].rotation_euler=(0,0,0);rig.pose.bones[names['Wrist']].rotation_euler=(0,0,0);bpy.context.view_layer.update()
    fq=rig.pose.bones[names['Forearm']].matrix.to_quaternion();wq=rig.pose.bones[names['Wrist']].matrix.to_quaternion();hq=rig.pose.bones['hand_'+s].matrix.to_quaternion()
    relativeW=fq.inverted()@wq;relativeH=wq.inverted()@hq;glove=Vector(setup['glove_long_hand_local']).normalized()
    def composition(x):return fq@Quaternion((0,1,0),float(x[0]))@relativeW@Euler((float(x[1]),0,float(x[2])),'XYZ').to_quaternion()@relativeH
    def residual(x):
     actual=composition(x);rotation=(handQ.inverted()@actual).normalized()
     if rotation.w<0:rotation.negate()
     # Grip closure is not traded for a preferred wrist angle. Actual wrist
     # bend remains a hard acceptance check below, and ranks valid solutions.
     return np.array(rotation)[1:]*100
    lastFore=last['controls'][names['Forearm']].to_euler('XYZ')[1];lastWrist=last['controls'][names['Wrist']].to_euler('XYZ')
    # Temporal preference ranks complete valid solutions; do not trap every
    # orientation audition in the previous frame's saturated twist branch.
    x=np.zeros(3);lo=np.radians([-90,-40,-15]);hi=np.radians([90,40,30]);lam=.02
    for iteration in range(18):
     r=residual(x);J=np.column_stack([(residual(x+np.eye(3)[i]*.001)-r)/.001 for i in range(3)]);H=J.T@J
     step=np.linalg.solve(H+np.diag(np.maximum(np.diag(H),1))*lam,-J.T@r);xx=np.clip(x+step,lo+1e-6,hi-1e-6);rr=residual(xx)
     if rr@rr<r@r:x=xx;lam=max(1e-6,lam*.4)
     else:lam=min(1e8,lam*5)
    rig.pose.bones[names['Forearm']].rotation_euler=(0,x[0],0);rig.pose.bones[names['Wrist']].rotation_euler=(x[1],0,x[2]);bpy.context.view_layer.update()
    compositionError=math.degrees(composition(x).rotation_difference(rig.pose.bones['hand_'+s].matrix.to_quaternion()).angle)
    compositionError=min(compositionError,360-compositionError);assert compositionError<.1,('cached composition differs from evaluated hand',s,compositionError)
    m=module.measure(rig,setup);palm=bindings.forward_height(rig.matrix_world@rig.pose.bones['hand_'+s].matrix@Vector(c['palm_hand_local_m']))
    width=surface_axes.channel(bindings,rig.matrix_world@rig.pose.bones['hand_'+s].matrix,c['palm_hand_local_m'],c['palm_axes']['width_hand_local'])
    angle=math.degrees(width.angle(goal.col[2].to_3d().normalized()));angle=min(angle,180-angle);error=(palm-palmtarget).length
    envelope=(-.251<=m['elbow_outside_m']<=.331 and -.071<=m['elbow_forward_m']<=.351 and (m['elbow_outside_m']>=0 or m['elbow_forward_m']>.069))
    valid=envelope and error<.004 and angle<sourceAngles[s]+2 and m['actual_glove_to_forearm_deg']<40 and m['upperarm_from_down_deg']<156
    if not valid:
     nearMisses.append({'grip_turn_deg':gripturn,'swivel_deg':degrees,'palm_error_mm':error*1000,'shaft_channel_deg':angle,'envelope':envelope,'profiles':m,'orientation_residual':float(residual(x)@residual(x))})
     continue
    av,_=gk.world_mesh(skin);contacts=len(BVHTree.FromPolygons(av.tolist(),regions[s].tolist(),all_triangles=True).overlap(tree))
    if contacts:continue
    bracerContacts=len(gk.world_bvh(bpy.data.objects['Lord_Varangian_Bracer_'+s.upper()]).overlap(tree))
    if bracerContacts:continue
    hq=rig.pose.bones['hand_'+s].matrix.to_quaternion();dangle=math.degrees(last['hand_q'].rotation_difference(hq).angle);dangle=min(dangle,360-dangle)
    score=(E-last['elbow']).length**2*2000+dangle**2*.02+m['actual_glove_to_forearm_deg']**2*.001+max(0,m['actual_glove_to_forearm_deg']-35)**2*5+(gripturn-guide)**2*.002
    poses={n:rig.pose.bones[n].matrix_basis.copy() for n in names.values()}
    rec={'grip_turn_deg':gripturn,'swivel_deg':degrees,'palm_error_mm':error*1000,'shaft_channel_deg':angle,'forearm_torso_pairs':contacts,'bracer_torso_pairs':bracerContacts,'profiles':m,'hand_delta_deg':dangle,'score':score,'native_control_bases':{n:[list(r) for r in M] for n,M in poses.items()}}
    candidates.append((score,poses,rec,E.copy(),hq.copy()))
  if candidates:break
 if not candidates:
  nearMisses.sort(key=lambda v:max(0,v['palm_error_mm']-4)*10+max(0,v['shaft_channel_deg']-sourceAngles[s]-2)*10+max(0,v['profiles']['actual_glove_to_forearm_deg']-35)+100*(not v['envelope']))
  (ROOT/f'analytic_motion_near_misses_{s}.json').write_text(json.dumps({'phase':phase,'closest_invalid':nearMisses[:10]},indent=2))
  return None
 best=min(candidates,key=lambda v:v[0])
 for n,M in best[1].items():rig.pose.bones[n].matrix_basis=M
 bpy.context.view_layer.update();previous[s]={'elbow':best[3],'hand_q':best[4],'grip':best[2]['grip_turn_deg'],'controls':best[1]}
 return best[2]

for row in data['frames']:
 f=row['frame'];scene.frame_set(f);bpy.context.view_layer.update()
 bodyDelta=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_quaternion()@sourceQ.inverted()
 phase=smooth((f-8)/36);q=bodyDelta@Quaternion(sourceAxis,math.radians(160*phase))
 socket['r']=originalRightSocket-Vector((0,0,.10*phase))
 anchor=bindings.forward_height(rig.matrix_world@rig.pose.bones['spine_03'].head)
 relative=sourceRelative.lerp(endRelative,phase)-Vector((0,0,.15*math.sin(math.pi*phase)))
 pivot=anchor+bodyDelta@relative
 goal=q.to_matrix().to_4x4()@sourceW;goal.translation=pivot-goal.to_3x3()@socket['l']
 torso.hide_viewport=False;tv,tt=gk.world_mesh(torso);tree=BVHTree.FromPolygons(tv.tolist(),tt.tolist(),all_triangles=True);torso.hide_viewport=True
 rec={'frame':f,'phase':phase,'right_hand_slide_m':.10*phase,'arms':{}}
 if f<=8:
  for s in 'lr':
   for n,M in entry.items():
    if n in setups[s]['names'].values():rig.pose.bones[n].matrix_basis=M
   bpy.context.view_layer.update();previous[s]['elbow']=rig.pose.bones['lowerarm_'+s].head.copy();previous[s]['hand_q']=rig.pose.bones['hand_'+s].matrix.to_quaternion()
   rec['arms'][s]={'source_hold':True}
 else:
  # Adapt a small shared rigid hand target, never stretch arms or enlarge joint
  # limits. Preserve the previous feasible offset before seeking nearby space.
  savedPrevious={s:{**previous[s],'controls':{n:M.copy() for n,M in previous[s]['controls'].items()}} for s in 'lr'}
  # Search both nearer and farther from the chest. A forward-only preference
  # can make the far arm unreachable; move the shared grip instead of stretching
  # the limb or widening the wrist limit. Every offset still requires skin and
  # bracer clearance for both arms.
  shifts=[lastOffset]+[lastOffset+Vector(v) for v in [(0,.02,0),(0,.04,0),(0,.06,0),(0,.08,0),(0,.04,-.02),(0,.04,.02),(0,-.02,0),(.02,-.02,0),(0,-.04,0),(0,-.02,-.02),(.04,0,0),(.06,0,0),(.08,0,0),(-.02,-.02,0),(0,0,-.03)]]
  if float(f) in knownRows:shifts=[Vector(knownRows[float(f)]['shared_palm_offset_m'])]
  for offset in shifts:
   if offset.length>.22:continue
   previous={s:{**savedPrevious[s]} for s in 'lr'}
   for s in 'lr':
    for n,M in previous[s]['controls'].items():rig.pose.bones[n].matrix_basis=M
   bpy.context.view_layer.update();goal.translation=pivot+bodyDelta@offset-goal.to_3x3()@socket['l'];rec['arms']={}
   for s in 'lr':
    rec['arms'][s]=solve(s,phase,q,goal,bodyDelta,tree,row)
    if rec['arms'][s] is None:break
   if all(rec['arms'].get(s) is not None for s in 'lr'):
    lastOffset=offset.copy();rec['shared_palm_offset_m']=list(offset);break
 if any(rec['arms'].get(s) is None for s in 'lr'):
  print('## Analytic motion rejected frame',f,flush=True);history.append(rec);break
 weapon.matrix_world=sourceW if f<=8 else goal
 for n in armnames:
  for prop in ['location','rotation_euler','scale']:rig.pose.bones[n].keyframe_insert(prop,frame=f)
 for prop in ['location','rotation_quaternion','scale']:weapon.keyframe_insert(prop,frame=f)
 history.append(rec);print('## Analytic motion frame',f,flush=True)
 (ROOT/'analytic_motion_report.json').write_text(json.dumps({'scope':'isolated downstroke probe; no recovery or author approval','samples':history},indent=2))
 if MODE in ['replay_dense','world'] and f>=12 and f%4==0:
  # Save a reviewable production-visibility copy without changing the active
  # source filename. No independent playback or author acceptance is implied.
  trialVisibility={n:bpy.data.objects[n].hide_viewport for n in vis}
  for n,hidden in vis.items():bpy.data.objects[n].hide_viewport=hidden
  bpy.context.view_layer.update();checkpoint=ROOT/('Checkpoint_'+draft.name+'.blend')
  bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),compress=True,copy=True)
  (ROOT/'dense_checkpoint_report.json').write_text(json.dumps({'body_sha256':data['body_sha256'],'checkpoint_sha256':sha(checkpoint),'checkpoint_path':str(checkpoint),'action':draft.name,'last_authored_frame':f,'author_review':'not_reviewed','independent_playback':'pending','samples':history},indent=2))
  for n,hidden in trialVisibility.items():bpy.data.objects[n].hide_viewport=hidden
  bpy.context.view_layer.update();print('## Pose checkpoint',f,flush=True)
for n,hidden in vis.items():bpy.data.objects[n].hide_viewport=hidden
for owner in [rig,weapon]:
 for fc in ac.channelbag(owner.animation_data.action).fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
protected=data['protected'];j=joints();fingers=[n for n in protected['joints'] if any(n.startswith(d+'_') for d in ['thumb','index','middle','ring','pinky'])]
assert len(fingers)==40 and all(j[n]==protected['joints'][n] for n in fingers)
assert all(geo(bpy.data.objects[n])==h for n,h in protected['meshes'].items())
assert all(material_hash(bpy.data.materials[n])==h for n,h in protected['materials'].items())
assert all(acts()[n]==h for n,h in protected['actions'].items())
complete=all(rec['arms'].get(s) is not None for rec in history for s in 'lr') and len(history)==45
# A rejected trial must reopen on a genuinely authored, valid sample, not the
# last solver's unkeyed failure pose. Retain the rejected frame in the report.
validFrames=[rec['frame'] for rec in history if all(rec['arms'].get(s) is not None for s in 'lr')]
assert validFrames,'No preserved source entry'
scene.frame_end=validFrames[-1];scene.frame_set(scene.frame_end);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;out=ROOT/'Lord_R15_Analytic_Motion_Probe.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
report={'body_sha256':data['body_sha256'],'candidate_sha256':sha(out),'action':draft.name,'scope':'isolated downstroke probe; no recovery or author approval','downstroke_samples_complete':complete,'last_authored_valid_frame':validFrames[-1],'author_review':'not_reviewed','coverage':'integer-frame selected forearms/torso and palms; half frames, full outfit and mesh containment pending','samples':history}
(ROOT/'analytic_motion_report.json').write_text(json.dumps(report,indent=2))
print('## Analytic motion saved',report['downstroke_samples_complete'],flush=True)
