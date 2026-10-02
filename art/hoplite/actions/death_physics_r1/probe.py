import bpy, sys, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import b1_common as b1
import b2_common as b2
BASE=HERE.parents[1]/'buckle_metal_candidate/hoplite_buckle_metal.blend'
bpy.ops.wm.open_mainfile(filepath=str(BASE))
ctx=b1.Ctx();ctx.turntable.rotation_euler.z=0;ctx.detach()
bpy.context.view_layer.update()
result={'rig_world':[list(r) for r in ctx.rig.matrix_world], 'bones':{},'props':{}}
for n in b1.BODY:
 b=ctx.rig.pose.bones[n]
 result['bones'][n]={'parent':b.parent.name if b.parent else None,'length':b.length,'head':list(ctx.rig.matrix_world@b.head),'tail':list(ctx.rig.matrix_world@b.tail)}
for n,o in ctx.props.items():
 result['props'][n]={'bone':o.parent_bone,'dimensions':list(o.dimensions),'world':[list(r) for r in o.matrix_world]}
(HERE/'probe.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
