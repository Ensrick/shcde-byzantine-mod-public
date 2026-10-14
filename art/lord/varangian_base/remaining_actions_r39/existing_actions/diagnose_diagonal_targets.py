"""Compare desired tool pose with rejected fitted windup; offline subset only."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
sys.path.insert(0,str(REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'))
from strict_surface_contacts import contacts,regression
def load(p):return json.loads(Path(p).read_text())
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def points(m,p):return (np.c_[p,np.ones(len(p))]@np.asarray(m).T)[:,:3]
gp=WORK/'existing_actions/current_geometry_v1/RESULT.json';g=load(gp);z=np.load(g['surfaces_npz']);targetpath=WORK/'existing_actions/reachable_right_diagonal_v3/TARGETS.json';targets=load(targetpath);planpath=WORK/'existing_actions/reachable_right_diagonal_grip_v1/PLAN.json';plan=load(planpath);meta=load(WORK/'existing_actions/samples_v2/right_diagonal.json');source=np.load(meta['samples_file'])
assert sha(g['surfaces_npz'])==g['surfaces_sha256'] and sha(meta['samples_file'])==meta['samples_sha256']
assert len(targets['rows'])==len(plan['rows'])==len(source['phases'])==181
base=load(WORK/'calm_walk/native_probe_v2/BASELINE.json');headlocal=np.asarray(base['actual_mace_local_head']);M=np.asarray(g['mace_world']);u,s,v=np.linalg.svd(M[:3,:3]);R=u@v;stretch=R.T@M[:3,:3]
parts=[]
for o in g['objects']:
 if not(o['name'].startswith('Lord_Helmet') or o['name']=='Lord_R17_Neck_and_Upper_Chest_Guard'):continue
 bone=o['parent_bone'];assert o['parent_type']=='BONE' and bone in g['head_neck_chest']
 parts.append(dict(name=o['name'],index=meta['bones'].index(bone),points=points(np.linalg.inv(g['head_neck_chest'][bone]['matrix_world']),z[o['array_prefix']+'_world']),triangles=z[o['array_prefix']+'_triangles']))
raw=z['mace_raw_local_points'];mace=next(o for o in g['objects'] if o['name']=='Lord_Mace');tri=z[mace['array_prefix']+'_triangles'];rows=[];started=time.monotonic()
for index in range(61):
 target=targets['rows'][index];fitted=plan['rows'][index];W=np.eye(4);W[:3,:3]=np.asarray(target['roll_target'])@stretch;W[:3,3]=np.asarray(target['head_target'])-W[:3,:3]@headlocal
 desired=points(W,raw);fittedpoints=points(fitted['weapon_world'],raw);observations=[]
 for part in parts:
  actual=points(source['world'][index]@source['pose'][index,part['index']],part['points'])
  goal_contact=contacts(desired,tri,actual,part['triangles']);fit_contact=contacts(fittedpoints,tri,actual,part['triangles'])
  observations.append(dict(name=part['name'],desired_crossing_pairs=goal_contact['noncoplanar_crossing_pairs'],fitted_crossing_pairs=fit_contact['noncoplanar_crossing_pairs']))
 rows.append(dict(source_phase=float(source['phases'][index]),head_target_deviation_mm=float(np.linalg.norm(np.asarray(fitted['mace_head_world'])-target['head_target'])*1000),desired_weapon_world=W.tolist(),observations=observations))
 if index%15==0:print('DIAGONAL_TARGET_DIAG',source['phases'][index],sum(r['desired_crossing_pairs'] for r in observations),sum(r['fitted_crossing_pairs'] for r in observations),flush=True)
out=WORK/'existing_actions/DIAGONAL_TARGET_DIAGNOSTIC.json';assert not out.exists()
result=dict(status='READ-ONLY windup subset diagnostic; no new accepted curve',sampled_source_range=[0,30],sample_count=len(rows),desired_bad_phases=[r['source_phase'] for r in rows if any(o['desired_crossing_pairs'] for o in r['observations'])],fitted_bad_phases=[r['source_phase'] for r in rows if any(o['fitted_crossing_pairs'] for o in r['observations'])],rows=rows,dependencies={str(p):sha(p) for p in [gp,Path(g['surfaces_npz']),targetpath,planpath,Path(meta['samples_file']),Path(__file__),Path(__import__('strict_surface_contacts').__file__)]},elapsed_seconds=time.monotonic()-started,limits='Desired source-led tool pose is reconstructed with original current affine stretch and target head/rotation. It is not proven reachable by protected arms. Subset61 samples only, no actual skinned/native/containment/continuous or visual pass. Preserve rejected curve and all original body/model/bounds.')
out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:result[k] for k in ['desired_bad_phases','fitted_bad_phases','elapsed_seconds']}),flush=True)
