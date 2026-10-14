"""Part-specific action height proposals from all649 actual original-path floors."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import json,hashlib,numpy as np
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
merged=WORK/'current_floor_complete_v4/RESULT.json';assert sha(merged)=='8f50790768347855fafe81896b029af9c9d37c1efb4d358a13a949277867c8a3'
rows=[]
for file in [WORK/'current_floor_probe_v3_run1/PHASES.jsonl',WORK/'current_floor_tail_v4_run1/PHASES.jsonl']:
    rows += [json.loads(line) for line in file.read_text(encoding='utf-8').splitlines() if line.strip()]
assert len(rows)==649 and np.array_equal([r['native_frame'] for r in rows],np.arange(0,324.01,.5))
G=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');geo=json.loads(G.read_text(encoding='utf-8'));roles={o['name']:o['role'] for o in geo['objects']}
body_names={n for n,r in roles.items() if r in ('body_or_equipment','waist_or_skirt')}|{'Lord_R17_Neck_and_Upper_Chest_Guard'}
assert 'Lord_Mace' not in body_names and not any('Helmet' in n or 'Scale_' in n or 'Bracer' in n or 'Closed_Hands' in n for n in body_names)
margin=.001;body=[];weapon=[];authority=[]
for row in rows:
    floor=row['floor_z'];candidates=[o for o in row['objects'] if o['name'] in body_names and 'min_z' in o]
    controlling=min(candidates,key=lambda o:o['min_z']);body.append(max(0,floor+margin-controlling['min_z']));authority.append(controlling['name'])
    mace=next(o for o in row['objects'] if o['name']=='Lord_Mace');weapon.append(max(0,floor+margin-mace['min_z']))
body=np.array(body);weapon=np.array(weapon)
def envelope(req,radius=6):
    expanded=np.lib.stride_tricks.sliding_window_view(np.pad(req,(radius,radius),mode='edge'),2*radius+1).max(axis=1)
    x=np.arange(-radius,radius+1);kernel=np.exp(-.5*(x/2.5)**2);kernel/=kernel.sum()
    result=np.convolve(np.pad(expanded,(radius,radius),mode='edge'),kernel,mode='valid')
    assert np.min(result-req)>-1e-12
    return result
root=envelope(body);mace=envelope(weapon)
assert np.max(root)<.025,'Measured torso-only action correction exceeds declared25mm cap'
assert np.max(abs(mace[:97]))==0,'Held right-hand through48 must not receive a separate weapon correction'
assert root[0]==0 and mace[0]==0
out=WORK/'floor_heights_v1';out.mkdir(exist_ok=False)
np.savez_compressed(out/'HEIGHTS.npz',native_half_frames=np.arange(0,324.01,.5),root_z_required=body,root_z=root,mace_z_required=weapon,mace_z=mace,body_minimum_authority=np.array(authority))
result=dict(status='UNACCEPTED source-action-only part-specific floor height proposals; original actor unchanged',complete649_witness_sha256=sha(merged),phase_count=649,native_clock=[0,324,60],margin_m=margin,root_cap_m=.025,maximum_torso_only_root_lift_mm=float(root.max()*1000),root_final_lift_mm=float(root[-1]*1000),maximum_released_mace_lift_mm=float(mace.max()*1000),mace_final_lift_mm=float(mace[-1]*1000),maximum_root_half_phase_step_mm=float(np.max(abs(np.diff(root)))*1000),maximum_mace_half_phase_step_mm=float(np.max(abs(np.diff(mace)))*1000),body_authority_names=sorted(body_names),helmet_arm_mace_excluded_from_root=True,held_mace_separate_lift_identically_zero=True,majorization_min_m=float(min(np.min(root-body),np.min(mace-weapon))),heights_sha256=sha(out/'HEIGHTS.npz'),limits='Action Root-local Z only if current body world/rest root prove worldZ alignment. Preserve original Root rotation/X/Y/scale and all other source channels. Weapon correction is separate worldZ only after release; original release blend remains. Head/neck and released-arm geometry are independent. Native649 surface/contact/source/static-protection and visual approval remain mandatory.')
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
