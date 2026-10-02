"""Diagnose rejected R43 against the actual source elbow frame, not local X."""
import sys, math, json
from pathlib import Path
from mathutils import Vector, Quaternion
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hip_thrust_r43 as old

OUT = old.base.ART/'border_rider/review/arm_controls_r44'

def short_angle(q):
    a=math.degrees(q.angle)
    return min(a,360-a)

def split(q,axis):
    q=q.normalized()
    v=Vector((q.x,q.y,q.z)); t=axis*v.dot(axis)
    twist=Quaternion((q.w,t.x,t.y,t.z))
    if twist.magnitude < 1e-7: return 180.,180.
    twist.normalize()
    signed=math.degrees(2*math.atan2(Vector((twist.x,twist.y,twist.z)).dot(axis),twist.w))
    signed=(signed+180)%360-180
    return signed,short_angle(q@twist.inverted())

def calibration(p,side):
    up,lo,ha=('upperarm_'+side,'lowerarm_'+side,'hand_'+side)
    u=(p.head(lo)-p.head(up)).normalized()
    f=(p.head(ha)-p.head(lo)).normalized()
    n=u.cross(f)
    if n.length<.02: raise RuntimeError('Source elbow too straight to calibrate')
    n.normalize()
    return {'hinge_upper':p.m[up].to_3x3().inverted()@n,
            'hinge_lower':p.m[lo].to_3x3().inverted()@n,
            'source_flex_deg':math.degrees(u.angle(f)),
            'upper_x_error_deg':math.degrees(n.angle(p.axis(up,0)))}

def measure(p,c,side):
    up,lo,ha=('upperarm_'+side,'lowerarm_'+side,'hand_'+side)
    u=(p.head(lo)-p.head(up)).normalized(); f=(p.head(ha)-p.head(lo)).normalized()
    n=u.cross(f)
    if n.length<.02: raise RuntimeError('Degenerate posed elbow frame')
    n.normalize()
    h=p.m[up].to_3x3()@c['hinge_upper']
    relative=p.basis([lo])[lo].to_quaternion()
    hinge_delta,off_hinge=split(relative,c['hinge_lower'])
    wrist=p.basis([ha])[ha].to_quaternion()
    wrist_roll,wrist_swing=split(wrist,Vector((0,1,0)))
    return {'elbow_flex_deg':math.degrees(u.angle(f)),
            'hinge_plane_error_deg':math.degrees(n.angle(h)),
            'lower_local_hinge_delta_deg':hinge_delta,
            'lower_off_hinge_swing_deg':off_hinge,
            'wrist_local_axial_roll_deg':wrist_roll,
            'wrist_local_swing_deg':wrist_swing,
            'upper_basis_wxyz':list(p.basis([up])[up].to_quaternion()),
            'lower_basis_wxyz':list(relative),'hand_basis_wxyz':list(wrist)}

def main():
    original=old.choose
    def capture(actor,rest):
        choice=original(actor,rest)
        source=actor.rider.pose0
        c=calibration(source,'r')
        rows=[]
        for i in range(145):
            p,_,_,_=old.solve(actor,rest,i/144,choice[1],choice[2])
            rows.append({'phase':i/144,**measure(p,c,'r')})
        data={'source_scene':str(old.source.REFERENCE),'source_sha256':old.base.sha(old.source.REFERENCE),
              'calibration':{k:list(v) if isinstance(v,Vector) else v for k,v in c.items()},
              'source_frame':measure(source,c,'r'),'rejected_R43':rows}
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'rejected_audit.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
        print('## R44 source calibration',data['calibration'],flush=True)
        print('## R44 rejected ranges',{k:[min(x[k] for x in rows),max(x[k] for x in rows)]
              for k in ('hinge_plane_error_deg','lower_off_hinge_swing_deg','wrist_local_axial_roll_deg','wrist_local_swing_deg')},flush=True)
        return choice
    old.choose=capture;old.OUT=OUT/'_work'
    if '--solve-only' not in sys.argv:sys.argv.append('--solve-only')
    old.main()

if __name__=='__main__':main()
