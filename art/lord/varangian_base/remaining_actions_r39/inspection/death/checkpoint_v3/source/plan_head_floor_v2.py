"""Offline action-only head clearance proposal from preserved rigid geometry.
No scene, mesh, body source or native production action is edited. Native skin,
neck contact, exact half-frame replay and visual acceptance remain mandatory.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import json,hashlib,numpy as np
OWN=Path(__file__).resolve().parent
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
G=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json')
geo=json.loads(G.read_text(encoding='utf-8'));surfaces=dict(np.load(G.with_name('SURFACES.npz')))
z=dict(np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz'))
with Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json').open(encoding='utf-8') as f:meta=json.loads(f.read(180000).split(',\n  "animated_objects":')[0]+'}')
index=meta['bones'].index('Head');floor=-.004000000189989805;margin=.001
clouds=[]
base=np.array(geo['head_neck_chest']['Head']['matrix_world']);inv=np.linalg.inv(base)
for o in geo['objects']:
    if o['role']=='head_or_helmet' and o['parent_type']=='BONE' and o['parent_bone']=='Head' and not o['modifiers']:
        points=surfaces[o['array_prefix']+'_world'];local=(np.c_[points,np.ones(len(points))]@inv.T)[:,:3]
        clouds.append((o['name'],local))
assert len(clouds)==8
rows=[]
with (WORK/'current_floor_probe_v3_run1/PHASES.jsonl').open(encoding='utf-8') as f:
    for line in f:
        try:rows.append(json.loads(line))
        except json.JSONDecodeError:break
assert len(rows)==414
roles={o['name']:o['role'] for o in geo['objects']}
# Root planning comes only from actual torso/waist/knees/feet equipment.
# R17 chest guard is explicitly spine_03 rigid equipment, not Head.
body_names={n for n,r in roles.items() if r in ('body_or_equipment','waist_or_skirt','boot_or_leg')}|{'Lord_R17_Neck_and_Upper_Chest_Guard'}
body_req={}
for row in rows:
    body_req[row['native_frame']]=max([0]+[floor+margin-o['min_z'] for o in row['objects'] if o['name'] in body_names and 'min_z' in o])
raw=[];measurements=[]
def pitch(a):
    c,s=np.cos(a),np.sin(a);return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1]])
for i in range(325):
    head=z['world'][i]@z['pose'][i,index]
    root_lift=body_req.get(float(i),0.) # Tail root evidence is pending; no guessed lift is supplied.
    def height(angle):
        moved=head@pitch(-angle);moved=moved.copy();moved[2,3]+=root_lift
        return min(float((v@moved[:3,:3].T+moved[:3,3])[:,2].min()) for _,v in clouds)
    initial=height(0.)
    if initial>=floor+margin:angle=0.
    else:
        assert height(np.deg2rad(30))>=floor+margin,('30degree bounded head delta cannot clear full helmet',i)
        lo,hi=0.,np.deg2rad(30)
        for _ in range(40):
            middle=(lo+hi)/2
            if height(middle)>=floor+margin:hi=middle
            else:lo=middle
        angle=hi
    raw.append(angle);measurements.append(dict(native_frame=i,body_root_clearance_from_actual_prefix_m=root_lift,original_helmet_min_z=initial,required_negative_head_local_x_deg=float(np.rad2deg(angle))))
raw=np.array(raw);radius=5
# Nonnegative convolution of an expanded max window is a proven majorizer:
# each neighbour's window contains the original central clearance requirement.
expanded=np.lib.stride_tricks.sliding_window_view(np.pad(raw,(radius,radius),mode='edge'),2*radius+1).max(axis=1)
x=np.arange(-radius,radius+1);kernel=np.exp(-.5*(x/2)**2);kernel/=kernel.sum()
envelope=np.convolve(np.pad(expanded,(radius,radius),mode='edge'),kernel,mode='valid')
assert np.min(envelope-raw)>-1e-12
result=dict(status='UNACCEPTED offline head-only clearance proposal; no actor edit',source_current_sha256=geo['source_sha256'],native_plan_frames=325,head_local_axis='negative X postrotation on unchanged source Head basis',maximum_delta_deg=float(np.rad2deg(envelope.max())),maximum_step_deg=float(np.rad2deg(np.abs(np.diff(envelope)).max())),first_changed_frame=int(np.flatnonzero(envelope>1e-8)[0]),last_changed_frame=int(np.flatnonzero(envelope>1e-8)[-1]),margin_m=margin,head_limit_delta_deg=30,root_sources='Actual prefix torso/waist/leg/chest only; never arms/mace/helmet. Tail root pending and treated as0.',raw_rows=measurements,limits='Rigid-cloud/source-native integer parity only; native head/neck/chest contacts, actual full649 replay, original rig/mesh protection and visual review are still required.')
out=WORK/'head_floor_plan_v2';out.mkdir(exist_ok=False)
np.savez_compressed(out/'HEAD_PLAN.npz',required=raw,negative_x=envelope,native_frames=np.arange(325))
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='raw_rows'}))
