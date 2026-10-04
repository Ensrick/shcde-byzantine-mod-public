"""Record actual completed R48 check coverage and local preview inspection."""
import json,hashlib,math
from pathlib import Path
H=Path(__file__).resolve().parent
m=json.loads((H/'manifest.json').read_text())
import timing
image_count=len(timing.review_phases('head_shake'))*2
assert len(m['checks'])==72 and len(m['post_render_checks'])==image_count
assert set((x['idle'],x['phase']) for x in m['checks'])==set(('head_shake',p) for p in range(1,73))
protected=max(x['protected_limb_basis_error'] for x in m['checks'])
body=max(x['horse_body_basis_error'] for x in m['checks'])
render=max(x['post_render_pose_max_error'] for x in m['post_render_checks'])
assert max(protected,body,render)<2e-6
contacts={n:max(x['cape_surface_triangle_pairs'][n] for x in m['checks']) for n in m['checks'][0]['cape_surface_triangle_pairs']}
media=json.loads((H/'media_receipt.json').read_text())
assert len([k for k in media if k.endswith('.png')])==image_count
assert all(v['duration_ms']==3600 for k,v in media.items() if k.endswith('.gif'))
for k,v in media.items():assert hashlib.sha256((H/k).read_bytes()).hexdigest()==v['sha256']
observations=json.loads((H/m['observations']['local_file']).read_text())
assert len(observations)==72
def heading(p):
    mat=observations[p]['horse_head_world']
    return math.atan2(mat[0][1],-mat[1][1])
baseline=heading(0)
yaw={str(p/20):math.degrees(math.atan2(math.sin(heading(p)-baseline),math.cos(heading(p)-baseline))) for p in [14,18,23,28,33,71]}
# Actual evaluated head direction must reach both sides; a signed timing curve
# alone could still drive a nod or be erased during dependency-graph evaluation.
assert yaw['0.9'] < -10 and yaw['1.15'] > 10
assert -.6*abs(yaw['0.9']) < yaw['1.4'] < 0
assert abs(yaw['1.65'])<.1 and abs(yaw['3.55'])<.1
previous=H.parent/'side_to_side_shake_r47'
old_manifest=json.loads((previous/'manifest.json').read_text())
old_path=previous/old_manifest['observations']['local_file']
assert hashlib.sha256(old_path.read_bytes()).hexdigest()==old_manifest['observations']['sha256']
old=json.loads(old_path.read_text())
lift={str(p/20):observations[p]['horse_head_world'][2][3]-old[p]['horse_head_world'][2][3] for p in [10,17,18,24,30,36,71]}
assert lift['0.85']>.02 and lift['1.2']<-.01
assert abs(lift['1.8'])<2e-6 and abs(lift['3.55'])<2e-6
out={'status':'PROPOSED: author motion verdict pending; not installed',
 'recipe_sha256':{n:hashlib.sha256((H/n).read_bytes()).hexdigest() for n in ['render.py','timing.py','compose.py','idle_selector.py','check_policy.py','finalize_review.py']},
 'inspection':'All four QA pages covering every rendered phase inspected in full-mount and opposite-side horse-head views: lift, lowering through both shake sides, settling and recovery. GIF durations decoded and checked; not a claim of interactive playback or author approval.',
 'motion_samples':72,'fresh_image_pose_checks':image_count,'protected_rider_basis_max_error':protected,
 'native_non_head_horse_basis_max_error':body,'actual_post_render_pose_max_error':render,
 'maximum_head_local_angle_degrees':max(x['horse_head_local_angles_deg']['Head'] for x in m['checks']),
 'actual_world_head_yaw_relative_start_degrees':yaw,
 'actual_head_joint_height_change_from_r47_m':lift,
 'cape_surface_triangle_pairs_max':contacts,'cape_shield_triangle_pairs_max':max(x['cape_shield_pairs'] for x in m['checks']),
 'source_geometry_materials_weights_rest_preserved':True,
 'policy':'Offline reference: one shake per eight complete idle choices; minimum four intervening gentle choices. See policy_receipt.json. Not wired to the game.',
 'pending':['Author visual verdict','Fresh cloth/current-equipment collision validation','Alternate shields/weapons and appearance combinations','Eight-facing sprite export and correct Cataphract carrier slots','Runtime per-unit rare-idle dispatch'],
 'preview_gifs':{k:{a:v[a] for a in ['frames','duration_ms','sha256']} for k,v in media.items() if k.endswith('.gif')}}
(H/'review_receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!='preview_gifs'},indent=2))
