"""Run only AFTER inspecting the final complete phase sheets for all four views."""
import json,hashlib,math
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());views=('front_quarter','side','rear_quarter','sword_side');receipts=[]
for view in views:
 r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256'] and r['frames']==list(range(1,41,2))
 sheets=[Path(m['raw_render_root'])/'review'/f'qa_{view}_{i}.jpg' for i in range(1,4)];gif=Path(m['raw_render_root'])/'review'/f'vanguard_sprint_{view}_r92.gif';assert gif.is_file() and all(p.is_file() for p in sheets)
 im=Image.open(gif);assert im.n_frames==20;duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert duration==670
 receipts.append(dict(view=view,frames=r['frames'],preview_fps=30,gif=str(gif),gif_sha256=hashlib.sha256(gif.read_bytes()).hexdigest(),reviewed_sheets=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sheets]))
report=dict(sha256=m['sha256'],status='complete_frame_sequence_review',reviewer='Codex',views=receipts,rendered_frame_count=80,reviewed_sheet_count=12,observations=['The upper-body chain is visibly more upright through the cycle; source leg stride/support/flight and timing retained.','Shield stays in a steadier upright guarded carry; the whole left chain and original grasp remain connected.','Author-liked sword-arm local swing retained, carried by the lifted torso rather than changed independently.','No obvious shield/knee/boot crossing, weapon/armor penetration or hand detachment in the final phase sheets.','Approved armor, scratched helmet, sleeves, original fists and sword appearance preserved.'],limits=['Complete phase-sheet inspection and decoded GIF timing/pixels, not real-time playback or native game timing.','81 half-frame equipped surface checks, 129 saved-R91 scoped motion comparisons and 81 prop-ground measurements; not continuous collision or universal anatomical certification.','New torso/shield correction requires author review. R90 walk remains separately accepted.','No native-rig migration, sprite export or installation.'])
(HERE/'media_review.json').write_text(json.dumps(report,indent=2)+'\n');print('Recorded full final sprint inspection: 80 frames, four views, 12 sheets.')
