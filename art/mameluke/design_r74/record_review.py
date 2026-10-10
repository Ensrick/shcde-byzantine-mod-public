"""Record the authoring agent's actual phase-sheet/native/GIF-frame inspection."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'intake.json').read_text())['output']);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sheets=sorted(H.glob('inspect_*_game_*.jpg'))+sorted(H.glob('inspect_*_right_*.jpg'))+sorted(H.glob('inspect_*_back_*.jpg'));assert len(sheets)==18
native=[O/l/'review'/v/f'p{f:03d}.png' for l in ['saber'] for v in ['game','right','back'] for f in [1,37,143]]
native += [O/'lance'/'review'/'game'/'p001.png']+[O/'lance'/'review'/v/'p037.png' for v in ['game','right','back']]
encoded=sorted(H.glob('inspect_encoded_*.png'));assert len(encoded)==6
review={'reviewer':'Authoring agent self-review, not independent human approval','all_phase_sheets_inspected':True,'critical_native_pngs_inspected':True,'encoded_gif_frames_inspected':True,'actual_images_sha256':{str(p):sha(p) for p in sheets+native+encoded},'native_frames_covered':432,'observations':['All72 native phases from each3-angle bank for both loadouts viewed in actual sheets.','Horse and rider stay seated together; subtle head/torso fidget, consistent armor coverage and equipment support.','Original carry fist shapes and shield attachment remain; saber/lance grips do not visibly drift in sampled phases.','Complete fixed native framing includes whole horse and held weapons; decoded GIF start/middle/end retain appearance and frame order.'],'limits':'Static phase-sheet and decoded-frame inspection, not actual real-time playback. Sparse motion and metallic sampling noise remain visible; author should judge the timed GIF. Sampled geometry passes do not prove continuous clearance or universal human anatomy. Current palette/plain loadouts only.','author_native_approval':False,'installed':False}
(H/'visual_review.json').write_text(json.dumps(review,indent=2),encoding='utf-8')
print('Actual authoring visual inspection recorded; human verdict pending')
