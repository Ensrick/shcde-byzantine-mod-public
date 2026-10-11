"""Distinguish raw cloth contact from post-surface modifier intersections."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *
source=ROOT/'cloth_a/inspection_frozen.blend'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
body=bpy.data.objects['Foot R1 | body']
body.hide_viewport=False
body.hide_set(False)
rows=[]
for f in (121,239):
    frame(f)
    surface=fit.evaluated(body)
    for role in ('mantle','cloak'):
        obj=bpy.data.objects['R17 | frozen native '+role]
        obj.hide_viewport=False
        obj.hide_set(False)
        mods=[dict(name=m.name,type=m.type,enabled=m.show_viewport,
            object=m.object.name if hasattr(m,'object') and m.object else None,
            thickness=m.thickness if hasattr(m,'thickness') else None) for m in obj.modifiers]
        actual=fit.evaluated(obj)
        enabled=[m for m in obj.modifiers if m.show_viewport]
        for m in enabled:
            m.show_viewport=False
        fit.update()
        raw=fit.evaluated(obj)
        rows.append(dict(frame=f,role=role,modifiers=mods,
            constraints=[dict(name=c.name,type=c.type,target=c.target.name if hasattr(c,'target') and c.target else None,
                bone=c.subtarget if hasattr(c,'subtarget') else None) for c in obj.constraints],
            raw=dict(vertices=len(raw[0]),triangles=len(raw[1]),body_crossings=len(fit.crossings(*raw,*surface))),
            actual=dict(vertices=len(actual[0]),triangles=len(actual[1]),body_crossings=len(fit.crossings(*actual,*surface)))))
        for m in enabled:
            m.show_viewport=True
dump(ROOT/'cloth_a/stage_diagnostic.json',dict(source_sha256=sha(source),samples=rows))
print(json.dumps(rows),flush=True)
