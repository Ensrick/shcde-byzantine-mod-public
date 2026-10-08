"""Test exact recorded production matrices on the actual lance object."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import attachment_guard as guard
rows=json.loads((H/'precision_diagnostic.json').read_text())['rows']
ob=bpy.data.objects['Mameluke_Arabic_Lance_R42']
original=dict(rotation_mode=ob.rotation_mode,parent=ob.parent.name if ob.parent else None,constraints=[c.name for c in ob.constraints])
results={}
for mode in (original['rotation_mode'],'QUATERNION'):
    out=[];ob.rotation_mode=mode
    for q in rows:
        expected=Matrix(q['expected']);ob.matrix_world=expected;bpy.context.view_layer.update()
        out.append(dict(mode=q['mode'],aim=q['aim'],index=q['index'],**guard.measure(ob,expected)))
    results[mode]=out
(H/'rotation_storage_probe.json').write_text(json.dumps(dict(original=original,results=results),indent=2))
for mode,r in results.items():print('## R62 rotation storage',mode,'max actual vertex error m',max(q['max_world_vertex_error_m'] for q in r),flush=True)
