"""Remove the sole personal path from committed source metadata, no pose changes."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=HERE/'source_capture.json';raw=p.read_bytes();d=json.loads(raw);before=json.loads(raw)
relative='art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend'
assert Path(d['model']).resolve()==(REPO/relative).resolve()
assert sha(REPO/relative)==d['model_sha256']
d['model']=relative
assert {k:v for k,v in d.items() if k!='model'}=={k:v for k,v in before.items() if k!='model'}
p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
mp=HERE/'manifest.json';m=json.loads(mp.read_text(encoding='utf-8'));assert m['source_capture_sha256']==hashlib.sha256(raw).hexdigest()
m['source_capture_sha256']=sha(p);assert sha(m['scene'])==m['sha256']
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
receipt={'failure':'Commit personal-path gate rejected source_capture.model absolute user path. No commit occurred.',
 'old_capture_sha256':hashlib.sha256(raw).hexdigest(),'new_capture_sha256':sha(p),'sole_changed_field':'model','replacement':relative,
 'all_pose_rest_source_material_data_equal':True,'candidate_scene_unchanged':True,'candidate_sha256':m['sha256']}
(HERE/'path_gate_correction.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('Source metadata path made repository-relative; all pose/rest data and saved scene unchanged.')
