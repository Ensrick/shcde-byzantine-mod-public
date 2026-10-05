"""Run only after inspecting every final full-action phase sheet in all views."""
import json,hashlib,math
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());views=('front_quarter','side','rear_quarter','sword_side');receipts=[];sheetcount=0;framecount=0
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for view in views:
 r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256'];assert r['frames'][0]==1 and r['frames'][-1]<289
 sheets=[Path(m['raw_render_root'])/'review'/f'qa_{view}_{i}.jpg' for i in range(1,math.ceil(len(r['frames'])/8)+1)];gif=Path(m['raw_render_root'])/'review'/f'vanguard_ladder_{view}_r93.gif';assert gif.is_file() and all(p.is_file() for p in sheets)
 im=Image.open(gif);assert im.n_frames==len(r['frames']);duration=0
 for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
 assert duration==4800;sheetcount+=len(sheets);framecount+=len(r['frames'])
 receipts.append(dict(view=view,frames=r['frames'],preview_fps=r['preview_fps'],gif=str(gif),gif_sha256=sha(gif),reviewed_sheets=[dict(path=str(p),sha256=sha(p)) for p in sheets]))
report=dict(sha256=m['sha256'],status='complete_frame_sequence_review',reviewer='Codex',views=receipts,rendered_frame_count=framecount,reviewed_sheet_count=sheetcount,observations=['Complete alternating reach and bent-knee ascent viewed across two rungs; head counterpitch offsets part of the guide lean, with gaze direction still subject to author review.','Original arms/hands retain their source shapes; both hands are free with the sword sheathed.','Derived shield stays upright on the back; no obvious crossing of sword, armor, helmet or legs in the final sheets.','Current scratched helmet, scale armor, dark team sleeves and original belt equipment appearance retained.'],limits=['Full phase-sheet inspection, not real-time playback. Decoded GIF pixels/timing checked separately in compose.py.','97 sampled visible equipment/limb surface checks; rung grips, upper arm seams and anatomy not certified numerically.','Preview ladder is a guide, not runtime alignment. Two-rung loop resets height intentionally.','Author review, native migration, sprite export and installation pending.'])
(HERE/'media_review.json').write_text(json.dumps(report,indent=2)+'\n');print('Recorded complete climb inspection',framecount,'frames,',sheetcount,'sheets.')
