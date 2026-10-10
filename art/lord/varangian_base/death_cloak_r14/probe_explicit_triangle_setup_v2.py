"""Test current generated-cloth replacement before another complete native run."""
import bpy,sys,json,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here))
from triangulate_cloth_input_v2 import triangulate_initial_cloth
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');cl.show_viewport=False
mesh,receipt=triangulate_initial_cloth(cloth,cl)
source=bpy.data.filepath;bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
receipt.update(source=source,groups=[(g.name,g.index) for g in cloth.vertex_groups])
(out/'triangle_setup_probe.json').write_text(json.dumps(receipt,indent=2));print('## Standalone explicit triangle setup PASS',flush=True)
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out/'Explicit_Triangle_Input.blend'),compress=True)
