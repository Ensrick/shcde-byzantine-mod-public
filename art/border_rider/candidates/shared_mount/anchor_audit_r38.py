"""Measure the actual rejected layer join before any new full render."""
import sys, json, math
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import shoot_directions_r36 as shot
import render_movement_r35 as movement
base,r28,r14,r23,source=shot.base,shot.r28,shot.r14,shot.r23,shot.source
OUT=base.ART/'border_rider/review/shoot_anchor_r38'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    stage,originals,_=r14.prepare()
    original_horse_pose=stage.horse_pose
    socket=Matrix(json.loads((HERE/'wrist_inward_r20_receipt.json').read_text())['socket_hand_local'])
    idle,_,_=r28.build(stage,originals,socket,.50)
    idle=[r28.gesture(stage,r28.synchronize_seat(stage,f)) for f in idle]
    r28.r26.install_horse_samples(stage,idle)
    rest=idle[0]
    r23.apply(stage,rest,True)
    actor,upper=shot.build(stage,rest)
    stage.horse_pose=original_horse_pose
    moving=movement.build(stage,rest)
    r28.r26.install_horse_samples(stage,idle)
    r23.apply(stage,rest,True)
    parts=base.warrior._STATE['parts']
    joins=set(parts['upper'][1]) & set(np.concatenate([parts[n][1] for n in ('skirt_l','skirt_r','leg_l','leg_r')]))
    print('## R38 join vertices',len(joins),flush=True)
    rows=[]
    for family,frames in (('upper',upper),('standing',idle),('moving',moving)):
        r28.r26.install_horse_samples(stage,moving if family=='moving' else idle)
        for i,f in enumerate(frames):
            stage.sc.tt.matrix_world=Matrix.Identity(4)
            r23.apply(stage,f,True)
            pelvis=stage.sc.rig.matrix_world@stage.sc.rig.pose.bones['pelvis'].matrix.translation
            disp=base.warrior._STATE['display']
            pts=[disp.matrix_world@disp.data.vertices[k].co for k in sorted(joins)]
            center=sum(pts,Vector())/len(pts) if pts else None
            rows.append({'family':family,'index':i,'pelvis':list(pelvis),'join_center':list(center) if center else None})
    rejected=[]
    for heading in range(8):
        r=Matrix.Rotation(base.hc.facing_turn(heading),4,'Z')
        pivot=Vector(rows[0]['pelvis']);pivot.z=0
        bad=r@pivot-pivot
        good=r@pivot-r@pivot
        rejected.append({'heading':heading,'r37_rotated_pelvis_xy':list(bad),
                         'r38_rotated_pelvis_xy':list(good)})
    report={'shared_waist_vertices':len(joins),'samples':rows,'rotation_control':rejected,
        'explanation':'R37 used Translation(-pivot) @ Rotation. Correct centering is Rotation @ Translation(-pivot). Per-heading translation must be -Rotation @ pivot.'}
    (OUT/'anchor_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('## R38 rotation control',json.dumps(rejected),flush=True)
    for family in ('upper','standing','moving'):
        sel=[r for r in rows if r['family']==family]
        co=np.array([r['pelvis'] for r in sel])
        print('## R38 pelvis range',family,co.min(axis=0).tolist(),co.max(axis=0).tolist(),flush=True)
        if sel[0]['join_center']:
            co=np.array([r['join_center'] for r in sel])
            print('## R38 mesh seam range',family,co.min(axis=0).tolist(),co.max(axis=0).tolist(),flush=True)

if __name__=='__main__':main()
