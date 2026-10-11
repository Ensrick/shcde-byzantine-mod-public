"""Compare actual resting drape before/after the sewn CHILD_OF is evaluated."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
source=ROOT/'cloth_e/inspection_native.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
for o in bpy.context.scene.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=False
frame(1)
surface=fit.evaluated(bpy.data.objects['Foot R1 | body'])
rows=[]
for role in ('mantle',):
    obj=bpy.data.objects['R17 | native '+role]
    obj.hide_viewport=False
    obj.hide_set(False)
    c=next(c for c in obj.constraints if c.type=='CHILD_OF')
    c.influence=0
    fit.update()
    without=obj.matrix_world.copy()
    before=len(fit.crossings(*fit.evaluated(obj),*surface))
    c.influence=1
    fit.update()
    after=obj.matrix_world.copy()
    rows.append(dict(role=role,before_attachment_body_pairs=before,
        after_attachment_body_pairs=len(fit.crossings(*fit.evaluated(obj),*surface)),
        maximum_matrix_change=float(np.max(np.abs(np.array(after)-np.array(without)))),
        world_translation_delta=list(after.translation-without.translation),
        bone_length=bpy.data.objects['Templar'].pose.bones[P+'Spine2'].bone.length))
dump(ROOT/'cloth_e/attachment_diagnostic.json',dict(source_sha256=sha(source),rows=rows))
print(json.dumps(rows),flush=True)
