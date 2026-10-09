"""Record actual authoring-agent inspection, distinct from human approval."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text());M=json.loads((H/'media_receipt.json').read_text());D=json.loads((H/'caption_draft_media_receipt.json').read_text())
assert M['native_png_sha256']==D['native_png_sha256'],'Caption-only change altered native render bank'
draft=Path(S['scene']).parent/'caption_draft.gif'
assert hashlib.sha256(draft.read_bytes()).hexdigest()==D['gif_sha256']
V={'scene_sha256':S['sha256'],'reviewer':'Sol, authoring agent self-review','date':'2026-10-09',
 'self_review_status':'ready for author native review','author_arrow_verdict':'pending',
 'inspected':'All15 timestamped contact sheets:97 newly rendered native fall/settle phases per view,3 views,291 native frames. Also original-size frame1 in game/right, frame41 in game/right, and final193 in all3 views. Final GIF first frame/layout inspected separately; real-time playback not observed.',
 'inspection_sheets':M['inspection_sheets'],'native_views':['game','right','opposite'],'complete_fall_frames_per_view':97,
 'observations':[
  'Original armor, wrap, shield, patterned cloth and equipment retain the approved R70 appearance; no visible texture/material loss in these views.',
  'Arrow starts embedded in front horse barding; follows its entry through the roll rather than drifting as a separate prop.',
  'Actual shaft orientation is initially foreshortened in the true side view. Game/oblique roll and grounded views show the tail/shaft; no new enlargement or unnatural floating mount introduced.',
  'Native final193 images show the same fallen horse/rider and original released props; arrow remains planted. Exact one-second whole-arrow hold is checked numerically and represented by repeated native193 PNGs.',
  'No obvious arrow teleports, reins catches, geometry explosions or detached body parts introduced in the inspected phase sequence.'
 ],
 'limits':[
  'The existing right view foreshortens the rider corpse and can appear seated; the approved R70 geometry/motion is exactly preserved. Game/opposite show the fall and corpse more clearly.',
  'The original blood pool is subtle and partly covered; no new blood placement or size change was requested.',
  'Still-sheet inspection and numeric checks do not establish real-time motion naturalness or continuous clearance. Author native verdict remains pending.',
  'Only the shown saber/Seljuk-shield armor/team palette. Ordinary lance death, other appearances and game translation remain separate.'
 ],'installed':False}
(H/'visual_review.json').write_text(json.dumps(V,indent=2),encoding='utf-8')
(H/'caption_failure.json').write_text(json.dumps({'draft_gif':str(draft),'draft_sha256':D['gif_sha256'],'corrected_gif':M['gif'],'corrected_sha256':M['gif_sha256'],'native_png_bank_identical':True,'failure':'Damaged caption separators from implicit Windows default text decoding','correction':'Explicit UTF-8 source reads and ASCII caption separators; GIF palette optimization only','native_scene_unchanged':True},indent=2))
print('Recorded inspected full native sequence; identical render bank after caption-only correction')
