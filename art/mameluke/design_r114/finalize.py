from pathlib import Path
import json,hashlib,ast
H=Path(__file__).resolve().parent
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
media=json.loads((H/'media_receipt.json').read_text());assert media['complete_loops']==84 and media['native_images']==3556;inspection=json.loads((H/'SELF_REVIEW.json').read_text());assert inspection['author_review']=='pending';natives=[];actions=[]
for style in ['scale','lamellar']:
    for mode in ['stationary','riding']:
        case=style+'_'+mode;n=json.loads((H/(case+'_native.json')).read_text());assert sha(n['scene'])==n['sha256'];natives.append(n);r=json.loads((H/(case+'_fast_readback.json')).read_text());fits=json.loads((H/(case+'_fit.json')).read_text());assert len(r)==len(fits)==7
        for a in r:
            assert len(a['samples'])==46 and all(not q['shaft_contacts'] for q in a['samples']);f=next(q for q in fits if q['aim']==a['aim']);assert f['shaft_crossing_samples']==0;actions.append({'style':style,'mode':mode,'aim':a['aim'],'source_samples':46,'saved_native_samples':46,'shaft_crossings':0,'offset_world_m':f['offset_world_m'],'source':f['source']})
for r in inspection['sheets']:assert sha(r['path'])==r['sha256']
for p in H.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
for n in json.loads((H.parent/'design_r113/CURRENT_REVIEW.json').read_text())['native_setups']:assert sha(n['scene'])==n['sha256']
record={'review':media['review'],'scope':'Seven additional relative bow aims, both outfits standing/riding, saber/lance loadouts; current Border Rider changing lance carry fitted around Mameluke equipment. Approved forward R113 retained unchanged.','native_banks':natives,'actions':actions,'loadout_actions':56,'unique_outfit_movement_aim_actions':28,'samples_per_action':46,'source_and_reopened_observations_each':1288,'sampled_shaft_crossings':0,'media_receipt_sha256':sha(H/'media_receipt.json'),'self_review_receipt_sha256':sha(H/'SELF_REVIEW.json'),'source_alignment':json.loads((H/'source_alignment.json').read_text()),'known_limits':['Exact sampled native review banks, not continuous baked or final game banks.','Independent horse/upper-body clocks, eight world-facing sprite sets/layers/export/game remain open.','Shaft surfaces checked at46 phases, not continuous collision certification; full sling/cuff contact finish remains open.','Existing R112 cuff/lining/waist findings and inherited continuous rear-cloth seam retained.','Current demo finish and horse only; all palettes/horse combinations are separate.'],'author_review':'pending','installed':False,'reviewer':'Sol self-review, not independent'};assert not (H/'CURRENT_REVIEW.json').exists();(H/'CURRENT_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({'review':record['review'],'native_banks':4,'loadout_actions':56,'native_images':3556,'sampled_shaft_crossings':0}))
