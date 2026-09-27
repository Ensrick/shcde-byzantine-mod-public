"""Record CC0 gait rig rest layout for exact retarget mapping."""
import bpy
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE/'_work'
rig=bpy.data.objects['AnimalArmature']
result={"rig":rig.name,
        "bones":[{"name":b.name,"parent":b.parent.name if b.parent else None,
                  "head":[round(x,4) for x in b.head_local],
                  "tail":[round(x,4) for x in b.tail_local],
                  "use_deform":b.use_deform} for b in rig.data.bones],
        "actions":[{"name":a.name,"range":list(a.frame_range)} for a in bpy.data.actions],
        "horse_mesh":{"verts":len(bpy.data.objects['Horse'].data.vertices),
                      "groups":[g.name for g in bpy.data.objects['Horse'].vertex_groups]}}
(OUT/'cc0_inspect.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('CC0 bones',len(result['bones']),'actions',len(result['actions']))
