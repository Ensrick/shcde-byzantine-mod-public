import sys,json
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pattern_common as c
rig,cam=c.r10.setup_after();c.r9.team(c.r9.RED)
o=bpy.data.objects[c.r9.WOOD];selected=[p for p in o.data.polygons if p.material_index==o.data.materials.find(c.r9.PAINT)]
assert len(selected)==178
proof={'object':o.name,'faces':len(selected),'vertices':len({v for p in selected for v in p.vertices}),'new_uv_layer':c.UV,'source_plane':'Raw OBJ X/Y, source +Y up, +Z outward; displayed round face verified on R10','projection_center_source':c.CENTRE,'projection_radius_source':c.RADIUS}
c.h.render.HERE=c.HERE;c.h.render.diagnostic([o.name]);c.h.render.render('selection',180)
(c.HERE/'selection.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof),flush=True)
