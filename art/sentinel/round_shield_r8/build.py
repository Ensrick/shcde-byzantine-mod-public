import sys,json,hashlib
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
c.prepare()
bpy.ops.wm.open_mainfile(filepath=str(c.r6.CANDIDATE))
rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,bpy.data.actions[c.r6.ACTION]);bpy.context.scene.frame_set(1)
objects=c.install()
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest={'baseline':str(c.r6.CANDIDATE),'baseline_sha256':sha(c.r6.CANDIDATE),'candidate':str(c.CANDIDATE),'candidate_sha256':sha(c.CANDIDATE),'source':c.FIT['source'],'source_sha256':sha(c.FIT['source']),'texture_archive_sha256':sha(c.FIT['texture_archive']),'fit':c.FIT,'objects':{o.name:{'vertices':len(o.data.vertices),'faces':len(o.data.polygons)} for o in objects},'source_provenance':'User downloaded VikingShield.obj plus matching separately downloaded textures. Creator/page/license not confirmed from inspected files. Local review only; raw assets ignored.','status':'Alternate shield option, static author review pending; R7 preserved; no sprites or installation'}
inputs=[c.HERE/'fit.json',c.HERE/'shield_common.py',c.HERE.parent/'source_idle_r6/source_common.py',c.HERE.parent/'source_idle_r6/fit.json',c.HERE.parent/'gear/faolan_helmet.py',c.HERE.parent/'gear/hip_quiver.py',c.HERE.parent/'gear/sentinel_gear.py',c.HERE.parents[1]/'hoplite/game_ready_r1/sprite_config.json']
manifest['review_input_sha256']={str(p.relative_to(c.HERE.parents[2])).replace('\\','/'):sha(p) for p in inputs}
(c.HERE/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('Saved clean alternate shield candidate',flush=True)
