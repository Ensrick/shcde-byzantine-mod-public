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
for file in [WORK/'current_floor_probe_v3_run1/PHASES.jsonl',WORK/'current_floor_tail_v4_run1/PHASES.jsonl']:
    rows += [json.loads(line) for line in file.read_text(encoding='utf-8').splitlines() if line.strip()]
assert len(rows)==649
heights=dict(np.load(WORK/'floor_heights_v1/HEIGHTS.npz'))
roles={o['name']:o['role'] for o in geo['objects']}
# Root planning comes only from actual torso/waist/knees/feet equipment.
# R17 chest guard is explicitly spine_03 rigid equipment, not Head.
body_names={n for n,r in roles.items() if r in ('body_or_equipment','waist_or_skirt','boot_or_leg')}|{'Lord_R17_Neck_and_Upper_Chest_Guard'}
body_req={}
for row in rows:
    body_req[row['native_frame']]=float(heights['root_z'][int(row['native_frame']*2)])

neck_index=meta['bones'].index('neck_01');raw=[];upper=[];measurements=[]
def pitch(a):
    c,s=np.cos(a),np.sin(a);return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1]])
height_functions=[]
for i in range(325):
    head=z['world'][i]@z['pose'][i,index];neck=z['world'][i]@z['pose'][i,neck_index];root_lift=body_req.get(float(i),0.)
    def height(angle,head=head,neck=neck,root_lift=root_lift):
        moved=neck@pitch(-angle)@np.linalg.inv(neck)@head@pitch(-angle)
        moved=moved.copy();moved[2,3]+=root_lift
        return min(float((v@moved[:3,:3].T+moved[:3,3])[:,2].min()) for _,v in clouds)
    height_functions.append(height)
    grid=np.deg2rad(np.linspace(0,15,61));values=np.array([height(a)-floor-margin for a in grid])
    safe=np.flatnonzero(values>=0)
    assert len(safe),('No15degree coordinated neck/head candidate',i,float(values.max()))
    first=int(safe[0]);last=first
    while last+1<len(grid) and values[last+1]>=0:last+=1
    low=float(grid[first]);high=float(grid[last])
    if first:
        lo,hi=grid[first-1],grid[first]
        for _ in range(32):
            mid=(lo+hi)/2
            if height(mid)>=floor+margin:hi=mid
            else:lo=mid
        low=float(hi)
    if last<len(grid)-1:
        lo,hi=grid[last],grid[last+1]
        for _ in range(32):
            mid=(lo+hi)/2
            if height(mid)>=floor+margin:lo=mid
            else:hi=mid
        high=float(lo)
    raw.append(low);upper.append(high);measurements.append(dict(native_frame=i,independent_actual_body_root_requirement_m=root_lift,required_equal_negative_neck_head_x_deg=float(np.rad2deg(low)),safe_interval_max_deg=float(np.rad2deg(high))))
raw=np.array(raw);upper=np.array(upper);required=np.flatnonzero(raw>1e-8)
assert len(required)
# A single complete path, not isolated pose selection. Banded projected relaxation
# minimizes angular offsets, velocity and acceleration under every actual cloud interval.
lo=raw.copy();hi=upper.copy();hi[:max(0,int(required[0])-12)]=0;hi[min(325,int(required[-1])+13):]=0
N=325;D1=np.diff(np.eye(N),axis=0);D2=np.diff(np.eye(N),n=2,axis=0)
A=.005*np.eye(N)+.1*D1.T@D1+D2.T@D2
x=lo.copy()
for iteration in range(1500):
    previous=x.copy()
    for i in range(N):
        a=max(0,i-2);b=min(N,i+3)
        rest=float(A[i,a:b]@x[a:b]-A[i,i]*x[i])
        x[i]=np.clip(-rest/A[i,i],lo[i],hi[i])
    if np.max(abs(x-previous))<1e-10:break
clearance=np.array([height_functions[i](x[i])-floor for i in range(N)])
assert np.min(clearance)>=margin-1e-8 and np.max(x)<=np.deg2rad(15)
result=dict(status='UNACCEPTED complete offline coordinated neck/head clearance proposal; no actor edit',current_source_sha256=geo['source_sha256'],native_integer_frames=N,local_axes='Negative X postrotation at both neck_01 and Head, original source basis preserved',maximum_each_joint_delta_deg=float(np.rad2deg(x.max())),maximum_each_joint_offset_step_deg=float(np.rad2deg(np.abs(np.diff(x)).max())),minimum_predicted_helmet_clearance_m=float(clearance.min()),first_required_frame=int(required[0]),last_required_frame=int(required[-1]),iterations=iteration+1,body_root_source='Complete649 measured and majorizing torso/chest/waist/legs-only root envelope, excluding head/arms/weapon',raw_rows=measurements,limits='Full protected helmet clouds and source integer matrices; exact native649 replay, original static/raw protection, neck/body/helmet contacts and visual review remain required. No source/world fall approval claimed after action corrections.')
out=WORK/'cervical_floor_plan_v4';out.mkdir(exist_ok=False)
np.savez_compressed(out/'CERVICAL_PLAN.npz',minimum_required=lo,maximum_allowed=hi,negative_x_each=x,native_frames=np.arange(N),predicted_clearance_m=clearance)
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='raw_rows'}))
