"""Record real complete-preview coverage after inspecting all QA pages."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
d=json.loads((H/'manifest.json').read_text());media=json.loads((H/'media_receipt.json').read_text())
assert len(d['checks'])==33 and len(d['post_render_checks'])==64
assert max(c['protected_limb_basis_error'] for c in d['checks'])<2e-6
assert max(c['native_horse_basis_error'] for c in d['checks'])<2e-6
assert max(c['pose_error'] for c in d['post_render_checks'])<2e-6
assert d['loop_error']<2e-5
assert all(m['frames']==32 and m['duration_ms']==800 for m in media.values())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/d['source']['scene'])==d['source']['scene_sha256']
assert sha(R/d['donor']['proof'])==d['donor']['proof_sha256']
receipt={'date':'2026-10-04','state':'PROPOSED','installed':False,
 'qa_review':'All 32 samples in quarter and side views, including endpoint join; current shown mace/small-round Black assembly only. Severe rear-skirt flare corrected; hind-leg/barding penetration remains in some strides, notably side phases 4–8. Gait/rider review only; not complete armor clearance.',
 'motion_checks':33,'post_render_checks':64,'loop_pose_error':d['loop_error'],
 'native_horse_basis_max_error':max(c['native_horse_basis_error'] for c in d['checks']),
 'protected_limb_basis_max_error':max(c['protected_limb_basis_error'] for c in d['checks']),
 'post_render_pose_max_error':max(c['pose_error'] for c in d['post_render_checks']),
 'chest_absorb_range_deg':[min(c['chest_absorb_deg'] for c in d['checks']),max(c['chest_absorb_deg'] for c in d['checks'])],
 'sampled_cape_contact_maxima':{n:max(c['cape_triangle_pairs'][n] for c in d['checks']) for n in d['checks'][0]['cape_triangle_pairs']},
 'barding_skin_repair':d['barding_skin_repair'],
 'cloth_status':d['cloth'],'check_limits':'Arm guard plus source/basis/mesh/material preservation and complete visual review; not a universal anatomical or collision certificate. Variant/action-fitting and new secondary physics pending.',
 'recipe_hashes':{p.name:sha(p) for p in [H/'inspect_walk.py',H/'render.py',H/'barding.py',H/'compose.py',H/'finalize_review.py']},'media':media}
(H/'review_receipt.json').write_text(json.dumps(receipt,indent=2))
pointer=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';p=json.loads(pointer.read_text())
p['walk_review']='art/cataphract/review/walk_current_r49/README.md'
p['walk_status']='R49 PROPOSED for gait/rider review: current corrected mace/small-round Black assembly on registered native walk, 32 samples/0.8 seconds. Full quarter/side cycle; guarded original limbs and grips retained. Severe rear armor flare fixed, but leg/barding intersections still require collision/heavy-cloth work. Author gait review, variants and export pending.'
pointer.write_text(json.dumps(p,indent=2)+'\n')
print(json.dumps({k:v for k,v in receipt.items() if k not in ['recipe_hashes','media']},indent=2))
