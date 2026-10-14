"""Fit the actual captured native source and inspected donor without Blender.

This is numerical FK feasibility only. The native saved/moving geometry guard
and rendered complete action remain mandatory; no mock collision is claimed.
"""
from pathlib import Path
import json,sys
from types import SimpleNamespace
import numpy as np
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN))
from fit_native import FreeLeftArm,fit
class Collection(dict):
    def __iter__(self):return iter(self.values())
inventory=json.loads(Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json').read_text())
rig=next(r for r in inventory['rigs'] if r['name']=='Lord_R26_Original_Quaternius_Arm_Rig')
body=next(r for r in inventory['rigs'] if r['name']=='Shared_Humanoid_CC0_Rig')
bones=Collection({b['name']:SimpleNamespace(name=b['name'],matrix_local=np.asarray(b['matrix_local']),parent=None) for b in rig['bones']})
for b in rig['bones']:bones[b['name']].parent=bones[b['parent']] if b['parent'] else None
poses=Collection({p['name']:SimpleNamespace(name=p['name'],matrix_basis=np.asarray(p['matrix_basis']),matrix=np.asarray(p['matrix']),
                                         rotation_mode=p['rotation_mode'],rotation_euler=p['rotation_euler'].copy(),
                                         constraints=[SimpleNamespace(**c) for c in p['constraints']]) for p in rig['pose_bones']})
fake=SimpleNamespace(data=SimpleNamespace(bones=bones),pose=SimpleNamespace(bones=poses))
model=FreeLeftArm(fake)
palms=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['palms']
palm=np.asarray(palms['l']);base=model.fk(model.initial)['hand_l']@palm
axis=base[:3,2]/np.linalg.norm(base[:3,2]);elbow=model.fk(model.initial)['lowerarm_l'][:3,3]
chest=next(p for p in body['pose_bones'] if p['name']=='spine_03')['matrix']
rotation=(np.linalg.inv(np.asarray(rig['matrix_world']))@np.asarray(body['matrix_world'])@np.asarray(chest))[:3,:3]
rows=json.loads(Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/donor_v1/joints.json').read_text())['samples']
def points(row):
    inv=np.linalg.inv(np.asarray(row['bones']['spine_03']['matrix_world']))
    return tuple((inv@np.r_[row['bones'][name]['head_world'],1])[:3] for name in ('hand_l','lowerarm_l')) + (inv@np.asarray(row['bones']['lowerarm_l']['matrix_world']),)
reference=points(rows[0]);previous=model.initial.copy();reports=[]
for row in rows:
    wrist,source_elbow,forearm=points(row)
    goal=base[:3,3]+.8*(rotation@(wrist-reference[0]));guide=elbow+.8*(rotation@(source_elbow-reference[1]))
    axis_goal=axis.copy()
    if '--forearm-axis' in sys.argv:
        delta=forearm[:3,:3]@reference[2][:3,:3].T
        theta=np.arccos(np.clip((np.trace(delta)-1)/2,-1,1))
        vector=np.array([delta[2,1]-delta[1,2],delta[0,2]-delta[2,0],delta[1,0]-delta[0,1]])
        if theta>1e-7:
            vector/=2*np.sin(theta)
            cross=np.array([[0,-vector[2],vector[1]],[vector[2],0,-vector[0]],[-vector[1],vector[0],0]])
            delta=np.eye(3)+np.sin(theta*.8)*cross+(1-np.cos(theta*.8))*cross@cross
        axis_goal=rotation@delta@np.linalg.inv(rotation)@axis
        axis_goal/=np.linalg.norm(axis_goal)
    def residual(values):
        transform=model.fk(values);actual=transform['hand_l']@palm;direction=actual[:3,2]/np.linalg.norm(actual[:3,2])
        return np.r_[12000*(actual[:3,3]-goal),1200*(direction-axis_goal),30*(transform['lowerarm_l'][:3,3]-guide),
                     .5*(values-model.initial),.7*(values-previous)]
    values,cost=fit(residual,previous,model.lo,model.hi)
    actual=model.fk(values)['hand_l']@palm
    error=float(np.linalg.norm(actual[:3,3]-goal)*1000)
    reports.append(dict(source_frame=row['source_frame'],error_mm=error,values=values.tolist(),cost=cost))
    previous=values.copy()
result=dict(status='Captured source FK numerical feasibility only; no native pose mutation or saved geometry checks',
            calibration_error=model.calibration_error,maximum_error_mm=max(r['error_mm'] for r in reports),
            actual_native_parameter_axes=model.params,rows=reports,
            limitations='Uses captured walk-frame240 relative-chest frame rather than freshly evaluated rest. No geometry/collision/containment/curve/cloth/media acceptance.')
out=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/'+('offline_targets_v2' if '--forearm-axis' in sys.argv else 'offline_targets_v1'))
out.mkdir(parents=True,exist_ok=False)
(out/'FEASIBILITY.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:result[k] for k in ('status','calibration_error','maximum_error_mm')}))
