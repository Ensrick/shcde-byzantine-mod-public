"""Read-only R26 reach derivation from the original approved p14 scene.

This is a geometric lower-bound diagnosis, not a new grasp or animation.
Only the frozen source and inspected builder's body/tool functions are read.
No scene is saved; all source hand/finger transforms remain unchanged.
"""
import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent;H=HERE.parent;REPO=H.parents[3]
sys.path.insert(0,str(H))
source=Path(bpy.data.filepath)
SOURCE_SHA='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Load immutable original p14')
import build_cycle as b

def receipt(path):
    return {'path':path.resolve().relative_to(REPO).as_posix(),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
initial_receipts={name:receipt(H/name) for name in ('build_cycle.py','arm_solver.py')}
key_path=(H/b.P['baseline_dump']).resolve()
key_receipt=receipt(key_path)
base={name:0.0 for name in ('roll','lean','drop','forward','shift','turn','shoulder_l','shoulder_r','shoulder_drop_l','shoulder_drop_r')}
base.update(tip=b.TIP0.copy(),pitch=math.degrees(b.pitch0),yaw=0,t=0,phase='source')
source_G={s:Matrix(b.K['hand_rel'][s]) for s in 'lr'}
source_fingers={n:M.copy() for n,M in b.BASE.items() if any(x in n for x in ('thumb_','index_','middle_','ring_','pinky_'))}

def reach_range(side):
    a,c=b.solver.lengths[side];lo,hi=b.solver.bounds[side]['elbow_flexion']
    return (math.sqrt(a*a+c*c+2*a*c*math.cos(math.radians(hi))),
            math.sqrt(a*a+c*c+2*a*c*math.cos(math.radians(lo))))

def slide_interval(S,Wr,z):
    """Solve |Wr-S-z*s|<=maxReach exactly; s>0 is towards the handle."""
    R=reach_range('l')[1];D=Wr-S;a=D.dot(z);disc=a*a-(D.length_squared-R*R)
    if D.length<=R:return {'minimum_m':0.0,'shaft_line_sphere_entry_m':None,'fixed_reachable':True}
    if disc<0:return {'minimum_m':None,'fixed_reachable':False,'reason':'shaft_line_misses_maximum_reach_sphere'}
    entry,exit=a-math.sqrt(disc),a+math.sqrt(disc)
    if exit<0:return {'minimum_m':None,'fixed_reachable':False,'reason':'reach_sphere_is_opposite_slide_direction'}
    return {'minimum_m':max(0.0,entry),'maximum_m':exit,'shaft_line_sphere_entry_m':entry,'fixed_reachable':False}

bodies=[('exact_source',{}),
        ('ordinary_max_pro0',{'lean':6,'drop':.025,'shoulder_drop_l':25,'shoulder_l':0,'shoulder_drop_r':-30}),
        ('ordinary_max_pro15',{'lean':6,'drop':.025,'shoulder_drop_l':25,'shoulder_l':15,'shoulder_drop_r':-30}),
        ('ordinary_max_pro35',{'lean':6,'drop':.025,'shoulder_drop_l':25,'shoulder_l':35,'shoulder_drop_r':-30})]
rows=[];body_rows=[]
for label,changes in bodies:
    bp=dict(base);bp.update(changes);knees=b.body(bp,True)
    shoulders={s:b.solver._shoulder(s) for s in 'lr'}
    body_rows.append({'label':label,'additional_controls':changes,'shoulders_world_m':{s:list(v) for s,v in shoulders.items()},'knees_deg':knees})
    for pitch in (45,55,65):
        for yaw in (-15,0,15,30):
            for x in (.10,.20,.30):
                for y in (-.85,-.95,-1.05):
                    p=dict(bp);p.update(tip=Vector((x,y,0)),pitch=pitch,yaw=yaw,roll=0)
                    T=b.tool_from_tip(p);z=(T.to_3x3()@Vector((0,0,1))).normalized()
                    Mh={s:T@source_G[s] for s in 'lr'}
                    interval=slide_interval(shoulders['l'],Mh['l'].translation,z)
                    slide=interval['minimum_m'];right_distance=(Mh['r'].translation-shoulders['r']).length
                    rlo,rhi=reach_range('r');right_reachable=rlo<=right_distance<=rhi
                    endpoint_left=None
                    if slide is not None:
                        # A copy proves what the proposed axial translation means.
                        # The source G and every orientation remain unmodified.
                        Gtrial=source_G['l'].copy();Gtrial.translation.z-=slide
                        endpoint_left=T@Gtrial
                    rows.append({'body':label,'tip_world_m':list(p['tip']),'pitch_deg':pitch,'yaw_deg':yaw,'roll_deg':0,
                         'left_fixed_wrist_world_m':list(Mh['l'].translation),
                         'left_fixed_distance_m':(Mh['l'].translation-shoulders['l']).length,
                         'left_reach_interval_m':list(reach_range('l')),'slide_reach_lower_bound':interval,
                         'minimum_slide_within_042m':slide is not None and slide<=.42,
                         'left_wrist_at_minimum_slide_world_m':list(endpoint_left.translation) if endpoint_left is not None else None,
                         'left_matrix_station_z_at_minimum_m':source_G['l'].translation.z-slide if slide is not None else None,
                         'left_canonical_grasp_station_at_minimum_m':.78-slide if slide is not None else None,
                         'right_wrist_world_m':list(Mh['r'].translation),'right_fixed_distance_m':right_distance,
                         'right_reach_interval_m':[rlo,rhi],'right_fixed_reachable':right_reachable})

summary={}
for label,_ in bodies:
    rr=[r for r in rows if r['body']==label]
    candidates=[r for r in rr if r['right_fixed_reachable'] and r['minimum_slide_within_042m']]
    candidates.sort(key=lambda r:r['slide_reach_lower_bound']['minimum_m'])
    summary[label]={'placements_checked':len(rr),'left_fixed_reachable_count':sum(r['slide_reach_lower_bound']['fixed_reachable'] for r in rr),
                    'both_fixed_reachable_count':sum(r['slide_reach_lower_bound']['fixed_reachable'] and r['right_fixed_reachable'] for r in rr),
                    'right_reachable_with_slide_count':len(candidates),'least_slide_examples':candidates[:5]}

# Vertical necessity independent of target X/Y and yaw. The rolled bound gives
# the BEST possible radial offset, even though that roll may not pass wrists.
lowest_S=min(r['shoulders_world_m']['l'][2] for r in body_rows)
Gl=source_G['l'].translation;length_to_tip=1.3-Gl.z;radial=math.hypot(Gl.x,Gl.y)
pmax=math.radians(65)
roll0_max=length_to_tip*math.sin(pmax)-Gl.y*math.cos(pmax)
any_roll_max=length_to_tip*math.sin(pmax)+radial*math.cos(pmax)
needed_wrist_z=lowest_S-reach_range('l')[1]
vertical={'scope':'Implemented body extrema listed above; ground tip Z0 and pitch45..65. Horizontal clavicle protraction does not change its shoulder height.',
          'lowest_measured_left_shoulder_z_m':lowest_S,'left_minimum_reachable_wrist_z_m':needed_wrist_z,
          'highest_fixed_left_wrist_z_roll0_m':roll0_max,'highest_fixed_left_wrist_z_any_rigid_roll_m':any_roll_max,
          'required_vertical_raise_even_with_any_roll_m':max(0.0,needed_wrist_z-any_roll_max),
          'axial_slide_lower_bound_roll0_m':max(0.0,(needed_wrist_z-roll0_max)/math.sin(pmax)),
          'axial_slide_lower_bound_any_rigid_roll_m':max(0.0,(needed_wrist_z-any_roll_max)/math.sin(pmax)),
          'fixed_wide_ground_reach_fails_this_vertical_bound':needed_wrist_z>any_roll_max}
candidate_comparisons=[]
cp=dict(base);cp.update(shoulder_l=30,shoulder_drop_l=25,shoulder_r=15,shoulder_drop_r=0)
b.body(cp,True);cs={s:b.solver._shoulder(s) for s in 'lr'}
for x in (.20,.25,.30):
    p=dict(cp);p.update(tip=Vector((x,-.85,0)),pitch=55,yaw=15,roll=10)
    T=b.tool_from_tip(p);z=(T.to_3x3()@Vector((0,0,1))).normalized()
    ml=T@source_G['l'];mr=T@source_G['r'];interval=slide_interval(cs['l'],ml.translation,z)
    slide=interval['minimum_m'];rlo,rhi=reach_range('r');rd=(mr.translation-cs['r']).length
    candidate_comparisons.append({'additional_body_lean_deg':0,'additional_root_drop_m':0,
       'clavicle_controls':{'Lpro':30,'Ldep':25,'Rpro':15,'Rdep':0},
       'tip_world_m':list(p['tip']),'pitch_deg':55,'yaw_deg':15,'roll_deg':10,
       'left_fixed_wrist_world_m':list(ml.translation),'left_shoulder_world_m':list(cs['l']),
       'slide_reach_lower_bound':interval,'left_canonical_station_at_minimum_m':.78-slide if slide is not None else None,
       'right_fixed_wrist_world_m':list(mr.translation),'right_shoulder_world_m':list(cs['r']),
       'right_fixed_distance_m':rd,'right_fixed_reachable':rlo<=rd<=rhi})
for s in 'lr':
    if max(abs(b.G[s][i][j]-source_G[s][i][j]) for i in range(4) for j in range(4))>1e-7:
        raise ValueError('Source grasp mutated')
finger_error=max(max(abs(b.pb[n].matrix_basis[i][j]-M[i][j]) for i in range(4) for j in range(4)) for n,M in source_fingers.items())
if finger_error>1e-6:raise ValueError('Source fingers mutated')
if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Original source changed')
out={'schema':'hoplite_r26_minimal_slide_reach/1','source':receipt(source),'protected_source_key':key_receipt,
     'helper_receipts_read_at_start':initial_receipts,'diagnostic':receipt(Path(__file__)),
     'source_hand_rel_matrices':{s:[list(row) for row in G] for s,G in source_G.items()},
     'source_canonical_grasp_stations_m':{'l':.78,'r':.06},
     'source_hand_matrix_station_z_m':{s:G.translation.z for s,G in source_G.items()},
     'fingers_unchanged_matrix_error':finger_error,'slide_direction':'left G translation.z decreases towards the handle; full hand orientation and radial translation remain original',
     'source_scene_saved':False,'source_initial_grasp_changed':False,'right_grasp_changed':False,
     'vertical_necessity':vertical,'body_configurations':body_rows,'summary_by_body':summary,'placements':rows,
     'zero_torso_native_candidate_geometry_comparison':candidate_comparisons,
     'limitations':['These are exact ray/sphere reach and native elbow-flexion lower bounds, not sufficient wrist or equipped-mesh acceptance.',
                    'The placement/body comparison is a finite stated grid, not a global minimum over every continuous posture.',
                    'A wrist-safe complete action may require a larger slide and must preserve original orientation/fingers and the exact initial p14 checkpoint.',
                    'No motion, collision, glove/shaft surface, appearance, hand overlap or author approval is certified.']}
(HERE/'minimal_slide_check.json').write_text(json.dumps(out,indent=2))
print('VERTICAL_NECESSITY',json.dumps(vertical),flush=True)
print('ZERO_TORSO_TIPX_COMPARISON',json.dumps(candidate_comparisons),flush=True)
for name,record in summary.items():
    print('REACH_SUMMARY',json.dumps({'body':name,**{k:v for k,v in record.items() if k!='least_slide_examples'},
                                   'least_slide':record['least_slide_examples'][0] if record['least_slide_examples'] else None}),flush=True)
print('MINIMAL_SLIDE_CHECK_DONE',flush=True)
