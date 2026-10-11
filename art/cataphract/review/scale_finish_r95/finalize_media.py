"""Merge independently composed complete clips after actual visual inspection."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent
ACTIONS=('mace_cheer','lance_cheer','death','arrow')
clips=[]
review=json.loads((H/'visual_review_progress.json').read_text(encoding='utf8'))
for a in ACTIONS:
    d=json.loads((H/f'media_{a}.json').read_text(encoding='utf8'))
    assert len(d['clips'])==3
    assert sum(x['decoded_frames'] for x in d['clips'])==review['actions'][a]['decoded_frames_inspected']
    assert review['actions'][a]['opposite_phases_inspected']==9
    clips.extend(d['clips'])
assert len(clips)==12 and sum(c['decoded_frames'] for c in clips)==1122
(H/'media_receipt.json').write_text(json.dumps({'clips':clips,'processing':'Native Blender renders composited, captioned and encoded only; no generated or painted model pixels.'},indent=2)+'\n',encoding='utf8')
print('Merged 12 complete clips / 1122 decoded frames; four visual reviews recorded')
