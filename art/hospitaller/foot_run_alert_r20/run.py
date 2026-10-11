"""Rest-aware human sprint with the R19 supported shield and restrained carry."""
from pathlib import Path
import math
import numpy as np
from mathutils import Quaternion,Vector


def remap_cycle(raw,heights):
    times=sorted(raw)
    names=[n for n in raw[0] if n=='Hips' or any(n.startswith(s+p) for s in ('Left','Right') for p in ('UpLeg','Leg','Foot','ToeBase'))]
    progress=[0.]
    for before,after in zip(times,times[1:]):
        angles=[math.degrees(Quaternion(raw[before][n]['rotation']).rotation_difference(Quaternion(raw[after][n]['rotation'])).angle) for n in names]
        progress.append(progress[-1]+max(min(a,360-a) for a in angles)+3)
    progress=np.array(progress)/progress[-1]
    transfer,soles,mapping={},{},[]
    for target in np.arange(0,30.01,.5):
        source=float(np.interp(target/30,progress,times))
        lo=math.floor(source*2)/2
        hi=min(20,lo+.5)
        u=(source-lo)*2
        transfer[target]={n:dict(rotation=list(Quaternion(raw[lo][n]['rotation']).slerp(Quaternion(raw[hi][n]['rotation']),u)),
            location=list(Vector(raw[lo][n]['location']).lerp(Vector(raw[hi][n]['location']),u))) for n in raw[lo]}
        soles[target]={s:heights[lo][s]*(1-u)+heights[hi][s]*u for s in heights[lo]}
        mapping.append(dict(target_frame=float(target),source_frame=source))
    assert mapping[0]['source_frame']==0 and mapping[-1]['source_frame']==20
    assert all(b['source_frame']>a['source_frame'] for a,b in zip(mapping,mapping[1:]))
    return transfer,soles,mapping

source=Path(__file__).resolve().parent.parent/'foot_walk_r18/build.py'
code=source.read_text()
changes={
    "CLIP = 'Walk_Loop'":"CLIP = 'Sprint_Loop'",
    "ACTION = 'Foot R18 | sword-shield walk | three review cycles'":
        "ACTION = 'Foot R20 | sword-shield sprint | four review cycles'",
    "START, END, PERIOD, FPS = 121, 241, 40, 30":
        "START, END, PERIOD, FPS = 121, 241, 30, 30",
    "assert list(donor_action.frame_range) == [0, PERIOD]":"assert list(donor_action.frame_range) == [0, 20]",
    "adapter, range(PERIOD+1),":"adapter, range(21),",
    "for f in range(PERIOD+1):":"for f in np.arange(0,20.01,.5):",
    "for f in range(1, END+1):":"for f in np.arange(1,END+.01,.5):",
    "Quaternion(row[name]['rotation']), .08)":
        "Quaternion(row[name]['rotation']), .24)",
    "        fit.update()\n        points, _ = fit.evaluated(body)":
        "        fore=rig.pose.bones[P+'RightForeArm']\n        fore.rotation_quaternion=Quaternion(original[fore.name]['rotation'])@Quaternion(Vector((0,0,-1)),math.radians(72))\n        fit.update()\n        upper=rig.pose.bones[P+'RightArm']\n        fit.set_rotation(rig,upper,Quaternion(Vector((0,1,0)),math.radians(6))@Quaternion(Vector((1,0,0)),math.radians(-15))@fit.world(rig,upper).to_quaternion())\n        upper = rig.pose.bones[P+'LeftArm']\n        fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(-30)) @ fit.world(rig,upper).to_quaternion())\n        points, _ = fit.evaluated(body)",
    "action=CLIP,range=[0,40],fps=30":"action=CLIP,range=[0,20],fps=30,target_period=PERIOD,source_time_map=time_map",
    "    donor_floor = min(v for row in sole_heights.values() for v in row.values())":
        "    donor_floor = min(v for row in sole_heights.values() for v in row.values())\n    transfer,sole_heights,time_map=remap_cycle(transfer,sole_heights)",
    "R18 WALK KEYED":"R20 SPRINT KEYED",
    "R18 BODY SAVED":"R20 SPRINT SAVED",
}
for before,after in changes.items():
    assert code.count(before)==1,before
    code=code.replace(before,after)
begin='        targets = {}'
end='        metrics = guard.check()'
assert code.count(begin)==code.count(end)==1
first,last=code.index(begin),code.index(end)
code=code[:first]+'''        # Preserve the complete human lower-chain articulation. Coupled vertical
        # support corrects boot proportions without re-solving a straight knee.
        target_height=min(max(0,sole_heights[t][s]-donor_floor)*ratio+.012 for s in sole_ids)
        current_height=min(points[i].z for ids in sole_ids.values() for i in ids)
        drop=current_height-target_height
        rig.pose.bones[P+'Hips'].location+=pelvis_local_shift(rig,(0,0,-drop))
        fit.update()
        targets={s:(fit.position(rig,rig.pose.bones[P+s+'Foot']),) for s in sole_ids}
'''+code[last:]
before="duration=(END-START)/FPS,source_pose=original,source_asset_hashes=assets,"
assert code.count(before)==1
code=code.replace(before,"duration=(END-START)/FPS,source_pose=original,carry_pose={n:dict(v,rotation=list(Quaternion(v['rotation'])@Quaternion(Vector((0,0,-1)),math.radians(72)))) if n==P+'RightForeArm' else v for n,v in original.items()},source_asset_hashes=assets,")
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='__main__',remap_cycle=remap_cycle))
