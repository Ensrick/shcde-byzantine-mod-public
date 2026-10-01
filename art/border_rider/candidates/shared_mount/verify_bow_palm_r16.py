"""Fresh-load R16 preservation and measurement checks; no rendering/saving."""
import sys,json
from pathlib import Path
import bpy
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import bow_palm_r16 as r16
r14=r16.r14;base=r16.base;OUT=r16.OUT

def main():
    report=json.loads((OUT/'proof.json').read_text())
    frozen={**report['source_sha256']}
    frozen[str(Path(r16.ge.__file__).relative_to(base.REPO))]=base.sha(Path(r16.ge.__file__))
    frozen[str(Path(__file__).relative_to(base.REPO))]=base.sha(Path(__file__))
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    stage,frames,_=r14.prepare();c=report['candidate'];rows=[]
    hand=bpy.data.objects[base.warrior.ARMS];mesh_hash=r16.r12.fingerprint(hand.data)
    rig=stage.sc.rig
    def hand_mesh():
        ev=hand.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
        pts=np.array([tuple(ev.matrix_world@v.co) for v in me.vertices]);ev.to_mesh_clear();return pts
    def pose_matrices():return {b.name:np.array(b.matrix) for b in rig.pose.bones}
    for f,expected in zip(frames,report['checks']):
        r14.apply(stage,f);a=r16.anatomy(stage,f);before_hand=hand_mesh();before_bones=pose_matrices()
        changed=r16.tilt(stage,f,c['roll_deg'],c['tilt_x_deg'],c['tilt_y_deg']);r14.apply(stage,changed)
        after_hand=hand_mesh();after_bones=pose_matrices()
        hand_delta=float(np.max(np.abs(before_hand-after_hand)))
        bone_delta=max(float(np.max(np.abs(before_bones[n]-after_bones[n]))) for n in before_bones)
        assert hand_delta<1e-7 and bone_delta<1e-7,(f['p'],hand_delta,bone_delta)
        assert changed['pose'] is f['pose']
        grip_delta=(changed['bow_m'].translation-f['bow_m'].translation).length;assert grip_delta<1e-7
        actual=r16.measure(stage,changed,a)
        for k,v in actual.items():assert abs(v-expected[k])<1e-4,(f['p'],k,v,expected[k])
        rows.append({'phase':f['p'],'visible_hand_max_coordinate_delta_m':hand_delta,
                     'all_pose_bones_max_matrix_delta':bone_delta,'bow_grip_delta_m':grip_delta,
                     'finger_curl_palm_dot_m':a['finger_curl_palm_dot_m']})
    assert len(rows)==len(frames)==len(report['checks'])==32
    assert r16.r12.fingerprint(hand.data)==mesh_hash
    for rel,sha in frozen.items():assert base.sha(base.REPO/rel)==sha,rel
    result={'rows':rows,'source_sha256':frozen,'hand_mesh_hash':mesh_hash,
            'reproduced_contact_and_surface_distance_measurements':True,
            'limits':'32 existing idle samples only; no continuous clearance, shooting or author approval claimed.'}
    (OUT/'verified.json').write_text(json.dumps(result,indent=2))
    print('## R16 verified',len(rows),'poses; all bone matrices, evaluated visible hand and grip centre identical',flush=True)

if __name__=='__main__':main()
