"""R24 geometry-only connected entry check; exact p14 grips, no scene save."""
import bpy, sys, json, math, copy, hashlib
from pathlib import Path
from mathutils import Vector, Quaternion

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import build_cycle as b

source_pitch=math.degrees(b.pitch0)
def knot(t,phase,**changes):
    row=dict(t=t,phase=phase,tip=list(b.TIP0),pitch=source_pitch,yaw=0,roll=0,
             lean=0,drop=0,forward=0,shift=0,turn=0,shoulder_l=0,
             shoulder_r=0,shoulder_drop_l=0,shoulder_drop_r=0)
    row.update(changes); return row
b.P=copy.deepcopy(b.P)
b.P['duration']=3.3; b.P['fps']=60
b.P['knots']=[knot(0,'approved primed'),knot(.24,'ready arms',shoulder_l=14),
    knot(.86,'entry geometry endpoint',tip=[.25,-.78,.02],pitch=65,yaw=30,
         lean=12,drop=.08,forward=-.02,shoulder_l=35,shoulder_drop_l=45),
    knot(3.3,'approved primed')]
for o in (b.rig,b.shovel,b.soil,b.shield): o.animation_data_clear()

def snapshot(t,row):
    heads=b.heads(['pelvis','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l'])
    out={'t':t,'pelvis':list(heads['pelvis']),'arms':{},'knees':row.get('knees',{}),
         'tip':list(b.sample(t)['tip'])}
    for s in 'lr':
        S,E,Wr=[heads[n+'_'+s] for n in ('upperarm','lowerarm','hand')]
        out['arms'][s]=dict(row.get('arms',{}).get(s,{}))
        out['arms'][s].update(shoulder=list(S),elbow=list(E),wrist=list(Wr),
             reach_m=(Wr-S).length,elbow_flexion=180-math.degrees((S-E).angle(Wr-E)),
             native_upper_quaternion=list((b.W @ b.pb['upperarm_'+s].matrix).to_quaternion().normalized()))
    return out

times=[i/60 for i in range(math.floor(.86*60)+1)]+[.86]
rows=[]; prev=None; failure=None
for i,t in enumerate(times):
    b.scene.frame_set(i+1)
    try:
        row=b.pose(t,prev)
        rows.append(snapshot(t,row)); prev=row
    except Exception as e:
        failure={'t':t,'error':str(e)}; break

start,end=rows[0],rows[-1]
summary={'sample_count':len(rows),'requested_samples':len(times),'failure':failure,
         'hip_displacement_m':(Vector(end['pelvis'])-Vector(start['pelvis'])).length,
         'hip_displacement_xyz_m':list(Vector(end['pelvis'])-Vector(start['pelvis'])),
         'arms':{}}
for s in 'lr':
    first,last=start['arms'][s],end['arms'][s]
    arm={ 'start_elbow_flexion_deg':first['elbow_flexion'],
          'end_elbow_flexion_deg':last['elbow_flexion'],
          'extension_change_deg':first['elbow_flexion']-last['elbow_flexion'],
          'start_reach_m':first['reach_m'],'end_reach_m':last['reach_m'],
          'reach_gain_m':last['reach_m']-first['reach_m'],
          'wrist_displacement_m':(Vector(last['wrist'])-Vector(first['wrist'])).length,
          'wrist_displacement_xyz_m':list(Vector(last['wrist'])-Vector(first['wrist'])),
          'shoulder_displacement_m':(Vector(last['shoulder'])-Vector(first['shoulder'])).length,
          'maximum_native_upper_step_deg':0,'maximum_native_upper_step_t':None,
          'maximum_elbow_step_m':0,'maximum_hand_error_m':0,
          'minimum_wrist_bound_margin_deg':None }
    margins=[]
    for j,row in enumerate(rows):
        a=row['arms'][s]
        if j:
            dq=Quaternion(a['native_upper_quaternion']).rotation_difference(Quaternion(rows[j-1]['arms'][s]['native_upper_quaternion'])).normalized()
            step=math.degrees(2*math.atan2(Vector((dq.x,dq.y,dq.z)).length,abs(dq.w)))
            if step>arm['maximum_native_upper_step_deg']:
                arm['maximum_native_upper_step_deg']=step; arm['maximum_native_upper_step_t']=row['t']
            arm['maximum_elbow_step_m']=max(arm['maximum_elbow_step_m'],(Vector(a['elbow'])-Vector(rows[j-1]['arms'][s]['elbow'])).length)
        arm['maximum_hand_error_m']=max(arm['maximum_hand_error_m'],a.get('position_error',0))
        for key in ('supination','extension','deviation_radial'):
            if key in a:
                low,high=b.solver.bounds[s][key]; margins.append(min(a[key]-low,high-a[key]))
    arm['minimum_wrist_bound_margin_deg']=min(margins,default=None)
    summary['arms'][s]=arm

receipt={'purpose':'Entry connectivity only; blade tip remains .02m above ground; no full-cycle or actual-mesh claim',
         'source':(b.H/b.P['baseline']).resolve().relative_to(b.H.parents[3]).as_posix(),'recipe_in_memory':b.P,
         'builder_sha256':hashlib.sha256((b.H/'build_cycle.py').read_bytes()).hexdigest(),
         'solver_sha256':hashlib.sha256((b.H/'arm_solver.py').read_bytes()).hexdigest(),
         'summary':summary,'rows':rows}
(HERE/'entry_motion_check.json').write_text(json.dumps(receipt,indent=2))
print('R24_ENTRY_CHECK',json.dumps(summary),flush=True)
