"""Collect actual completed R52 evidence; does not grant author approval."""
from pathlib import Path
import json,hashlib
from PIL import Image
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52')
def read(n):return json.loads((H/n).read_text(encoding='utf-8'))
p=read('preview_scene.json');v=read('reopen_check.json');q=read('quarter_render_check.json');m=read('loop_receipt.json')
assert len(p['production_render_checks'])==128 and len(p['native_guard_checks'])==129
assert len(v['checks'])==129 and len(q['render_checks'])==64
assert p['sha256']==v['scene_sha256']==q['scene_sha256']
media={}
for file in sorted((W/'review').glob('*')):
    if file.suffix not in ['.gif','.jpg'] or file.name.startswith('first_stride'):continue
    entry={'path':str(file),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'bytes':file.stat().st_size}
    if file.suffix=='.gif':
        im=Image.open(file);duration=0
        for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
        assert im.n_frames==64 and duration==3200
        entry.update({'frames':64,'duration_ms':duration,'resolution':list(im.size)})
    media[file.name]=entry
report={'status':'PROPOSED; local completed-frame visual inspection recorded separately; author review pending; no export/install',
    'source_scene':p['source'],'candidate_scene':{'path':p['scene'],'sha256':p['sha256']},
    'rendered_production_frames':128,'additional_rear_quarter_frames':64,
    'reopened_native_samples':129,'unchanged_other_meshes':len(p['protected_meshes_unchanged']),
    'cloth_material_uv_topology_preserved':v['saved_cloth_surface_signatures_unchanged'],
    'maximum_render_pose_drift':max(c['pose_drift'] for c in p['production_render_checks']+q['render_checks']),
    'loop_receipt':m,'media':media,'deployed':False}
(H/'review_receipt.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ['media','loop_receipt','cloth_material_uv_topology_preserved','source_scene']},indent=2))
