"""Run only after viewing every sheet listed in self_review_batches.json."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent
def read(n):return json.loads((H/n).read_text())
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
S,R,M,B,A=map(read,['scene_receipt_v2.json','render_receipt.json','media_receipt.json','self_review_batches.json','transfer_audit_final.json'])
assert len(R['images'])==45 and len(B['outputs'])==15
for receipt in [R,M,B,A]:assert receipt['scene_sha256']==S['scene_sha256']==sha(S['scene'])
for row in R['images']+M['outputs']+B['outputs']:assert sha(row['path'])==row['sha256']
assert len({(r['kind'],r['key'],r['view']) for r in R['images']})==45
assert {r['key'] for r in R['images'] if r['kind']=='lamellar' and r['view']=='upper'}==set(S['registry'])
for view in ['upper','mounted','native_density']:
    assert {r['key'] for r in R['images'] if r['kind']=='scale' and r['view']==view}==set(S['registry'])
assert len(A['effective_silver_materials'])==10
review=dict(scene_sha256=S['scene_sha256'],reviewer='authoring agent, self-review',author_review='pending',installed=False,
    all45_native_images_visually_reviewed_via_native_size_dark_sheets=True,
    opened_visual_batches=B['outputs'],native_images=R['images'],
    observations=[
        'Actual lamellar vs scale: all five plate finish families remain distinct; gold/silver variants show corresponding ornament/helmet/shield/kit trim.',
        'The silver body conversion is visible on the chest medallion and shoulder binding areas, rather than remaining gold.',
        'Full rider/horse, front, side and back coverage retain accepted anatomy, shield position and scale geometry. Original scale pattern/relief remains visible.',
        'Game-density proofs inspect color readability only. Original source normal/UV/wear, geometry/poses/actions and gold variant graph/state equivalence are separately checked numerically.'
    ],limits=[
        'Self-review is not author acceptance or an independent reviewer.',
        'Different original body shapes/normal maps/poses produce different local highlights; matched camera/lights do not imply identical pixels.',
        'Static frame 1 only; old retained action bank is not connected/revalidated on scale carrier. Full teams/horse colors/loadouts/mounted-bow/action coverage and game integration remain open.'
    ])
path=H/'review_receipt.json';assert not path.exists();path.write_text(json.dumps(review,indent=2))
print('Recorded completed native color self-review; author verdict pending.')
