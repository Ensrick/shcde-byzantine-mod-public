"""325-pose frozen evaluated rigid-surface transport; no skin/native proof.

Actual source evaluated vertices are transformed only for rigid bone-parented
objects with no skin/nodes/cloth modifiers. Skinned clothing/armor/boots are
explicitly not inferred from one posed surface and require the native job.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
from pathlib import Path
import sys,json,hashlib,numpy as np
OWN=Path(__file__).resolve().parent;sys.path.insert(0,str(OWN.parent.parent/'existing_actions'))
from arm_model import ArmModel
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
G=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');geo=load(G);surfaces=np.load(G.with_name('SURFACES.npz'))
inventory=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json')
model=ArmModel(inventory,load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'),load(OWN.parents[2]/'carry_skirt_r28/PROPOSED_REVIEW.json'))
p=np.load(WORK/'complete_plan_v4/PLAN.npz');z=np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz')
with Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json').open(encoding='utf-8') as f:meta=json.loads(f.read(180000).split(',\n  "animated_objects":')[0]+'}')
native_rigs={r['name']:r for r in inventory['rigs']};native_bones={n:{b['name']:np.array(b['matrix']) for b in r['pose_bones']} for n,r in native_rigs.items()}
body_indices={n:i for i,n in enumerate(meta['bones'])}
g=next(o for o in geo['objects'] if o['name']=='Ground');floor=float(surfaces[g['array_prefix']+'_world'][:,2].min());assert floor==-.004000000189989805
rigid=[];skipped=[]
for o in geo['objects']:
    if o['name']=='Lord_Mace':rigid.append(o);continue
    if o['role']=='ground':continue
    if o['parent_type']=='BONE' and o['parent'] in (model.body['name'],model.rig['name']) and not any(m['type'] in ('ARMATURE','NODES','CLOTH','SOFT_BODY') for m in o['modifiers']):rigid.append(o)
    else:skipped.append(dict(name=o['name'],reason='No rigid bone-parent transport proof; skin/modifiers/other binding require native evaluated geometry'))
rows=[]
for i,t in enumerate(z['phases']):
    fk=model.fk(p['controls'][i],True);aw=z['chest'][i]@model.attachment
    for o in rigid:
        v=surfaces[o['array_prefix']+'_world']
        if o['name']=='Lord_Mace':move=p['desired_mace_world'][i]@np.linalg.inv(np.array(o['matrix_world']))
        elif o['parent']==model.rig['name']:
            old=np.array(native_rigs[o['parent']]['matrix_world'])@native_bones[o['parent']][o['parent_bone']]
            move=aw@fk[o['parent_bone']]@np.linalg.inv(old)
        else:
            old=np.array(native_rigs[o['parent']]['matrix_world'])@native_bones[o['parent']][o['parent_bone']]
            move=z['world'][i]@z['pose'][i,body_indices[o['parent_bone']]]@np.linalg.inv(old)
        actual=(np.c_[v,np.ones(len(v))]@move.T)[:,:3];lowest=float(actual[:,2].min())
        rows.append(dict(source_phase=float(t),object=o['name'],minimum_z=lowest,below_actual_source_floor_mm=max(0,(floor-lowest)*1000),below_floor_plus3mm_count=int(np.count_nonzero(actual[:,2]<floor-.003))))
summary=[]
for o in rigid:
    r=max((r for r in rows if r['object']==o['name']),key=lambda r:r['below_actual_source_floor_mm']);summary.append(r)
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
result=dict(status='READONLY numerical rigid-surface floor diagnostic; native still required',plan_sha256=sha(WORK/'complete_plan_v4/PLAN.npz'),source_geometry_sha256=sha(G),source_surfaces_sha256=sha(G.with_name('SURFACES.npz')),source_phase_count=325,source_actual_ground_z=floor,rigid_objects=len(rigid),worst_per_object=summary,skipped=skipped,limits='Exact captured evaluated geometry transported by accepted source bone or current scalar FK. Current source FK has submicrometre native calibration discrepancy; saved rig constraints/readback still require native verification. Not a skin/boot/garment/floor/contact/visibility acceptance certificate.')
observed={}
with (WORK/'current_floor_probe_v3_run1/PHASES.jsonl').open(encoding='utf-8') as stream:
    for line in stream:
        try:r=json.loads(line)
        except json.JSONDecodeError:break
        if r['native_frame']%1==0:
            for o in r['objects']:
                if 'min_z' in o:observed[(int(r['native_frame']),o['name'])]=o['min_z']
comparison=[]
for r in rows:
    key=(int(r['source_phase']*2),r['object'])
    if key in observed:comparison.append(dict(native_frame=key[0],name=key[1],predicted_min_z=r['minimum_z'],actual_min_z=observed[key],error_m=abs(r['minimum_z']-observed[key])))
worst=max(comparison,key=lambda r:r['error_m'])
result['current_prefix_native_parity']=dict(compared=len(comparison),max_minimum_z_error_m=worst['error_m'],worst=worst,per_phase= comparison,original_actual_source_receipt_sha256=sha(WORK/'current_floor_probe_v3_run1/PHASES.jsonl'))
result['native_parity_not_skin_proof']=True
target=WORK/'RIGID_FLOOR_PARITY_V2.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(path=str(target),sha256=sha(target),count=len(comparison),worst=worst,rigid_objects=len(rigid))))
