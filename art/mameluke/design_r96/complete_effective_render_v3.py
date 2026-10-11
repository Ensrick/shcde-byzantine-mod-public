"""Complete reviewed candidate without rerendering verified prototype frames."""
from pathlib import Path
import json,sys,shutil
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import preview as p
R=json.loads((H/'prototype_receipt.json').read_text())
assert R['scene_sha256']==p.S['first_transfer_sha256']
assert p.S['gold_variant_all_material_graphs_and_bindings_identical'] and p.S['second_candidate_all_geometry_pose_grip_attachment_texture_action_state_exact']
old=json.loads((H/'render_progress_initial_transfer.json').read_text())
assert old['scene_sha256']==p.S['first_transfer_sha256']
root=Path(p.S['scene']).parent/'matched_native_v5';assert not root.exists();root.mkdir();frames=R['framing'];rows=[]
for r in old['images']:
    assert p.fit.g.sha(r['path'])==r['sha256']
    if r['kind']=='scale' and not r['key'].endswith('_gold'):continue
    copy=dict(r);dest=root/Path(r['path']).name;assert not dest.exists();shutil.copy2(r['path'],dest)
    assert p.fit.g.sha(dest)==r['sha256'];copy['path']=str(dest)
    copy['reused_from_first_transfer']=r['path']
    copy['reuse_proof']='Actual source lamellar scene identical' if r['kind']=='lamellar' else 'V2 snapshot geometry/pose/state exact and all selected gold material graphs/bindings identical'
    rows.append(copy)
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
    verified_unchanged_gold_and_original_reference_frames_reused_by_sha=True,render_only_bow=p.BS,owned_bow_cleanup_after_real_render=True,
    same_lighting_camera_resolution=True,author_review='pending',installed=False),indent=2))
print('## R96 all45 native reference and candidate images complete',flush=True)
