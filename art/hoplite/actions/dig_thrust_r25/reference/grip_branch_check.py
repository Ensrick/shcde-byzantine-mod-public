"""Bounded, non-saving R25 elbow-circle diagnosis on original approved p14.

Enumerates explicit nearby tool alternatives, or a coupled near-feasible target.
Neither grip nor anatomical bounds can change. A sampled circle is not a
continuous certificate or an authored animation; clearance is a point proxy.
"""
import bpy, sys, math, json, hashlib
from pathlib import Path
from collections import Counter
from mathutils import Vector, Matrix

HERE=Path(__file__).resolve().parent
H=HERE.parent
REPO=H.parents[3]
sys.path.insert(0,str(H))
source=Path(bpy.data.filepath)
EXPECTED='98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4'
if hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED:
    raise ValueError('Load the unchanged original p14 scene')
# Inspected import: source data reads and in-memory bindings only; main is guarded.
import build_cycle as b
from arm_solver import wrist_decomp
import validate_cycle as checks

old_path=H.parent/'dig_lever_r24'/'cycle.json'
old=json.loads(old_path.read_text())
entry=next(k for k in old['knots'] if k['phase']=='shove')
finger_basis={n:M.copy() for n,M in b.BASE.items()
              if any(x in n for x in ('thumb_','index_','middle_','ring_','pinky_'))}

def receipt(path):
    return {'path':path.resolve().relative_to(REPO).as_posix(),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def xyz(p):return [float(x) for x in p]

def ring(side,Mh,forward):
    solver=b.solver;S=solver._shoulder(side);Wr=Mh.translation
    out={'side':side,'shoulder':xyz(S),'wrist':xyz(Wr),
         'wrist_z_minus_shoulder_m':float(Wr.z-S.z),
         'wrist_forward_of_shoulder_m':float((Wr-S).dot(forward)),
         'frozen_bounds':solver.bounds[side]}
    try:C,r,u=solver._circle(side,S,Wr)
    except Exception as e:
        out.update({'reachable':False,'reason':str(e)});return out,None
    out['reachable']=True
    out['geometric_min_elbow_z_minus_shoulder_m']=float(C.z-r*math.sqrt(max(0,1-u.z*u.z))-S.z)
    axis=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda a:abs(a.dot(u)))
    v=(axis-u*axis.dot(u)).normalized();w=u.cross(v).normalized()
    tool=Mh @ solver.grip_rel_inv[side]
    shaft=(tool.to_3x3() @ Vector((0,0,1))).normalized()
    flex=180-math.degrees((S-(C+r*v)).angle(Wr-(C+r*v)))
    counts=Counter();rejected=Counter();target_rejected=Counter();best=None;min_safe=None
    wrist_min=None;nearest_wrist=None
    for i in range(1440):
        phi=math.radians(i*.25);E=C+r*(v*math.cos(phi)+w*math.sin(phi))
        dz=float(E.z-S.z);front=float((E-S).dot(forward))
        requested=dz<=-.10 and front>=0
        counts['samples']+=1
        if dz<=-.10:counts['geometric_below_10cm']+=1
        if requested:counts['geometric_down10cm_front_positive']+=1
        dc=wrist_decomp(side,S,E,Wr,Mh.to_3x3(),solver.axes[side],shaft)
        reasons=[]
        if dc is None:reasons=['singular_wrist']
        else:
            dc['elbow_flexion']=flex
            for name,(lo,hi) in solver.bounds[side].items():
                if not lo<=dc[name]<=hi:reasons.append(name)
            if dc['thumb_to_blade']<.2:reasons.append('thumb_direction')
            penalty=sum(max(lo-dc[n],0,dc[n]-hi)**2 for n,(lo,hi) in solver.bounds[side].items())
            if nearest_wrist is None or penalty<nearest_wrist['squared_bound_error_deg']:
                nearest_wrist={'squared_bound_error_deg':penalty,'elbow':xyz(E),'anatomy':dc,
                               'elbow_z_minus_shoulder_m':dz,'forward_of_shoulder_m':front}
        if reasons:
            rejected.update(reasons)
            if requested:target_rejected.update(reasons)
            continue
        counts['wrist_allowed']+=1
        if wrist_min is None or dz<wrist_min['elbow_z_minus_shoulder_m']:
            wrist_min={'elbow':xyz(E),'elbow_z_minus_shoulder_m':dz,'forward_of_shoulder_m':front,'anatomy':dc}
        clearance,_,reason=solver._clearance_row(side,S,E,Wr)
        if reason:
            rejected.update([reason])
            if requested:target_rejected.update([reason])
            continue
        counts['point_clearance_allowed']+=1
        row={'elbow':xyz(E),'elbow_z_minus_shoulder_m':dz,'forward_of_shoulder_m':front,
             'phi_deg':i*.25,'anatomy':dc,'clearance_m':clearance}
        if min_safe is None or dz<min_safe['elbow_z_minus_shoulder_m']:min_safe=row
        if dz<=-.1 and front>=0:counts['safe_down10cm_front_positive']+=1
        if requested:
            counts['safe_requested']+=1
            # Preserve a clear anatomical/clearance margin among requested poses.
            margin=min(min(dc[n]-lo,hi-dc[n]) for n,(lo,hi) in solver.bounds[side].items())
            cost=-margin+20*abs(front-.15)+10*abs(dz+.15)
            if best is None or cost<best[0]:best=(cost,E.copy(),row)
    out.update({'counts':dict(counts),'rejection_counts':dict(rejected),
                'requested_pose_rejection_counts':dict(target_rejected),
                'nearest_wrist_to_bounds':nearest_wrist,
                'minimum_wrist_allowed_elbow':wrist_min,'minimum_safe_elbow':min_safe,
                'selected_requested_elbow':best[2] if best else None})
    return out,best[1] if best else None

coupled='--coupled' in sys.argv
cases=[('R24_shove',{}),
       ('pitch65',{'pitch':65}),
       ('pitch60',{'pitch':60}),
       ('deeper_tip12',{'tip_z':-.12}),
       ('pitch65_deeper12',{'pitch':65,'tip_z':-.12}),
       ('pitch65_deeper12_nearer',{'pitch':65,'tip_z':-.12,'tip_y':-.65})]
if coupled:
    cases=[('closest_roll'+str(roll),{'pitch':75,'yaw':40,'tip_z':-.12,'tip_y':-.70,
                                  'lean':22,'shoulder_l':35,'shoulder_drop_l':60,'roll':roll})
           for roll in (0,-4,4,-8,8,-12,12)]
if '--lower' in sys.argv:
    coupled=True
    cases=[('lower_pitch'+str(pitch),{'pitch':pitch,'yaw':40,'tip_z':-.12,'tip_y':-.70,
                                    'lean':22,'shoulder_l':35,'shoulder_drop_l':60})
           for pitch in (60,55,50)]
if '--raised' in sys.argv:
    coupled=True
    common={'pitch':65,'yaw':30,'tip_z':-.08,'tip_y':-.70,'lean':18,
            'shoulder_l':35,'shoulder_drop_l':60,'shoulder_r':20}
    cases=[('raisedR20',dict(common,shoulder_drop_r=-20)),
           ('raisedR35',dict(common,shoulder_drop_r=-35)),
           ('raisedR35pitch60',dict(common,shoulder_drop_r=-35,pitch=60)),
           ('raisedR35pitch55shallow',dict(common,shoulder_drop_r=-35,pitch=55,tip_z=-.04)),
           ('raisedR35pitch60nearer',dict(common,shoulder_drop_r=-35,pitch=60,tip_y=-.66))]
if '--raised_zero_protraction' in sys.argv:
    coupled=True
    common={'pitch':65,'yaw':30,'tip_z':-.08,'tip_y':-.70,'lean':18,
            'shoulder_l':35,'shoulder_drop_l':60,'shoulder_r':0}
    cases=[('raisedR20pro0',dict(common,shoulder_drop_r=-20)),
           ('raisedR35pro0',dict(common,shoulder_drop_r=-35)),
           ('raisedR20pro0pitch60',dict(common,shoulder_drop_r=-20,pitch=60)),
           ('raisedR20pro0pitch55shallow',dict(common,shoulder_drop_r=-20,pitch=55,tip_z=-.04))]
if '--costume_bounded' in sys.argv:
    coupled=True
    common={'pitch':55,'yaw':30,'tip_z':-.04,'tip_y':-.70,
            'shoulder_l':35,'shoulder_r':0,'shoulder_drop_r':-35}
    cases=[('lean30Ldep30',dict(common,lean=30,shoulder_drop_l=30)),
           ('lean35Ldep30',dict(common,lean=35,shoulder_drop_l=30)),
           ('lean30Ldep40',dict(common,lean=30,shoulder_drop_l=40)),
           ('lean35Ldep40',dict(common,lean=35,shoulder_drop_l=40)),
           ('lean35Ldep30surface',dict(common,lean=35,shoulder_drop_l=30,tip_z=0)),
           ('lean35Ldep40p60surface',dict(common,lean=35,shoulder_drop_l=40,pitch=60,tip_z=0))]
if '--forward_tool' in sys.argv:
    coupled=True
    common={'pitch':55,'yaw':30,'tip_z':-.04,'lean':30,
            'shoulder_l':35,'shoulder_drop_l':30,'shoulder_r':0,'shoulder_drop_r':-35}
    cases=[('front76Ldep30',dict(common,tip_y=-.76)),
           ('front80Ldep30',dict(common,tip_y=-.80)),
           ('front80lean35Ldep40',dict(common,tip_y=-.80,lean=35,shoulder_drop_l=40))]
if '--forward_body_margin' in sys.argv:
    coupled=True
    common={'pitch':55,'yaw':30,'tip_z':-.04,'tip_y':-.80,'lean':30,
            'shoulder_l':35,'shoulder_drop_l':30,'shoulder_r':0,'shoulder_drop_r':-35}
    cases=[('front80body0',dict(common,forward=0)),
           ('front80body02',dict(common,forward=.02)),
           ('front82body0',dict(common,forward=0,tip_y=-.82))]
records=[]
for label,changes in cases:
    p=dict(entry);p['tip']=Vector(entry['tip'])
    for name,value in changes.items():
        if name=='tip_z':p['tip'].z=value
        elif name=='tip_y':p['tip'].y=value
        else:p[name]=value
    b.solver.previous_applied_twist.clear()
    knees=b.body(p,legs=True)
    T=b.tool_from_tip(p);b.shovel.matrix_world=T
    b.solver.clearance=b.clearance_factory()
    b.solver.minimum_clearance={'torso':.02,'shield':.05}
    turn=math.radians(-20+p['turn']);forward=Vector((math.sin(turn),-math.cos(turn),0))
    rr,E=ring('r',T @ b.G['r'],forward)
    requested_right=E is not None
    if E is None and rr.get('minimum_safe_elbow'):
        E=Vector(rr['minimum_safe_elbow']['elbow'])
    lr,_=ring('l',T @ b.G['l'],forward)
    rec={'label':label,'changes':changes,'tip':xyz(p['tip']),'pitch':p['pitch'],'yaw':p['yaw'],
         'knees':knees,'forward_axis_world':xyz(forward),'right':rr,'both_arms_feasible':False}
    rec['left_circle']=lr
    rec['requested_right_elbow_met']=requested_right
    rec['actual_right_elbow']=xyz(E) if E is not None else None
    # Left arm follows the native bounded selector, while R is the sampled
    # requested branch. This is a static existence test, never a motion bake.
    try:
        cur=b.W @ b.pb['upperarm_l'].matrix
        guide=cur @ b.base_up['l'].inverted() @ b.base_E['l']
        El,left=b.solver.solve('l',T @ b.G['l'],guide)
        rec['left']=left
        if E is not None:
            b.solver.apply('l',T @ b.G['l'],El)
            b.solver.apply('r',T @ b.G['r'],E)
            errors={}
            for s in 'lr':
                actual=b.W @ b.pb['hand_'+s].matrix;target=T @ b.G[s]
                q=actual.to_quaternion().rotation_difference(target.to_quaternion()).normalized()
                errors[s]={'position_m':float((actual.translation-target.translation).length),
                           'rotation_deg':math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))}
            if max(e['position_m'] for e in errors.values())>2e-5 or max(e['rotation_deg'] for e in errors.values())>.02:
                raise ValueError('Full fixed hand transform failed')
            finger_error=max(max(abs(b.pb[n].matrix_basis[i][j]-M[i][j]) for i in range(4) for j in range(4))
                             for n,M in finger_basis.items())
            if finger_error>1e-6:raise ValueError('Protected finger basis changed')
            rec['both_arms_feasible']=True;rec['hand_errors']=errors;rec['finger_basis_error']=finger_error
            armor=checks.evaluated_triangles(['Byzantine_Quilted_Cuirass'],b.rig)
            sh=checks.evaluated_triangles(['Byzantine_Left_Forearm_Shield'],b.rig)
            pairs={}
            for s in 'lr':
                arm=checks.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],b.rig,s,distal=True)
                for name,other in [('cuirass',armor),('shield',sh)]:
                    pairs[s+'_'+name]=checks.overlap_report(arm,other)['narrow_phase']
            rec['actual_distal_mesh_pairs']=pairs
    except Exception as e:rec['static_failure']=str(e)
    records.append(rec)
    print('BRANCH_CASE',json.dumps({'label':label,'both':rec['both_arms_feasible'],'right':{k:rr.get(k) for k in ('wrist_z_minus_shoulder_m','geometric_min_elbow_z_minus_shoulder_m','counts')},'failure':rec.get('static_failure')}),flush=True)

if hashlib.sha256(source.read_bytes()).hexdigest()!=EXPECTED:raise ValueError('Original source changed')
out={'schema':'hoplite_r25_grip_branch_check/1','source':receipt(source),
     'recipes_and_helpers':{'frozen_r24_recipe':receipt(old_path),'builder':receipt(H/'build_cycle.py'),
                           'arm_solver':receipt(H/'arm_solver.py'),'mesh_helper':receipt(H/'validate_cycle.py'),
                           'diagnostic':receipt(Path(__file__))},
    'scope':'Explicit static tool targets; coupled near-feasible roll probe.' if coupled else 'Six explicit static tool targets. Both complete p14 hand/tool matrices and original fingers fixed. No save or core edit.',
     'circle_step_deg':.25,'requested_elbow':{'below_own_shoulder_m':.10,'forward_of_own_shoulder_m':0},
     'records':records,'limitations':['Circle sampling is not a mathematical continuous feasibility certificate.',
                  'Point-envelope clearance and sampled distal mesh checks are separate; source sleeve joins can cross.',
                  'No native/half-frame motion, velocity, recovery, skinning visibility or author acceptance is certified.']}
(HERE/'grip_branch_check.json').write_text(json.dumps(out,indent=2))
print('BRANCH_CHECK_DONE',flush=True)
