"""Read-only visible barding/UV/source-material inventory."""
from pathlib import Path
import bpy,json,numpy as np,hashlib
R=Path(__file__).resolve().parents[4]
OUT=R/'art/cataphract/review/varangian_barding_r4';OUT.mkdir(exist_ok=True)
obs=[]
for ob in bpy.context.scene.objects:
 if ob.type!='MESH' or ob.hide_render:continue
 if not any(w in ob.name.lower() for w in ('armor','barding','flank','croup','neck')):continue
 layers=[]
 for layer in ob.data.uv_layers:
  uv=np.array([list(x.uv) for x in layer.data]);layers.append({'name':layer.name,'min':uv.min(0).tolist(),'max':uv.max(0).tolist()})
 pts=np.array([list(ob.matrix_world@v.co) for v in ob.data.vertices])
 obs.append({'name':ob.name,'vertices':len(ob.data.vertices),'faces':len(ob.data.polygons),'bounds':[pts.min(0).tolist(),pts.max(0).tolist()],
 'uv':layers,'mats':[s.material.name if s.material else None for s in ob.material_slots],
 'mods':[(m.name,m.type,m.show_render) for m in ob.modifiers]})
report={'scene':bpy.data.filepath,'sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'visible_armor':obs}
(OUT/'probe.json').write_text(json.dumps(report,indent=2))
print('## visible armor',json.dumps(obs),flush=True)
