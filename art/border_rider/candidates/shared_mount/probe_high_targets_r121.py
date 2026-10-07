"""Probe reachable high-target key paths without widening native arm bounds."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import high_stab_r121 as r

def main():
    old,source,rig,body,arm=r.receipt();original=rig.animation_data.action;trials=[]
    for tilt in (.25,.35):
        for xpos in (-.50,-.58,-.66):
            height=1.60
            r.DIRECTION=Vector((0,-1,tilt)).normalized();r.READY=Vector((xpos,-.30,height));r.BACK=Vector((xpos,-.13,height));r.REACH=r.BACK+r.DIRECTION*.60;r.use_direction();keys=[]
            for frame in (1,7,12,17):
                rig.animation_data.action=original;bpy.context.scene.frame_set(frame);rig.animation_data.action=None
                r.body_overlay(rig,body,frame);seed=r.controls_vector(rig,source['setup']);parent=r.build.matrices(rig,[arm.parent])[arm.parent];right,forward=body.frame()
                x,metrics=arm.solve(r.target(frame),parent,seed,seed[3],right,forward)
                keys.append({'frame':frame,'target':list(r.target(frame)),'controls':x.tolist(),'metrics':metrics})
            row={'tilt':tilt,'height':height,'xpos':xpos,'maximum_fit_error_m':max(k['metrics']['target_error_m'] for k in keys),'minimum_palm_down_dot':min(k['metrics']['palm_down_dot'] for k in keys),'maximum_shaft_angle_error_deg':max(k['metrics']['shaft_target_angle_deg'] for k in keys),'keys':keys};trials.append(row)
            print('## high trial',json.dumps({k:v for k,v in row.items() if k!='keys'}),flush=True)
    out=r.OUT/'_work';out.mkdir(exist_ok=True,parents=True);(out/'high_key_target_trials.json').write_text(json.dumps(trials,indent=2),encoding='utf-8')
if __name__=='__main__':main()
