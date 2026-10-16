from pathlib import Path
import json,numpy as np,hashlib
H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);cases=['scale_stationary','lamellar_stationary','scale_riding','lamellar_riding'];samples=[];natives=[];full_differences=[]
for case in cases:
 n=json.loads((H/(case+'_fast_native.json')).read_text());natives.append(n)
 for row in json.loads(Path(n['actions']).read_text()):samples.extend(row['samples'])
 # Appearance-independent support geometry is checked from independently fitted arrays.
for mode in ['stationary','riding']:
 a=json.loads((H/('scale_'+mode+'_fast_actions.json')).read_text());b=json.loads((H/('lamellar_'+mode+'_fast_actions.json')).read_text())
 for ar,br in zip(a,b):
  with np.load(ar['cache']) as x,np.load(br['cache']) as y:assert max(float(np.abs(x[k]-y[k]).max()) for k in ['sling','cuffs'])<2e-5
slow=json.loads((H/'scale_stationary_actions.json').read_text());fast=json.loads((H/'scale_stationary_fast_actions.json').read_text());assert len(slow)==len(fast)==8
for a,b in zip(slow,fast):
 with np.load(a['cache']) as x,np.load(b['cache']) as y:full_differences.append(max(float(np.abs(x[k]-y[k]).max()) for k in ['sling','cuffs']))
assert max(full_differences)<2e-5
result={'native_banks':natives,'shield_space_samples':len(samples),'actual_full_native_readbacks':sum('actual_native_readback' in s for s in samples),'all_phase_full_native_equivalence_reference':'Original build1 completed scale_stationary all8 aims/46 samples; original caches retained. Optimized rigid shield path compared against all368 full native samples.','full_native_equivalence_max_m':max(full_differences),'original_exposed_vertex_observations':sum(s['baseline_exposed_vertices'] for s in samples),'candidate_exposed_vertex_observations':sum(s['candidate_exposed_vertices'] for s in samples),'native_shield_triangle_pairs':sum(s['native_shield_triangle_pairs'] for s in samples),'max_endpoint_relative_error_m':max(s['endpoint_relative_error_m'] for s in samples),'max_cuff_slide_m':max(v['slide_m'] for s in samples for v in s['cuff_slides']),'max_cross_section_error_m':max(s['cross_section_error_m'] for s in samples),'scope':'Eight relative shooting directions on two outfits, standing/riding. Exact sampled support geometry, four complete native pose readbacks per action. Full native reference comparison for all standing scale phases. Body, original fingers, shield and pole geometry/poses/materials unchanged. Does not certify continuous between-sample/full garment contacts or game.'}
(H/'validation_summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='native_banks'},indent=2))
