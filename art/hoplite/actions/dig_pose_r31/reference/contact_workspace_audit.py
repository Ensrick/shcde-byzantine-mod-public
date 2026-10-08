"""Bounded read-only original-grasp workspace geometry for R31; no pose is saved."""
import bpy,hashlib,json,math,sys,itertools,time
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;ACTION=HERE.parent;REPO=ACTION.parents[3]
SOURCE=ACTION.parent/'dig_r20/out/key/p14.blend'
EXPECTED='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
KEY=REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
PARAMS=ACTION.parent/'dig_r20/key_primed_v14.json'
CALIBRATION=ACTION.parent/'dig_grip_r14/surface_calibration.json'
HELPERS=ACTION.parent/'dig_arm_push_r26'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vec(v):return [float(x) for x in v]
def receipt(p):return {'path':p.relative_to(REPO).as_posix(),'sha256':sha(p)}
if Path(bpy.data.filepath).resolve()!=SOURCE.resolve() or sha(SOURCE)!=EXPECTED:raise ValueError('Load pinned original p14 only')
sys.path.insert(0,str(HELPERS));import build_cycle as d
START=time.monotonic();protect={p:sha(p) for p in [SOURCE,KEY,PARAMS,CALIBRATION,HELPERS/'build_cycle.py',HELPERS/'arm_solver.py',Path(__file__).resolve()]}
K=json.loads(KEY.read_bytes());cal=json.loads(CALIBRATION.read_bytes());parameters=json.loads(PARAMS.read_bytes())
R=d.rig;W=d.W;pb=d.pb;G={s:Matrix(K['hand_rel'][s]) for s in 'lr'}
def torso_measure():
    points={n:(W@pb[n].matrix).translation for n in ('pelvis','spine_01','spine_03')}
    axis=points['spine_03']-points['pelvis'];spine=points['spine_03']-points['spine_01']
    return {'pelvis_to_upper_spine_inclination_deg':math.degrees(math.atan2(Vector((axis.x,axis.y,0)).length,axis.z)),
            'lower_to_upper_spine_inclination_deg':math.degrees(math.atan2(Vector((spine.x,spine.y,0)).length,spine.z)),
            'points_world_m':{n:vec(v) for n,v in points.items()}}
source={'torso':torso_measure(),'shaft_axis_world':vec(d.T0.to_3x3().col[2]),'nominal_tip_world_m':vec(d.TIP0),
        'shovel_origin_world_m':vec(d.T0.translation),'shaft_pitch_deg':math.degrees(d.pitch0),
        'authored_body_parameters':{n:parameters.get(n) for n in ('pelvis_offset','pelvis_bend_deg','spine_bend_deg')}}
for s in 'lr':
    S,E,H=[(W@pb[n+s].matrix).translation for n in ('upperarm_','lowerarm_','hand_')]
    channel=G[s]@Matrix(cal[s]['channel_hand_local']);g=G[s].translation
    source[s]={'full_hand_relative_tool':[vec(q) for q in G[s]],'wrist_station_z_m':g.z,'wrist_radial_offset_m':math.hypot(g.x,g.y),
               'calibrated_channel_center_tool_m':vec(channel.translation),'calibrated_grasp_station_z_m':channel.translation.z,
               'tip_to_wrist_axial_distance_m':1.3-g.z,'shoulder_world_m':vec(S),'elbow_world_m':vec(E),'wrist_world_m':vec(H),
               'segment_lengths_m':list(d.solver.lengths[s]),'segment_length_sum_m':sum(d.solver.lengths[s]),
               'max_reach_with_original3deg_elbow_min_m':math.sqrt(sum(x*x for x in d.solver.lengths[s])+2*math.prod(d.solver.lengths[s])*math.cos(math.radians(3)))}
source['wrist_axial_spacing_m']=abs(G['l'].translation.z-G['r'].translation.z)
source['wrist_center_separation_m']=(G['l'].translation-G['r'].translation).length
source['calibrated_grasp_axial_spacing_m']=source['l']['calibrated_grasp_station_z_m']-source['r']['calibrated_grasp_station_z_m']
shovel=bpy.data.objects['B3_Shovel'];verts=[v.co for v in shovel.data.vertices]
source['shovel_local_geometry']={'total_axis_length_m':max(v.z for v in verts)-min(v.z for v in verts),
    'wood_handle_z_bounds_m':[min(v.z for v in verts[:16]),max(v.z for v in verts[:16])],
    'metal_socket_z_bounds_m':[min(v.z for v in verts[16:32]),max(v.z for v in verts[16:32])],
    'blade_z_bounds_m':[min(v.z for v in verts[32:]),max(v.z for v in verts[32:])],
    'wood_handle_midpoint_z_m':.5*(min(v.z for v in verts[:16])+max(v.z for v in verts[:16])),
    'wood_only_before_socket_midpoint_z_m':.5*min(v.z for v in verts[16:32])}
# Source hand-surface vertices near the original cylinder are a finite geometric
# contact proxy, not a newly solved finger pose or a proof of pressure/contact.
arm=bpy.data.objects['Male_Peasant_Arms'];evaluated=arm.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
try:
    for s in 'lr':
        groupids={g.index for g in arm.vertex_groups if g.name=='hand_'+s or (g.name.endswith('_'+s) and g.name.startswith(('thumb','index','middle','ring','pinky')))}
        close=[]
        for vertex in mesh.vertices:
            weight=sum(g.weight for g in vertex.groups if g.group in groupids)
            if weight<.75:continue
            co=d.T0.inverted()@(evaluated.matrix_world@vertex.co);rho=math.hypot(co.x,co.y)
            if 0<=co.z<=1.05 and abs(rho-.017)<=.010:close.append({'source_vertex':vertex.index,'tool_xyz_m':vec(co),'radial_m':rho,'hand_finger_weight':weight})
        source[s]['near_shaft_hand_surface_proxy']={'radial_tolerance_from017m_cylinder_m':.010,'sample_count':len(close),
            'axial_bounds_m':[min(q['tool_xyz_m'][2] for q in close),max(q['tool_xyz_m'][2] for q in close)] if close else None,
            'radial_bounds_m':[min(q['radial_m'] for q in close),max(q['radial_m'] for q in close)] if close else None,
            'examples':close[:6],'coverage':'Original evaluated hand/finger vertices withdominant>.75weight andwithin1cm ofcylinder; proxy only, nofinger changes.'}
finally:evaluated.to_mesh_clear()
revised=[]
for offset in (.15,.22):
    revised.append({'initial_LH_offset_toward_handle_m':offset,
        'constant_LH_calibrated_grasp_station_m':source['l']['calibrated_grasp_station_z_m']-offset,
        'constant_LH_wrist_station_m':source['l']['wrist_station_z_m']-offset,
        'constant_calibrated_grasp_spacing_m':source['calibrated_grasp_axial_spacing_m']-offset,
        'further_allowed006m_LH_travel_grasp_station_m':source['l']['calibrated_grasp_station_z_m']-offset-.06,
        'source_orientation_radial_fingers_retained':True})
# Only the documented modest body band is sampled. Ordinary left-girdle values
# are reported explicitly; they are not claimed as a global shoulder search.
rows=[];minimum={};minima={dep:{'z':float('inf')} for dep in (0,15,25,30,40)}
strata={str(drop)+'/'+str(dep):{'z':float('inf')} for drop in (0,.06,.18,.22) for dep in (0,15,25,30,40)}
for lean,drop,pro,dep in itertools.product((-12,-6,0),(0,.06,.18,.22),(0,15,30),(0,15,25,30,40)):
    if time.monotonic()-START>45:raise ValueError('Bounded audit timeout; no partial pass')
    p={'lean':lean,'drop':drop,'forward':0,'shift':0,'turn':0,'shoulder_l':pro,'shoulder_drop_l':dep,'shoulder_r':0,'shoulder_drop_r':0}
    d.body(p,legs=False);S=(W@pb['upperarm_l'].matrix).translation.copy()
    row={'params':p,'L_shoulder_world_m':vec(S)};rows.append(row)
    if S.z<minima[dep]['z']:minima[dep]={'z':S.z,'row':row}
    label=str(drop)+'/'+str(dep)
    if S.z<strata[label]['z']:strata[label]={'z':S.z,'row':row}
rho=source['l']['wrist_radial_offset_m'];a=source['l']['tip_to_wrist_axial_distance_m'];Lmax=source['l']['max_reach_with_original3deg_elbow_min_m']
bound_rows=[]
for pitch,depth,slide in itertools.product((40,45,48),(.06,.08),(0,.06,.15,.21,.22,.28)):
    p=math.radians(pitch)
    # Rigid roll can orient every radial offset toward +worldZ, so this is a
    # favorable upper bound over ALL yaw/roll/toolXY placements, not a sampled
    # wrist orientation. Original anatomy/thumb gates can only reduce it.
    upper_z=-depth+(a+slide)*math.sin(p)+rho*math.cos(p)
    allowed_shoulder_z=upper_z+Lmax
    body={}
    for dep,record in minima.items():
        min_z=record['z'];required_slide=max(0.,(min_z-Lmax+depth-rho*math.cos(p))/math.sin(p)-a)
        body[str(dep)]={'sampled_min_shoulder_z_m':min_z,'maximum_L_wrist_z_m_over_all_yaw_roll':upper_z,
                        'maximum_reachable_shoulder_z_m':allowed_shoulder_z,'vertical_necessary_gap_beyond_arm_m':min_z-allowed_shoulder_z,
                        'minimum_slide_from_vertical_bound_m':required_slide,'geometrically_unreachable_in_sampled_body_band':min_z>allowed_shoulder_z,
                        'lowest_shoulder_body_params':record['row']['params']}
    bound_rows.append({'pitch_deg':pitch,'nominal_tip_depth_m':depth,'allowed_left_slide_m':slide,'ordinary_shoulder_depression_cases':body})
# Demonstrate exact actual hand locations for the most favorable pitch/depth at
# a few fixed rotations, not merely an abstract bound. ToolX/Y cannot cure the
# vertical deficit, so no broad translation or native wrist-fit search is run.
actual=[]
best=min(minima.values(),key=lambda v:v['z']);d.body(best['row']['params'],legs=False)
S=(W@pb['upperarm_l'].matrix).translation.copy()
for roll in (-30,0,30):
    p={**best['row']['params'],'pitch':48,'yaw':0,'roll':roll,'tip':Vector((.2,-.85,-.06))}
    T=d.tool_from_tip(p)
    for slide in (.15,.22,.28):
        gl=G['l'].copy();gl.translation.z-=slide;H=(T@gl).translation
        actual.append({'roll_deg':roll,'slide_l_m':slide,'L_shoulder_world_m':vec(S),'L_wrist_world_m':vec(H),'vertical_gap_m':S.z-H.z,
                       'full_distance_m':(H-S).length,'original_max_reach_m':Lmax,'RH_wrist_world_m':vec((T@G['r']).translation)})
for p,value in protect.items():
    if sha(p)!=value:raise ValueError('Protected source/helper changed during audit')
out={'schema':'hoplite_contact_workspace_r31/1','scope':'Bounded read-only source geometry and necessary reach inequalities. No new static pose, action, grip authorization or global infeasibility claim.',
     'source':receipt(SOURCE),'key':receipt(KEY),'script':receipt(Path(__file__).resolve()),'helpers':[receipt(p) for p in protect if p not in (SOURCE,KEY,Path(__file__).resolve())],
     'original_p14':source,'new_revised_middle_LH_contact_options':revised,'sampled_body_count':len(rows),'sampled_body_bounds':{'additional_lean_deg':[-12,0],'additional_drop_m':[0,.22],
        'drop_samples_m':[0,.06,.18,.22],
        'left_protraction_deg_samples':[0,15,30],'left_depression_deg_samples':[0,15,25,30,40],'feet_not_solved':'These necessary shoulder positions precede planted-foot feasibility; adding foot constraints cannot enlarge this sampled workspace.'},
     'sampled_lowest_L_shoulder_by_depression_deg':{str(k):v for k,v in minima.items()},
     'sampled_lowest_L_shoulder_by_drop_and_depression':strata,'necessary_vertical_reach_bounds':bound_rows,
     'actual_fixed_G_wrist_examples':actual,'original_arm_bounds':d.solver.bounds,
     'interpretation':['The source RH calibrated grasp is near the top end, source LH grasp lower on shaft; actual wrist axial spacing differs slightly because hand calibration is retained.',
        'At fixed LH socket, a buried blade and shallowshaft force the LH wrist low. Favorable maximumheight already permits arbitrary rigidyaw/roll; actual wrist/finger/clearance constraints only shrink feasibility.',
        'Changing only RHstation cannot alter the LH wrist height or rescue a failed LH vertical reach bound. No RH contact was changed.',
        'Original0..6cm travel and revised initial15..22cm offset plus<=6cm travel are separated; only root/author canchoose the revised contact.',
        'Sampled18..22cm crouch is an explicitly new preload option, not a claim that lowdrop was feasible. Feet/knees/garment/hip appearance need native fitting.',
        'Lowering an already nearmax-reach p14 tool without changing the body does not create missing LH reach. Original lower-start and buriedfinish must each be checked natively.'],
     'seconds':time.monotonic()-START,'scene_saved':False,'source_files_changed':False,'author_approved':False}
OUT=ACTION/'out/contact_workspace_audit.json';OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8',newline='\n')
print('R31_CONTACT_WORKSPACE',json.dumps({'out':receipt(OUT),'source_grasps':{s:source[s] for s in 'lr'},'spacing':source['calibrated_grasp_axial_spacing_m'],
    'sampled_lowest_shoulders':out['sampled_lowest_L_shoulder_by_depression_deg'],'most_favorable_bound':bound_rows[-2:],'seconds':out['seconds']}),flush=True)
