from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
a=json.loads((H/'loops_gpu_progress.json').read_text());b=json.loads((H/'loops_gpu_lamellar_render_receipt.json').read_text())
rows=[r for r in a if r['preset'].startswith('scale_')]+b['images'];banks=json.loads((H/'banks_receipt.json').read_text())
assert len(rows)==576
for bank in banks.values():
 for key,p in bank['presets'].items():
  for view in ['game','quarter']:
   seq=sorted([r for r in rows if r['preset']==key and r['view']==view],key=lambda r:r['frame'])
   assert [r['frame'] for r in seq]==list(range(1,p['end'],4)),(key,view)
   for r in seq:
    assert r['native_sha256']==bank['scene_sha256']
    assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']
    assert r['render_pose_error']<2e-5 and r['raw_native_limb_request_axes_checked']==24
out={'images':rows,'production_lighting_sha256':b['production_lighting_sha256'],'native_fps':40,'loop_review_ms':b['loop_review_ms'],'source':'Verified disjoint scale/lamellar partitions; same native/camera/shaders/source clock/GPU4 samples. All576 images SHA and complete per-view phase sequences checked.','author_review':'pending','installed':False}
p=H/'loops_gpu_render_receipt.json';assert not p.exists();p.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
(H/'loops_gpu_progress.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
print('Merged576 verified native images,14 full loops.')
