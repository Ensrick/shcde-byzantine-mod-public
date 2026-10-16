from pathlib import Path
import json,hashlib,ast
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);native=[]
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for style in ['scale','lamellar']:
    rows=json.loads((H/(style+'_selected_render_receipt.json')).read_text())['native'];assert len(rows)==2
    for row in rows:
        assert not row['lance_actual_surface_contacts'];assert len(row['checked_source_samples'])==46 and row['saved_readback_samples']==46;assert sha(row['scene'])==row['sha256'];native.append(row)
media=json.loads((H/'fitted_media_receipt.json').read_text());assert media['complete_loops']==8 and media['native_images']==344
inspection=json.loads((H/'SELF_REVIEW.json').read_text());assert inspection['sheet_count']==12
for row in inspection['sheets']:assert sha(row['path'])==row['sha256']
for p in H.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
protected=json.loads((H.parent/'design_r112/CURRENT_REVIEW.json').read_text())['native_setups']
for row in protected:assert sha(row['scene'])==row['sha256']
record={'review':media['review'],'scope':'Forward standing/moving shooting on both current outfits; current Border Rider changing lance carry fitted around Mameluke back equipment. Saber-only source unchanged.','source_alignment':json.loads((H/'source_alignment.json').read_text()),'offsets_world_m':{'standing':json.loads((H/'bounded_fit.json').read_text())['selected']['offset_world_m'],'moving':json.loads((H/'riding_fit.json').read_text())['selected']['offset_world_m']},'native_setups':native,'media_receipt_sha256':sha(H/'fitted_media_receipt.json'),'source_pose_and_saved_samples_per_setup':46,'shaft_crossings_at_these_samples':0,'known_limits':['Forward relative aim only; other seven aims and eight horse facings open.','Synchronized horse/shot clocks only; independent native clocks and render layers open.','Surface crossings checked for lance; sling/cuff complete contact finishing is separate.','Existing R112 cuff/underarm/waist and continuous rear-cloth observations retained.','Native cache-driven review setups, not baked game animation banks.'],'author_review':'pending','installed':False,'reviewer':'Sol self-review; no independent reviewer','preserved_R112_setup_hashes_verified':True}
record['self_review_receipt_sha256']=sha(H/'SELF_REVIEW.json')
assert not (H/'CURRENT_REVIEW.json').exists();(H/'CURRENT_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({'review':record['review'],'native_cases':len(native),'native_images':344,'lance_crossings':0}))
