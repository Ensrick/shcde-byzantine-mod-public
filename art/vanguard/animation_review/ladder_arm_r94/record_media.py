"""Run after inspecting all complete current-material multi-angle sheets."""
import json,hashlib
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());views=('front_quarter','side','rear_quarter','sword_side');receipts=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for view in views:
 r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256'] and r['frames']==list(range(1,289,6))
 sheets=[Path(m['raw_render_root'])/'review'/f'qa_{view}_{i}.jpg' for i in range(1,7)];gif=Path(m['raw_render_root'])/'review'/f'vanguard_ladder_{view}_r94.gif';assert gif.is_file() and all(p.is_file() for p in sheets)
 im=Image.open(gif);assert im.n_frames==48;duration=0
 for i in range(48):im.seek(i);duration+=im.info['duration']
 assert duration==4800;receipts.append(dict(view=view,frames=r['frames'],gif=str(gif),gif_sha256=sha(gif),reviewed_sheets=[dict(path=str(p),sha256=sha(p)) for p in sheets]))
report=dict(sha256=m['sha256'],status='complete_frame_sequence_review',reviewer='Codex',rendered_frame_count=192,reviewed_sheet_count=24,views=receipts,observations=['Left elbow and upper arm sit visibly lower through both rung cycles; arm still follows the climb instead of holding the previous high shoulder pose.','Existing closed hand follows the same rail-side path at a lower grip, with its original orientation retained.','Back shield and sheathed sword remain clear of each other and the named visible armor/limb surfaces.','Right arm, torso, head, legs, equipment and appearance retain the reviewed R93 movement/details.'],limits=['Phase-sheet inspection and separately decoded GIF timing/pixels, not real-time playback.','769 source-relative intermediate motion samples and 97 equipped surface samples; no continuous collision, guide-rung grasp or universal anatomical certificate.','Author judges shoulder/wrist naturalness; no approval inferred from numeric passes.','No native migration, sprites or installation. Preview resets after two rungs.'])
(HERE/'media_review.json').write_text(json.dumps(report,indent=2)+'\n');print('Recorded R94 complete four-angle inspection: 192 frames, 24 sheets.')
