"""Read existing human-donor native samples; no render, fit, or source mutation."""
import hashlib, importlib.util, json, math
from pathlib import Path
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[4]
OUT=HERE/'installed_dig_reference.json'
WORKBENCH=REPO/'tools/animation_workbench.py'
DENSE=REPO/'art/hoplite/actions/dig_motion_r21/reference/kaykit_dense_motion.json'
SCRIPT=REPO/'art/hoplite/actions/dig_motion_r21/reference/sample_kaykit.py'
OVERVIEW=REPO/'art/hoplite/actions/dig_reference_kaykit/donor_body_only/Digging_overview.jpg'
PROP=REPO/'art/reference_workflow/dig_reference_kaykit/prop_fit_review/camera_and_contact_metadata.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
def sub(a,b):return [x-y for x,y in zip(a,b)]
def norm(a):return math.sqrt(sum(q*q for q in a))
spec=importlib.util.spec_from_file_location('read_only_animation_workbench',WORKBENCH);workbench=importlib.util.module_from_spec(spec);spec.loader.exec_module(workbench)
inventory=[workbench.source_info(s,'Dig') for s in workbench.registered_sources()]
if any(not s['hash_matches'] for s in inventory):raise ValueError('Installed original donor changed')
if OUT.exists():raise ValueError('Fresh reference receipt only')
data=json.loads(DENSE.read_bytes()); rows=data['records']
def sample(row):
 p=row['points'];result={k:row[k] for k in ('t','blade_tip','shaft_top','shaft_pitch_deg','torso_forward_lean_deg','elbow_flex_l_deg','elbow_flex_r_deg')}
 result['native_world_m']={n:p[n] for n in ('hips','chest','upperarm.l','lowerarm.l','wrist.l','upperarm.r','lowerarm.r','wrist.r')}
 result['elbow_minus_own_shoulder_world_m']={s:sub(p['lowerarm.'+s],p['upperarm.'+s]) for s in 'lr'}
 return result
summary={}
for clip,record in rows.items():
 extrema={key:{'minimum':{'value':min(record,key=lambda q:q[key])[key],'t_s':min(record,key=lambda q:q[key])['t']},
                'maximum':{'value':max(record,key=lambda q:q[key])[key],'t_s':max(record,key=lambda q:q[key])['t']}}
          for key in ('shaft_pitch_deg','torso_forward_lean_deg','elbow_flex_l_deg','elbow_flex_r_deg')}
 feet={s:max(norm(sub(q['points']['foot.'+s],record[0]['points']['foot.'+s])) for q in record) for s in 'lr'}
 summary[clip]={'native_sample_count':len(record),'sample_hz':data['sample_hz'],'duration_s':record[-1]['t'],
  'native_joint_and_inferred_prop_extrema':extrema,'both_foot_bone_head_max_translation_m':feet,
  'hip_world_range_xyz_m':[max(q['points']['hips'][i] for q in record)-min(q['points']['hips'][i] for q in record) for i in range(3)]}
digging=rows['Digging'];low=min(digging,key=lambda q:q['blade_tip'][2]);high=max(digging,key=lambda q:q['blade_tip'][2])
summary['Digging']['observable_phase_samples']={
 'loop_start':sample(digging[0]),'fitted_blade_low':sample(low),'fitted_blade_high':sample(high),'loop_end':sample(digging[-1])}
dig=rows['Dig'];strokes=[]
for lo,hi in ((.3,1.7),(1.7,3.1),(3.1,4.3)):
 phase=[q for q in dig if lo<=q['t']<hi];down=min(phase,key=lambda q:q['blade_tip'][2]);up=max([q for q in phase if q['t']>=down['t']],key=lambda q:q['blade_tip'][2])
 strokes.append({'inferred_prop_low':sample(down),'inferred_prop_lift_peak':sample(up)})
summary['Dig']['three_strokes']=strokes
summary['Dig']['entry_recovery_samples']=[sample(min(dig,key=lambda q:abs(q['t']-t))) for t in (0,.3,4.1,4.6666667)]
result={'schema':'hoplite_r36_installed_human_dig_reference/1','scope':'Existing original human-authored GLB inventory plus already sampled native joints and inferred shovel path. No source import, retarget, fitting, render, animation change, or approval.',
 'script':rec(Path(__file__)),'inputs':[rec(p) for p in (WORKBENCH,DENSE,SCRIPT,OVERVIEW,PROP)],
 'installed_source_inventory':inventory,'motion_evidence':summary,
 'mechanical_limits':['The KayKit GLB contains no shovel; blade/top/pitch values depend on a constant inferred handslot.r fixture and0.65 prop scale. They are not creator-authored soil/contact evidence.',
 'Dig one-handed entry/recovery cannot be copied into a fixed two-hand Hoplite cycle. Donor handslot.r changes relative to hand during entry/recovery.',
 'Different KayKit versus Quaternius native rig/rest proportions. Copy phase rhythm and inspect world trajectories; do not assign actions or copy local Euler rotations.',
 'The source nearly vertical drive and large side sweep do not establish the requested45-degree near-left-foot direct thrust, stable blade/lower-hand lever, carried soil or actual release.'],
 'r36_useful_phase_plan':[
  {'phase':'initial and short anticipation','fraction':[0,.10],'evidence':'Human donor stands/settles and hands prepare. Current corrected Hoplite initial stance is authoritative, not donor ready pose.'},
  {'phase':'arm-led axial shove','fraction':[.10,.32],'evidence':'Loop lowers tool for roughly first quarter; require meaningful shoulder-relative elbow/hand change while actual blade enters near-foot soil along shaft.'},
  {'phase':'break soil with lever','fraction':[.32,.44],'evidence':'Separate authored mechanism; lower hand/blade support and top handle down with blade up. Source does not prove a fixed pivot.'},
  {'phase':'loaded lift and draw close','fraction':[.44,.64],'evidence':'Donor low→high fitted blade takes about0.5s; human hand/arm arcs plus modest hip rise provide rhythm. Keep visible load on actual blade.'},
  {'phase':'short side toss and release','fraction':[.64,.78],'evidence':'Donor turns/sweeps tool sideways; shorten the source lateral excursion for armor/shield and existing foot lane. Separate actual load release is authored, not observed source dirt.'},
  {'phase':'empty recovery to same initial','fraction':[.78,1],'evidence':'Loop returns to initial by1.4s. Complete Dig returns to one-hand idle after4.0s, so its wrist release is excluded from two-hand recovery.'}],
 'contact_and_visibility_checks':['Use complete declared source fist contacts together with rigid tool; fingers and RH station unchanged; LH only declared station/orbit variation.',
 'Track correct native-rest elbow plane, continuous spatial elbow hemisphere, forearm axial skin phase and full/half-key grip errors independently.',
 'Sample actual skin/sleeve equipment contacts and no-added forearm nesting throughout shove/lever/lift/toss/recovery, not just phase endpoints.',
 'Actual soil attaches before lift, detaches at release with measurable outgoing velocity, lands/hides before reset; no attached-soil teleport.',
 'Review front/side/rear/quarter and production pixels; source inventory or numeric pass is not visual/author approval.']}
OUT.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'receipt':rec(OUT),'loop_low':sample(low),'loop_high':sample(high),'complete_stroke_times':[[q['inferred_prop_low']['t'],q['inferred_prop_lift_peak']['t']] for q in strokes]},indent=2))
