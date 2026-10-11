from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text());R=json.loads((H/'render_receipt.json').read_text());B=json.loads((H/'self_review_batches.json').read_text())
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert len(R['images'])==16 and len(B['pages'])==9
for row in R['images']+B['pages']:assert sha(row['path'])==row['sha256']
seen=[sheet for p in B['pages'] for sheet in p['sheets']]
assert len(seen)==18 and len(set(seen))==18
dest=H/'review_receipt.json';assert not dest.exists()
dest.write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],reviewer='authoring agent, self-review',author_review='pending',installed=False,
    native_images=R['images'],opened_batches=B['pages'],all16_native_frames_visually_inspected_in_native_size_before_after_sheets=True,
    observations=['All ten armor finishes retain the R96 body/horse/helmet/shield appearance outside the scoped chest and strap regions.',
        'Chest centers visibly follow the warm, blue-grey, ruddy, brass and charcoal plate finishes; rims remain gold even with silver elsewhere.',
        'Engraved crossed straps no longer use gold or silver metal finish. Original leather texture and response are restored; bright front-light highlights remain, rear straps read darker.',
        'Front/side/back/full views preserve model and shield placement. Red cloth, face and source relief remain.',
        'Two game-density proofs show smaller gold-outline chest highlights rather than the previous full gold/silver disk. These are static proofs, not installed or animated-unit acceptance.'],
    actual_guard_coverage=S['preserved'],limitations='Static material review only; original retained action bank is not connected/revalidated on fitted scale carrier. No independent or author verdict inferred.'),indent=2))
print('R97 nine opened batches / sixteen native frames recorded as self-review; author verdict pending.')
