"""Record full frame-sheet review after Codex inspects all twenty sheets."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
m=json.loads((HERE/'manifest.json').read_text());views=('front_quarter','side','rear_quarter','sword_side')
receipts=[]
for view in views:
 r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256'] and len(r['frames'])==40
 sheets=[Path(m['raw_render_root'])/'review'/f'qa_{view}_{i}.jpg' for i in range(1,6)]
 gif=Path(m['raw_render_root'])/'review'/f'vanguard_walk_{view}_r90.gif'
 assert gif.is_file() and all(p.is_file() for p in sheets)
 receipts.append({'view':view,'frames':r['frames'],'gif':str(gif),'gif_sha256':hashlib.sha256(gif.read_bytes()).hexdigest(),'reviewed_contact_sheets':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sheets]})
report={'sha256':m['sha256'],'status':'complete_frame_sequence_review','reviewer':'Codex','views':receipts,'rendered_frame_count':160,'reviewed_sheet_count':20,'observations':['The approved lowered elbow and upright shield persist across both steps.','Shield hand and forearm stay fitted; no visible detached grip or sudden wrist flip.','The right sword arm retains the accepted walking swing, with both legs carrying the stride.','Original helmet, armor, original fists, sleeves and sword appearance retained.','No obvious shield/foot or shield/leg crossing in the inspected frame sequence.'],'limits':['Frame-sheet review, not real-time GIF playback or native in-game timing.','161 half-frame sampled equipped checks are not continuous collision or universal anatomical certification.','Author accepted the static carry; the complete walk still needs author review.','No sprite export, game installation or new sprint has been performed.']}
(HERE/'media_review.json').write_text(json.dumps(report,indent=2)+'\n')
print('Recorded review of 160 frames across four views; author review pending.')
