"""Retain only completed, guarded frames from the intentionally stopped CPU job."""
import json,re,hashlib
from pathlib import Path
from PIL import Image
H=Path(__file__).resolve().parent;W=H/'_work'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
log=W/'cpu_full_completed.log';recipe=W/'cpu_full_recipe.py'
probe=json.loads((H/'probe.json').read_text())
assert len(probe['post_render_checks'])==33
assert all(x['post_render_pose_max_error']==0 for x in probe['post_render_checks'])
completed=[int(x)-1 for x in re.findall(r'^## current rest phase rendered (\d+)',log.read_text(),re.M)]
assert completed==list(range(max(completed)+1))
entries={}
for p in completed:
 for name in [f'full_motion_p{p:02d}.png',f'close_f1_p{p:02d}.png',f'close_f2_p{p:02d}.png']:
  path=H/'frames'/name
  with Image.open(path) as im:im.verify()
  entries['frames/'+name]={'sha256':sha(path),'authority':'completed CPU job phase with post-render guard <2e-6','phase':p}
for x in probe['post_render_checks']:
 phase=int(re.search(r'_p(\d+)\.png$',x['image']).group(1))
 # The next incomplete CPU phase may have overwritten some probe images.
 # Reuse only probe phases strictly beyond that phase.
 if phase<=max(completed)+1:continue
 path=H/x['image']
 with Image.open(path) as im:im.verify()
 entries[x['image']]={'sha256':sha(path),'authority':'completed corrected probe, exact zero post-render pose drift','phase':phase}
for f in range(8):
 path=H/'frames'/f'full_f{f}.png'
 with Image.open(path) as im:im.verify()
 entries[str(path.relative_to(H))]={'sha256':sha(path),'authority':'completed CPU job phase 0 with post-render guard <2e-6','phase':0}
entries={k.replace('\\','/'):v for k,v in entries.items()}
out={'source':probe['source'],'source_sha256':probe['source_sha256'],'native_cloth_cache_sha256':probe['native_cloth_cache_sha256'],
 'frozen_recipe':str(recipe.relative_to(H)),'recipe_sha256':sha(recipe),'completed_log':str(log.relative_to(H)),'log_sha256':sha(log),
 'original_probe_sha256':sha(H/'probe.json'),'completed_cpu_phases':completed,'images':entries,
 'reason':'Own CPU render stopped to reduce review sampling under concurrent art load; no source or other jobs changed. Only completed guarded phases/probe frames reused. Incomplete current phase excluded.'}
(H/'cache_receipt.json').write_text(json.dumps(out,indent=2))
print('Guarded reusable images:',len(entries))
