"""Complete reviewed candidate without rerendering verified prototype frames."""
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import preview as p
R=json.loads((H/'prototype_receipt.json').read_text());assert R['scene_sha256']==p.S['scene_sha256']
rows=R['images'];root=Path(p.S['scene']).parent/'matched_native_v4';frames=R['framing']
for r in rows:assert p.fit.g.sha(r['path'])==r['sha256']
made={(r['kind'],r['key'],r['view']) for r in rows};jobs=[]
for key in p.S['registry']:
    for kind,views in [('lamellar',['upper']),('scale',['upper','mounted','native_density'])]:
        views=[v for v in views if (kind,key,v) not in made]
        if views:jobs.append((kind,key,views))
jobs.append(('scale','ruddy_gold',['front','side','back']))
p.render_set(root,frames,jobs,rows)
assert len(rows)==45
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=p.S['scene_sha256'],images=rows,
    lighting_config_sha256=p.CONFIG_SHA,framing=frames,source='Actual ten R41 lamellar native scenes, hash-verified.',
    matched_reference_count=10,scale_variant_count=10,game_density_count=10,
    original_prototype_frames_reused_by_sha=True,render_only_bow=p.BS,owned_bow_cleanup_after_real_render=True,
    same_lighting_camera_resolution=True,author_review='pending',installed=False),indent=2))
print('## R96 all45 native reference and candidate images complete',flush=True)
