import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
p=ROOT/'art/reference_workflow/cases/sentinel-downward-shot-r30/native_motion.json';d=json.loads(p.read_text())
keys=['input_sha256','source_file_unchanged','sample_count','fps','frame_range','rotation_jump_review','anatomical_limits','mesh_interpenetration','limitations']
r={k:d[k] for k in keys};r['input_report_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['contact_status']='not_checked; actual equipped geometry audit separate'
assert r['sample_count']==471 and r['source_file_unchanged']
(HERE/'workbench_summary.json').write_text(json.dumps(r,indent=2)+'\n')
print({k:v for k,v in r.items() if k not in ['limitations','anatomical_limits','mesh_interpenetration']})
