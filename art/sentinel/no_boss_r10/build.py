import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import boss_common as c
bpy.ops.wm.open_mainfile(filepath=str(c.r9.CANDIDATE))
report=c.remove_boss_and_fill()
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE))
manifest={'baseline':str(c.r9.CANDIDATE),'baseline_sha256':c.h.base.sha(c.r9.CANDIDATE),'candidate':str(c.CANDIDATE),'candidate_sha256':c.h.base.sha(c.CANDIDATE),'change':report,'status':'R9 team finish accepted; removal of central steel boss pending review. Static model change, no sprites or installation.'}
inputs=[c.HERE/'boss_common.py',c.HERE/'team_region.json',c.HERE.parent/'team_shield_r9/paint_common.py',c.HERE.parent/'source_idle_r6/source_common.py',c.HERE.parent/'source_idle_r6/fit.json',c.HERE.parent/'gear/faolan_helmet.py',c.HERE.parent/'gear/hip_quiver.py',c.HERE.parent/'gear/sentinel_gear.py',c.HERE.parents[1]/'hoplite/game_ready_r1/sprite_config.json']
manifest['review_input_sha256']={str(p.relative_to(c.HERE.parents[2])).replace('\\','/'):c.h.base.sha(p) for p in inputs}
(c.HERE/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(report),flush=True)
