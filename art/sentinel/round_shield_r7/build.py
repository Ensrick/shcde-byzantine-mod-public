import sys,json,hashlib
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
# Clean R6 scene preserves all source actions, without dressing borrowed bows.
bpy.ops.wm.open_mainfile(filepath=str(c.r6.CANDIDATE))
rig=bpy.data.objects[c.h.base.RIG]
c.h.carry.b1.ac.play(rig,bpy.data.actions[c.r6.ACTION]);bpy.context.scene.frame_set(1)
o=c.install()
for m in o.data.materials:
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image:n.image.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(c.CANDIDATE))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest={'baseline':str(c.r6.CANDIDATE),'baseline_sha256':sha(c.r6.CANDIDATE),'candidate':str(c.CANDIDATE),'candidate_sha256':sha(c.CANDIDATE),'source':c.FIT['source'],'source_sha256':sha(c.FIT['source']),'copied_source_sha256':sha(c.HERE/'_source'/'Medieval+shields.blend'),'texture_archive':'C:/Users/danjo/Downloads/textures.rar','texture_archive_sha256':sha('C:/Users/danjo/Downloads/textures.rar'),'source_object':'Round shield','vertices':len(o.data.vertices),'faces':len(o.data.polygons),'parent_bone':o.parent_bone,'matrix_basis':[list(row) for row in o.matrix_basis],'fit':c.FIT,'source_provenance':'User-downloaded human-authored Medieval shields set. Author/page/license not present in inspected source; local review only. Raw assets not committed.','status':'Static shield fit pending author review; no animation, sprites or installation'}
inputs=[c.HERE/'fit.json',c.HERE/'shield_common.py',c.HERE.parent/'source_idle_r6/source_common.py',c.HERE.parent/'source_idle_r6/fit.json',c.HERE.parent/'gear/faolan_helmet.py',c.HERE.parent/'gear/hip_quiver.py',c.HERE.parent/'gear/sentinel_gear.py',c.HERE.parents[1]/'hoplite/game_ready_r1/sprite_config.json']
manifest['review_input_sha256']={str(p.relative_to(c.HERE.parents[2])).replace('\\','/'):sha(p) for p in inputs}
(c.HERE/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('Saved clean shield-only R7 candidate',flush=True)
