"""Record actual completed R46 check coverage and local preview inspection."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
m=json.loads((H/'manifest.json').read_text())
assert len(m['checks'])==144 and len(m['post_render_checks'])==114
assert set((x['idle'],x['phase']) for x in m['checks'])==set((k,p) for k in ['head_turn','head_shake'] for p in range(1,73))
protected=max(x['protected_limb_basis_error'] for x in m['checks'])
body=max(x['horse_body_basis_error'] for x in m['checks'])
render=max(x['post_render_pose_max_error'] for x in m['post_render_checks'])
assert max(protected,body,render)<2e-6
contacts={n:max(x['cape_surface_triangle_pairs'][n] for x in m['checks']) for n in m['checks'][0]['cape_surface_triangle_pairs']}
media=json.loads((H/'media_receipt.json').read_text())
assert len([k for k in media if k.endswith('.png')])==114
assert all(v['duration_ms']==3600 for k,v in media.items() if k.endswith('.gif'))
for k,v in media.items():assert hashlib.sha256((H/k).read_bytes()).hexdigest()==v['sha256']
out={'status':'PROPOSED: author motion verdict pending; not installed',
 'inspection':'All six QA pages covering every rendered phase inspected in full-mount and opposite-side horse-head views, including the full single-shake onset and recovery. GIF durations decoded and checked; not a claim of interactive playback or author approval.',
 'motion_samples':144,'fresh_image_pose_checks':114,'protected_rider_basis_max_error':protected,
 'native_non_head_horse_basis_max_error':body,'actual_post_render_pose_max_error':render,
 'maximum_head_local_angle_degrees':max(x['horse_head_local_angles_deg']['Head'] for x in m['checks']),
 'cape_surface_triangle_pairs_max':contacts,'cape_shield_triangle_pairs_max':max(x['cape_shield_pairs'] for x in m['checks']),
 'source_geometry_materials_weights_rest_preserved':True,
 'policy':'Offline reference: one shake per eight complete idle choices; minimum four intervening gentle choices. See policy_receipt.json. Not wired to the game.',
 'pending':['Author visual verdict','Fresh cloth/current-equipment collision validation','Alternate shields/weapons and appearance combinations','Eight-facing sprite export and correct Cataphract carrier slots','Runtime per-unit rare-idle dispatch'],
 'preview_gifs':{k:{a:v[a] for a in ['frames','duration_ms','sha256']} for k,v in media.items() if k.endswith('.gif')}}
(H/'review_receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!='preview_gifs'},indent=2))
