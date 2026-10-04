"""Measure the actual R65 draw-arm chain before attempting smoothing."""
import sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_unroll_r65 as old
c=old.c;base=old.base
OUT=HERE.parents[1]/'review/draw_arm_r66'
def physical(p,side='r'):
    w=p.head('hand_'+side);tips=[p.head(n+'_01_'+side) for n in ('index','middle','ring','pinky')]
    y=(sum(tips,Vector())/4-w).normalized()
    fore=(w-p.head('lowerarm_'+side)).normalized()
    return math.degrees(y.angle(fore))
def main():
    s=old.setup();rows=json.loads((c.OUT/'fit_probe.json').read_text());cal=c.fit.audit.calibration(base.br.Pose(s['stage'].sc.rig).fk({}),'r')
    out=[];last=None
    for i,row in enumerate(rows):
        f=c.r62.restore(s,c.old.apply(s,i),row);p=f['pose'];basis=p.basis()
        measured=c.fit.audit.measure(p,cal,'r')
        steps={n:c.short_delta(p.m[n].to_quaternion(),last.m[n].to_quaternion()) for n in ('upperarm_r','lowerarm_r','hand_r')} if last else {}
        rec=dict(phase=i+1,physical_wrist_bend_deg=physical(p),step_deg=steps,**measured,
            hand_matrix=list(map(list,p.m['hand_r'])),palm=list(p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation),
            elbow=list(p.head('lowerarm_r')),shoulder=list(p.head('upperarm_r')),head=list(p.head('Head')),
            basis={n:list(map(list,basis[n])) for n in ('upperarm_r','lowerarm_r','hand_r')})
        out.append(rec);last=p
        print('## R66 source',i+1,'step', {n:round(v,1) for n,v in steps.items()},'wrist',round(rec['physical_wrist_bend_deg'],1),'hinge',round(rec['hinge_plane_error_deg'],1),flush=True)
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'diagnosis.json').write_text(json.dumps(dict(source_rows_sha256=base.sha(c.OUT/'fit_probe.json'),checks=out,calibration={k:list(v) if isinstance(v,Vector) else v for k,v in cal.items()}),indent=2))
if __name__=='__main__':main()
