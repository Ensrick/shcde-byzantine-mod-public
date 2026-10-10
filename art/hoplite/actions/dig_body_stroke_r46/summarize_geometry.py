import json
from pathlib import Path
H=Path(__file__).resolve().parent
def summarize(p):
 d=json.loads(p.read_bytes());g=[r['actual_geometry'] for r in d['mesh_samples']];out={}
 for s in 'lr':
  out[s]={k:max(r[s][k]['crossing'] for r in g) for k in ('coat','shield','full_arm_shield')}
  out[s]['maximum_new_skin_faces_vs_original']=max(len(r[s]['new_skin_faces_vs_original']) for r in g)
 out['shield_coat_crossing']=max(r['shield_cuirass']['narrow_phase']['crossing'] for r in g);out['sample_count']=len(g);out['equipped_geometry_passed']=False
 return out
r={k:summarize(p) for k,p in [('r45',H.parent/'dig_tgrip_amplitude_r45/out/saved_motion_checks.json'),('r46',H/'out/saved_motion_checks.json')]}
(H/'out/geometry_comparison.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print(json.dumps(r,indent=2))
