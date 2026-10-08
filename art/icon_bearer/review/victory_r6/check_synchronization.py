"""Reopen actual R5/R6 actions: both arms must accent the same two raises.

This checks the reported phase defect and visibly larger standard movement;
it does not certify animation aesthetics or human anatomy. Baseline RED is
expected and recorded, never overwritten or mislabeled as author acceptance.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'art/tools'))
import anim_cookbook as ac
ap=argparse.ArgumentParser();ap.add_argument('--report',required=True)
ap.add_argument('--expect',choices=('PASS','FAIL'),required=True)
a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
folder=Path(bpy.data.filepath).parent
rep=json.loads((folder/'body_receipt.json').read_text(encoding='utf-8'))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];standard=bpy.data.objects['IB_Icon_Standard']
ac.play(rig,bpy.data.actions[rep['action']]);sc=bpy.context.scene
start,end=rep['frames']['action'];rows=[]
for h in range(start*2,end*2+1):
    f=h/2;sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    axis=standard.matrix_world.col[2].xyz.normalized()
    if not rows:neutral=axis.copy()
    rows.append({'frame':f,'right_wrist_z':(rig.matrix_world@rig.pose.bones['hand_r'].matrix).translation.z,
                 'standard_tilt_degrees':math.degrees(neutral.angle(axis))})
# Each gesture must have a sword and standard peak together, independently.
windows=[(start+6,start+30),(start+37,start+71)]
peaks=[]
for lo,hi in windows:
    bank=[r for r in rows if lo<=r['frame']<=hi]
    sword=max(bank,key=lambda r:r['right_wrist_z']);pole=max(bank,key=lambda r:r['standard_tilt_degrees'])
    peaks.append({'sword_frame':sword['frame'],'standard_frame':pole['frame'],
                  'offset_frames':abs(sword['frame']-pole['frame']),'standard_tilt_degrees':pole['standard_tilt_degrees']})
checks={'both_raises_together':all(p['offset_frames']<=2 for p in peaks),
        'standard_more_vigorous':all(p['standard_tilt_degrees']>=11 for p in peaks)}
result='PASS' if all(checks.values()) else 'FAIL'
report={'scene_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        'action':rep['action'],'sample_count':len(rows),'peaks':peaks,'checks':checks,'result':result,
        'criteria':'Each pump has sword/standard maxima within2 frames; at least11deg standard tilt. Style-specific diagnostics, not ROM.',
        'rows':rows,'author_review':'pending'}
Path(a.report).write_text(json.dumps(report,indent=1),encoding='utf-8')
print('## synchronization',result,peaks,flush=True)
assert result==a.expect,(result,a.expect)
