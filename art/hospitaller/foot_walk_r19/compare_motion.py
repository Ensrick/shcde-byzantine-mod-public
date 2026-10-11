"""Saved R18/R19 comparison: preserve gait/grips and measure the intended change."""
import argparse
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'combat_ready_slash_r17'))
from common_r17 import *

p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
r=json.loads(a.source.with_name('build.json').read_text())
correction=r['arm_correction']
changed=set(correction['changed_bones'])
banks=[]
for source,expected in [(Path(correction['source']),correction['source_sha256']),
                        (a.source,r['candidate_sha256'])]:
    assert sha(source)==expected
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    rig=bpy.data.objects['Templar']
    rows=[]
    for f in range(121,242):
        frame(f)
        shield=fit.evaluated(bpy.data.objects['R9 board | templar_heater'])[0]
        torso=fit.world(rig,rig.pose.bones[P+'Spine2'])
        rows.append(dict(frame=f,pose=pose(rig),shield_mean_z=sum(v.z for v in shield)/len(shield),
            upper_relative={s:tuple((torso.inverted()@fit.world(rig,rig.pose.bones[P+s+'Arm'])).to_quaternion())
                            for s in ('Left','Right')}))
    banks.append(rows)
differences=[(old['frame'],n) for old,new in zip(*banks) for n,v in old['pose'].items()
             if n not in changed and new['pose'][n]!=v]
assert not differences,('Unowned gait/grip channels changed',differences)
spans=[]
for rows in banks:
    spans.append({s:max(math.degrees(Quaternion(x['upper_relative'][s]).rotation_difference(
        Quaternion(rows[0]['upper_relative'][s])).angle) for x in rows) for s in ('Left','Right')})
raises=[new['shield_mean_z']-old['shield_mean_z'] for old,new in zip(*banks)]
assert min(raises)>.2 and all(spans[1][s]>spans[0][s] for s in ('Left','Right'))
dump(a.out,dict(candidate_sha256=r['candidate_sha256'],baseline_sha256=correction['source_sha256'],
    frames=121,unchanged_local_channels_except=sorted(changed),exact_gait_core_grips_preserved=True,
    upper_arm_excursion_degrees=dict(baseline=spans[0],candidate=spans[1]),
    shield_mean_height_gain=dict(minimum=min(raises),maximum=max(raises)),
    limitations='Local channels and sampled torso-relative excursion; not clinical ROM or author approval.'))
print('R19 SAVED MOTION COMPARISON PASS',spans, min(raises),max(raises),flush=True)
