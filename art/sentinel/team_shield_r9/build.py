import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paint_common as c
bpy.ops.wm.open_mainfile(filepath=str(c.r8.CANDIDATE))
faces=c.paint()
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE))
manifest={'baseline':str(c.r8.CANDIDATE),'baseline_sha256':c.h.base.sha(c.r8.CANDIDATE),'candidate':str(c.CANDIDATE),'candidate_sha256':c.h.base.sha(c.CANDIDATE),'object':c.WOOD,'material':c.PAINT,'selected_face_count':len(faces),'team_parameter':'SHCDE_Team_Color RGB node, linear team RGB; local preview adapter paints shield and updates garment tint nodes','protected':'All geometry, UVs, weights, mounts, pose, fingers, rest rig, actions, rear board, grip and original steel boss/rim material unchanged','status':'R8 shield shape/back fit accepted; R9 painted finish pending author review. Static material change only; no sprites or installation'}
inputs=[c.HERE/'paint_common.py',c.HERE/'team_region.json',c.HERE.parent/'round_shield_r8/shield_common.py',c.HERE.parent/'source_idle_r6/source_common.py',c.HERE.parent/'source_idle_r6/fit.json',c.HERE.parent/'gear/faolan_helmet.py',c.HERE.parent/'gear/hip_quiver.py',c.HERE.parent/'gear/sentinel_gear.py',c.HERE.parents[1]/'hoplite/game_ready_r1/sprite_config.json']
manifest['review_input_sha256']={str(p.relative_to(c.HERE.parents[2])).replace('\\','/'):c.h.base.sha(p) for p in inputs}
(c.HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print('Saved material-only team shield',flush=True)
