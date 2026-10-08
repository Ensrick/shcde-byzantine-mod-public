import bpy,json,sys
import numpy as np
from pathlib import Path
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
o=bpy.data.objects['Lord_R10_Native_Free_Cloak'];c=next(m for m in o.modifiers if m.type=='CLOTH');c.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update()
keys=o.data.shape_keys.key_blocks
arrays={k.name:np.array([list(v.co) for v in k.data]) for k in keys}
rest=c.settings.rest_shape_key;basis=keys[0].name
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
result=dict(basis_key=basis,rest_shape_key=rest.name if rest else None,rest_difference=float(np.abs(arrays[rest.name]-arrays[basis]).max()) if rest else None,
 chest_matrix=[list(r) for r in chest],cloth_matrix=[list(r) for r in o.matrix_world],
 shape_keys=[k.name for k in keys][:8],settings={p:getattr(c.settings,p) for p in ['mass','quality','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','vertex_group_mass']})
np.savez_compressed(out/'input.npz',basis=arrays[basis],rest=arrays[rest.name] if rest else arrays[basis],chest=np.array(chest),cloth=np.array(o.matrix_world))
(out/'inspection.json').write_text(json.dumps(result,indent=2));print('## input',json.dumps(result),flush=True)
